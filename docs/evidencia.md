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

**Prompt:**
> Procede con el bloque 3: sube la cobertura arriba del 90 % probando `main.py` con
> `monkeypatch` para simular `input()`, prueba `api.main()` y corre mutation testing
> sobre `api.py`. Usa AAA y no cambies las 20 pruebas originales.

### 3.1 Organización de la suite

| Archivo | Tipo | Pruebas | Qué cubre |
|---|---|---|---|
| `test_gestor.py`, `test_almacen.py`, `test_reportes.py` | Unitarias (originales del Módulo 1) | 20 | Reglas de negocio existentes, sin cambios |
| `test_api.py` | Unitarias | 33 | `listar_productos`, `procesar_venta` (validaciones, idempotencia), `api.main()` |
| `test_api_integracion.py` | **Integración** | 10 | Servidor HTTP real + `gestor` + `almacen` |
| `test_main.py` | Unitarias + flujo | 13 | Menú de consola con `input()` simulado |
| `test_complementarias.py` | Unitarias (edge cases) | 10 | Huecos de los módulos originales |
| **Total** | | **86** | |

*(Cada caso de `parametrize` cuenta como una prueba. Los números salen de
`pytest --collect-only`.)*

### 3.2 Técnicas usadas

- **Arrange–Act–Assert** con comentarios en todas las pruebas nuevas.
- **Fixtures:** `inventario_basico`, `idempotencia_limpia` (autouse), `teclado`
  (programa las respuestas de `input()`), `archivo_temporal` (usa `tmp_path` para no
  tocar `datos_ejemplo.json`) y `servidor` (setup/teardown del servidor HTTP).
- **Mocks / dobles de prueba:**
  - `monkeypatch.setattr("builtins.input", ...)` para el menú.
  - `ServidorFalso` sustituye a `HTTPServer` para probar `api.main()` sin abrir un
    puerto: su `serve_forever` lanza `KeyboardInterrupt` como si fuera Ctrl+C.
- **Parametrize** para los edge cases: 5 tipos de JSON inválido, 4 de código
  inválido y 6 de cantidad inválida (`0`, `-1`, `2.5`, `"3"`, `True`, `None`).
- **Integración:** el servidor se levanta en el **puerto 0** (el sistema operativo
  escoge uno libre). Así no choca con otros servicios, que fue justo el problema que
  tuve en la prueba manual.

### 3.3 Edge cases cubiertos

| Edge case | Prueba |
|---|---|
| JSON vacío, mal formado, lista, cadena, bytes no UTF-8 | `test_procesar_venta_json_invalido_regresa_400` |
| Cantidad `True` (bool es subclase de int) | `test_procesar_venta_cantidad_invalida_regresa_400[booleano]` |
| Vender exactamente todo el stock (límite) | `test_procesar_venta_cantidad_igual_al_stock_si_procede` |
| Un error no deja cambios a medias | `test_procesar_venta_con_error_no_modifica_nada` |
| Misma clave + mismo cuerpo / otro cuerpo / llaves en otro orden | pruebas de idempotencia |
| Reintento después de un error | `test_reintento_despues_de_un_error_se_vuelve_a_evaluar` |
| Usuario escribe texto donde va un número | `test_pedir_numero_reintenta_hasta_recibir_un_numero` |
| Empate en más vendidos (orden estable) | `test_mas_vendidos_empate_conserva_el_orden_de_aparicion` |

### 3.4 Resultados de cobertura

Comando: `pytest --cov --cov-report=term-missing` (líneas + ramas, mínimo 80 %
configurado en `pyproject.toml`).

| Módulo | Antes (bloque 0) | Después |
|---|---|---|
| `almacen.py` | 89 % | **100 %** |
| `gestor.py` | 91 % | **100 %** |
| `reportes.py` | 81 % | **100 %** |
| `main.py` | 0 % | **98 %** |
| `api.py` (nuevo) | – | **98 %** |
| **Total** | **63 %** | **98.97 %** |

```
Name              Stmts   Miss Branch BrPart  Cover   Missing
-------------------------------------------------------------
src\almacen.py       26      0      2      0   100%
src\api.py           95      1     28      2    98%   164->166, 177
src\gestor.py       116      0     40      0   100%
src\main.py          80      1     22      1    98%   141
src\reportes.py      55      0     22      0   100%
-------------------------------------------------------------
TOTAL               372      2    114      3    99%
Required test coverage of 80.0% reached. Total coverage: 98.97%
83 passed
```

