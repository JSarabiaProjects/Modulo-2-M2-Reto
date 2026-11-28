"""Pruebas unitarias de la API REST (funciones de api.py, sin servidor)."""

import json

import pytest

import api
import gestor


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
