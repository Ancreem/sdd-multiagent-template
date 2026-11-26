# Plantilla de Flujo SDD Multiagente

Plantilla reutilizable para trabajar con **Spec-Driven Development (SDD)**, **TDD independiente** y **entornos aislados (`git worktree`)** coordinando:

- **Antigravity CLI (`agy`)**: Orquestador SDD, auditor de specs, autor de pruebas previas (TDD Rojo), QA y líder de Git/PRs.
- **OpenCode (modelos gratuitos)**: Explorador de solo lectura y redactor de especificaciones en `specs/<id>-<slug>/`.
- **Claude Code Pro (`claude`)**: Implementador quirúrgico exclusivo (TDD Verde + Refactor) con mínimo gasto de cuota.
- **PI Agent + Gentle AI / Engram / `codebase-memory-mcp`**: Memoria persistente sanitizada y grafo de código.

## Cómo usar esta plantilla en un proyecto nuevo o existente

1. Copia el contenido de esta carpeta a la raíz de tu repositorio (sin sobrescribir tu código existente).
2. Reemplaza los marcadores `<NOMBRE-PROYECTO>`, `<SLUG-PROYECTO>`, `<COMANDO-PRUEBAS>`, `<COMANDO-PRUEBA-PUNTUAL>`, `<CARPETA-PRUEBAS>` y `<RUTAS-PRIVADAS>` en:
   - `AGENTS.md`
   - `CLAUDE.md`
   - `agents/explorer-spec.md`
   - `agents/qa-git-leader.md`
   - `openspec/config.yaml`
   - `.mcp.json`, `.pi/mcp.json`, `.pi/settings.json`, `opencode.json`
   - `.cbmignore`
3. Haz commit inicial de la configuración en tu rama base (`main` o `develop`).
4. Crea los 3 entornos aislados por agente ejecutando:
   ```powershell
   .\scripts\crear-worktrees.ps1
   ```
   (También puedes pedirle a Antigravity que use la skill global `sdd-multiagente-setup` para adaptarlo automáticamente.)

## Estructura incluida

- `AGENTS.md` — Reglas globales, privacidad, TDD independiente y mapa de roles.
- `CLAUDE.md` — Contrato estricto del implementador quirúrgico.
- `agents/qa-git-leader.md` — Contrato de Antigravity (orquestación, TDD Rojo, QA, Git/PR y registro de requerimientos).
- `agents/explorer-spec.md` — Contrato de OpenCode (exploración y redacción de `specs/`).
- `specs/README.md` — Convención de `proposal.md`, `requirements.md`, `design.md` y `tasks.md`.
- `docs/REQUERIMIENTOS.md` — Plantilla de registro oficial de requerimientos confirmados.
- `openspec/config.yaml`, `.pi/`, `.mcp.json`, `opencode.json`, `.cbmignore` — Configuración MCP, OpenSpec y cortafuegos de privacidad.
- `scripts/crear-worktrees.ps1` — Script para crear los 3 `git worktree` aislados (`opencode-spec`, `claude-impl`, `qa-pruebas`).
