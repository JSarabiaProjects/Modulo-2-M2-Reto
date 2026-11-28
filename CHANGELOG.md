# Changelog

Todos los cambios relevantes del proyecto se documentan en este archivo.
El formato se basa en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y el
proyecto usa [versionado semántico](https://semver.org/lang/es/).

## [Sin publicar]

### Agregado
- `requirements-dev.txt` con pytest-cov y cosmic-ray para cobertura y mutation
  testing.
- Configuración de coverage en `pyproject.toml` (ramas incluidas, mínimo 80 %).
- `docs/evidencia.md` para registrar el proceso con IA.

### Cambiado
- `CLAUDE.md` actualizado con las reglas del Módulo 2.
- ruff ahora también revisa `tests/`; se quitaron las declaraciones de codificación y
  se ordenaron los imports de las pruebas existentes (sin cambios de lógica).
- La bitácora y la reflexión del Módulo 1 se movieron a `docs/modulo1/`.

## [1.0.0] - 2026-10-08

### Base
- Código refactorizado del Módulo 1: gestor de inventario y ventas de consola, 20
  pruebas de caja negra y ruff sin errores.
