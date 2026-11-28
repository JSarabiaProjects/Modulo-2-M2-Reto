# Changelog

Todos los cambios relevantes del proyecto se documentan en este archivo.
El formato se basa en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y el
proyecto usa [versionado semántico](https://semver.org/lang/es/).

## [Sin publicar]

### Agregado
- **API REST** (`src/api.py`) con `http.server`: `GET /productos` y `POST /ventas`,
  validación del cuerpo JSON, errores uniformes (400/404/409) e idempotencia con el
  header `Idempotency-Key`. Puerto 8888 por defecto, configurable:
  `python api.py [puerto]`.
- Pruebas: `test_api.py` (unitarias), `test_api_integracion.py` (servidor real),
  `test_main.py` (menú con `input()` simulado) y `test_complementarias.py`. Son 86
  pruebas en ese momento (88 al final) y la cobertura subió de 63 % a 99 %.
- Mutation testing con cosmic-ray (`cosmic-ray.toml`): score de 92.9 % en `api.py`.
- `docs/especificacion.md` con los criterios de aceptación de la API.
- `requirements-dev.txt` con pytest-cov y cosmic-ray para cobertura y mutation
  testing.
- Configuración de coverage en `pyproject.toml` (ramas incluidas, mínimo 80 %).
- `docs/evidencia.md` para registrar el proceso con IA.

### Corregido
- La API mostraba un `PermissionError [WinError 10013]` crudo cuando el puerto estaba
  ocupado. Ahora muestra un mensaje claro y sugiere otro puerto. Lo mismo con un
  puerto no numérico.
- La suite tardaba 5.6 s por el `poll_interval` de `serve_forever` en el fixture de
  integración; ahora tarda 0.6 s.
- `cosmic-ray.toml`: el comando de pruebas no se encontraba en Windows, y la salida
  con acentos se marcaba como `INCOMPETENT`.

### Cambiado
- La API valida solo los tipos del cuerpo; las reglas de valor (código vacío,
  cantidad <= 0) quedan en `gestor` para no duplicarlas.
- `reportes.mas_vendidos` usa `sorted()` en lugar de un ordenamiento de burbuja
  (mismo resultado, incluidos los empates).
- `CLAUDE.md` actualizado con las reglas del Módulo 2.
- ruff ahora también revisa `tests/`; se quitaron las declaraciones de codificación y
  se ordenaron los imports de las pruebas existentes (sin cambios de lógica).
- La bitácora y la reflexión del Módulo 1 se movieron a `docs/modulo1/`.

## [1.0.0] - 2026-10-08

### Base
- Código refactorizado del Módulo 1: gestor de inventario y ventas de consola, 20
  pruebas de caja negra y ruff sin errores.
