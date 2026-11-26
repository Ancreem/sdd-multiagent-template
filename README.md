# Plantilla de Flujo SDD Multiagente

Plantilla reutilizable para trabajar con **Spec-Driven Development (SDD)**, **TDD independiente** y **entornos aislados (`git worktree`)** coordinando:

- **Antigravity CLI (`agy`)**: Orquestador SDD, auditor de specs, autor de pruebas previas (TDD Rojo), QA, líder de Git/PRs y único encargado de actualizar `docs/REQUERIMIENTOS.md`.
- **OpenCode (modelos gratuitos)**: Explorador de solo lectura y redactor de especificaciones en `specs/<id>-<slug>/`.
- **Claude Code Pro (`claude`)**: Implementador quirúrgico exclusivo (TDD Verde + Refactor) con mínimo gasto de cuota (`claude-impl` para features y `claude-bugs` para bugs reales).
- **PI Agent + Gentle AI**: Router de fases SDD, *Skill Digestion* y puente con memoria persistente.

## Flujo de Trabajo y Comunicación Multi-Agente (SDD + TDD)

```mermaid
flowchart TD
    %% Estilos
    classDef human fill:#1e293b,stroke:#38bdf8,stroke-width:2px,color:#fff
    classDef orchestrator fill:#0f172a,stroke:#a855f7,stroke-width:2px,color:#fff
    classDef freeAgent fill:#064e3b,stroke:#34d399,stroke-width:2px,color:#fff
    classDef paidAgent fill:#451a03,stroke:#fbbf24,stroke-width:2px,color:#fff
    classDef memory fill:#1e1b4b,stroke:#818cf8,stroke-width:2px,stroke-dasharray: 5 5,color:#fff

    User(["👤 Humano / Arquitecto"]):::human

    subgraph Orquestacion ["Orquestación y Control (PI Agent + Antigravity CLI)"]
        Lead["🧠 Orquestador Líder y Triaje<br/>(PI Agent / Antigravity CLI)"]:::orchestrator
        Git["🚀 Verificación, Git/PR y Registro<br/>(Antigravity CLI)"]:::orchestrator
    end

    subgraph Ejecucion ["Subagentes Aislados por Fase (git worktree)"]
        Spec["📝 Spec Author & Explorer<br/>(OpenCode - Modelos Gratis)<br/>worktree: opencode-spec"]:::freeAgent
        Red["🔴 TDD Rojo & QA<br/>(Antigravity CLI: tests/)<br/>worktree: qa-pruebas"]:::orchestrator
        Impl["⚡ Implementador Quirúrgico<br/>(Claude Code Pro - TDD Verde)<br/>worktree: claude-impl"]:::paidAgent
        Bugs["🐛 Corrector de Bugs Reales<br/>(Claude Code Pro - TDD Verde)<br/>worktree: claude-bugs"]:::paidAgent
    end

    subgraph Memoria ["Capa de Memoria y Contexto Compartido"]
        SpecsDir[("📂 specs/<br/>(proposal, requirements, design, tasks)")]:::memory
        BugsDoc[("🐞 docs/BUGS.md<br/>(Bug real / Prevención / Cambio)")]:::memory
        ReqDoc[("📘 docs/REQUERIMIENTOS.md<br/>(Fuente oficial confirmada)")]:::memory
        Engram[("🧠 Engram SQLite<br/>(Decisiones y Aprendizajes)")]:::memory
        CodeGraph[("🕸️ codebase-memory-mcp<br/>(Grafo de Símbolos)")]:::memory
        Skills[("📋 .atl/skill-registry.md<br/>(Skills Digeridas)")]:::memory
    end

    %% Flujo Principal SDD + Triaje de Bugs
    User -->|"1. Solicita feature / cambio / bug"| Lead
    Lead <-->|"Consulta estado e índice"| Engram
    Lead <-->|"Selecciona skill digerida"| Skills
    Lead <-->|"Contrasta reglas confirmadas"| ReqDoc
    Lead -->|"2a. Delega exploración (Feature/Cambio)"| Spec
    Lead -->|"2b. Triaje de reporte"| BugsDoc
    Spec <-->|"Navega símbolos sin leer todo"| CodeGraph
    Spec -->|"3. Genera borradores"| SpecsDir
    Spec -.->|"Guarda hallazgos"| Engram

    SpecsDir -->|"4. Checkpoint Humano"| User
    BugsDoc -->|"Bug real aprobado"| Red
    User -->|"Aprueba especificaciones"| Red

    Red -->|"5a. Escribe tests en Rojo (Feature)"| Impl
    Red -->|"5b. Escribe test en Rojo (Bug real)"| Bugs
    Impl <-->|"Consulta firmas puntuales"| CodeGraph
    Bugs <-->|"Consulta firmas puntuales"| CodeGraph
    Impl -->|"6. Código mínimo en Verde"| Git
    Bugs -->|"6. Fix mínimo en Verde"| Git
    Git -->|"7. Corre suite QA, actualiza diagrama y abre PR"| User
    Git -.->|"Persiste resumen y re-indexa"| Engram
    User -->|"8. Confirma en local → actualiza registro"| ReqDoc
```

