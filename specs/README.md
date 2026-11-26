# Especificaciones SDD (`specs/`)

Esta carpeta almacena las especificaciones activas del flujo **Spec-Driven Development (SDD)** de **<NOMBRE-PROYECTO>**.

> La fuente oficial de comportamiento confirmado es [docs/REQUERIMIENTOS.md](../docs/REQUERIMIENTOS.md), que solo se actualiza cuando la dueña del proyecto confirma el cambio en local.

## Estructura por pieza (`specs/<id>-<slug>/`)

| Archivo | Autor | Propósito |
|---|---|---|
| `proposal.md` | OpenCode | Problema, estado real verificado, contradicciones, alcance y dudas. |
| `requirements.md` | OpenCode | Reglas de negocio y escenarios `Given / When / Then` para TDD Rojo. |
| `design.md` | OpenCode | Contrato cerrado de archivos/líneas, APIs/datos y estrategia de pruebas. |
| `tasks.md` | OpenCode | Tareas atómicas: `T0` (Antigravity TDD Rojo) → `T1..Tn` (Claude Code TDD Verde) → QA y Git (Antigravity). |

Una vez confirmado y registrado en `docs/REQUERIMIENTOS.md`, la carpeta puede archivarse en `specs/archivo/`.
