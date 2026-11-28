"""Pruebas complementarias de los modulos originales (Modulo 2).

Cubren edge cases que las 20 pruebas originales no revisaban. Tambien
sirven como red de seguridad antes de refactorizar.
"""

import pytest

import almacen
import gestor
import reportes


@pytest.mark.parametrize("codigo", ["", None])
def test_agregar_producto_codigo_vacio_se_rechaza(codigo):
    # Act
    agregado = gestor.agregarProducto(codigo, "Sin codigo", 10.0, 1)

    # Assert
    assert agregado is False
    assert gestor.ultimo_error == "codigo vacio"
    assert gestor.INVENTARIO == {}


def test_actualizar_stock_producto_inexistente_falla():
    # Act
    actualizado = gestor.actualizar_stock("Z999", 5)

    # Assert
    assert actualizado is False
    assert gestor.ultimo_error == "producto no existe"


def test_registrar_venta_codigo_vacio_falla():
    # Act
    venta = gestor.registrar_venta("", 1)

    # Assert
    assert venta is None
    assert gestor.ultimo_error == "codigo vacio"


@pytest.mark.parametrize("cantidad", [0, -3, None])
def test_cotizar_cantidad_invalida_regresa_none(cantidad):
    # Arrange
    gestor.agregarProducto("A001", "Cafe", 185.0, 12)

    # Act
    total = gestor.cotizar("A001", cantidad)

    # Assert
    assert total is None
    assert gestor.ultimo_error == "cantidad invalida"


def test_cargar_datos_archivo_corrupto_regresa_false(tmp_path):
    # Arrange
    ruta = tmp_path / "roto.json"
    ruta.write_text("{esto no es json", encoding="utf-8")

    # Act
    cargado = almacen.cargar_datos(str(ruta))

    # Assert
    assert cargado is False
    assert gestor.ultimo_error == "archivo corrupto"


def test_mas_vendidos_ordena_aunque_el_mayor_se_venda_despues():
    # Arrange: el que mas se vende aparece al final de la lista de ventas
    gestor.agregarProducto("A", "Uno", 10.0, 50)
    gestor.agregarProducto("B", "Dos", 10.0, 50)
    gestor.agregarProducto("C", "Tres", 10.0, 50)
    gestor.registrar_venta("A", 1)
    gestor.registrar_venta("B", 2)
    gestor.registrar_venta("C", 5)

    # Act
    ranking = reportes.mas_vendidos(3)

    # Assert
    assert ranking == [("C", 5), ("B", 2), ("A", 1)]


def test_mas_vendidos_empate_conserva_el_orden_de_aparicion():
    # Arrange: A y B empatan; A se vendio primero
    gestor.agregarProducto("A", "Uno", 10.0, 50)
    gestor.agregarProducto("B", "Dos", 10.0, 50)
    gestor.registrar_venta("A", 2)
    gestor.registrar_venta("B", 2)

    # Act
    ranking = reportes.mas_vendidos(2)

    # Assert
    assert ranking == [("A", 2), ("B", 2)]
