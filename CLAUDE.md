# CLAUDE.md

Contexto del proyecto para Claude Code. Léelo completo antes de proponer o aplicar
cambios.

## Qué es este proyecto

Aplicación en Python para administrar el inventario y las ventas de una tienda
pequeña ("La Esquina"). El código base viene del **Módulo 1** (reto de
refactorización): ya está limpio, con type hints, sin errores de ruff y con 20 pruebas
de caja negra.

En el **Módulo 2 (Desarrollo y testing con IA)** se agrega una **feature nueva**
integrada al proyecto, con:

- código generado con IA siguiendo un patrón (test-first / skeleton-first, en
  iteraciones incrementales);
- suite de pruebas con **cobertura > 80 % de líneas y ramas** (meta: > 90 %),
  edge cases, al menos un test de integración y mutation testing;
- debugging y refactorización asistidos, documentados;
- docstrings, README y CHANGELOG, más la evidencia del proceso.

La especificación de la feature (alcance, criterios de aceptación) está en
`docs/especificacion.md`.

## Reglas de negocio existentes (no romper)

- **Alta de productos** (`agregarProducto(codigo, nombre, precio, stock)`): rechaza
  código vacío o `None`, código duplicado, `precio <= 0` y `stock < 0`. Cada producto
  es un `dict` con las llaves `codigo`, `nombre`, `precio`, `stock`.
- **Eliminar producto** y **actualizar stock** (suma o resta). El stock nunca puede
  quedar negativo.
- **Búsqueda** (`buscarProducto(texto)`): por subcadena del nombre, sin importar
  mayúsculas; regresa una lista de productos.
- **Registrar venta** (`registrar_venta(codigo, cantidad, cliente="")`):
  1. Valida en este orden: código vacío → producto inexistente → cantidad inválida
     (`None` o `<= 0`) → stock insuficiente. Si falla, regresa `None`, no modifica nada
     y deja el motivo en `gestor.ultimo_error`.
  2. `subtotal = precio * cantidad`.
  3. Descuento por volumen: **10 %** si subtotal `>= 1000`; **5 %** si `>= 500`; si no,
     0.
  4. Descuento extra **VIP**: si el cliente empieza con `"VIP"` y
     `subtotal - descuento > 200`, se suma un **2 % del subtotal** al descuento.
  5. `IVA = 16 %` sobre `subtotal - descuento`; `total = round(base + IVA, 2)`.
  6. Descuenta el stock, incrementa el folio (`contador_ventas`) y guarda la venta en
     `VENTAS` con: `folio, codigo, nombre, cantidad, subtotal, descuento, impuesto,
     total, cliente, fecha, ticket`.
  7. El `ticket` es texto plano con encabezado `TIENDA LA ESQUINA`; la línea de
     descuento solo aparece si el descuento es mayor que 0.
- **Cotizar** (`cotizar(codigo, cantidad)`): total con descuento por volumen e IVA
  **sin** registrar la venta. No aplica VIP ni revisa stock.
- **Reportes**: stock bajo (`stock < 5`), reporte de inventario, total vendido,
  `mas_vendidos(n=3)` (lista de tuplas `(codigo, unidades)` descendente) y resumen de
  ventas.
- **Persistencia** en JSON (`guardar_datos` / `cargar_datos`): guarda inventario,
  ventas y contador; `cargar_datos` regresa `False` si el archivo no existe o está
  corrupto.

## Estructura

```
src/
  gestor.py    # Estado global + lógica de productos y ventas (el núcleo)
  almacen.py   # Carga/guardado en JSON
  reportes.py  # Reportes e indicadores
  main.py      # Menú interactivo de consola
tests/         # Pruebas pytest (las 20 originales + las del Módulo 2)
docs/
  especificacion.md  # Feature del Módulo 2: objetivo, alcance, criterios de aceptación
  evidencia.md       # Bitácora del proceso con IA: prompts, iteraciones, decisiones
  modulo1/           # Bitácora y reflexión del Módulo 1 (histórico, no se edita)
CHANGELOG.md
datos_ejemplo.json   # Datos semilla para el menú interactivo
pyproject.toml       # Configuración de ruff, pytest y coverage
requirements.txt     # Dependencias de ejecución (ninguna externa)
requirements-dev.txt # pytest, pytest-cov, ruff, cosmic-ray
material_curso/      # Enunciado, rúbrica y plantilla (ignorado por git)
```

