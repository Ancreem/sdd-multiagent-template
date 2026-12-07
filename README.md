# Plantilla de Flujo SDD Multiagente (Opción 3)

Plantilla reutilizable para trabajar con **Spec-Driven Development (SDD)**, **Delegation Harness** (Ruta rápida vs. Ruta completa), **TDD independiente** y **entornos aislados (`git worktree`)** coordinando:

- **Scripts locales (`scripts/ciclo-local.py`, 0 tokens)**: sincronización de worktrees en solo lectura (`sync`), verificación compacta (`verificar`, con `--impactadas`), contratos de spec (`auditar-spec`, `encargo`, `diff-contrato`), bandeja (`inbox`) y cierre (`cierre`).
- **PI Agent (`pi`) + Gentle AI (`agents/pi-dispatcher.md`)**: Orquestador de rutina (Fase 0, `docs/memoria/`, `codebase-memory-mcp`, `.atl/skill-registry.md`, despacho a OpenCode y resumen compacto hacia `agy`) con rotación de modelos gratuitos (1 principal + ≥2 respaldos).
- **OpenCode (`opencode-spec`, modelos gratuitos con rotación)**: Fase 1–2 (`specs/`), borradores de pruebas no críticas (auditados por `agy`) y **Ruta rápida** (<15 líneas de texto/CSS fuera de lógica crítica, backend y seguridad).
- **Antigravity CLI (`agy`, `qa-pruebas`)**: **Arquitecto Auditor y Gatekeeper** — audita specs y borradores de OpenCode, escribe/endurece TDD Rojo crítico, delega TDD Verde complejo a Claude, valida QA, ejecuta Git/PR y actualiza `docs/REQUERIMIENTOS.md`.
- **Claude Code Pro (`claude`, `claude-impl` y `claude-bugs`, `ub-mode`, SIN subagentes)**: Implementador quirúrgico exclusivo (TDD Verde + Refactor) para lógica de negocio, backend, seguridad y frontend complejo.
- **GitHub Copilot Student** *(opcional, 0 créditos)*: IDE/NES (autocompletado y *Next Edit Suggestions*), pre-chequeo local opcional con `/review` y `/diff` y 2ª opinión en PR **bajo demanda en modo *Lite***. Sin `/fleet`, sin Cloud Agent y sin review automático *Balanced*; la autoridad de auditoría, TDD Rojo crítico, QA y gate Git/PR sigue en `agy`.

## Flujo de Trabajo y Comunicación Multi-Agente (SDD + TDD — Opción 3)