Lo que queda sin cubrir son las líneas `if __name__ == "__main__":` de `api.py` y
`main.py`, que solo corren al ejecutar el archivo directamente. Decidí no forzar
pruebas para eso.

### 3.5 Mutation testing (cosmic-ray sobre `api.py`)

Configuración en `cosmic-ray.toml`. Cada mutante cambia algo pequeño del código
(`400` → `401`, `==` → `<`, `False` → `True`...) y se corren las pruebas de la API. Si
alguna falla, el mutante "muere", y eso es bueno: las pruebas detectaron el cambio.

Hice **tres corridas**. Las dos primeras tuvieron problemas que tuve que investigar:

| Corrida | Resultado | Qué pasó |
|---|---|---|
| 1 | 139 mutantes, **0 sobrevivientes en 14 segundos** | Sospechoso. Todos salieron `INCOMPETENT`: cosmic-ray no encontraba `.venv/Scripts/python` (`FileNotFoundError: [WinError 2]`), así que **nunca corrió las pruebas**. Ver bloque 4, bug 1. |
| 2 (corregida) | 86 muertos, **48 sobrevivientes**, 5 incompetentes | El primer resultado real. 33 de los 48 eran mutantes equivalentes en type hints |
| 2b (+3 pruebas, filtro) | 89 muertos, 12 sobrevivientes, 5 incompetentes | Los incompetentes eran mutantes que **sí** se detectaban, pero cosmic-ray tronaba al leer la salida de pytest (acentos en cp1252) |
| **3 (final del bloque)** | **93 muertos, 13 sobrevivientes, 0 incompetentes, 33 excluidos** | Corrida con `PYTHONUTF8=1` |

**Mutation score final del bloque 3: 93 / 106 = 87.7 %** (sin contar los 33
equivalentes excluidos).

**Lección:** una cobertura de 99 % no significa que las pruebas detecten errores. La
segunda corrida mostró que la mitad de los mutantes "útiles" no se detectaban, y la
primera dio un falso 100 % que habría reportado si no reviso el detalle.

#### Análisis de los sobrevivientes y qué hice con cada grupo

| Grupo | Líneas | Mutantes | Acción |
|---|---|---|---|
| Equivalentes: `str \| None` → `str + None`, etc. Python 3.14 no evalúa las anotaciones al ejecutar | 52, 63, 82 | 33 | **Excluidos** con `exclude-operators` en `cosmic-ray.toml` (decisión documentada) |
| Ruta `/ventas/1` tratada como `/ventas` (`!=` → `<`) | 131 | 1 | ✅ **Nueva prueba** `test_post_a_subruta_de_ventas_regresa_404` |
| POST sin header `Content-Length` (default `0` → `1`/`-1`) | 134 | 2 | ✅ **Nueva prueba** `test_post_sin_content_length_se_trata_como_cuerpo_vacio` (con `http.client`) |
| Acentos escapados (`ensure_ascii=False` → `True`) | 141 | 1 | ✅ **Nueva prueba** `test_respuesta_manda_acentos_en_utf8` |
| **Validación duplicada**: `api.py` revisa código y cantidad, y `gestor` lo vuelve a revisar, así que las entradas `"codigo vacio"` y `"cantidad invalida"` de `ERRORES_GESTOR` **nunca se usan** | 26, 28, 66, 72 | 9 | ⏭️ **Code smell** → se refactoriza en el bloque 4 |
| `if __name__ == "__main__"` y `argumentos[0]` → `[-1]` (con un solo argumento da lo mismo) | 163, 176, 177 | 4 | Aceptados: no se prueban por diseño o son equivalentes |

Comandos (con el entorno activado):
```powershell
$env:PYTHONUTF8 = "1"
cosmic-ray init cosmic-ray.toml mutantes.sqlite
cr-filter-operators mutantes.sqlite cosmic-ray.toml
cosmic-ray exec cosmic-ray.toml mutantes.sqlite
cr-report mutantes.sqlite
```

### 3.6 Resumen del bloque

- 20 → **86 pruebas**, todas pasan. ruff sin errores.
- Cobertura **63 % → 98.97 %** (líneas + ramas).
- Mutation score de `api.py`: **87.7 %**.
- Pendientes para el bloque 4: la validación duplicada que encontró el mutation
  testing, la lentitud de la suite (~5.7 s) y el error confuso cuando el puerto está
  ocupado.

## Bloque 4 – Debugging y refactorización