Los módulos se importan como módulos sueltos (`import gestor`), no como paquete:
`tests/conftest.py` agrega `src/` al `sys.path` y `main.py` se ejecuta desde `src/`.

### Estado global

`gestor.py` guarda el estado en variables de módulo: `INVENTARIO` (dict
código → producto), `VENTAS` (lista), `contador_ventas` (último folio) y `ultimo_error`.
`INVENTARIO` y `VENTAS` se vacían con `.clear()`, nunca se reasignan, para que ninguna
referencia quede apuntando a un objeto viejo. Las pruebas usan `reiniciar_sistema()`
(fixture autouse en `conftest.py`) para aislarse entre sí.

## API pública existente (no romper)

- `gestor`: `INVENTARIO`, `VENTAS`, `reiniciar_sistema()`, `agregarProducto()`,
  `eliminar_producto()`, `actualizar_stock()`, `buscarProducto()`,
  `registrar_venta()`, `cotizar()`.
- `almacen`: `guardar_datos(ruta)`, `cargar_datos(ruta)`.
- `reportes`: `productos_stock_bajo()`, `total_vendido()`, `mas_vendidos(n)`,
  `reporte_inventario()`.

`agregarProducto` y `buscarProducto` conservan su nombre en camelCase (exentos en
`pyproject.toml`).

## Comandos

En Windows (PowerShell), desde la raíz del repositorio:

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt

pytest                                   # todas las pruebas
pytest --cov --cov-report=term-missing   # cobertura (mínimo 80 %, falla si es menor)
ruff check src tests                     # linter: 0 errores
cd src; python main.py                   # app interactiva
```

Sin activar el entorno: `.venv\Scripts\python -m pytest ...`.

## Reglas obligatorias

1. **Las 20 pruebas originales no se modifican en su lógica.** Si una falla después de
   un cambio, el error está en `src/`. Las pruebas nuevas van en archivos nuevos
   (`tests/test_<feature>.py`).
2. **No relajar el linter**: no agregar `ignore`, `noqa` generalizados ni subir
   `max-complexity` en `pyproject.toml`.
3. **No cambiar el comportamiento existente** (cálculos, redondeos, mensajes de
   `ultimo_error`, formato del ticket, reportes y JSON) salvo que la especificación lo
   pida explícitamente.
4. **Iteraciones cortas y verificables**: después de cada cambio correr `pytest` y
   `ruff check src tests` y mostrar el resultado antes de seguir.
5. **Un commit atómico por paso**, con mensaje en español. **Sin** líneas
   `Co-Authored-By` ni otra atribución a Claude: el repositorio es del alumno.
6. La aplicación usa **solo la biblioteca estándar** (Python 3.10+). Las herramientas de
   desarrollo van en `requirements-dev.txt`.
7. **Debugging**: ante un fallo, primero proponer hipótesis a partir del stack trace y
   el comportamiento esperado; después el fix, validado con pruebas.
8. Registrar en `docs/evidencia.md` cada prompt relevante, qué propuso la IA, qué se
   aceptó o rechazó y por qué.
9. Comentarios, docstrings y mensajes de commit **en español**, igual que el resto del
   código.
10. No leer ni editar entornos virtuales, cachés, datos generados ni `material_curso/`
    salvo que se pida (ver `.claudeignore`).

## Pruebas: convenciones

- Estructura **Arrange–Act–Assert**, con comentarios `# Arrange`, `# Act`, `# Assert`
  en las pruebas nuevas.
- Un comportamiento por prueba; nombres descriptivos `test_<qué>_<condición>_<resultado>`.
- Usar fixtures de `conftest.py` y `tmp_path` para archivos; `monkeypatch` para
  `input()`, fechas o dependencias externas.
- Edge cases obligatorios para cada validación nueva (vacío, `None`, límites, tipos
  incorrectos, duplicados/idempotencia).
- Mutation testing con `cosmic-ray` (funciona en Windows; mutmut no).
