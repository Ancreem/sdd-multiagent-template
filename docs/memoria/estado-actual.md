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

- Rama base: `main` (limpia y sincronizada con `origin/main` tras commit/push de sincronización de docs).
- Piezas cerradas:
  - **Migración `engram` → `docs/memoria/`:** actualizados 10 archivos (`.claude/skills/orquestacion-microsesiones/SKILL.md`, `.mcp.json`, `.pi/mcp.json`, `.pi/sdd.json`, `.pi/settings.json`, `agents/pi-dispatcher.md`, `agents/qa-git-leader.md`, `docs/HERRAMIENTAS_IA.md`, `opencode.json`, `openspec/config.yaml`) y eliminado `scripts/__pycache__/`.
  - **GitHub Copilot Student** en la plantilla (vía rápida flujo/docs): `AGENTS.md` (§ tabla de reparto, §1.1 y §2), `.github/copilot-instructions.md` y Diagrama Vivo en `README.md`.
  - **Verificación de `scripts/ciclo-local.py` fuera del sandbox (`BypassSandbox: true`):** `sync --sin-fetch` OK (exit 0); `inbox` (exit 1: `origin/inbox` no disponible) y `verificar` (exit 1: placeholder `<COMANDO-PRUEBAS>` en `.pi/sdd.json`), comportamiento esperado en la plantilla.
  - **Guía NotebookLM vía Apps Script (vía rápida flujo/docs):** creada [docs/CONECTAR-NOTEBOOKLM.md](../CONECTAR-NOTEBOOKLM.md) (100% sanitizada con marcadores genéricos, PAT fine-grained solo lectura, `Google Docs API v1`, `GITHUB_TOKEN` en `ScriptProperties`, filtro de rutas privadas + redacción, `batchUpdate` incremental y activador cada 15 min), enlazada en `docs/HERRAMIENTAS_IA.md` y `README.md`, y commiteada/pusheada a `main` (`a94962e`).
  - **Auditoría de consistencia, enlaces y placeholders:** 0 referencias activas a `engram`/`mempalace`/`claude-mem`/`obsidian`; corregido enlace roto en este índice (`../CONECTAR-NOTEBOOKLM.md`).
  - **Desalineaciones en docs (vía rápida flujo/docs):**
    - `docs/HERRAMIENTAS_IA.md`: alineada la fila de **GitHub Copilot Student** (`AGENTS.md` §1.1 y §2) y actualizado `orquestacion-microsesiones` a **Modo Autónomo acotado**.
    - `README.md`: añadido marcador `<SCRIPT-CICLO-LOCAL>` y los 8 archivos con marcadores faltantes en «Cómo usar esta plantilla».
    - Commiteado y pusheado a `main` tras confirmación explícita de la dueña.
  - **Guía de sincronización preparada (`main` `ccc7abd`):** checklist por bloques (sobreescribir vs fusionar vs nuevo) para proyectos derivados, más nota de brecha en la skill global `sdd-multiagente-setup/SKILL.md` (aún cita `engram` y omite `ciclo-local.py` y `.github/copilot-instructions.md`).
  - **Skill global `sdd-multiagente-setup/SKILL.md` actualizada:** eliminadas referencias a `engram`/`gentle-engram` y alineada con `docs/memoria/` (Lazy Loading), `scripts/ciclo-local.py`, `agents/pi-dispatcher.md`, `.claude/skills/orquestacion-microsesiones/SKILL.md` y `.github/copilot-instructions.md` (Copilot Student opcional).
  - **Sincronización en repo derivado (`Ancreem/Google-API`):** verificado `0` referencias a `engram`; `scripts/ciclo-local.py`, `.github/copilot-instructions.md` y `orquestacion-microsesiones` ya alineados; actualizado `docs/HERRAMIENTAS_IA.md` (Copilot Student y Modo Autónomo acotado).
  - **Sincronización de docs commiteada y pusheada (`origin/main`):** `docs/memoria/estado-actual.md` en `sdd-multiagent-template` y `docs/HERRAMIENTAS_IA.md` + `docs/memoria/estado-actual.md` en `Ancreem/Google-API`.
- Siguiente paso acordado: continuar en `Ancreem/Google-API` (con autorización: commit de T0 en `agente/qa-pruebas`, sync `agente/claude-impl` y delegación de `T1` de `001-core-db-webhook` a Claude) o definir nueva mejora en la plantilla.

## Cómo mantener este índice

- Mantener este archivo en **80 líneas o menos**; mover detalles a archivos temáticos de 50–150 líneas dentro de `docs/memoria/`.
- Al cerrar una micro-sesión, actualizar el estado sanitizado (sin secretos ni datos privados de `<RUTAS-PRIVADAS>`).
