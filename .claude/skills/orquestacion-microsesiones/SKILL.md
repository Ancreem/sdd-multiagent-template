---
name: orquestacion-microsesiones
description: Reglas de orquestación para Antigravity CLI (agy) y PI Agent. Obliga a trabajar en micro-sesiones pequeñas cerrables con /clear; a aplicar «Preguntar primero, cerrar después» abriendo la ventanita nativa de preguntas (2 a 4 opciones, recomendada primero) antes de cerrar o de entregar un prompt de continuación ya resuelto y encabezado por `Contexto: <pieza> — <decisión>`; a mantener una sola ventana activa de agy con prompts cortos que referencian esta skill; a declarar la pre-autorización de sandbox al inicio de cada encargo; y a cerrar guardando estado en docs/memoria/estado-actual.md (Lazy Loading, 0 tokens con git grep, sin codebase-memory-mcp en MD). Define el Modo Autónomo acotado («Sigue tú solo con el proceso»), que ejecuta directamente pi, opencode, claude y <SCRIPT-CICLO-LOCAL> sin saltarse preguntas abiertas ni líneas rojas. Úsala al iniciar o cerrar cualquier sesión de orquestación, al recibir un prompt de continuación o al delegar a otros agentes.
---

# Orquestación en micro-sesiones

Cada sesión de `agy` o `pi` debe poder terminarse y limpiarse con `/clear` sin perder nada importante. Lo que no está en disco (`docs/memoria/`) o en Git se pierde al limpiar.

## 1. Micro-sesiones con `/clear`

- Acota cada entrega a **un paso pequeño y cerrable** (una tarea atómica de `tasks.md`, un documento, una verificación).
- No arrastres contexto: lee solo lo que el paso necesita (grafo de `codebase-memory-mcp` antes que archivos de código largos `>300` líneas).
- **Memoria con Lazy Loading (`docs/memoria/`):** al iniciar sesión lee **solo** `docs/memoria/estado-actual.md` (≤80 líneas); carga un temático (50–150 líneas) únicamente si la tarea lo pide.
- **Ahorro en `agy` para Markdown (`docs/*.md`):** usa `git grep` (0 tokens) primero; **prohibido** leer `docs/*.md` de más de 150 líneas completos (lee solo el rango localizado) y **prohibido** usar `codebase-memory-mcp` en archivos Markdown.
- En cada corte natural recomienda `/clear`; así se evita contexto basura y gasto innecesario de cuota.
- Si el paso crece, divídelo y deja el resto para la siguiente micro-sesión.

## 2. Preguntar primero, cerrar después

- Siempre que necesites cualquier decisión, confirmación, aclaración o elección del usuario (qué requerimiento o bug iniciar, aprobar una spec, elegir un enfoque técnico, autorizar un paso sensible, etc.), **abre primero tu herramienta nativa de pregunta interactiva (la ventanita de preguntas) con 2 a 4 opciones concretas, la recomendada primero, y detente ahí**.
- **Prohibido** asumir una opción por defecto, adelantar trabajo no aprobado o imprimir el prompt de la siguiente sesión antes de recibir la respuesta del usuario.
- **Prohibido** entregar prompts de continuación con huecos por llenar (como `<PEGA AQUÍ TUS RESPUESTAS>`) o que dependan de leer texto largo de arriba para recordar el contexto.
- Solo **después** de que el usuario responda en la ventanita: guarda la decisión en `docs/memoria/estado-actual.md` (y el temático si aplica, sanitizado), recomienda `/clear` y entrega **únicamente** el siguiente prompt ya resuelto y autocontenido, encabezándolo con una línea corta de contexto (`Contexto: <pieza o tarea exacta> — <decisión tomada>`).

## 3. Una sola ventana activa de `agy`, Herdr-first y prompts cortos

- El paralelismo ocurre en los **worktrees delegados** (`opencode-spec`, `qa-pruebas`, `claude-impl`, `claude-bugs`) y en sus procesos, **no** en varios chats de `agy`.
- **Herdr-first (`HERDR_ENV=1`):** delegar tareas pequeñas a `pi`, `opencode` y `claude` en paneles hermanos con `herdr agent start` / `herdr agent prompt --wait`, manteniendo 1 sola ventana activa de `agy` con `/clear`.
- Mantén **una sola ventana activa de `agy`** por pieza. Las demás tareas esperan su turno o corren como agente o subproceso delegado; no abras una ventana nueva para «avanzar en paralelo».
- Los prompts de continuación **referencian esta skill** en una línea (por ejemplo, `Reglas: aplica .claude/skills/orquestacion-microsesiones/SKILL.md`) en vez de repetir bloques extensos de reglas. Solo añaden el `Contexto:` y el paso concreto.

### Vía rápida para cambios solo de flujo/docs

- Cuando un cambio sea **solo de documentación o flujo** (cero código de producción, cero scripts de proyecto, cero pruebas), validar únicamente con el chequeo previo sin pruebas (`<COMANDO-VERIFICACION> --sin-pruebas`, sin suite completa) y permitir push directo a `main` si cuenta con autorización explícita de la dueña del proyecto.

### Fallback directo de cuota (`#291`, sin bucles en OpenCode)

