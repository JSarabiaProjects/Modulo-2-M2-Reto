"""API REST de la tienda "La Esquina" (solo biblioteca estandar).

Expone el inventario y el registro de ventas por HTTP reutilizando la
logica de gestor.py. Ver docs/especificacion.md.
"""

import json
from typing import Any

import gestor

Respuesta = tuple[int, dict[str, Any]]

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


def _validar_datos_venta(datos: dict[str, Any]) -> Respuesta | None:
    """Revisa tipos y valores del cuerpo. Regresa el error o None si es valido."""
    codigo = datos.get("codigo")
    if not isinstance(codigo, str) or codigo == "":
        return respuesta_error(
            400, "codigo_invalido", "el codigo es obligatorio y debe ser texto"
        )
    cantidad = datos.get("cantidad")
    # bool es subclase de int en Python, por eso se descarta aparte
    if not isinstance(cantidad, int) or isinstance(cantidad, bool) or cantidad <= 0:
        return respuesta_error(
            400, "cantidad_invalida", "la cantidad debe ser un entero mayor que 0"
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
    error = _validar_datos_venta(datos)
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