**Prompt base para cada bug** (regla 7 de `CLAUDE.md`):
> Te paso el stack trace y el comportamiento esperado. **Antes de proponer una
> solución**, dame tus hipótesis de la causa y cómo comprobar cada una. Después
> aplicamos el fix, primero con una prueba que reproduzca el bug.

### Bug 1 – El mutation testing daba 0 sobrevivientes falsos

**Síntoma:** 139 mutantes "terminados" en 14 segundos, 0 sobrevivientes, todos
`INCOMPETENT`.

**Stack trace** (guardado en `mutantes.sqlite` por cosmic-ray):
```
File ".venv\Lib\site-packages\cosmic_ray\testing.py", line 62, in run_tests
    proc = subprocess.Popen(shlex.split(command), ...)
File "...\Lib\subprocess.py", line 1552, in _execute_child
    hp, ht, pid, tid = _winapi.CreateProcess(executable, args, ...)
FileNotFoundError: [WinError 2] El sistema no puede encontrar el archivo especificado
```

**Hipótesis de la IA y comprobación:**

| # | Hipótesis | Cómo se comprobó | Resultado |
|---|---|---|---|
| 1 | `CreateProcess` de Windows no resuelve rutas relativas con `/` (`.venv/Scripts/python`) | `subprocess.run(shlex.split(...))` con esa ruta, con y sin `.exe` | ✅ Confirmada: `WinError 2` en ambos casos |
| 2 | Usar backslashes (`.venv\Scripts\python.exe`) | Misma prueba | ❌ `shlex.split` (modo POSIX) se come los `\`: queda `.venvScriptspython.exe` |
| 3 | Usar `python` a secas | Misma prueba | ❌ Funciona, pero abre el Python **del sistema**, no el del venv |
| 4 | Usar `pytest` con el venv al inicio del PATH (venv activado) | Misma prueba | ✅ Corre las pruebas del venv |

**Fix:** `test-command = "pytest ..."` en `cosmic-ray.toml`, con la instrucción de
correrlo con el venv activado. Además uso `cosmic-ray baseline` para verificar que las
pruebas corren **antes** de mutar.

**Bug relacionado (1b):** en la siguiente corrida quedaron 5 `INCOMPETENT` con
`UnicodeDecodeError: 'utf-8' codec can't decode byte 0xf3`. La hipótesis era que pytest
escribía en cp1252 (la codificación de Windows) y cosmic-ray esperaba UTF-8. El byte
`0xf3` es la "ó" de "Jabón" en cp1252. Con `PYTHONUTF8=1` los 5 pasaron a `KILLED`.

### Bug 2 – Puerto ocupado: error que dice "permisos"

**Síntoma:** con el puerto ocupado, la API terminaba con este stack trace:
```
File "src\api.py", line 153, in crear_servidor
    return HTTPServer((host, puerto), ManejadorAPI)
File "...\Lib\socketserver.py", line 478, in server_bind
    self.socket.bind(self.server_address)
PermissionError: [WinError 10013] Intento de acceso a un socket no permitido por sus permisos de acceso
```
**Comportamiento esperado:** un mensaje que diga qué pasó y cómo seguir.

**Hipótesis:**
1. Windows reporta un puerto ocupado (cuando el otro programa lo abrió en modo
   exclusivo) como `WSAEACCES` (10013) y no como `EADDRINUSE` (10048). **Comprobada**
   reproduciéndolo: un socket escuchando en 8899 + `crear_servidor(8899)` da 10013.
2. También da 10013 si el puerto está **reservado** por Windows (Hyper-V/WSL), así
   que el mensaje debe mencionar los dos casos.
3. En Linux/Mac el mismo caso es `OSError: [Errno 98] Address already in use`, así que
   conviene capturar `OSError` (la clase base) y no solo `PermissionError`.

**Fix (test-first):**
1. Prueba `test_main_con_puerto_ocupado_muestra_mensaje_claro`: abre un socket real
   en un puerto libre y luego llama `api.main([ese_puerto])`. **Falló** con el
   `PermissionError` de arriba.
2. Prueba `test_main_con_puerto_no_numerico_muestra_mensaje_claro`. **Falló** con
   `ValueError: invalid literal for int()`. Este caso lo encontré al pensar en edge
   cases del mismo bug.
3. `main()` ahora captura `OSError` y `ValueError`, imprime en stderr y sale con
   código 1:
```
No se pudo usar el puerto 8899: esta ocupado o reservado ([WinError 10013] ...).
Prueba con otro, por ejemplo: python api.py 9000
```
**Validación:** 88/88 pruebas ✅ y prueba manual con un subproceso real (exit code 1).

