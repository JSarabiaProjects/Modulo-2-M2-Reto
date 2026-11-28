"""Pruebas unitarias de la API REST (funciones de api.py, sin servidor)."""

import json
import socket

import pytest

import api
import gestor


@pytest.fixture(autouse=True)
def idempotencia_limpia():
    """Olvida las Idempotency-Key guardadas entre una prueba y otra."""
    api.reiniciar_idempotencia()
    yield
    api.reiniciar_idempotencia()


@pytest.fixture
def inventario_basico():
    """Dos productos: uno con stock suficiente y otro casi agotado."""
    gestor.agregarProducto("A001", "Cafe de grano 500g", 185.0, 12)
    gestor.agregarProducto("B002", "Chocolate en polvo", 78.9, 2)


def a_bytes(datos) -> bytes:
    """Convierte un dict al cuerpo JSON que mandaria un cliente HTTP."""
    return json.dumps(datos).encode("utf-8")


# ---------------------------------------------------------------
# GET /productos
# ---------------------------------------------------------------


def test_listar_productos_con_inventario_regresa_200_y_lista(inventario_basico):
    # Act
    status, cuerpo = api.listar_productos()

    # Assert
    assert status == 200
    codigos = [p["codigo"] for p in cuerpo["productos"]]
    assert codigos == ["A001", "B002"]


def test_listar_productos_inventario_vacio_regresa_lista_vacia():
    # Act
    status, cuerpo = api.listar_productos()

    # Assert
    assert status == 200
    assert cuerpo == {"productos": []}


# ---------------------------------------------------------------
# POST /ventas: caso exitoso
# ---------------------------------------------------------------


def test_procesar_venta_valida_regresa_201_y_descuenta_stock(inventario_basico):
    # Arrange
    cuerpo = a_bytes({"codigo": "A001", "cantidad": 3})

    # Act
    status, respuesta = api.procesar_venta(cuerpo)

    # Assert
    assert status == 201
    venta = respuesta["venta"]
    assert venta["folio"] == 1
    assert venta["total"] == 611.61
    assert gestor.INVENTARIO["A001"]["stock"] == 9
    assert len(gestor.VENTAS) == 1


def test_procesar_venta_cliente_vip_aplica_descuento_vip(inventario_basico):
    # Arrange: subtotal 555 -> 5 % volumen + 2 % VIP = 38.85 de descuento
    cuerpo = a_bytes({"codigo": "A001", "cantidad": 3, "cliente": "VIP-Juan"})

    # Act
    status, respuesta = api.procesar_venta(cuerpo)

    # Assert
    assert status == 201
    assert respuesta["venta"]["descuento"] == 38.85
    assert respuesta["venta"]["cliente"] == "VIP-Juan"


# ---------------------------------------------------------------
# POST /ventas: validaciones (edge cases)
# ---------------------------------------------------------------


def assert_error(status, respuesta, status_esperado, codigo_esperado):
    """Revisa el status y el formato uniforme de error."""
    assert status == status_esperado
    assert respuesta["error"]["codigo"] == codigo_esperado
    assert respuesta["error"]["mensaje"]


@pytest.mark.parametrize(
    "cuerpo",
    [b"esto no es json", b"", b"[1, 2, 3]", b'"texto"', b"\xff\xfe"],
    ids=["texto", "vacio", "lista", "cadena", "no_utf8"],
)
def test_procesar_venta_json_invalido_regresa_400(inventario_basico, cuerpo):
    # Act
    status, respuesta = api.procesar_venta(cuerpo)

    # Assert
    assert_error(status, respuesta, 400, "json_invalido")


@pytest.mark.parametrize(
    "datos",
    [{"cantidad": 1}, {"codigo": "", "cantidad": 1}, {"codigo": 123, "cantidad": 1},
     {"codigo": None, "cantidad": 1}],
    ids=["falta", "vacio", "numero", "none"],
)
def test_procesar_venta_codigo_invalido_regresa_400(inventario_basico, datos):
    # Act
    status, respuesta = api.procesar_venta(a_bytes(datos))

    # Assert
    assert_error(status, respuesta, 400, "codigo_invalido")


