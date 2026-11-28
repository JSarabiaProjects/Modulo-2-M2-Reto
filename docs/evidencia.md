# Evidencia del proceso con IA – Módulo 2

Registro de prompts, propuestas de la IA, decisiones y resultados. Sirve como insumo
para la plantilla de entrega (secciones 1 a 5).

**Herramienta:** Claude Code (extensión de VS Code)
**Modalidad:** la IA avanza por bloques y se detiene para que el alumno revise y
apruebe cada uno.

---

## Bloque 0 – Análisis del reto y preparación del proyecto

### 0.1 Análisis de los documentos del curso

**Prompt:**
> Actúa como el alumno, checa los documentos. Y al final elabórame un poco más
> resumido lo que debería realizar para dicho ejercicio entregable. Analiza cada
> documento primero, y al final haz el resumen e indícamelo en un md.

**Resultado:** la IA extrajo el texto de los tres `.docx` (plan, plantilla y rúbrica)
y generó `material_curso/Resumen_Reto_Modulo_2.md`, con pasos y checklist.

### 0.2 Revisión del proyecto base

**Prompt:**
> Antes de trabajar el proyecto como tal, checa si es funcional así como lo coloqué
> en esta carpeta, y dame el resumen final antes de trabajar.

**Hallazgos de la IA:**

| Revisión | Resultado |
|---|---|
| `pytest` | 20/20 pruebas pasan |
| `ruff check src` | 0 errores |
| App de consola | Arranca y carga los datos correctamente |
| Cobertura inicial (línea base) | **63 %** (`main.py` en 0 %, `reportes.py` 81 %, `almacen.py` 89 %, `gestor.py` 91 %) |

**Problemas detectados y decisiones:**

| Problema | Opciones que planteó la IA | Decisión del alumno |
|---|---|---|
| El plan describe una API REST de tareas, pero el proyecto base es un inventario de consola | A) Agregar la feature al inventario; B) crear una API de tareas desde cero | **A**: la rúbrica califica la integración con el proyecto base (15 %) |
| Los commits del Módulo 1 incluían atribución a Claude como coautor | Historial limpio, o reescribir los commits | **Historial limpio**: el repo se publica en la cuenta del alumno |
| Las reglas del `CLAUDE.md` del Módulo 1 ("no modificar tests", "sin dependencias") chocan con el Módulo 2 | Actualizar `CLAUDE.md` | Aceptado |
| mutmut no funciona en Windows | Usar cosmic-ray | Aceptado |

### 0.3 Ajustes aplicados

- Se aplanó la estructura de carpetas (venía duplicada desde el zip) y se borraron los
  restos de macOS (`__MACOSX`, `.DS_Store`).
- Se creó un entorno virtual nuevo y `requirements-dev.txt` (pytest, pytest-cov, ruff,
  cosmic-ray).
- Coverage configurado en `pyproject.toml` con ramas incluidas y mínimo de 80 %.
- ruff ahora revisa también `tests/`. Los 5 errores triviales de las pruebas originales
  (UP009, I001) se corrigieron con `ruff --fix`.
- `CLAUDE.md` reescrito para el Módulo 2: reglas, convenciones de pruebas (AAA), flujo
  de debugging (primero hipótesis, luego fix) y commits sin atribución a la IA.
- `CHANGELOG.md` creado; la documentación del Módulo 1 se movió a `docs/modulo1/`.

**Validación:** `pytest` 20/20 ✅ · `ruff check src tests` 0 errores ✅

---

## Bloque 1 – Especificación y contexto

### 1.1 Elección de la feature

**Prompt:**
> Me parece bien [la API REST con GET /productos, POST /ventas e idempotencia].
> Haz el reto no como un profesional del desarrollo, sino utiliza mi perfil: un
> alumno del curso con un promedio aproximado de 90. Ve trabajándolo y me vas
> preguntando cualquier cosa que necesites.

**Propuesta de la IA:** una API REST con `http.server` (biblioteca estándar) sobre el
inventario, que reutiliza `gestor.registrar_venta`. Los edge cases del plan (título
inválido, fecha pasada, prioridad fuera de rango, idempotencia) se adaptaron al
dominio de la tienda: código inválido, cantidad fuera de rango o de tipo incorrecto,
producto inexistente, stock insuficiente e idempotencia.

**Decisiones:**
- ✅ Acepté `http.server` en lugar de Flask/FastAPI: el proyecto pide solo biblioteca
  estándar y así no agrego dependencias.
- ✅ Acepté separar la lógica (`procesar_venta` regresa `(status, cuerpo)`) del
  manejador HTTP, porque se puede probar sin levantar el servidor.
- ✅ Solo se guardan para idempotencia las respuestas exitosas (CA12): si una
  petición falló por falta de stock, tiene sentido poder reintentarla.
- ❌ Dejé fuera el guardado automático en JSON y la autenticación para no salirme del
  tiempo del reto (4 horas).

**Resultado:** `docs/especificacion.md` con objetivo, alcance, contrato de la API, 15
criterios de aceptación, diseño, contexto para la IA y patrón elegido.

### 1.2 Contexto para la IA

- `CLAUDE.md` actualizado en el bloque 0 (reglas, comandos, convenciones de pruebas).
- Archivos referenciados: `@src/gestor.py`, `@src/almacen.py`, `@tests/conftest.py` y
  `@docs/especificacion.md`.

### 1.3 Patrón: test-first + incremental

Los criterios de aceptación ya estaban en una tabla, así que cada uno se convierte en
una prueba antes de escribir el código (ver justificación en la especificación,
sección 6).

## Bloque 2 – Generación de código