- Cadena obligatoria: **0 tokens** (`git grep` / `<SCRIPT-CICLO-LOCAL>`) → **`opencode` modelo principal** (en Herdr usar `--timeout 300000` y revisar `herdr agent read <nombre> --source visible`, o `opencode run --format json`, para distinguir trabajo en curso de un error real de cuota/`429`/*rate-limit*) → si falla por cuota o *rate-limit*, **NO** reintentar otros modelos gratuitos de OpenCode y saltar directo a la CLI oficial **`claude --model haiku`** (sin subagentes y sin inyectar Claude Pro en `opencode.json`).
- Alcance exclusivo de `claude --model haiku` como fallback: `specs/`, auditorías de documentación, borradores de pruebas y texto/CSS (`<15` líneas). **TDD Verde crítico sigue en Sonnet/Opus.**

## 4. Pre-autorización de sandbox

- Al inicio de cada prompt o encargo, **declara la lista mínima de permisos locales estrictamente necesarios** para ese paso, por ejemplo: `python` (pruebas y herramientas), `git` de solo lectura, `pi`, `opencode`, `claude`, lectura de `<CARPETA-DEL-PROYECTO>` y escritura **solo** en los archivos del alcance declarado.
- No pidas permisos generales ni autorices escritura fuera del alcance. Si un paso necesita un permiso nuevo, se pregunta antes (regla 2).
- Si el permiso ya está declarado y es de solo lectura, no vuelvas a pedirlo: así se evitan pausas innecesarias a mitad del paso.

## 5. Modo Autónomo acotado

Se activa cuando la dueña del proyecto escribe **«Sigue tú solo con el proceso»** (o una frase equivalente que indique que no estará pendiente).

- Ejecuta directamente `pi`, `opencode`, `claude` y `<SCRIPT-CICLO-LOCAL>` en sus worktrees o terminales **una vez definidas las decisiones**, sin detenerte y sin devolver prompts para que ella los reenvíe.
- Respeta los contratos de cada agente y la regla de worktrees (`ramas-y-worktrees-agentes`).
- Al final entrega **un reporte consolidado**: qué se hizo, salidas reales de pruebas, diff resumido y pendientes.

**Líneas rojas (siguen vigentes en modo autónomo):**
- No `git push`, no PR y no merge sin permiso previo para ese cambio.
- No ejecutar el script de despliegue sin permiso.
- No tocar datos privados definidos en la sección de privacidad de `AGENTS.md`.
- No actualizar `docs/REQUERIMIENTOS.md` antes de la validación manual en local.
- No saltarse preguntas abiertas ni decidir por el usuario.

## 6. Cierre obligatorio y auto-propagable

Al terminar **cada** micro-sesión (y solo después de resolver cualquier pregunta abierta en la ventanita interactiva):

1. **Guarda** estado y decisiones sanitizadas en `docs/memoria/estado-actual.md` (≤80L; mueve detalle a un temático de 50–150L si hace falta): qué se hizo, rutas tocadas y qué queda pendiente. Nunca datos privados de `AGENTS.md`.
2. **Recomienda `/clear`.**
3. **Entrega el prompt exacto de continuación (≤12 líneas)** (listo para copiar y pegar, ya resuelto, sin huecos por llenar), referenciando esta skill y `docs/memoria/estado-actual.md` para que Windows no lo corte al pegar, encabezado por `Contexto: <pieza o tarea exacta> — <decisión tomada>`:
   - una línea `Reglas: aplica .claude/skills/orquestacion-microsesiones/SKILL.md (micro-sesiones, preguntar primero, cierre en docs/memoria/estado-actual.md, una sola ventana de agy, sandbox pre-autorizado y modo autónomo acotado)`;
   - el paso concreto y sus archivos permitidos;
   - la pre-autorización de sandbox de ese paso;
   - la instrucción de cerrar igual (`docs/memoria/estado-actual.md` + `/clear` + prompt corto ≤12 líneas).

## 7. Recordatorio Tool-First

Sin herramienta no hay pase de fase (`AGENTS.md` §4.1): antes de razonar a mano, corre la herramienta que existe (`scripts/ciclo-local.py sync|auditar-spec|encargo|diff-contrato|verificar|inbox|cierre`, `<COMANDO-VERIFICACION>`, `codebase-memory-mcp`, `git grep`). El cierre de cada micro-sesión incluye una línea `Herramientas ejecutadas:` con lo realmente corrido; el prompt de continuación también debe recordar esta regla.

## Qué no hacer

- No entregues un prompt de continuación sin la referencia a esta skill, con huecos por llenar, ni antes de recibir la respuesta del usuario en la ventanita interactiva.
- No repitas en cada prompt bloques largos de reglas: referéncialas.
- No abras varias ventanas de `agy` para paralelizar; el paralelismo va en los worktrees delegados.
- No uses el Modo Autónomo para saltarte preguntas abiertas, decisiones del usuario ni permisos de Git, despliegue o requerimientos.
- No dejes decisiones solo en la conversación.

> Adaptación: al instalar la plantilla en `<NOMBRE-PROYECTO>`, reemplaza `<SCRIPT-CICLO-LOCAL>` y `<COMANDO-VERIFICACION>` por los valores reales del proyecto.
