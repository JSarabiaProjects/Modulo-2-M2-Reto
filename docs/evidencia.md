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

*(pendiente)*

## Bloque 2 – Generación de código

*(pendiente)*

## Bloque 3 – Tests y cobertura

*(pendiente)*

## Bloque 4 – Debugging y refactorización

*(pendiente)*

## Bloque 5 – Documentación

*(pendiente)*

## Reflexión final

*(la escribe el alumno al cerrar)*
