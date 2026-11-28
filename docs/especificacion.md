# Especificación de la feature: API REST de ventas

## 1. Descripción

### Objetivo
Hoy las ventas de "La Esquina" solo se pueden registrar desde el menú de consola. Si
alguien quiere registrar una venta desde otro lado (una caja, una tablet o un script),
no hay forma. Además, si se pierde la conexión y se repite la petición, la venta se
puede registrar dos veces.

La feature agrega una **API REST** sencilla para consultar el inventario y registrar
ventas, **reutilizando la lógica que ya existe en `gestor.py`** (descuentos, IVA,
folios y ticket) y evitando ventas duplicadas mediante **idempotencia**.

Se relaciona con el objetivo del sprint del plan del reto: *reducir pérdidas de
trabajo no registrado y mejorar la trazabilidad*.

### Alcance

**Incluye:**
- `GET /productos`: lista el inventario.
- `POST /ventas`: registra una venta.
- Validación del cuerpo JSON y códigos HTTP claros.
- Idempotencia con el header `Idempotency-Key`.
- Formato de error uniforme.
- Servidor hecho solo con la biblioteca estándar (`http.server`), sin frameworks.

**No incluye (fuera de alcance):**
- Autenticación o usuarios.
- Alta, edición o borrado de productos por la API.
- Guardar automáticamente en el JSON después de cada venta (se puede seguir usando
  `almacen.guardar_datos`).
- Concurrencia avanzada: el servidor atiende una petición a la vez.

## 2. Contrato de la API

### `GET /productos`

Respuesta `200 OK`:
```json
{
  "productos": [
    {"codigo": "A001", "nombre": "Café de grano 500g", "precio": 185.0, "stock": 12}
  ]
}
```

### `POST /ventas`

Headers:
- `Content-Type: application/json`
- `Idempotency-Key: <texto>` *(opcional, recomendado)*

Cuerpo:
```json
{"codigo": "A001", "cantidad": 3, "cliente": "VIP-Juan"}
```

| Campo | Tipo | Obligatorio | Regla |
|---|---|---|---|
| `codigo` | texto | Sí | No vacío |
| `cantidad` | entero | Sí | Mayor que 0. No se aceptan decimales, texto ni `true`/`false` |
| `cliente` | texto | No | Si empieza con `VIP` aplica el descuento VIP de siempre |

Respuesta `201 Created`: la venta completa, igual que la regresa
`gestor.registrar_venta` (folio, montos, fecha y ticket).
```json
{
  "venta": {
    "folio": 1, "codigo": "A001", "nombre": "Café de grano 500g", "cantidad": 3,
    "subtotal": 555.0, "descuento": 27.75, "impuesto": 84.36, "total": 611.61,
    "cliente": "", "fecha": "2026-11-27 20:15:00", "ticket": "TIENDA LA ESQUINA\n..."
  }
}
```

### Formato de error (todas las respuestas 4xx)
```json
{"error": {"codigo": "stock_insuficiente", "mensaje": "stock insuficiente"}}
```

## 3. Criterios de aceptación

| # | Dado / Cuando | Entonces |
|---|---|---|
| CA1 | Hay productos y llega `GET /productos` | `200` con la lista de productos |
| CA2 | El inventario está vacío y llega `GET /productos` | `200` con `{"productos": []}` |
| CA3 | Llega `POST /ventas` válido | `201`, se descuenta el stock, se crea el folio y la venta aparece en `gestor.VENTAS` |
| CA4 | El cuerpo no es JSON válido o no es un objeto | `400` con código `json_invalido` |
| CA5 | Falta `codigo`, no es texto o está vacío | `400` con código `codigo_invalido` |
| CA6 | Falta `cantidad`, es ≤ 0, decimal, texto o booleano | `400` con código `cantidad_invalida` |
| CA7 | `cliente` viene pero no es texto | `400` con código `cliente_invalido` |
| CA8 | El producto no existe | `404` con código `producto_no_existe` |
| CA9 | No hay stock suficiente | `409` con código `stock_insuficiente` |
| CA10 | Se repite un `POST /ventas` exitoso con la misma `Idempotency-Key` y el mismo cuerpo | Se regresa la **misma** respuesta `201` (mismo folio) y **no** se descuenta stock otra vez |
| CA11 | Se usa una `Idempotency-Key` ya usada pero con **otro** cuerpo | `409` con código `idempotencia_conflicto`, sin registrar nada |
| CA12 | Una petición falló (4xx) y se reintenta con la misma `Idempotency-Key` | Se vuelve a evaluar (solo se guardan las respuestas exitosas) |
| CA13 | Ruta desconocida (`GET /otra`, `POST /productos`) | `404` con código `ruta_no_encontrada` |
| CA14 | Cualquier caso de error | No se modifica el inventario ni las ventas |
| CA15 | Cualquier respuesta | `Content-Type: application/json; charset=utf-8` |

Las reglas de negocio (descuentos, VIP, IVA, redondeo, ticket) **no cambian**: la API
solo traduce HTTP ↔ `gestor`.

## 4. Diseño

```
cliente HTTP ──▶ ManejadorAPI (http.server)        ← solo lee/escribe HTTP
                     │
                     ▼
               funciones de api.py                  ← validación + idempotencia
               listar_productos()                     (se prueban sin servidor)
               procesar_venta(cuerpo, clave)
                     │
                     ▼
               gestor.registrar_venta()             ← lógica que ya existía
```

- **`src/api.py`** (archivo nuevo):
  - `listar_productos() -> tuple[int, dict]`
  - `procesar_venta(cuerpo: bytes, clave: str | None) -> tuple[int, dict]`
  - `ManejadorAPI(BaseHTTPRequestHandler)` con `do_GET` y `do_POST`
  - `crear_servidor(host, puerto) -> HTTPServer`
  - Al ejecutarse (`python api.py`) carga `datos_ejemplo.json` y escucha en
    `http://127.0.0.1:8000`.
- Separé la lógica (funciones que regresan `(status, cuerpo)`) del manejador HTTP para
  poder probarla con pruebas unitarias rápidas y dejar el servidor real para la
  prueba de integración.
- Los errores de `gestor.ultimo_error` se traducen a HTTP con un diccionario:

| `ultimo_error` | HTTP | código |
|---|---|---|
| `codigo vacio` | 400 | `codigo_invalido` |
| `producto no existe` | 404 | `producto_no_existe` |
| `cantidad invalida` | 400 | `cantidad_invalida` |
| `stock insuficiente` | 409 | `stock_insuficiente` |

## 5. Contexto preparado para la IA

- `@src/gestor.py`: funciones `registrar_venta`, `_validar_venta` y los mensajes de
  `ultimo_error`.
- `@src/almacen.py`: `cargar_datos` para arrancar el servidor con datos.
- `@tests/conftest.py`: fixture `sistema_limpio` (autouse) que reinicia el estado.
- `@CLAUDE.md`: reglas del proyecto (no tocar las pruebas originales, solo biblioteca
  estándar, AAA, commits en español).
- Este documento (contrato y criterios de aceptación) como especificación.

## 6. Patrón de generación elegido

**Test-first con iteraciones incrementales.**

Justificación: los criterios de aceptación ya están definidos en una tabla, así que
cada criterio se puede convertir directamente en una prueba. Escribir primero las
pruebas me obliga a que la IA genere código que cumpla el contrato, y no al revés.
Las iteraciones cortas (GET → POST feliz → validaciones → idempotencia → servidor)
permiten revisar cada paso y detectar rápido si la IA se sale del alcance.
