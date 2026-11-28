"""API REST de la tienda "La Esquina" (solo biblioteca estandar).

Expone el inventario y el registro de ventas por HTTP reutilizando la
logica de gestor.py. Ver docs/especificacion.md.
"""

from typing import Any

import gestor

Respuesta = tuple[int, dict[str, Any]]


def listar_productos() -> Respuesta:
    """Regresa (200, {"productos": [...]}) con todo el inventario."""
    return 200, {"productos": list(gestor.INVENTARIO.values())}


def procesar_venta(cuerpo: bytes, clave: str | None = None) -> Respuesta:
    """Valida el cuerpo JSON, registra la venta y regresa (status, cuerpo)."""
    raise NotImplementedError
