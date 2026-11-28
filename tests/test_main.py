"""Pruebas del menu de consola (main.py) simulando lo que teclea el usuario.

Se reemplaza input() con monkeypatch para darle una lista de respuestas y se
revisa lo que se imprime con capsys. El archivo de datos se apunta a tmp_path
para no tocar datos_ejemplo.json.
"""

import json

import pytest

import gestor
import main


@pytest.fixture
def teclado(monkeypatch):
    """Regresa una funcion para programar lo que 'escribe' el usuario."""

    def programar(*respuestas: str) -> None:
        pendientes = iter(respuestas)
        monkeypatch.setattr("builtins.input", lambda _mensaje="": next(pendientes))

    return programar


@pytest.fixture
def archivo_temporal(tmp_path, monkeypatch):
    """Hace que el menu lea y guarde en un archivo temporal."""
    ruta = tmp_path / "datos.json"
    monkeypatch.setattr(main, "ARCHIVO", str(ruta))
    return ruta


@pytest.fixture
def con_productos():
    gestor.agregarProducto("A001", "Cafe de grano 500g", 185.0, 12)
    gestor.agregarProducto("B002", "Chocolate en polvo", 78.9, 2)


# ---------------------------------------------------------------
# pedir_numero
# ---------------------------------------------------------------


def test_pedir_numero_reintenta_hasta_recibir_un_numero(teclado, capsys):
    # Arrange
    teclado("abc", "", "12.5")

    # Act
    numero = main.pedir_numero("Precio: ")

    # Assert
    assert numero == 12.5
    assert capsys.readouterr().out.count("Eso no es un numero") == 2


# ---------------------------------------------------------------
# Opciones del menu
# ---------------------------------------------------------------


def test_agregar_producto_valido_lo_da_de_alta(teclado, capsys):
    # Arrange
    teclado("C001", "Jabon", "21", "25")

    # Act
    main.agregar_producto()

    # Assert
    assert gestor.INVENTARIO["C001"]["stock"] == 25
    assert "Producto agregado." in capsys.readouterr().out


def test_agregar_producto_con_precio_invalido_muestra_error(teclado, capsys):
    # Arrange
    teclado("C001", "Jabon", "0", "25")

    # Act
    main.agregar_producto()

    # Assert
    assert "C001" not in gestor.INVENTARIO
    assert "Error: precio invalido" in capsys.readouterr().out


def test_registrar_venta_valida_imprime_ticket(teclado, capsys, con_productos):
    # Arrange
    teclado("A001", "2", "")

    # Act
    main.registrar_venta()

    # Assert
    salida = capsys.readouterr().out
    assert "TIENDA LA ESQUINA" in salida
    assert gestor.INVENTARIO["A001"]["stock"] == 10


def test_registrar_venta_sin_stock_muestra_error(teclado, capsys, con_productos):
    # Arrange
    teclado("B002", "10", "")

    # Act
    main.registrar_venta()

    # Assert
    assert "Error: stock insuficiente" in capsys.readouterr().out


def test_cotizar_imprime_total_estimado(teclado, capsys, con_productos):
    # Arrange: 185 x 3 = 555 -> 5 % descuento -> 611.61 con IVA
    teclado("A001", "3")

    # Act
    main.cotizar()

    # Assert
    assert "Total estimado (con IVA): $611.61" in capsys.readouterr().out
    assert gestor.VENTAS == []


def test_cotizar_producto_inexistente_muestra_error(teclado, capsys):
    # Arrange
    teclado("Z999", "1")

    # Act
    main.cotizar()

    # Assert
    assert "Error: producto no existe" in capsys.readouterr().out


def test_mostrar_mas_vendidos(capsys, con_productos):
    # Arrange
    gestor.registrar_venta("A001", 3)
    gestor.registrar_venta("B002", 1)

    # Act
    main.mostrar_mas_vendidos()

    # Assert
    salida = capsys.readouterr().out
    assert salida.index("A001 -> 3") < salida.index("B002 -> 1")


def test_mostrar_stock_bajo_con_alertas(capsys, con_productos):
    # Act
    main.mostrar_stock_bajo()

    # Assert
    salida = capsys.readouterr().out
    assert "OJO: Chocolate en polvo solo tiene 2 unidades" in salida
    assert "Cafe" not in salida


def test_mostrar_stock_bajo_sin_alertas(capsys):
    # Arrange
    gestor.agregarProducto("A001", "Cafe", 185.0, 50)

    # Act
    main.mostrar_stock_bajo()

    # Assert
    assert "No hay productos con stock bajo." in capsys.readouterr().out


def test_reportes_de_inventario_y_ventas(capsys, con_productos):
    # Arrange
    gestor.registrar_venta("A001", 1)

    # Act
    main.mostrar_reporte_inventario()
    main.mostrar_resumen_ventas()

    # Assert
    salida = capsys.readouterr().out
    assert "===== INVENTARIO =====" in salida
    assert "===== RESUMEN DE VENTAS =====" in salida
    assert "Numero de ventas: 1" in salida


# ---------------------------------------------------------------
# Ciclo del menu (prueba de flujo completo)
# ---------------------------------------------------------------


def test_menu_flujo_completo_guarda_al_salir(teclado, capsys, archivo_temporal):
    # Arrange: opcion invalida, alta de producto, venta y guardar y salir
    teclado(
        "9",
        "1", "C001", "Jabon", "21", "25",
        "2", "C001", "3", "",
        "8",
    )

    # Act
    main.menu()

    # Assert
    salida = capsys.readouterr().out
    assert "Opcion no valida." in salida
    assert "Datos guardados. Hasta luego." in salida
    guardado = json.loads(archivo_temporal.read_text(encoding="utf-8"))
    assert guardado["inventario"]["C001"]["stock"] == 22
    assert guardado["contador"] == 1


def test_menu_carga_datos_si_el_archivo_existe(teclado, capsys, archivo_temporal):
    # Arrange: un archivo previo con un producto
    gestor.agregarProducto("A001", "Cafe", 185.0, 12)
    main.almacen.guardar_datos(str(archivo_temporal))
    gestor.reiniciar_sistema()
    teclado("8")

    # Act
    main.menu()

    # Assert
    assert "Datos cargados de" in capsys.readouterr().out
    assert "A001" in gestor.INVENTARIO
