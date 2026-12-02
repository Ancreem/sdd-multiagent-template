---
name: orquestacion-microsesiones
description: Reglas de orquestación para Antigravity CLI (agy) y PI Agent. Obliga a trabajar en micro-sesiones pequeñas cerrables con /clear, a aplicar «Preguntar primero, cerrar después» usando la herramienta nativa de pregunta interactiva antes de cerrar o entregar un prompt de continuación (ya resuelto y con línea corta de Contexto), a cerrar guardando estado en engram, y define el Modo Autónomo («Sigue tú solo con el proceso») sin saltarse preguntas abiertas. Úsala al iniciar o cerrar cualquier sesión de orquestación, al recibir un prompt de continuación o al delegar a otros agentes.
---

# Orquestación en micro-sesiones

Cada sesión de `agy` o `pi` debe poder terminarse y limpiarse con `/clear` sin perder nada importante. Lo que no está en disco, en Git o en `engram` se pierde al limpiar.

## 1. Micro-sesiones con `/clear`

- Acota cada entrega a **un paso pequeño y cerrable** (una tarea atómica de `tasks.md`, un documento, una verificación).
- No arrastres contexto: lee solo lo que el paso necesita (grafo de `codebase-memory-mcp` antes que archivos largos).
- En cada corte natural recomienda `/clear`; así se evita contexto basura y gasto innecesario de cuota.
- Si el paso crece, divídelo y deja el resto para la siguiente micro-sesión.

## 2. Preguntar primero, cerrar después

- Siempre que necesites cualquier decisión, confirmación, aclaración o elección del usuario (qué requerimiento/bug iniciar, aprobar una spec, elegir enfoque técnico, autorizar un paso sensible, etc.), **debes abrir primero tu herramienta nativa de pregunta interactiva (ventanita de preguntas) y detenerte ahí**.
- **Prohibido** asumir una opción por defecto, adelantar trabajo no aprobado o imprimir el prompt de la siguiente sesión antes de recibir la respuesta del usuario.
- **Prohibido** entregar prompts de continuación con huecos por llenar (como `<PEGA AQUÍ TUS RESPUESTAS>`) o que dependan de leer texto largo de arriba para acordarse del contexto.
- Solo **después** de que el usuario responda en la ventanita, guarda la decisión en `engram` (proyecto `"<PROYECTO-ENGRAM>"`, sanitizado), recomienda `/clear` y entrega **únicamente** el siguiente prompt ya resuelto y autocontenido, encabezándolo con una línea corta de contexto (`Contexto: <pieza o tarea exacta> — <decisión tomada>`).

## 3. Modo Autónomo por ausencia

Se activa cuando la dueña del proyecto escribe **«Sigue tú solo con el proceso»** (o una frase equivalente que indique que no estará pendiente).

- Aplica a ejecutar directamente `pi`, `opencode`, `claude` y `<SCRIPT-CICLO-LOCAL>` en sus worktrees/terminales una vez definida la tarea y sus decisiones, sin detenerse y sin devolver prompts para que ella los reenvíe; **nunca** autoriza a saltarse preguntas abiertas ni a decidir por el usuario.
- Respeta los contratos de cada agente y la regla de worktrees (`ramas-y-worktrees-agentes`).
- Al final entrega **un reporte consolidado**: qué se hizo, salidas reales de pruebas, diff resumido y pendientes.

**Líneas rojas (no negociables, siguen vigentes en modo autónomo):**
- No `git push`, no PR y no merge sin permiso previo para ese cambio.
- No ejecutar el script de despliegue sin permiso.
- No tocar datos privados definidos en la sección de privacidad de `AGENTS.md`.
- No actualizar `docs/REQUERIMIENTOS.md` antes de la validación manual en local.

## 4. Cierre obligatorio y auto-propagable

Al terminar **cada** micro-sesión (y solo después de resolver cualquier pregunta abierta en la ventanita interactiva):

1. **Guarda** estado y decisiones sanitizadas en `engram` (proyecto `"<PROYECTO-ENGRAM>"`): qué se hizo, rutas tocadas y qué queda pendiente. Nunca datos privados de `AGENTS.md`.
2. **Recomienda `/clear`.**
3. **Entrega el prompt exacto de continuación** (listo para copiar y pegar, ya resuelto, sin huecos por llenar), encabezándolo con `Contexto: <pieza o tarea exacta> — <decisión tomada>`, y conservando obligatoriamente estas cuatro reglas:
   - paso pequeño y acotado, cerrable con `/clear`;
   - preguntar primero, cerrar después (ventanita interactiva ante cualquier decisión abierta, y entrega del prompt resuelto con línea corta de `Contexto:` solo tras la respuesta);
   - cierre auto-propagable (`engram` + `/clear` + prompt que repite estas reglas);
   - Modo Autónomo ante «Sigue tú solo con el proceso», con sus líneas rojas y sin saltarse preguntas abiertas.

## 5. Recordatorio Tool-First

Sin herramienta no hay pase de fase (`AGENTS.md` §4.1): antes de razonar a mano, corre la herramienta que existe (`scripts/ciclo-local.py sync|auditar-spec|encargo|diff-contrato|verificar`, `<COMANDO-VERIFICACION>`, `codebase-memory-mcp`, `engram`). El cierre de cada micro-sesión incluye una línea `Herramientas ejecutadas:` con lo realmente corrido; el prompt de continuación también debe recordar esta regla.

## Qué no hacer

- No entregues un prompt de continuación sin estas cuatro cláusulas, ni con huecos por llenar, ni antes de recibir la respuesta del usuario en la ventanita interactiva.
- No uses el Modo Autónomo para saltarte preguntas abiertas, decisiones del usuario, ni permisos de Git, despliegue o requerimientos.
- No dejes decisiones solo en la conversación.

> Adaptación: al instalar la plantilla en `<NOMBRE-PROYECTO>`, reemplaza `<PROYECTO-ENGRAM>` y `<SCRIPT-CICLO-LOCAL>` por los valores reales del proyecto.
