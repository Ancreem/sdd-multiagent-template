# Instrucciones de GitHub Copilot — <NOMBRE-PROYECTO>

Este repositorio usa **Spec-Driven Development (SDD)** con **TDD independiente** y un arnés multi-agente (Opción 3). Las reglas completas están en [AGENTS.md](../AGENTS.md); este archivo solo fija **qué puede y qué no puede hacer GitHub Copilot Student**. Si una regla de aquí contradice un requerimiento confirmado en `docs/REQUERIMIENTOS.md`, manda el requerimiento.

## Rol de Copilot Student en el arnés

Copilot es una **ayuda pasiva y opcional**, de costo 0 créditos, que nunca reemplaza una fase del flujo. Su alcance confirmado es:

- **IDE/NES (0 créditos):** autocompletado, *Next Edit Suggestions*, sintaxis y navegación dentro del editor. Es el único uso permanente permitido.
- **Pre-chequeo local opcional (0 créditos):** `/review` y `/diff` sobre cambios locales **ya preparados por el humano**. Su salida es un insumo de lectura, no un QA aprobado.
- **2ª opinión en PR bajo demanda, en modo *Lite*:** solo cuando la dueña del proyecto lo pide explícitamente sobre un PR concreto. La revisión es informativa y no aprueba, bloquea ni mergea nada.

## Autoridad retenida por Antigravity CLI (`agy`)

Aunque Copilot opine, **Antigravity CLI conserva**:

- Auditoría crítica de `specs/` y de los borradores de pruebas.
- **TDD Rojo crítico** en `<CARPETA-PRUEBAS>/`.
- **QA** y verificación independiente del diff.
- **Gate de Git/PR**: commits, push, PR, merge y despliegue.
- Actualización de `docs/REQUERIMIENTOS.md`.

El **TDD Verde crítico** sigue siendo exclusivo de Claude Code Pro (`ub-mode`, sin subagentes). Copilot no escribe código de producción, ni pruebas críticas, ni `specs/`, ni `docs/`, ni la configuración del arnés.

## Prohibiciones explícitas

| Prohibido | Motivo |
|---|---|
| `/fleet` (orquestación multi-agente) | Duplica y desordena el reparto de agentes; el orquestador es `pi` y el gatekeeper `agy`. |
| **Cloud Agent** / ejecución remota sobre el repo | Sale del control local, ejecuta y comenta sin supervisión humana. |
| Review **automático** en modo *Balanced* (o cualquier modo que comente PRs sin pedido) | Ruido y falsos positivos sobre el gate de QA. Solo `Lite` **bajo demanda**. |
| Editar código de producción, `<CARPETA-PRUEBAS>/`, `specs/` o `docs/` | Cada fase tiene dueño; Copilot solo sugiere en el editor. |
| Aceptar sugerencias que incluyan rutas privadas, credenciales o datos reales | Cortafuegos de privacidad. |

## Uso correcto en el día a día

1. Copilot completa y navega en el editor (IDE/NES). Nada más automático.
2. Antes de commitear, el humano revisa el diff y, si quiere, corre `/diff` o `/review` **en local** como pre-chequeo.
3. El cambio igual pasa por `<COMANDO-VERIFICACION>` y `python scripts/ciclo-local.py verificar [--impactadas] [--con-verificacion]`.
4. En el PR, si la dueña lo pide, se solicita la 2ª opinión en modo *Lite* y se responde a sus comentarios como sugerencias, no como veredictos.
5. `agy` audita, valida QA y ejecuta el gate de Git/PR; solo tras confirmación humana se actualiza `docs/REQUERIMIENTOS.md`.

## Checklist de opt-out de entrenamiento y privacidad

Repetir antes de habilitar Copilot en un equipo nuevo y cuando cambie la cuenta, la organización o la política del editor. Se marca con evidencia interna, nunca con datos privados.

- [ ] Sesión iniciada con la cuenta **Student verificada** del proyecto (sin cuentas personales cruzadas).
- [ ] Desactivado *"Allow GitHub to use my code snippets for product improvements"* en la configuración de la cuenta.
- [ ] Desactivada la telemetría/retención de prompts equivalente en el editor instalado.
- [ ] Política de organización: uso de datos para entrenamiento **deshabilitado** y retención de prompts al mínimo.
- [ ] Solo se trabaja en repositorios **privados** del proyecto; Copilot no se activa en repos públicos ajenos.
- [ ] `.gitignore`, `.cbmignore` y exclusiones del editor cubren `<RUTAS-PRIVADAS>`, `.env*`, `*.pem`, `*.key`, `*.db`, `*.sqlite`, `*.sqlite3` y respaldos.
- [ ] `/fleet`, **Cloud Agent** y review automático *Balanced* **apagados**; solo `Lite` bajo demanda.
- [ ] Ningún output de Copilot se commitea sin `<COMANDO-VERIFICACION>` y `python scripts/ciclo-local.py verificar`.
- [ ] Antes de `/review` o `/diff` local, el diff no contiene credenciales, tokens, IPs internas ni rutas personales.
- [ ] La habilitación (fecha, cuenta, modos permitidos) queda registrada de forma sanitaria en `docs/memoria/estado-actual.md`.

## Estilo de las sugerencias aceptadas

- Cambios mínimos, un propósito por diff, coherentes con la estructura y nombres del código vecino.
- Nada de refactors masivos, dependencias nuevas ni reescrituras de archivos completos.
- Español para documentación y comentarios de negocio; identificadores y código en el idioma que ya use el repositorio.
- Sin datos reales, rutas personales ni secretos en ejemplos, comentarios o pruebas.