@pytest.mark.parametrize(
    "cantidad",
    [0, -1, 2.5, "3", True, None],
    ids=["cero", "negativa", "decimal", "texto", "booleano", "none"],
)
def test_procesar_venta_cantidad_invalida_regresa_400(inventario_basico, cantidad):
    # Arrange
    cuerpo = a_bytes({"codigo": "A001", "cantidad": cantidad})

    # Act
    status, respuesta = api.procesar_venta(cuerpo)

    # Assert
    assert_error(status, respuesta, 400, "cantidad_invalida")


def test_procesar_venta_sin_cantidad_regresa_400(inventario_basico):
    # Act
    status, respuesta = api.procesar_venta(a_bytes({"codigo": "A001"}))

    # Assert
    assert_error(status, respuesta, 400, "cantidad_invalida")


def test_procesar_venta_cliente_no_texto_regresa_400(inventario_basico):
    # Arrange
    cuerpo = a_bytes({"codigo": "A001", "cantidad": 1, "cliente": 99})

    # Act
    status, respuesta = api.procesar_venta(cuerpo)

    # Assert
    assert_error(status, respuesta, 400, "cliente_invalido")


def test_procesar_venta_producto_inexistente_regresa_404(inventario_basico):
    # Act
    status, respuesta = api.procesar_venta(a_bytes({"codigo": "Z999", "cantidad": 1}))

    # Assert
    assert_error(status, respuesta, 404, "producto_no_existe")


def test_procesar_venta_stock_insuficiente_regresa_409(inventario_basico):
    # Act: B002 solo tiene 2 unidades
    status, respuesta = api.procesar_venta(a_bytes({"codigo": "B002", "cantidad": 3}))

    # Assert
    assert_error(status, respuesta, 409, "stock_insuficiente")


def test_procesar_venta_cantidad_igual_al_stock_si_procede(inventario_basico):
    # Act: limite exacto, se vende todo el stock
    status, _ = api.procesar_venta(a_bytes({"codigo": "B002", "cantidad": 2}))

    # Assert
    assert status == 201
    assert gestor.INVENTARIO["B002"]["stock"] == 0


def test_procesar_venta_con_error_no_modifica_nada(inventario_basico):
    # Arrange
    stock_antes = gestor.INVENTARIO["B002"]["stock"]

    # Act
    api.procesar_venta(a_bytes({"codigo": "B002", "cantidad": 50}))

    # Assert
    assert gestor.INVENTARIO["B002"]["stock"] == stock_antes
    assert gestor.VENTAS == []


# ---------------------------------------------------------------
# POST /ventas: idempotencia
# ---------------------------------------------------------------


def test_misma_clave_y_mismo_cuerpo_no_duplica_la_venta(inventario_basico):
    # Arrange
    cuerpo = a_bytes({"codigo": "A001", "cantidad": 2})
    primera = api.procesar_venta(cuerpo, "clave-1")

    # Act: el cliente reintenta la misma peticion
    segunda = api.procesar_venta(cuerpo, "clave-1")

    # Assert
    assert segunda == primera
    assert len(gestor.VENTAS) == 1
    assert gestor.INVENTARIO["A001"]["stock"] == 10


def test_misma_clave_con_otro_cuerpo_regresa_409(inventario_basico):
    # Arrange
    api.procesar_venta(a_bytes({"codigo": "A001", "cantidad": 2}), "clave-1")

    # Act
    status, respuesta = api.procesar_venta(
        a_bytes({"codigo": "A001", "cantidad": 5}), "clave-1"
    )

    # Assert
    assert_error(status, respuesta, 409, "idempotencia_conflicto")
    assert len(gestor.VENTAS) == 1


def test_claves_distintas_registran_ventas_distintas(inventario_basico):
    # Arrange
    cuerpo = a_bytes({"codigo": "A001", "cantidad": 1})

    # Act
    _, primera = api.procesar_venta(cuerpo, "clave-1")
    _, segunda = api.procesar_venta(cuerpo, "clave-2")

    # Assert
    assert primera["venta"]["folio"] == 1
    assert segunda["venta"]["folio"] == 2


