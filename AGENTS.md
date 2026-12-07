# AGENTS.md — Reglas globales del repositorio y mapa SDD (Opción 3)

Este archivo es la **fuente única** de reglas para cualquier agente de IA que trabaje en **<NOMBRE-PROYECTO>**. Los contratos específicos de cada agente solo añaden sus límites propios y remiten aquí. Si una regla contradice un requerimiento confirmado en [docs/REQUERIMIENTOS.md](docs/REQUERIMIENTOS.md), **manda el requerimiento**.

## Instrucciones y contratos por agente (Reparto Opción 3)

| Agente / Herramienta | Rol en el arnés SDD | Contrato |
|---|---|---|
| **Scripts locales (0 tokens)** | Sincronización de worktrees en solo lectura (`sync`) y verificación compacta (`verificar`: ≤5 líneas si pasa, solo el error exacto si falla) | [scripts/ciclo-local.py](scripts/ciclo-local.py) |
| **PI Agent (`pi`) + Gentle AI** | Orquestador de rutina (Fase 0, `docs/memoria/`, `codebase-memory-mcp`, `.atl/skill-registry.md`, despacho a OpenCode, `scripts/ciclo-local.py` y resumen compacto hacia `agy`). Rotación gratuita en `.pi/sdd.json` | [agents/pi-dispatcher.md](agents/pi-dispatcher.md), [.pi/settings.json](.pi/settings.json), [.pi/sdd.json](.pi/sdd.json) |
| **OpenCode** (modelo principal) | Fase 1–2 (`specs/`), borradores de pruebas no críticas en `<CARPETA-PRUEBAS>/` (auditados por `agy`) y **Ruta rápida** (<15 líneas de texto/CSS fuera de lógica crítica, backend y seguridad). Si falla por cuota/*rate-limit*, fallback directo a `claude --model haiku` (sin bucles) | [agents/explorer-spec.md](agents/explorer-spec.md), [opencode.json](opencode.json) |
| **Antigravity CLI (`agy`)** | **Arquitecto Auditor y Gatekeeper:** audita specs y borradores de OpenCode, escribe/endurece TDD Rojo crítico, delega TDD Verde complejo a Claude, valida QA, ejecuta Git/PR y actualiza `docs/REQUERIMIENTOS.md` | [agents/qa-git-leader.md](agents/qa-git-leader.md) |
| **Claude Code Pro (`claude`)** | Implementador quirúrgico exclusivo (TDD Verde + Refactor en Sonnet/Opus, `ub-mode`, **SIN subagentes**) para lógica de negocio, backend, seguridad y frontend complejo (`claude-impl` / `claude-bugs`); `claude --model haiku` solo como fallback directo de cuota de OpenCode (`specs/`, docs, borradores de pruebas y texto/CSS <15 líneas) | [CLAUDE.md](CLAUDE.md) |
| **GitHub Copilot Student** *(opcional, 0 créditos)* | Asistente de IDE (autocompletado + NES) y segunda opinión **bajo demanda** en PR (modo *Lite*). Pre-chequeo local opcional con `/review` y `/diff`. **Prohibido:** `/fleet`, Cloud Agent y review automático *Balanced* (ver §1.1) | [.github/copilot-instructions.md](.github/copilot-instructions.md) |

---

## 0. Antes de tocar nada

1. **[docs/REQUERIMIENTOS.md](docs/REQUERIMIENTOS.md)** dice *qué debe hacer* la app y *por qué* (ids `RF`/`RN`/`RT`, estados e historial).
2. **[docs/BUGS.md](docs/BUGS.md)** separa el triaje y corrección de bugs del desarrollo principal (`specs/` y `docs/REQUERIMIENTOS.md`). Todo reporte se clasifica antes de tocar código en `Bug real`, `Intencional (prevención)` o `Cambio nuevo`.
3. **El código y las pruebas** dicen *qué hace hoy*. Si no coinciden, declara la diferencia; manda el requerimiento confirmado.
4. **Grafo de código primero (`codebase-memory-mcp`):** prioriza consultas al grafo (`get_file_outline`, `search_graph`, `get_code_snippet`, `trace_path`) antes de leer archivos completos de más de 300 líneas.
5. **Memoria persistente (`docs/memoria/`, Lazy Loading):** al iniciar sesión lee solo `docs/memoria/estado-actual.md` (≤80L), carga temáticos (50–150L) solo si la tarea lo pide, busca con `git grep` (0 tokens) y **prohibido** usar `codebase-memory-mcp` sobre Markdown. Verifica siempre contra el código real y nunca guardes secretos ni datos privados.

## 1. Flujo SDD, Delegation Harness y rotación de modelos gratuitos

```
Fase 0 (scripts/ciclo-local.py 0 tokens + PI Agent) ─► Delegation Harness:
  ├─ Ruta rápida (<15 líneas texto/CSS fuera de lógica crítica/backend/seguridad):
  │    micro-spec (OpenCode) ─► Auditoría + QA/Git (Antigravity)
  └─ Ruta completa SDD (features, backend, frontend complejo, seguridad, cálculos):
       Fase 1-2 (OpenCode → specs/) ─► Auditoría (Antigravity) ─► Checkpoint Humano
       ─► Fase 2.5 TDD Rojo (Antigravity → <CARPETA-PRUEBAS>/; borrador no crítico opcional OpenCode)
       ─► Fase 3 TDD Verde (Claude Code Pro, ub-mode, SIN subagentes → código de producción)
       ─► Fase 4 QA, Diff, ciclo-local.py, Git/PR (Antigravity) ─► Confirmación Humana ─► docs/REQUERIMIENTOS.md
```

- **Política de fallback directo sin bucles:** **0 tokens** (`git grep` / `scripts/ciclo-local.py`) → **`opencode` modelo principal** → si falla por cuota o *rate-limit*, **NO** reintentar otros modelos gratuitos de OpenCode y saltar directo a la CLI oficial **`claude --model haiku`** (sin subagentes y sin inyectar Claude Pro en `opencode.json`) **solo** para `specs/`, auditorías de docs, borradores de pruebas y texto/CSS (`<15` líneas). El **TDD Verde crítico** sigue en **Sonnet/Opus**.
- **Entornos aislados (`git worktree`):** cada agente trabaja en su propio worktree y rama fija (`agente/opencode-spec`, `agente/qa-pruebas`, `agente/claude-impl`, `agente/claude-bugs`) para no pisar archivos ni cambiar de rama en el entorno principal.
- **Checkpoint Humano obligatorio** antes de escribir pruebas/código cuando exista ambigüedad funcional o una decisión difícil de revertir (esquemas, borrados, APIs públicas, despliegue).

### 1.1. GitHub Copilot Student (alcance confirmado)

Copilot Student es una **ayuda pasiva y opcional**; nunca reemplaza una fase del arnés. No consume los créditos de Claude Code Pro.

- **Absorbe IDE/NES (0 créditos):** autocompletado, *Next Edit Suggestions*, sintaxis y navegación dentro del editor. Es el **único** uso permanente permitido.
- **Pre-chequeo local opcional (0 créditos):** `/review` y `/diff` sobre los cambios **locales y ya preparados** por el humano. Su salida es un insumo, **no** un QA aprobado; no sustituye `<COMANDO-VERIFICACION>` ni `python scripts/ciclo-local.py verificar`.
- **2ª opinión en PR bajo demanda en modo *Lite*:** solo si la dueña la pide explícitamente sobre un PR concreto. La revisión de Copilot es informativa y **no** bloquea ni aprueba el merge.
- **Prohibido:**
  - `/fleet` (orquestación multi-agente) y **Cloud Agent** (ejecución remota sobre el repo).
  - Review **automático** en modo *Balanced* (o cualquier modo que comente PRs sin pedido explícito).
  - Que Copilot edite código de producción, `<CARPETA-PRUEBAS>/`, `specs/`, `docs/` o configuración del arnés.
- **Retención de autoridad (sin cambios):** **Antigravity CLI (`agy`)** retiene auditoría crítica, **TDD Rojo crítico**, **QA**, **gate de Git/PR** y la actualización de `docs/REQUERIMIENTOS.md`. TDD Verde crítico sigue en Claude Code Pro.
- **Privacidad:** antes de habilitar Copilot en cualquier equipo o cuenta se cumple el **checklist de opt-out y privacidad** de la §2.

## 2. Privacidad y cortafuegos (§ Privacidad)

Nunca subas a Git, ni envíes a modelos externos gratuitos (OpenCode / PI Agent / GitHub Copilot Student), ni incluyas en `specs/`, pruebas o documentación:
- `.env`, `.env.*` (salvo `.env.example`), claves (`*.pem`, `*.key`), credenciales o tokens.
- Bases de datos reales (`*.db`, `*.sqlite`, `*.sqlite3`), respaldos y datos reales de clientes/negocio (`<RUTAS-PRIVADAS>`).
- Rutas personales del equipo ni IPs internas reales (usa marcadores como `<CARPETA-DEL-PROYECTO>`).

### Checklist de opt-out de entrenamiento y privacidad (GitHub Copilot Student)

Ejecutar **antes** de usar Copilot en cualquier equipo y repetir cuando cambie la cuenta, la organización o la política del editor. Cada punto se marca con evidencia (captura o enlace interno), nunca con datos privados.

1. **Cuenta correcta:** sesión iniciada con la cuenta Student verificada del proyecto; sin cuentas personales cruzadas.
2. **Opt-out de entrenamiento:** desactivar *"Allow GitHub to use my code snippets for product improvements"* (y el equivalente de datos de telemetría/prompts) en la configuración de la cuenta.
3. **Política de organización:** confirmar que la organización tiene deshabilitado el uso de datos para entrenamiento y que no hay retención de prompts más allá de lo mínimo.
4. **Sin repositorio público por accidente:** verificar que se trabaja en repositorios privados del proyecto y que no se activa Copilot en repos públicos ajenos.
5. **Exclusiones de contenido:** `.gitignore`, `.cbmignore` y las exclusiones de Copilot cubren `<RUTAS-PRIVADAS>`, `.env*`, `*.pem`, `*.key`, bases de datos y respaldos.
6. **Funciones desactivadas:** `/fleet`, **Cloud Agent** y el review **automático** *Balanced* quedan apagados (solo `Lite` bajo demanda).
7. **Revisión humana:** ningún output de Copilot se commitea sin pasar `<COMANDO-VERIFICACION>` y `python scripts/ciclo-local.py verificar`.
8. **Sin secretos en contexto:** antes de un `/review` o `/diff` local, el diff no contiene credenciales, tokens ni rutas privadas.
9. **Documentar la decisión:** registrar en `docs/memoria/estado-actual.md` (sanitizado) la fecha, cuenta habilitada y modos permitidos.

## 3. Pruebas primero (TDD independiente)

1. **TDD Rojo (Antigravity CLI):** escribe o endurece la prueba previa en `<CARPETA-PRUEBAS>/` a partir de `specs/<id>-<slug>/requirements.md` (si OpenCode generó un borrador no crítico, Antigravity siempre lo audita primero) y verifica que **falla por el motivo esperado**.
2. **TDD Verde + Refactor (Claude Code Pro):** implementa el cambio mínimo en código de producción (`ub-mode`, **sin subagentes**) sin editar `<CARPETA-PRUEBAS>/`. Si una prueba está mal hecha, **se detiene y lo reporta**; la corrige Antigravity.
3. **Verificación independiente (Antigravity CLI):** revisa el diff y ejecuta `python scripts/ciclo-local.py verificar --con-verificacion` (o `<COMANDO-PRUEBAS>` completo).
4. **Commits ordenados:** primero el commit de la prueba previa, luego el commit de implementación y, solo tras confirmación humana, el registro en `docs/REQUERIMIENTOS.md`.

## 4. Comandos del proyecto

- Sincronización local (0 tokens): `python scripts/ciclo-local.py sync [--sin-fetch]`
- Resumen de bandeja (0 tokens, sin red): `python scripts/ciclo-local.py inbox`
- Verificación compacta (0 tokens): `python scripts/ciclo-local.py verificar [--impactadas] [--con-verificacion]`
- Resumen de cierre de spec (0 tokens): `python scripts/ciclo-local.py cierre <slug>`
- Suite completa: `<COMANDO-PRUEBAS>`
- Prueba puntual: `<COMANDO-PRUEBA-PUNTUAL>`
- Revisión previa a commit: `<COMANDO-VERIFICACION>`

## 4.1. Política Tool-First Obligatoria (Sin herramienta no hay pase de fase)

Si existe una herramienta determinista para un paso, se usa **antes** que cualquier razonamiento manual. Una fase no se da por pasada sin haber corrido la herramienta que le corresponde:

| Paso | Herramienta obligatoria |
|---|---|
| Fase 0: estado de Git y worktrees | `python scripts/ciclo-local.py sync [--sin-fetch]` |
| Fase 0: bandeja de entrada (sin red) | `python scripts/ciclo-local.py inbox` |
| Fase 1–2: auditar la spec | `python scripts/ciclo-local.py auditar-spec <slug>` |
| Fase 2.5–3: encargo a Claude | `python scripts/ciclo-local.py encargo <slug> <Tn> [--verificar-rojo]` |
| Fase 4: cambios dentro del contrato | `python scripts/ciclo-local.py diff-contrato <slug>` |
| Fase 4: suite compacta | `python scripts/ciclo-local.py verificar [--impactadas] [--con-verificacion]` |
| Fase 4: resumen de cierre | `python scripts/ciclo-local.py cierre <slug>` |
| Antes de cada commit | `<COMANDO-VERIFICACION>` (idealmente con `--solo-staged` si hay cambios ajenos sin preparar) |
| Archivos de más de 300 líneas | consulta al grafo con `codebase-memory-mcp` antes de abrirlos |
| Decisiones y estado previos | `docs/memoria/estado-actual.md` + `git grep` (0 tokens) |
| Documentación de librerías y datos de PR/ramas | MCP `context7` y `github`, solo desde `pi` u `opencode` |
| Cambios de interfaz | herramienta de inspección visual del proyecto (`chrome-devtools-mcp` solo bajo demanda) |
| Delegar trabajo | `pi` (rutina de Fase 0), `opencode` (specs) y `claude` (TDD Verde + Refactor) |

Regla verificable: **todo reporte de fase incluye una línea `Herramientas ejecutadas:`** con los comandos o consultas realmente corridos y su resultado resumido. Está prohibido sustituir a mano una herramienta existente, salvo que haya fallado y el fallo quede documentado en esa misma línea.

## 5. Reglas de Git, Diagrama Vivo y protocolo de cierre

- Ningún agente ejecuta `git commit`, `git push`, creación/fusión de PR ni despliegue sin **autorización explícita** de la dueña del proyecto.
- `docs/REQUERIMIENTOS.md` lo actualiza **únicamente Antigravity** después de que la dueña confirme el cambio en local (salvo pasar un requerimiento existente a «En cambio» al iniciar su modificación).
- **Regla de Diagrama Vivo:** cada vez que se modifique un rol de agente, se agregue un MCP/herramienta o cambie el flujo SDD/TDD en `AGENTS.md` o `agents/`, el orquestador (**Antigravity CLI**) debe actualizar automáticamente el diagrama Mermaid en `README.md` antes de crear el Pull Request.
- **Protocolo de cierre obligatorio:** al finalizar y aprobar una pieza o bloque:
  1. Guardar las decisiones sanitizadas (sin datos de `<RUTAS-PRIVADAS>` ni secretos) en `docs/memoria/estado-actual.md` (≤80L, o en un temático de 50–150L).
  2. Recomendar ejecutar `/clear` para liberar ventana de contexto y ahorrar cuota.
  3. Entregar el siguiente prompt exacto listo para copiar y pegar.
- Un cambio = un propósito. Mantén diffs pequeños y limpios.
