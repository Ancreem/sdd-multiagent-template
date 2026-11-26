param(
    [string]$BaseRef = "HEAD"
)

$ErrorActionPreference = "Stop"

$repoRoot = (git rev-parse --show-toplevel).Trim()
if (-not $repoRoot) {
    Write-Error "Ejecuta este script dentro de un repositorio Git."
    exit 1
}

$repoName = Split-Path $repoRoot -Leaf
$parentDir = Split-Path $repoRoot -Parent
$worktreesRoot = Join-Path $parentDir "$repoName-worktrees"

$agentes = @(
    @{ Carpeta = "opencode-spec"; Rama = "agente/opencode-spec" },
    @{ Carpeta = "claude-impl";   Rama = "agente/claude-impl" },
    @{ Carpeta = "claude-bugs";   Rama = "agente/claude-bugs" },
    @{ Carpeta = "qa-pruebas";    Rama = "agente/qa-pruebas" }
)

foreach ($a in $agentes) {
    $destino = Join-Path $worktreesRoot $a.Carpeta
    if (Test-Path $destino) {
        Write-Host "Ya existe: $destino (omitido)"
        continue
    }
    git worktree add -b $a.Rama $destino $BaseRef
}

Write-Host "`nWorktrees activos:"
git worktree list
