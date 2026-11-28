"""API REST de la tienda "La Esquina" (solo biblioteca estandar).

Expone el inventario y el registro de ventas por HTTP reutilizando la
logica de gestor.py. Ver docs/especificacion.md.
"""

import json
import os
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any

import almacen
import gestor

Respuesta = tuple[int, dict[str, Any]]

HOST = "127.0.0.1"
# 8000 y 8080 suelen estar ocupados por otros servidores de desarrollo
PUERTO = 8888
# Mismo archivo semilla que usa el menu de consola (raiz del repositorio)
ARCHIVO_DATOS = os.path.join(os.path.dirname(__file__), "..", "datos_ejemplo.json")

# Traduccion de los mensajes de gestor.ultimo_error a (status HTTP, codigo)
ERRORES_GESTOR: dict[str, tuple[int, str]] = {
    "codigo vacio": (400, "codigo_invalido"),
    "producto no existe": (404, "producto_no_existe"),
    "cantidad invalida": (400, "cantidad_invalida"),
    "stock insuficiente": (409, "stock_insuficiente"),
}

# Idempotency-Key -> (datos de la peticion, respuesta exitosa que se dio)
# Solo se guardan las ventas exitosas para que un error se pueda reintentar.
RESPUESTAS_POR_CLAVE: dict[str, tuple[dict[str, Any], Respuesta]] = {}


def reiniciar_idempotencia() -> None:
    """Olvida todas las Idempotency-Key guardadas."""
    RESPUESTAS_POR_CLAVE.clear()


def respuesta_error(status: int, codigo: str, mensaje: str) -> Respuesta:
    """Arma una respuesta de error con el formato uniforme de la API."""
    return status, {"error": {"codigo": codigo, "mensaje": mensaje}}


def listar_productos() -> Respuesta:
    """Regresa (200, {"productos": [...]}) con todo el inventario."""
    return 200, {"productos": list(gestor.INVENTARIO.values())}


def _leer_json(cuerpo: bytes) -> dict[str, Any] | None:
    """Convierte el cuerpo a dict; regresa None si no es un objeto JSON."""
    try:
        datos = json.loads(cuerpo.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None
    if not isinstance(datos, dict):
        return None
    return datos


def _validar_tipos_venta(datos: dict[str, Any]) -> Respuesta | None:
    """Revisa solo los TIPOS del cuerpo. Regresa el error o None si son validos.

    Las reglas de valor (codigo vacio, cantidad <= 0, stock) las aplica
    gestor.registrar_venta, para no duplicar reglas de negocio aqui.
    """
    if not isinstance(datos.get("codigo"), str):
        return respuesta_error(400, "codigo_invalido", "el codigo debe ser texto")
    cantidad = datos.get("cantidad")
    # bool es subclase de int en Python, por eso se descarta aparte
    if not isinstance(cantidad, int) or isinstance(cantidad, bool):
        return respuesta_error(
            400, "cantidad_invalida", "la cantidad debe ser un numero entero"
        )
    cliente = datos.get("cliente", "")
    if not isinstance(cliente, str):
        return respuesta_error(400, "cliente_invalido", "el cliente debe ser texto")
    return None


def procesar_venta(cuerpo: bytes, clave: str | None = None) -> Respuesta:
    """Valida el cuerpo JSON, registra la venta y regresa (status, cuerpo).

    La validacion de tipos se hace aqui; las reglas de negocio (producto
    existente, stock, descuentos, IVA) las sigue aplicando gestor.

    Si llega una `clave` (header Idempotency-Key) que ya se uso con los
    mismos datos, se regresa la respuesta guardada sin registrar otra venta;
    si se uso con datos distintos, se responde 409.
    """
    datos = _leer_json(cuerpo)
    if datos is None:
        return respuesta_error(
            400, "json_invalido", "el cuerpo debe ser un objeto JSON"
        )
    if clave is not None and clave in RESPUESTAS_POR_CLAVE:
        datos_guardados, respuesta_guardada = RESPUESTAS_POR_CLAVE[clave]
        if datos_guardados != datos:
            return respuesta_error(
                409,
                "idempotencia_conflicto",
                "la Idempotency-Key ya se uso con otros datos",
            )
        return respuesta_guardada
    error = _validar_tipos_venta(datos)
    if error is not None:
        return error
    venta = gestor.registrar_venta(
        datos["codigo"], datos["cantidad"], datos.get("cliente", "")
    )
    if venta is None:
        status, codigo = ERRORES_GESTOR[gestor.ultimo_error]
        return respuesta_error(status, codigo, gestor.ultimo_error)
    respuesta: Respuesta = (201, {"venta": venta})
    if clave is not None:
        RESPUESTAS_POR_CLAVE[clave] = (datos, respuesta)
    return respuesta


class ManejadorAPI(BaseHTTPRequestHandler):
    """Traduce las peticiones HTTP a las funciones de este modulo."""

    def do_GET(self) -> None:  # noqa: N802 (nombre que exige http.server)
        if self.path == "/productos":
            self._responder(*listar_productos())
        else:
            self._responder(*_ruta_no_encontrada())

    def do_POST(self) -> None:  # noqa: N802 (nombre que exige http.server)
        if self.path != "/ventas":
            self._responder(*_ruta_no_encontrada())
            return
        largo = int(self.headers.get("Content-Length", 0))
        cuerpo = self.rfile.read(largo)
        clave = self.headers.get("Idempotency-Key")
        self._responder(*procesar_venta(cuerpo, clave))

    def _responder(self, status: int, cuerpo: dict[str, Any]) -> None:
        """Manda la respuesta como JSON en UTF-8."""
        datos = json.dumps(cuerpo, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(datos)))
        self.end_headers()
        self.wfile.write(datos)


def _ruta_no_encontrada() -> Respuesta:
    return respuesta_error(404, "ruta_no_encontrada", "la ruta no existe")


def crear_servidor(host: str = HOST, puerto: int = PUERTO) -> HTTPServer:
    """Crea el servidor HTTP (no lo arranca). Puerto 0 = uno libre."""
    return HTTPServer((host, puerto), ManejadorAPI)


def main(argumentos: list[str]) -> None:
    """Carga los datos de ejemplo y deja la API escuchando.

    Uso: python api.py [puerto]   (por defecto 8888)
    Si el puerto no es valido o no se puede abrir, termina con codigo 1.
    """
    try:
        puerto = int(argumentos[0]) if argumentos else PUERTO
    except ValueError:
        print(f"El puerto debe ser un numero: {argumentos[0]!r}", file=sys.stderr)
        sys.exit(1)
    if almacen.cargar_datos(ARCHIVO_DATOS):
        print("Datos cargados de", ARCHIVO_DATOS)
    try:
        servidor = crear_servidor(HOST, puerto)
    except OSError as error:
        # En Windows un puerto ocupado (o reservado por el sistema) da
        # PermissionError [WinError 10013]; en Linux/Mac, "Address already
        # in use". Ambos heredan de OSError.
        print(
            f"No se pudo usar el puerto {puerto}: esta ocupado o reservado "
            f"({error}).\nPrueba con otro, por ejemplo: python api.py 9000",
            file=sys.stderr,
        )
        sys.exit(1)
    print(f"API escuchando en http://{HOST}:{puerto} (Ctrl+C para salir)")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor detenido.")
    finally:
        servidor.server_close()


if __name__ == "__main__":
    main(sys.argv[1:])
