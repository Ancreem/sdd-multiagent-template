# Estado actual: índice maestro (`<NOMBRE-PROYECTO>`)

Este archivo es la memoria persistente en disco del proyecto. No se actualiza solo: verificar siempre con `git status` y `git log` antes de actuar.

## Protocolo de carga (Lazy Loading)

1. Al iniciar sesión, leer **solo** este archivo (`docs/memoria/estado-actual.md`, ≤80 líneas).
2. Cargar un archivo temático (50–150 líneas) únicamente cuando la tarea lo necesite.
3. Buscar en memoria con `git grep "<tema>" -- docs/memoria/` (0 tokens).
4. **Prohibido** usar `codebase-memory-mcp` sobre archivos Markdown (ese grafo solo indexa código).
5. No duplicar decisiones arquitectónicas (`docs/DECISIONES.md`) ni bugs (`docs/BUGS.md`); solo enlazarlos.
6. Verificar contra el código real y `docs/REQUERIMIENTOS.md` antes de dar por vigente cualquier nota.

## Estado de git y líneas activas

- Rama base: `main` (limpia y sincronizada con `origin/main`; migración `engram` → `docs/memoria/` e integración de Copilot Student ya commiteadas y pusheadas).
- Piezas cerradas:
  - **Migración `engram` → `docs/memoria/`:** actualizados 10 archivos (`.claude/skills/orquestacion-microsesiones/SKILL.md`, `.mcp.json`, `.pi/mcp.json`, `.pi/sdd.json`, `.pi/settings.json`, `agents/pi-dispatcher.md`, `agents/qa-git-leader.md`, `docs/HERRAMIENTAS_IA.md`, `opencode.json`, `openspec/config.yaml`) y eliminado `scripts/__pycache__/`.
  - **GitHub Copilot Student** en la plantilla (vía rápida flujo/docs): `AGENTS.md` (§ tabla de reparto, §1.1 y §2), `.github/copilot-instructions.md` y Diagrama Vivo en `README.md`.
  - Validación previa: `git grep -n "engram"` sin coincidencias en los 10 archivos migrados; `python scripts/ciclo-local.py sync --sin-fetch` no pudo ejecutarse en sandbox por falta de acceso a `python.exe`.
- Siguiente paso: definir la siguiente pieza o mejora de la plantilla `sdd-multiagent-template` (o verificar `ciclo-local.py` fuera del sandbox si hace falta).

## Cómo mantener este índice

- Mantener este archivo en **80 líneas o menos**; mover detalles a archivos temáticos de 50–150 líneas dentro de `docs/memoria/`.
- Al cerrar una micro-sesión, actualizar el estado sanitizado (sin secretos ni datos privados de `<RUTAS-PRIVADAS>`).
