# Plantilla de Flujo SDD Multiagente

Plantilla reutilizable para trabajar con **Spec-Driven Development (SDD)**, **TDD independiente** y **entornos aislados (`git worktree`)** coordinando:

- **Antigravity CLI (`agy`)**: Orquestador SDD, auditor de specs, autor de pruebas previas (TDD Rojo), QA, líder de Git/PRs y único encargado de actualizar `docs/REQUERIMIENTOS.md`.
- **OpenCode (modelos gratuitos)**: Explorador de solo lectura y redactor de especificaciones en `specs/<id>-<slug>/`.
- **Claude Code Pro (`claude`)**: Implementador quirúrgico exclusivo (TDD Verde + Refactor) con mínimo gasto de cuota.
- **PI Agent + Gentle AI**: Router de fases SDD, *Skill Digestion* y puente con memoria persistente.

## MCPs y Skills incluidos

Consulta el detalle completo en [docs/HERRAMIENTAS_IA.md](docs/HERRAMIENTAS_IA.md):

- **MCPs configurados:**
  - **`codebase-memory-mcp`**: grafo semántico del código (consultar antes de leer archivos >300 líneas; exclusiones en `.cbmignore`).
  - **`engram`**: memoria persistente local compartida entre agentes (siempre sanitizada, sin secretos ni datos privados).
  - **`context7`** *(opcional)*: documentación actualizada de librerías al diseñar.
- **Skills recomendadas:** `sdd-multiagente-setup` (global), `registro-requerimientos`, `retomar-requerimiento`, `guia-de-la-app`, `ub-mode` y guía de estilo UI del proyecto.

## Cómo usar esta plantilla en un proyecto nuevo o existente

1. Haz clic en **"Use this template"** en GitHub (o copia los archivos a la raíz de un repositorio existente sin sobrescribir tu código).
2. Reemplaza los marcadores `<NOMBRE-PROYECTO>`, `<SLUG-PROYECTO>`, `<COMANDO-PRUEBAS>`, `<COMANDO-PRUEBA-PUNTUAL>`, `<CARPETA-PRUEBAS>` y `<RUTAS-PRIVADAS>` en:
   - `AGENTS.md`, `CLAUDE.md`, `agents/explorer-spec.md`, `agents/qa-git-leader.md`
   - `openspec/config.yaml`, `.mcp.json`, `.pi/mcp.json`, `.pi/settings.json`, `opencode.json`, `.cbmignore`
3. Haz commit inicial de la configuración en tu rama base (`main` o `develop`).
4. Crea los 3 entornos aislados por agente ejecutando:
   ```powershell
   .\scripts\crear-worktrees.ps1
   ```
   *(También puedes pedirle a Antigravity que aplique la skill global `sdd-multiagente-setup` para adaptarlo automáticamente.)*

## Evolución continua del flujo

Este repositorio es vivo: cada vez que en un proyecto real se refine una regla, contrato, MCP, skill o script del flujo SDD, la mejora (sanitizada, sin datos ni nombres del proyecto) se sube aquí para que futuros proyectos la hereden.

## Estructura incluida

- `AGENTS.md` — Reglas globales, privacidad, TDD independiente y mapa de roles.
- `CLAUDE.md` — Contrato estricto del implementador quirúrgico.
- `agents/qa-git-leader.md` — Contrato de Antigravity (orquestación, TDD Rojo, QA, Git/PR y registro de requerimientos).
- `agents/explorer-spec.md` — Contrato de OpenCode (exploración y redacción de `specs/`).
- `specs/README.md` — Convención de `proposal.md`, `requirements.md`, `design.md` y `tasks.md`.
- `docs/REQUERIMIENTOS.md` — Plantilla de registro oficial de requerimientos confirmados.
- `docs/BUGS.md` — Triaje y cola separada de bugs (`Bug real` vs `Intencional (prevención)` vs `Cambio nuevo`) para el agente dedicado `claude-bugs`.
- `docs/HERRAMIENTAS_IA.md` — Catálogo de MCPs (`codebase-memory-mcp`, `engram`, etc.), runtime y skills del flujo.
- `openspec/config.yaml`, `.pi/`, `.mcp.json`, `opencode.json`, `.cbmignore` — Configuración MCP, OpenSpec y cortafuegos de privacidad.
- `scripts/crear-worktrees.ps1` — Script para crear los 4 `git worktree` aislados (`opencode-spec`, `claude-impl`, `claude-bugs`, `qa-pruebas`).
