"""Pruebas de integracion: servidor HTTP real + gestor + almacen.

Se levanta el servidor en un hilo, en un puerto libre que elige el sistema
operativo, y se le hacen peticiones reales con urllib.
"""

import http.client
import json
import threading
import urllib.error
import urllib.request

import pytest

import almacen
import api
import gestor


@pytest.fixture
def servidor(tmp_path):
    """Arranca la API con datos cargados desde un JSON y la apaga al final."""
    # Setup: datos de prueba en un archivo temporal, como en la app real
    gestor.agregarProducto("A001", "Cafe de grano 500g", 185.0, 12)
    gestor.agregarProducto("B002", "Chocolate en polvo", 78.9, 2)
    ruta = str(tmp_path / "datos.json")
    almacen.guardar_datos(ruta)
    gestor.reiniciar_sistema()
    almacen.cargar_datos(ruta)
    api.reiniciar_idempotencia()

    srv = api.crear_servidor("127.0.0.1", 0)  # puerto 0 = cualquiera libre
    # poll_interval chico: shutdown() espera hasta un "poll" completo (0.5 s
    # por defecto) y eso hacia lenta la suite (ver evidencia, bloque 4)
    hilo = threading.Thread(
        target=srv.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True
    )
    hilo.start()
    host, puerto = srv.server_address[:2]
    yield f"http://{host}:{puerto}"

    # Teardown
    srv.shutdown()
    srv.server_close()
    api.reiniciar_idempotencia()


def peticion(url, metodo="GET", datos=None, headers=None):
    """Hace una peticion HTTP y regresa (status, headers, cuerpo como dict)."""
    cuerpo = json.dumps(datos).encode("utf-8") if datos is not None else None
    req = urllib.request.Request(url, data=cuerpo, method=metodo)
    req.add_header("Content-Type", "application/json")
    for nombre, valor in (headers or {}).items():
        req.add_header(nombre, valor)
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, resp.headers, json.loads(resp.read())
    except urllib.error.HTTPError as error:
        return error.code, error.headers, json.loads(error.read())


def test_get_productos_regresa_el_inventario_cargado(servidor):
    # Act
    status, headers, cuerpo = peticion(f"{servidor}/productos")

    # Assert
    assert status == 200
    assert headers["Content-Type"] == "application/json; charset=utf-8"
    assert [p["codigo"] for p in cuerpo["productos"]] == ["A001", "B002"]


def test_flujo_completo_venta_idempotente_y_reporte(servidor):
    # Arrange
    venta = {"codigo": "A001", "cantidad": 3}
    clave = {"Idempotency-Key": "caja1-0001"}

    # Act: la caja manda la venta y la reintenta por un "timeout"
    status_1, _, cuerpo_1 = peticion(f"{servidor}/ventas", "POST", venta, clave)
    status_2, _, cuerpo_2 = peticion(f"{servidor}/ventas", "POST", venta, clave)
    _, _, inventario = peticion(f"{servidor}/productos")

    # Assert
    assert status_1 == 201
    assert status_2 == 201
    assert cuerpo_2["venta"]["folio"] == cuerpo_1["venta"]["folio"] == 1
    assert cuerpo_1["venta"]["ticket"].startswith("TIENDA LA ESQUINA")
    stock_a001 = inventario["productos"][0]["stock"]
    assert stock_a001 == 9  # solo se desconto una vez


def test_post_stock_insuficiente_regresa_409(servidor):
    # Act
    status, headers, cuerpo = peticion(
        f"{servidor}/ventas", "POST", {"codigo": "B002", "cantidad": 10}
    )

    # Assert
    assert status == 409
    assert headers["Content-Type"] == "application/json; charset=utf-8"
    assert cuerpo["error"]["codigo"] == "stock_insuficiente"


def test_post_sin_cuerpo_regresa_400(servidor):
    # Act
    status, _, cuerpo = peticion(f"{servidor}/ventas", "POST")

    # Assert
    assert status == 400
    assert cuerpo["error"]["codigo"] == "json_invalido"


@pytest.mark.parametrize(
    ("metodo", "ruta"),
    [("GET", "/otra"), ("GET", "/ventas"), ("POST", "/productos")],
)
def test_ruta_desconocida_regresa_404(servidor, metodo, ruta):
    # Act
    datos = {} if metodo == "POST" else None
    status, _, cuerpo = peticion(f"{servidor}{ruta}", metodo, datos)

    # Assert
    assert status == 404
    assert cuerpo["error"]["codigo"] == "ruta_no_encontrada"


# ---------------------------------------------------------------
# Agregadas despues del mutation testing (mutantes que sobrevivian)
# ---------------------------------------------------------------


def test_post_a_subruta_de_ventas_regresa_404(servidor):
    # Act: "/ventas/1" no es "/ventas" aunque empiece igual
    status, _, cuerpo = peticion(f"{servidor}/ventas/1", "POST", {})

    # Assert
    assert status == 404
    assert cuerpo["error"]["codigo"] == "ruta_no_encontrada"


def test_post_sin_content_length_se_trata_como_cuerpo_vacio(servidor):
    # Arrange: http.client permite mandar la peticion sin ese header
    host, puerto = servidor.removeprefix("http://").split(":")
    conexion = http.client.HTTPConnection(host, int(puerto), timeout=5)

    # Act
    conexion.putrequest("POST", "/ventas")
    conexion.endheaders()
    respuesta = conexion.getresponse()
    cuerpo = json.loads(respuesta.read())
    conexion.close()

    # Assert
    assert respuesta.status == 400
    assert cuerpo["error"]["codigo"] == "json_invalido"


def test_respuesta_manda_acentos_en_utf8(servidor):
    # Arrange
    gestor.agregarProducto("C001", "Jabón", 21.0, 5)

    # Act: se lee el cuerpo crudo, sin json.loads
    with urllib.request.urlopen(f"{servidor}/productos", timeout=5) as resp:
        crudo = resp.read()

    # Assert
    assert "Jabón".encode() in crudo
    assert rb"\u00f3" not in crudo  # asi se veria con ensure_ascii=True
