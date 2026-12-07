# Herramientas, MCPs y Skills del Flujo SDD Multiagente

Este documento describe los complementos (servidores **MCP**, runtime SDD y **skills**) que potencian a los agentes del flujo sin inflar el contexto ni exponer datos privados.

---

## 1. Servidores MCP (Model Context Protocol)

| MCP | Para qué sirve | Dónde se configura | Regla de uso |
|---|---|---|---|
| **`codebase-memory-mcp`** | Construye un grafo semántico de símbolos, llamadas y dependencias del repositorio (`get_file_outline`, `search_graph`, `get_code_snippet`, `trace_path`). | `.mcp.json` (`--tool-profile=analysis`), `opencode.json` (`--tool-profile=analysis`), `.pi/mcp.json` (`lazy`) | **Grafo primero:** consultar el grafo antes de abrir archivos completos de más de 300 líneas. Exclusiones obligatorias en `.cbmignore`. |
| **`docs/memoria/` (Lazy Loading)** | Memoria persistente en disco (`estado-actual.md` ≤80L + temáticos 50–150L) compartida entre todos los agentes. | `docs/memoria/estado-actual.md` | Leer solo el índice al iniciar, buscar con `git grep` (0 tokens), **prohibido** usar `codebase-memory-mcp` sobre Markdown. **Nunca** guardar secretos ni datos privados. |
| **`context7`** *(opcional)* | Consulta documentación actualizada de librerías y frameworks externos al redactar `design.md`. | Configuración MCP de usuario o proyecto | Útil para evitar APIs obsoletas sin pasar nunca datos internos del negocio. |

### Comandos frecuentes de MCP

- **Re-indexar el grafo tras cada merge a `main` o cambio estructural:**
  ```powershell
  codebase-memory-mcp cli --progress index_repository --repo-path "<CARPETA-DEL-PROYECTO>"
  ```
- **Buscar memoria sanitizada en `docs/memoria/` (0 tokens):**
  ```powershell
  git grep "<tema>" -- docs/memoria/
  ```

---

## 2. Runtime SDD y herramientas complementarias

| Herramienta | Rol en el flujo (Opción 3) | Configuración |
|---|---|---|
| **Scripts locales (`scripts/ciclo-local.py`, 0 tokens)** | Sincronización de worktrees en lectura (`sync [--sin-fetch]`), verificación compacta (`verificar [--impactadas] [--con-verificacion]`), contratos (`auditar-spec`, `encargo`, `diff-contrato`), bandeja (`inbox`) y resumen de cierre (`cierre`). Para `<COMANDO-VERIFICACION>`, se recomienda soportar `--solo-staged` para auditar únicamente el índice cuando hay cambios ajenos sin preparar. | `scripts/ciclo-local.py`, `.pi/sdd.json` |
| **PI Agent (`pi`) + Gentle AI** (`gentle-pi`, `skill-registry`) | Orquestador de rutina (Fase 0, `docs/memoria/`, `codebase-memory-mcp`, `.atl/skill-registry.md`, despacho a OpenCode y `ciclo-local.py`) con rotación gratuita (1 principal + ≥2 respaldos). | `agents/pi-dispatcher.md`, `.pi/settings.json`, `.pi/sdd.json`, `.pi/mcp.json`, `openspec/config.yaml` |
| **OpenCode** (modelos gratuitos con rotación) | Explorador y redactor de `specs/` (`opencode-spec`), borradores de pruebas no críticas (auditados por `agy`) y **Ruta rápida** (<15 líneas texto/CSS) con 1 principal + ≥2 respaldos. | `agents/explorer-spec.md`, `opencode.json` |
| **Antigravity CLI (`agy`)** | **Arquitecto Auditor y Gatekeeper** (`qa-pruebas`): audita specs/borradores, escribe/endurece TDD Rojo crítico, delega TDD Verde complejo a Claude, valida QA, ejecuta Git/PR y actualiza `docs/REQUERIMIENTOS.md`. | `agents/qa-git-leader.md` |
| **Claude Code Pro (`claude`)** | Implementador quirúrgico (`claude-impl` y `claude-bugs`, `ub-mode`, **SIN subagentes**) exclusivo para lógica de negocio, backend, seguridad y frontend complejo. | `CLAUDE.md`, `.mcp.json` |
| **GitHub Copilot Student** *(opcional, 0 créditos)* | Asistente de IDE (autocompletado + NES), pre-chequeo local opcional (`/review`, `/diff`) y 2ª opinión en PR **bajo demanda** (modo *Lite*). **Prohibido:** `/fleet`, Cloud Agent, review automático *Balanced* y editar código/pruebas/docs (ver `AGENTS.md` §1.1 y checklist de privacidad en §2). | `.github/copilot-instructions.md` |
| **`git worktree`** | Aislamiento físico por agente (`opencode-spec`, `qa-pruebas`, `claude-impl`, `claude-bugs`) para trabajar en ramas fijas sin pisar archivos ni copiar datos ignorados. | `scripts/crear-worktrees.ps1` |
| **GitHub CLI (`gh`)** | Creación y revisión de Pull Requests (ejecutado exclusivamente por Antigravity con permiso explícito). | — |
| **Puente Google Doc → NotebookLM (Apps Script)** *(opcional)* | Publica una copia de **texto filtrado** del repositorio privado en un Google Doc y lo actualiza cada 15 minutos, para consultarlo desde NotebookLM sin exponer el token ni el repositorio. PAT fine-grained de solo lectura (`Contents` + `Metadata`). | [CONECTAR-NOTEBOOKLM.md](CONECTAR-NOTEBOOKLM.md) |

---

## 3. Skills del flujo

Las skills son archivos Markdown (`SKILL.md`) que estandarizan procedimientos repetitivos para cualquier agente.

### Skill global (en tu equipo)
- **`sdd-multiagente-setup`** (`~/.agents/skills/sdd-multiagente-setup/SKILL.md`): instala y adapta esta plantilla en cualquier proyecto nuevo o existente, y mantiene sincronizadas las mejoras del flujo con este repositorio plantilla.

### Skills de proyecto recomendadas (`.claude/skills/` o `.agents/skills/`)
| Skill | Quién la ejecuta | Cuándo aplica |
|---|---|---|
| **`registro-requerimientos`** | **Antigravity** | Solo después de que la dueña del proyecto pruebe en local y confirme que el requerimiento quedó bien. Actualiza `docs/REQUERIMIENTOS.md`. |
| **`retomar-requerimiento`** | **Antigravity / OpenCode** | Al retomar o modificar un requerimiento previo (contrasta código real, `docs/REQUERIMIENTOS.md` y `docs/memoria/`). |
| **`orquestacion-microsesiones`** | **Antigravity / PI Agent** | Al iniciar o cerrar cualquier sesión de orquestación: micro-sesiones cerrables con `/clear`, preguntar primero, cierre en `docs/memoria/estado-actual.md` + prompt auto-propagable (≤12 líneas) y **Modo Autónomo acotado** («Sigue tú solo con el proceso») con líneas rojas. |
| **`guia-de-la-app`** | **OpenCode / Antigravity** | Al empezar sin contexto: mapa de capas, arquitectura y orden de lectura del repositorio. |
| **`ub-mode`** | **Antigravity / Claude** | Disciplina TDD (*First Make it Work → Then Make it Right*) y pruebas basadas en comportamiento observable. |
| **Guía de estilo UI** *(si hay frontend)* | **OpenCode / Claude / Antigravity** | Reglas visuales, accesibilidad, responsive y componentes obligatorios del proyecto. |
