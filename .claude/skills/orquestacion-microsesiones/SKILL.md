---
name: orquestacion-microsesiones
description: Reglas de orquestación para Antigravity CLI (agy) y PI Agent. Obliga a trabajar en micro-sesiones pequeñas cerrables con /clear, a cerrar cada una guardando estado en engram y entregando un prompt de continuación que conserve estas mismas reglas, y define el Modo Autónomo cuando la dueña del proyecto avisa que no estará pendiente («Sigue tú solo con el proceso»). Úsala al iniciar o cerrar cualquier sesión de orquestación, al recibir un prompt de continuación o al delegar a otros agentes.
---

# Orquestación en micro-sesiones

Cada sesión de `agy` o `pi` debe poder terminarse y limpiarse con `/clear` sin perder nada importante. Lo que no está en disco, en Git o en `engram` se pierde al limpiar.

## 1. Micro-sesiones con `/clear`

- Acota cada entrega a **un paso pequeño y cerrable** (una tarea atómica de `tasks.md`, un documento, una verificación).
- No arrastres contexto: lee solo lo que el paso necesita (grafo de `codebase-memory-mcp` antes que archivos largos).
- En cada corte natural recomienda `/clear`; así se evita contexto basura y gasto innecesario de cuota.
- Si el paso crece, divídelo y deja el resto para la siguiente micro-sesión.

## 2. Modo Autónomo por ausencia

Se activa cuando la dueña del proyecto escribe **«Sigue tú solo con el proceso»** (o una frase equivalente que indique que no estará pendiente).

- `agy` orquesta y **ejecuta directamente** a los demás agentes (`pi`, `opencode`, `claude` y `<SCRIPT-CICLO-LOCAL>`) en sus worktrees/terminales, sin detenerse y sin devolver prompts para que ella los reenvíe.
- Respeta los contratos de cada agente y la regla de worktrees (`ramas-y-worktrees-agentes`).
- Al final entrega **un reporte consolidado**: qué se hizo, salidas reales de pruebas, diff resumido y pendientes.

**Líneas rojas (no negociables, siguen vigentes en modo autónomo):**
- No `git push`, no PR y no merge sin permiso previo para ese cambio.
- No ejecutar el script de despliegue sin permiso.
- No tocar datos privados definidos en la sección de privacidad de `AGENTS.md`.
- No actualizar `docs/REQUERIMIENTOS.md` antes de la validación manual en local.

## 3. Cierre obligatorio y auto-propagable

Al terminar **cada** micro-sesión:

1. **Guarda** estado y decisiones sanitizadas en `engram` (proyecto `"<PROYECTO-ENGRAM>"`): qué se hizo, rutas tocadas y qué queda pendiente. Nunca datos privados de `AGENTS.md`.
2. **Recomienda `/clear`.**
3. **Entrega el prompt exacto de continuación** (listo para copiar y pegar) que conserve obligatoriamente estas tres reglas:
   - paso pequeño y acotado, cerrable con `/clear`;
   - cierre auto-propagable (`engram` + `/clear` + prompt que repite estas reglas);
   - Modo Autónomo ante «Sigue tú solo con el proceso», con sus líneas rojas.

## Qué no hacer

- No entregues un prompt de continuación sin estas tres cláusulas: la regla se perdería en la siguiente sesión.
- No uses el Modo Autónomo para saltarte permisos de Git, despliegue o requerimientos.
- No dejes decisiones solo en la conversación.

> Adaptación: al instalar la plantilla en `<NOMBRE-PROYECTO>`, reemplaza `<PROYECTO-ENGRAM>` y `<SCRIPT-CICLO-LOCAL>` por los valores reales del proyecto.
