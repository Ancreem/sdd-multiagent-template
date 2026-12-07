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

- Rama base: `main` (commit y push autorizados para los 4 archivos de Copilot Student/docs; quedan otros 10 archivos modificados de la migración `engram` → `docs/memoria/` sin commit en el working tree).
- Pieza cerrada: Integración de **GitHub Copilot Student** en la plantilla (vía rápida flujo/docs, delegada a OpenCode vía Herdr):
  - Alcance confirmado: `AGENTS.md` (§ tabla de reparto, §1.1 y checklist de opt-out/privacidad en §2), `.github/copilot-instructions.md` y Diagrama Vivo en `README.md` (sin crear `scripts/revisar_pr.py`).
  - Reparto: `agy` retiene auditoría crítica, TDD Rojo crítico, QA, gate Git/PR y `docs/REQUERIMIENTOS.md`; Copilot Student absorbe IDE/NES (0 créditos), pre-chequeo local opcional (`/review`, `/diff`) y 2.ª opinión en PR bajo demanda en modo *Lite* (prohibidos `/fleet`, Cloud Agent y review automático *Balanced*).
  - Validación: `python scripts/ciclo-local.py verificar --comando-pruebas "python -m py_compile scripts/ciclo-local.py"` en verde.
- Siguiente paso: revisar y decidir commit/push de los 10 archivos restantes de la migración `engram` → `docs/memoria/` (y limpiar `scripts/__pycache__/` si aplica).

## Cómo mantener este índice

- Mantener este archivo en **80 líneas o menos**; mover detalles a archivos temáticos de 50–150 líneas dentro de `docs/memoria/`.
- Al cerrar una micro-sesión, actualizar el estado sanitizado (sin secretos ni datos privados de `<RUTAS-PRIVADAS>`).
