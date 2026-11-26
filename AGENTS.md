# AGENTS.md — Reglas globales del repositorio y mapa SDD

Este archivo es la **fuente única** de reglas para cualquier agente de IA que trabaje en **<NOMBRE-PROYECTO>**. Los contratos específicos de cada agente solo añaden sus límites propios y remiten aquí. Si una regla contradice un requerimiento confirmado en [docs/REQUERIMIENTOS.md](docs/REQUERIMIENTOS.md), **manda el requerimiento**.

## Instrucciones y contratos por agente

| Agente / Herramienta | Rol en el arnés SDD | Contrato |
|---|---|---|
| **Antigravity CLI (`agy`)** | Orquestador SDD, autor de pruebas previas (TDD Rojo), QA/Verifier, líder de Git/PRs y registro de requerimientos | [agents/qa-git-leader.md](agents/qa-git-leader.md) |
| **Claude Code Pro (`claude`)** | Implementador quirúrgico exclusivo (TDD Verde + Refactor) sobre tareas atómicas de `specs/` | [CLAUDE.md](CLAUDE.md) |
| **OpenCode** (modelos gratuitos) | Explorador de solo lectura y redactor de especificaciones en `specs/` | [agents/explorer-spec.md](agents/explorer-spec.md) |
| **PI Agent (`pi`) + Gentle AI** | Router de fases (`.pi/sdd.json`), *Skill Digestion* (`.atl/skill-registry.md`), `openspec/config.yaml` y puente con Engram | [.pi/settings.json](.pi/settings.json), [.pi/sdd.json](.pi/sdd.json), [openspec/config.yaml](openspec/config.yaml) |

---

## 0. Antes de tocar nada

1. **[docs/REQUERIMIENTOS.md](docs/REQUERIMIENTOS.md)** dice *qué debe hacer* la app y *por qué* (ids `RF`/`RN`/`RT`, estados e historial).
2. **[docs/BUGS.md](docs/BUGS.md)** separa el triaje y corrección de bugs del desarrollo principal (`specs/` y `docs/REQUERIMIENTOS.md`). Todo reporte se clasifica antes de tocar código en `Bug real`, `Intencional (prevención)` o `Cambio nuevo`.
3. **El código y las pruebas** dicen *qué hace hoy*. Si no coinciden, declara la diferencia; manda el requerimiento confirmado.
4. **Grafo de código primero (`codebase-memory-mcp`):** prioriza consultas al grafo (`get_file_outline`, `search_graph`, `get_code_snippet`, `trace_path`) antes de leer archivos completos de más de 300 líneas.
5. **Memoria persistente (`engram`):** consulta recuerdos de `<SLUG-PROYECTO>` solo como pista verificable contra el código real. Nunca guardes secretos ni datos privados en Engram.

## 1. Flujo SDD y aislamiento por fases

```
Fase 0 (Antigravity) ─► Fase 1-2 (OpenCode → specs/) ─► Checkpoint Humano
  ─► Fase 2.5 TDD Rojo (Antigravity → <CARPETA-PRUEBAS>/)
  ─► Fase 3 TDD Verde (Claude Code → código de producción)
  ─► Fase 4 QA, Diff, Git/PR (Antigravity) ─► Confirmación Humana ─► docs/REQUERIMIENTOS.md
```

- **Entornos aislados (`git worktree`):** cada agente trabaja en su propio worktree y rama fija (`agente/opencode-spec`, `agente/claude-impl`, `agente/qa-pruebas`) para no pisar archivos ni cambiar de rama en el entorno principal.
- **Checkpoint Humano obligatorio** antes de escribir pruebas/código cuando exista ambigüedad funcional o una decisión difícil de revertir (esquemas, borrados, APIs públicas, despliegue).

## 2. Privacidad y cortafuegos (§ Privacidad)

Nunca subas a Git, ni envíes a modelos externos gratuitos (OpenCode), ni incluyas en `specs/`, pruebas o documentación:
- `.env`, `.env.*` (salvo `.env.example`), claves (`*.pem`, `*.key`), credenciales o tokens.
- Bases de datos reales (`*.db`, `*.sqlite`, `*.sqlite3`), respaldos y datos reales de clientes/negocio (`<RUTAS-PRIVADAS>`).
- Rutas personales del equipo ni IPs internas reales (usa marcadores como `<CARPETA-DEL-PROYECTO>`).

## 3. Pruebas primero (TDD independiente)

1. **TDD Rojo (Antigravity CLI):** escribe la prueba previa en `<CARPETA-PRUEBAS>/` a partir de `specs/<id>-<slug>/requirements.md` y verifica que **falla por el motivo esperado**.
2. **TDD Verde + Refactor (Claude Code Pro):** implementa el cambio mínimo en código de producción sin editar `<CARPETA-PRUEBAS>/`. Si una prueba está mal hecha, **se detiene y lo reporta**; la corrige Antigravity.
3. **Verificación independiente (Antigravity CLI):** revisa el diff y ejecuta `<COMANDO-PRUEBAS>` completo.
4. **Commits ordenados:** primero el commit de la prueba previa, luego el commit de implementación y, solo tras confirmación humana, el registro en `docs/REQUERIMIENTOS.md`.

## 4. Comandos del proyecto

- Suite completa: `<COMANDO-PRUEBAS>`
- Prueba puntual: `<COMANDO-PRUEBA-PUNTUAL>`
- Revisión previa a commit (opcional): `<COMANDO-ANTES-COMMIT>`

## 5. Reglas de Git y entrega

- Ningún agente ejecuta `git commit`, `git push`, creación/fusión de PR ni despliegue sin **autorización explícita** de la dueña del proyecto.
- `docs/REQUERIMIENTOS.md` lo actualiza **únicamente Antigravity** después de que la dueña confirme el cambio en local (salvo pasar un requerimiento existente a «En cambio» al iniciar su modificación).
- **Regla de Diagrama Vivo:** cada vez que se modifique un rol de agente, se agregue un MCP/herramienta o cambie el flujo SDD/TDD en `AGENTS.md` o `agents/`, el orquestador (**Antigravity CLI**) debe actualizar automáticamente el diagrama Mermaid en `README.md` antes de crear el Pull Request.
- Un cambio = un propósito. Mantén diffs pequeños y limpios.