```mermaid
flowchart TD
    %% Estilos
    classDef human fill:#1e293b,stroke:#38bdf8,stroke-width:2px,color:#fff
    classDef zeroToken fill:#1f2937,stroke:#94a3b8,stroke-width:2px,color:#fff
    classDef orchestrator fill:#0f172a,stroke:#a855f7,stroke-width:2px,color:#fff
    classDef freeAgent fill:#064e3b,stroke:#34d399,stroke-width:2px,color:#fff
    classDef paidAgent fill:#451a03,stroke:#fbbf24,stroke-width:2px,color:#fff
    classDef memory fill:#1e1b4b,stroke:#818cf8,stroke-width:2px,stroke-dasharray: 5 5,color:#fff

    User(["👤 Humano / Arquitecto"]):::human

    subgraph Rutina ["Rutina de Bajo Costo (0 tokens + PI Agent)"]
        Ciclo["⚙️ Scripts locales 0 tokens<br/>(scripts/ciclo-local.py:<br/>sync, verificar, auditar-spec, encargo, diff-contrato, inbox, cierre) · Tool-First"]:::zeroToken
        Pi["🧭 Orquestador de Rutina<br/>(PI Agent + gentle-pi<br/>rotación gratuita)"]:::freeAgent
    end

    subgraph Gatekeeper ["Arquitecto Auditor y Gatekeeper (Antigravity CLI)"]
        Red["🛡️ Auditoría, Triaje y TDD Rojo Crítico<br/>(Antigravity CLI: &lt;CARPETA-PRUEBAS&gt;/)<br/>worktree: qa-pruebas"]:::orchestrator
        Git["🚀 QA, Git/PR y Registro<br/>(Antigravity CLI = gate único<br/>+ Copilot Student 2ª opinión Lite bajo demanda)"]:::orchestrator
    end

    subgraph Ejecucion ["Agentes Aislados por Fase (git worktree)"]
        Spec["📝 OpenCode (Modelo Principal)<br/>Fallback directo: claude --model haiku (#291, sin bucles)<br/>Ruta rápida &lt;15L texto/CSS · Fase 1-2 specs/<br/>Borradores pruebas no críticas<br/>worktree: opencode-spec"]:::freeAgent
        Impl["⚡ Implementador Quirúrgico (ub-mode, SIN subagentes)<br/>(Claude Code Pro - Lógica/Backend/Frontend/Seguridad)<br/>worktree: claude-impl"]:::paidAgent
        Bugs["🐛 Corrector de Bugs Reales (ub-mode, SIN subagentes)<br/>(Claude Code Pro - TDD Verde)<br/>worktree: claude-bugs"]:::paidAgent
    end

    subgraph Pasiva ["Asistencia Pasiva en IDE (0 créditos)"]
        Cop["🤖 GitHub Copilot Student<br/>IDE/NES · /review y /diff local opcional<br/>PR Lite bajo demanda<br/>sin /fleet, Cloud Agent ni Balanced auto"]:::freeAgent
    end

    subgraph Memoria ["Capa de Memoria y Contexto Compartido"]
        SpecsDir[("📂 specs/<br/>(micro-spec o 4 fases SDD)")]:::memory
        BugsDoc[("🐞 docs/BUGS.md<br/>(Bug real / Prevención / Cambio)")]:::memory
        ReqDoc[("📘 docs/REQUERIMIENTOS.md<br/>(Fuente oficial confirmada)")]:::memory
        MemoriaIdx[("🧠 docs/memoria/<br/>(Índice ≤80L + Temáticos Lazy)")]:::memory
        CodeGraph[("🕸️ codebase-memory-mcp<br/>(Grafo de Símbolos)")]:::memory
        Skills[("📋 .atl/skill-registry.md + ub-mode<br/>(Skills Digeridas)")]:::memory
    end

    %% Flujo Principal Opción 3
    User -->|"1. Solicita feature / cambio / bug"| Pi
    Ciclo <-->|"Estado worktrees y tests"| Pi
    Pi <-->|"Lazy Loading / git grep 0T"| MemoriaIdx
    Pi <-->|"Digests mínimos"| Skills
    Pi <-->|"Símbolos sin leer todo"| CodeGraph
    Pi -->|"2a. Ruta completa o rápida"| Spec
    Pi -->|"2b. Triaje / paquete compacto"| Red
    Spec <-->|"Navega símbolos"| CodeGraph
    Spec -->|"3. Specs o micro-spec"| SpecsDir
    SpecsDir -->|"4. Auditoría anti-alucinación"| Red
    Red <-->|"Contrasta reglas"| ReqDoc
    Red -->|"Triaje de reporte"| BugsDoc
    Red -->|"5. Checkpoint Humano"| User

    User -->|"Aprueba Ruta completa"| Red
    BugsDoc -->|"Bug real aprobado"| Red
    Red -->|"6a. TDD Rojo (Feature compleja)"| Impl
    Red -->|"6b. TDD Rojo (Bug real)"| Bugs
    Red -->|"6c. Ruta rápida auditada / Vía rápida docs<br/>(git grep 0T, sin docs/*.md >150L ni grafo en MD)"| Git
    Impl <-->|"Firmas puntuales"| CodeGraph
    Bugs <-->|"Firmas puntuales"| CodeGraph
    Impl -->|"7. Código mínimo en Verde"| Git
    Bugs -->|"7. Fix mínimo en Verde"| Git
    Cop -.->|"Sugerencias IDE/NES que el humano acepta"| Impl
    Cop -.->|"Sugerencias IDE/NES que el humano acepta"| Bugs
    Cop -.->|"2ª opinión informativa (no es gate)"| Git
    Git <-->|"verificar compacto / --sin-pruebas (docs)"| Ciclo
    Git -->|"8. QA, actualiza diagrama y abre PR"| User
    Git -.->|"Cierre sanitizado + /clear"| MemoriaIdx
    User -->|"9. Confirma en local → actualiza registro"| ReqDoc
```

## MCPs y Skills incluidos

Consulta el detalle completo en [docs/HERRAMIENTAS_IA.md](docs/HERRAMIENTAS_IA.md):

- **MCPs configurados:**
  - **`codebase-memory-mcp`**: grafo semántico del código (consultar antes de leer archivos >300 líneas; exclusiones en `.cbmignore`).
  - **`docs/memoria/`**: memoria persistente en disco con *Lazy Loading* (`estado-actual.md` ≤80L + temáticos 50–150L), consultada con `git grep` (0 tokens) y sin `codebase-memory-mcp` sobre Markdown.
  - **`context7`** *(opcional)*: documentación actualizada de librerías al diseñar.
- **Skills recomendadas:** `sdd-multiagente-setup` (global), `registro-requerimientos`, `retomar-requerimiento`, `guia-de-la-app`, `ub-mode` y guía de estilo UI del proyecto.

## Cómo usar esta plantilla en un proyecto nuevo o existente

