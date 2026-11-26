# Registro y Triaje de Bugs — <NOMBRE-PROYECTO> (`docs/BUGS.md`)

Este documento separa el **triaje y corrección de bugs** del desarrollo principal de funcionalidades (`specs/`) y del registro oficial de comportamiento confirmado ([REQUERIMIENTOS.md](REQUERIMIENTOS.md)), para que un agente dedicado de Claude (`claude-bugs`) resuelva fallos reales sin interrumpir ni pisar el desarrollo principal.

---

## 1. Regla de oro: analizar ANTES de tocar código

Ningún reporte pasa directo a implementación. Cuando un usuario o miembro del equipo reporta un supuesto bug, **Antigravity** (o **OpenCode** en solo lectura) lo contrasta primero contra [REQUERIMIENTOS.md](REQUERIMIENTOS.md) y el código real, y lo clasifica en **una de estas 3 categorías**:

| Clasificación | Significado | Qué se hace |
|---|---|---|
| **`Bug real`** | Contradice un requerimiento confirmado o rompe un comportamiento esperado (error, cálculo incorrecto, bloqueo no deseado, fallo visual). | Pasa a cola de corrección: **Antigravity** escribe prueba previa que reproduce el fallo (TDD Rojo) → **Claude** (en el worktree `claude-bugs`) aplica el arreglo mínimo (TDD Verde). |
| **`Intencional (prevención)`** | El sistema actúa así **a propósito** por una regla de negocio o medida preventiva (validaciones, bloqueos contra duplicados o protección de datos). | **NO se toca el código.** Se documenta el motivo técnico/funcional para explicárselo a quien reportó. Solo si la dueña del proyecto decide cambiar esa regla, se convierte en `Cambio nuevo`. |
| **`Cambio nuevo`** | Pide una funcionalidad nueva o modificar una regla ya confirmada, no un fallo del código actual. | Sale de `BUGS.md` y entra al flujo SDD normal (`specs/`) cuando se priorice. |

---

## 2. Flujo de trabajo para un `Bug real`

1. **Triaje (Antigravity / OpenCode):** verificar en código y en `docs/REQUERIMIENTOS.md`. Asignar `BUG-xxx` y clasificación.
2. **Checkpoint Humano:** si hay duda entre `Intencional (prevención)` y `Cambio nuevo`, la dueña decide antes de tocar código.
3. **TDD Rojo (Antigravity):** escribir prueba en `<CARPETA-PRUEBAS>/` que reproduzca el bug y confirmar que falla por el motivo exacto.
4. **TDD Verde (Claude en worktree `claude-bugs`):** implementar el cambio mínimo leyendo solo la ficha `BUG-xxx`, la prueba fallida y los archivos indicados (sin editar `<CARPETA-PRUEBAS>/` ni hacer Git).
5. **QA y cierre (Antigravity):** revisar diff, correr `<COMANDO-PRUEBAS>` completo, entregar para validación manual y cerrar `BUG-xxx` tras confirmación.

---

## 3. Tablero activo

| ID | Fecha | Reportó | Resumen | Clasificación | Estado |
|---|---|---|---|---|---|
| *(sin casos activos)* | — | — | — | — | — |

**Estados válidos:** `En triaje` · `Aprobado para fix` · `En progreso (claude-bugs)` · `Listo para probar` · `Cerrado` · `Descartado (intencional)` · `Movido a SDD (cambio nuevo)`

---

## 4. Plantilla para registrar un caso nuevo

```markdown
### BUG-001 — <Título corto>
- **Fecha:** AAAA-MM-DD
- **Reportó:** <Rol / área>
- **Módulo o pantalla:** <ruta o componente>
- **Qué reporta:** <descripción exacta de lo observado>
- **Clasificación:** `En triaje` | `Bug real` | `Intencional (prevención)` | `Cambio nuevo`
- **Estado:** `En triaje`
- **Análisis (código vs. `docs/REQUERIMIENTOS.md`):**
  - Requerimiento relacionado: `RF-xxx` / `RN-xxx` / `RT-xxx` (o ninguno)
  - Comportamiento real verificado en `archivo:líneas`: ...
  - Conclusión del triaje: *(por qué es bug real, prevención intencional o cambio nuevo)*
- **Prueba previa (TDD Rojo):** `<archivo de prueba y comando puntual>` *(solo si es `Bug real`)*
- **Resolución / Notas:** *(commit, explicación para quien reportó o enlace a `specs/` si se movió a SDD)*
```