def test_sin_clave_cada_peticion_registra_una_venta(inventario_basico):
    # Arrange
    cuerpo = a_bytes({"codigo": "A001", "cantidad": 1})

    # Act
    api.procesar_venta(cuerpo)
    api.procesar_venta(cuerpo)

    # Assert
    assert len(gestor.VENTAS) == 2


def test_reintento_despues_de_un_error_se_vuelve_a_evaluar(inventario_basico):
    # Arrange: la primera falla por falta de stock
    cuerpo = a_bytes({"codigo": "B002", "cantidad": 5})
    status_1, _ = api.procesar_venta(cuerpo, "clave-1")
    gestor.actualizar_stock("B002", 10)

    # Act: se reintenta con la misma clave cuando ya hay stock
    status_2, _ = api.procesar_venta(cuerpo, "clave-1")

    # Assert
    assert status_1 == 409
    assert status_2 == 201


def test_mismo_cuerpo_con_llaves_en_otro_orden_es_la_misma_peticion(
    inventario_basico,
):
    # Arrange
    api.procesar_venta(b'{"codigo": "A001", "cantidad": 1}', "clave-1")

    # Act
    status, _ = api.procesar_venta(b'{"cantidad": 1, "codigo": "A001"}', "clave-1")

    # Assert
    assert status == 201
    assert len(gestor.VENTAS) == 1


# ---------------------------------------------------------------
# api.main(): arranque del servidor (sin abrir un puerto real)
# ---------------------------------------------------------------


class ServidorFalso:
    """Simula el HTTPServer: serve_forever 'recibe' un Ctrl+C."""

    def __init__(self):
        self.cerrado = False

    def serve_forever(self):
        raise KeyboardInterrupt

    def server_close(self):
        self.cerrado = True


def test_main_usa_puerto_por_defecto_y_cierra_con_ctrl_c(monkeypatch, capsys):
    # Arrange
    falso = ServidorFalso()
    usados = []

    def crear_falso(host, puerto):
        usados.append((host, puerto))
        return falso

    monkeypatch.setattr(api, "crear_servidor", crear_falso)

    # Act
    api.main([])

    # Assert
    assert usados == [("127.0.0.1", 8888)]
    assert falso.cerrado
    salida = capsys.readouterr().out
    assert "Datos cargados de" in salida
    assert "Servidor detenido." in salida


def test_main_acepta_puerto_como_argumento(monkeypatch):
    # Arrange
    usados = []

    def crear_falso(host, puerto):
        usados.append(puerto)
        return ServidorFalso()

    monkeypatch.setattr(api, "crear_servidor", crear_falso)

    # Act
    api.main(["9000"])

    # Assert
    assert usados == [9000]


# ---------------------------------------------------------------
# Bug: puerto ocupado (bloque 4). Antes salia un PermissionError crudo.
# ---------------------------------------------------------------


def test_main_con_puerto_ocupado_muestra_mensaje_claro(capsys):
    # Arrange: otro "programa" ya escucha en un puerto que elige el sistema
    otro = socket.socket()
    otro.bind(("127.0.0.1", 0))
    otro.listen()
    puerto_ocupado = otro.getsockname()[1]

    # Act
    with pytest.raises(SystemExit) as salida:
        api.main([str(puerto_ocupado)])
    otro.close()

    # Assert
    assert salida.value.code == 1
    mensaje = capsys.readouterr().err
    assert f"No se pudo usar el puerto {puerto_ocupado}" in mensaje
    assert "python api.py" in mensaje  # sugiere como usar otro puerto


def test_main_con_puerto_no_numerico_muestra_mensaje_claro(capsys):
    # Act
    with pytest.raises(SystemExit) as salida:
        api.main(["ocho mil"])

    # Assert
    assert salida.value.code == 1
    assert "El puerto debe ser un numero" in capsys.readouterr().err