## MCPs y Skills incluidos

Consulta el detalle completo en [docs/HERRAMIENTAS_IA.md](docs/HERRAMIENTAS_IA.md):

- **MCPs configurados:**
  - **`codebase-memory-mcp`**: grafo semántico del código (consultar antes de leer archivos >300 líneas; exclusiones en `.cbmignore`).
  - **`engram`**: memoria persistente local compartida entre agentes (siempre sanitizada, sin secretos ni datos privados).
  - **`context7`** *(opcional)*: documentación actualizada de librerías al diseñar.
- **Skills recomendadas:** `sdd-multiagente-setup` (global), `registro-requerimientos`, `retomar-requerimiento`, `guia-de-la-app`, `ub-mode` y guía de estilo UI del proyecto.

## Cómo usar esta plantilla en un proyecto nuevo o existente

1. Haz clic en **"Use this template"** en GitHub (o copia los archivos a la raíz de un repositorio existente sin sobrescribir tu código).
2. Reemplaza los marcadores `<NOMBRE-PROYECTO>`, `<SLUG-PROYECTO>`, `<COMANDO-PRUEBAS>`, `<COMANDO-PRUEBA-PUNTUAL>`, `<CARPETA-PRUEBAS>` y `<RUTAS-PRIVADAS>` en:
    - `AGENTS.md`, `CLAUDE.md`, `agents/explorer-spec.md`, `agents/qa-git-leader.md`
    - `openspec/config.yaml`, `.mcp.json`, `.pi/mcp.json`, `.pi/settings.json`, `opencode.json`, `.cbmignore`
    - `README.md`: el marcador `<CARPETA-PRUEBAS>` también aplica al nodo `Red` del diagrama Mermaid (`tests/`).
3. Haz commit inicial de la configuración en tu rama base (`main` o `develop`).
4. Crea los 4 entornos aislados por agente ejecutando:

    ```powershell
    .\scripts\crear-worktrees.ps1
    ```

    *(También puedes pedirle a Antigravity que aplique la skill global `sdd-multiagente-setup` para adaptarlo automáticamente.)*

## Evolución continua del flujo

Este repositorio es vivo: cada vez que en un proyecto real se refine una regla, contrato, MCP, skill o script del flujo SDD, la mejora (sanitizada, sin datos ni nombres del proyecto) se sube aquí para que futuros proyectos la hereden.

## Estructura incluida

- `AGENTS.md` — Reglas globales, privacidad, TDD independiente y mapa de roles.
- `CLAUDE.md` — Contrato estricto del implementador quirúrgico.
- `agents/qa-git-leader.md` — Contrato de Antigravity (orquestación, TDD Rojo, QA, Git/PR y registro de requerimientos).
- `agents/explorer-spec.md` — Contrato de OpenCode (exploración y redacción de `specs/`).
- `specs/README.md` — Convención de `proposal.md`, `requirements.md`, `design.md` y `tasks.md`.
- `docs/REQUERIMIENTOS.md` — Plantilla de registro oficial de requerimientos confirmados.
- `docs/BUGS.md` — Triaje y cola separada de bugs (`Bug real` vs `Intencional (prevención)` vs `Cambio nuevo`) para el agente dedicado `claude-bugs`.
- `docs/HERRAMIENTAS_IA.md` — Catálogo de MCPs (`codebase-memory-mcp`, `engram`, etc.), runtime y skills del flujo.
- `openspec/config.yaml`, `.pi/`, `.mcp.json`, `opencode.json`, `.cbmignore` — Configuración MCP, OpenSpec y cortafuegos de privacidad.
- `scripts/crear-worktrees.ps1` — Script para crear los 4 `git worktree` aislados (`opencode-spec`, `claude-impl`, `claude-bugs`, `qa-pruebas`).