Patrón **test-first** en 4 iteraciones cortas. En cada una le pedí a la IA primero las
pruebas del criterio de aceptación, comprobé que fallaran (rojo), luego la
implementación (verde) y al final `pytest` + `ruff`. Un commit por iteración.

**Prompt base de cada iteración** (con `@docs/especificacion.md`, `@src/gestor.py` y
`@CLAUDE.md` como contexto):
> Siguiendo test-first, escribe primero las pruebas de los criterios CAx–CAy en
> `tests/test_api.py` con estructura AAA. Córrelas para confirmar que fallan. Después
> implementa lo mínimo en `src/api.py` para que pasen, sin cambiar `gestor.py`.

| Iteración | Criterios | Rojo | Verde | Commit |
|---|---|---|---|---|
| 1. Esqueleto + `GET /productos` | CA1, CA2 | 2 fallan (`NotImplementedError`) | 22 pasan | `e5fdc39` |
| 2. `POST /ventas` + validaciones | CA3–CA9, CA14 | 23 fallan | 45 pasan | `44b92a3` |
| 3. Idempotencia | CA10–CA12 | 31 con error (no existía `reiniciar_idempotencia`) | 51 pasan | `0ae8979` |
| 4. Servidor HTTP + integración | CA13, CA15 | 7 con error (no existía `crear_servidor`) | 58 pasan | `cb19305` |

### Snippets relevantes

Traducción de errores de `gestor` a HTTP. Así no dupliqué las reglas de negocio:
```python
ERRORES_GESTOR: dict[str, tuple[int, str]] = {
    "codigo vacio": (400, "codigo_invalido"),
    "producto no existe": (404, "producto_no_existe"),
    "cantidad invalida": (400, "cantidad_invalida"),
    "stock insuficiente": (409, "stock_insuficiente"),
}
```

Validación de la cantidad. Me pareció interesante que `True` pasaría como 1, porque
`bool` hereda de `int`:
```python
if not isinstance(cantidad, int) or isinstance(cantidad, bool) or cantidad <= 0:
    return respuesta_error(400, "cantidad_invalida", "...")
```

### Integración con el codebase y estilo

- `api.py` **no modifica** `gestor.py`, `almacen.py` ni las 20 pruebas originales: usa
  `registrar_venta()`, `INVENTARIO` y `cargar_datos()` tal como estaban.
- `ruff check src tests`: 0 errores en todas las iteraciones.
- Los métodos `do_GET`/`do_POST` los exige `http.server` con ese nombre, así que llevan
  un `# noqa: N802` puntual con la razón (no se tocó `pyproject.toml`).

### Decisiones: qué acepté, rechacé o corregí

| Propuesta / situación | Decisión | Por qué |
|---|---|---|
| Separar la lógica en funciones que regresan `(status, cuerpo)` y dejar el manejador HTTP "delgado" | ✅ Aceptada | Las pruebas unitarias corren sin servidor y son rápidas |
| Guardar en idempotencia los datos ya parseados (dict) y no los bytes | ✅ Aceptada | `{"codigo":..,"cantidad":..}` y `{"cantidad":..,"codigo":..}` son la misma petición (hay prueba para eso) |
| La IA generó un `print("\nServidor detenido.")` con el `\n` mal escapado (quedó partido en dos líneas) | 🔧 Corregida | ruff marcó `invalid-syntax` y las pruebas no se pudieron recolectar; se arregló antes del commit |
| Puerto por defecto 8000 | ❌ Rechazada → **8888** configurable (`python api.py 9000`) | En mi máquina el 8000, 8080 y 8081 ya los usan otros proyectos |

### Incidente durante la prueba manual

Al probar la API a mano, la IA la arrancó en el puerto 8000 sin revisar que estuviera
libre. Ahí ya corría otro servidor mío, y al "detener la API" cerró **ese** proceso.
Se lo señalé y ajustamos el procedimiento: primero se verifica que el puerto esté libre
(`Get-NetTCPConnection`), se guarda el PID del proceso que se arranca y solo se detiene
ese. **Aprendizaje:** aunque la IA trabaje rápido, los comandos que afectan a la máquina
(matar procesos, puertos) hay que revisarlos igual que el código.

### Prueba manual con `curl` (puerto 8888)

```
GET  /productos                         -> 200 (6 productos de datos_ejemplo.json)
POST /ventas  A001 x3  [Key: prueba-1]  -> 201 folio 1, total 611.61
POST /ventas  A001 x3  [Key: prueba-1]  -> 201 folio 1 (no se duplicó)
POST /ventas  A001 x1  [Key: prueba-1]  -> 409 idempotencia_conflicto
POST /ventas  cantidad "tres"           -> 400 cantidad_invalida
POST /ventas  codigo Z9                 -> 404 producto_no_existe
POST /ventas  B002 x99                  -> 409 stock_insuficiente
GET  /nada                              -> 404 ruta_no_encontrada
GET  /productos                         -> stock A001 = 9 (se descontó una sola vez)
```

### Pendientes detectados (para los bloques 3 y 4)

- La cobertura total es de **70 %** (`api.py` 89 %), por debajo del 80 %: falta probar
  `main.py` (0 %) y `api.main()`.
- La suite pasó de 0.2 s a **4.3 s** al agregar las pruebas de integración.
- Si el puerto está ocupado, la API truena con un stack trace poco claro
  (`PermissionError: [WinError 10013]`) en lugar de un mensaje entendible.

## Bloque 3 – Tests y cobertura

*(pendiente)*

## Bloque 4 – Debugging y refactorización

*(pendiente)*

## Bloque 5 – Documentación

*(pendiente)*

## Reflexión final

*(la escribe el alumno al cerrar)*