1. Haz clic en **"Use this template"** en GitHub (o copia los archivos a la raíz de un repositorio existente sin sobrescribir tu código).
2. Reemplaza los marcadores genéricos:
   - `<NOMBRE-PROYECTO>`: nombre legible del proyecto.
   - `<COMANDO-PRUEBAS>`: comando completo de pruebas (usado por `scripts/ciclo-local.py verificar` y `.pi/sdd.json`).
   - `<COMANDO-PRUEBA-PUNTUAL>`: comando de ejecución rápida de una sola suite.
   - `<COMANDO-VERIFICACION>`: script de revisión de privacidad/secretos/lint antes de commit (usado con `--con-verificacion` en `scripts/ciclo-local.py`).
   - `<CARPETA-PRUEBAS>`: ruta de pruebas (ej. `tests` o `pruebas`), incluido el nodo `Red` del diagrama Mermaid.
   - `<RUTAS-PRIVADAS>`: rutas locales sensibles excluidas de Git, MCPs y modelos gratuitos.
   - `<CARPETA-DEL-PROYECTO>`: marcador para rutas absolutas en documentación.
   - `<SCRIPT-CICLO-LOCAL>`: comando de invocación del script de ciclo local (por defecto `python scripts/ciclo-local.py`).

   Archivos donde reemplazar marcadores:
   - `AGENTS.md`, `CLAUDE.md`, `agents/pi-dispatcher.md`, `agents/explorer-spec.md`, `agents/qa-git-leader.md`, `.github/copilot-instructions.md`, `.claude/skills/orquestacion-microsesiones/SKILL.md`
   - `openspec/config.yaml`, `.mcp.json`, `.pi/mcp.json`, `.pi/settings.json`, `.pi/sdd.json`, `opencode.json`, `.cbmignore`, `scripts/ciclo-local.py`, `specs/README.md`, `README.md`
   - `docs/REQUERIMIENTOS.md`, `docs/BUGS.md`, `docs/HERRAMIENTAS_IA.md`, `docs/CONECTAR-NOTEBOOKLM.md`, `docs/memoria/estado-actual.md`
3. Haz commit inicial de la configuración en tu rama base (`main` o `develop`).
4. Crea los 4 entornos aislados por agente ejecutando:

   ```powershell
   .\scripts\crear-worktrees.ps1
   ```

   *(También puedes pedirle a Antigravity que aplique la skill global `sdd-multiagente-setup` para adaptarlo automáticamente.)*

## Evolución continua del flujo

Este repositorio es vivo: cada vez que en un proyecto real se refine una regla, contrato, MCP, skill o script del flujo SDD, la mejora (sanitizada, sin datos ni nombres del proyecto) se sube aquí para que futuros proyectos la hereden.

## Estructura incluida

- `AGENTS.md` — Reglas globales, reparto Opción 3, Delegation Harness, privacidad, TDD independiente y protocolo de cierre.
- `CLAUDE.md` — Contrato estricto del implementador quirúrgico (`ub-mode`, sin subagentes).
- `agents/pi-dispatcher.md` — Contrato de PI Agent (orquestador de rutina, Fase 0, `docs/memoria/`, despacho a OpenCode y `scripts/ciclo-local.py`).
- `agents/qa-git-leader.md` — Contrato de Antigravity (Arquitecto Auditor, Gatekeeper, TDD Rojo crítico, QA, Git/PR y registro de requerimientos).
- `agents/explorer-spec.md` — Contrato de OpenCode (exploración, `specs/`, borradores no críticos y Ruta rápida <15 líneas texto/CSS).
- `.github/copilot-instructions.md` — Reglas de GitHub Copilot Student (IDE/NES, `/review` y `/diff` local opcional, PR *Lite* bajo demanda; sin `/fleet`, Cloud Agent ni *Balanced* automático) y checklist de opt-out/privacidad.
- `scripts/ciclo-local.py` — Script determinista de 0 tokens (`sync`, `verificar`, `auditar-spec`, `encargo`, `diff-contrato`, `inbox`, `cierre`).
- `scripts/crear-worktrees.ps1` — Script para crear los 4 `git worktree` aislados (`opencode-spec`, `qa-pruebas`, `claude-impl`, `claude-bugs`).
- `specs/README.md` — Convención de `proposal.md`, `requirements.md`, `design.md` y `tasks.md`.
- `docs/REQUERIMIENTOS.md` — Plantilla de registro oficial de requerimientos confirmados.
- `docs/BUGS.md` — Triaje y cola separada de bugs (`Bug real` vs `Intencional (prevención)` vs `Cambio nuevo`) para el agente dedicado `claude-bugs`.
- `docs/HERRAMIENTAS_IA.md` — Catálogo de MCPs (`codebase-memory-mcp`, etc.), memoria en disco (`docs/memoria/`), runtime y skills del flujo.
- `docs/CONECTAR-NOTEBOOKLM.md` — Guía sanitizada para publicar una copia de texto filtrado del repositorio privado en un Google Doc (Apps Script + PAT fine-grained de solo lectura) y consultarla desde NotebookLM.
- `openspec/config.yaml`, `.pi/`, `.mcp.json`, `opencode.json`, `.cbmignore` — Configuración MCP, OpenSpec, rotación de modelos gratuitos y cortafuegos de privacidad.