### Bug 3 – La suite tardaba 5.6 s (antes 0.2 s)

**Medición** con `pytest --durations=8`:
```
0.51s teardown tests/test_api_integracion.py::test_post_sin_cuerpo_regresa_400
0.51s teardown tests/test_api_integracion.py::test_flujo_completo_venta_idempotente_y_reporte
0.51s teardown ...   (las 10 pruebas de integración, todas ~0.5 s en el teardown)
```

**Hipótesis:**
1. `serve_forever()` revisa cada `poll_interval = 0.5 s` si debe apagarse, así que
   `shutdown()` espera hasta medio segundo. ← coincide con el 0.5 s exacto
2. Conexiones keep-alive que se cierran por timeout. Poco probable: `http.server` usa
   HTTP/1.0 y cierra cada conexión.
3. El log de cada petición a stderr. Descartada: eso afectaría al *call*, no al
   *teardown*.

**Comprobación de la hipótesis 1:**
```
poll_interval=0.5   -> shutdown tardo 313 ms
poll_interval=0.05  -> shutdown tardo 48 ms
poll_interval=0.01  -> shutdown tardo 14 ms
```
**Fix:** el fixture `servidor` usa `poll_interval=0.01`. No cambié el código de la API:
en producción no importa esperar medio segundo al dar Ctrl+C.
**Resultado:** suite de **5.6 s → 0.6 s**. El mutation testing también bajó de ~6 a
~4.5 minutos.

### Refactorización 1 – Validación duplicada (detectada por mutation testing)

**Code smell:** `api.py` revisaba código vacío y cantidad ≤ 0, y
`gestor.registrar_venta` también. Por eso las entradas `"codigo vacio"` y
`"cantidad invalida"` de `ERRORES_GESTOR` nunca se usaban, y los mutantes que las
cambiaban sobrevivían (9 mutantes).

**Opciones que planteó la IA:**
- A) Borrar esas entradas del diccionario. Si `gestor` cambia, la API truena con
  `KeyError`.
- B) **Que la API valide solo tipos** y deje las reglas de valor a `gestor` (una sola
  fuente de verdad). ← elegida

**Cambio:** `_validar_datos_venta` → `_validar_tipos_venta`, sin las condiciones
`codigo == ""` ni `cantidad <= 0`.

**Red de seguridad:** las 88 pruebas pasaron **sin modificar ninguna**, incluidas las
parametrizadas de código vacío y cantidad `0`/`-1`. La API responde el mismo status y el
mismo código de error; ahora la decisión la toma `gestor`.

### Refactorización 2 – Ordenamiento de burbuja en `mas_vendidos`

**Code smell:** venía del Módulo 1 con un `# TODO: algun dia usar sorted`: doble ciclo
manual, más difícil de leer y O(n²).

**Riesgo:** los empates. La burbuja solo intercambia si el de la derecha es *mayor*, así
que los empatados conservan su orden de aparición. Para cuidar eso, en el bloque 3 ya
había agregado `test_mas_vendidos_empate_conserva_el_orden_de_aparicion`.

**Cambio:**
```python
ranking = sorted(
    unidades_por_codigo.items(), key=lambda par: par[1], reverse=True
)
```
`sorted` es estable aun con `reverse=True`. También simplifiqué la acumulación con
`dict.get(codigo, 0)`.

**¿La red de seguridad sí protege?** Probé a propósito una variante incorrecta que
parecía razonable, `key=lambda par: (par[1], par[0])`, y la prueba falló:
```
E       AssertionError: assert [('B', 2), ('A', 2)] == [('A', 2), ('B', 2)]
1 failed, 3 passed
```
Regresé la versión correcta: 88/88 ✅.

### Resultados del bloque 4

| Métrica | Antes del bloque | Después |
|---|---|---|
| Pruebas | 86 | **88** (todas pasan) |
| Tiempo de la suite | 5.6 s | **0.6 s** |
| Cobertura | 98.97 % | **98.96 %** (se mantiene) |
| Mutation score `api.py` | 87.7 % (93/106) | **92.9 % (91/98)** |
| Sobrevivientes | 13 | **7**, todos equivalentes o del bloque `__main__` |
| ruff | 0 errores | 0 errores |

Mejoras: mensajes de error entendibles (estabilidad), una sola fuente de verdad para
las reglas de negocio (mantenibilidad) y un reporte más legible (claridad).

## Bloque 5 – Documentación

*(pendiente)*

## Reflexión final

*(la escribe el alumno al cerrar)*
