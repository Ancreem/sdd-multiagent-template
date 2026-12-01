#!/usr/bin/env python3
"""
Script determinista local de 0 tokens para tareas mecánicas del flujo SDD (Opción 3).

Subcomandos:
  python scripts/ciclo-local.py sync [--rama-inbox <rama>]
      - Resumen corto de `git status` del worktree actual.
      - Opcionalmente ejecuta `git fetch origin <rama-inbox>` si se indica `--rama-inbox`.
      - Reporta el estado de los worktrees (`opencode-spec`, `qa-pruebas`, `claude-impl`,
        `claude-bugs`) en modo estrictamente de solo lectura (`GIT_OPTIONAL_LOCKS=0`).
      - Indica si conviene re-indexar `codebase-memory-mcp`.

  python scripts/ciclo-local.py verificar [--comando-pruebas "<cmd>"] [--comando-verificacion "<cmd>"] [--con-verificacion]
      - Ejecuta `<COMANDO-PRUEBAS>` (desde flag o `.pi/sdd.json`) filtrando el ruido.
      - Con `--con-verificacion`, ejecuta además `<COMANDO-VERIFICACION>` (revisión de privacidad/secretos).
      - Si todo pasa: imprime máximo 5 líneas de resumen.
      - Si algo falla: imprime únicamente el bloque/error exacto del fallo.

Garantías:
  - Solo usa la biblioteca estándar de Python (0 dependencias externas).
  - Nunca lee `.env` ni `<RUTAS-PRIVADAS>` ni modifica worktrees ajenos.
"""
import argparse
import json
import os
import subprocess
import sys

for _flujo in (sys.stdout, sys.stderr):
    if hasattr(_flujo, "reconfigure"):
        _flujo.reconfigure(encoding="utf-8", errors="replace")

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORKTREES_OBJETIVO = ("opencode-spec", "qa-pruebas", "claude-impl", "claude-bugs")
EXTENSIONES_GRAFO = (".py", ".js", ".ts", ".tsx", ".jsx", ".html", ".css", ".go", ".rs", ".java")


def _cargar_config_local():
    """Lee comandos por defecto desde `.pi/sdd.json` si existe."""
    ruta = os.path.join(RAIZ, ".pi", "sdd.json")
    if not os.path.isfile(ruta):
        return {}
    try:
        with open(ruta, "r", encoding="utf-8") as fh:
            datos = json.load(fh)
        return datos.get("localScripts", {})
    except Exception:
        return {}


def _git(ruta, *args, solo_lectura=True):
    """Ejecuta un comando git devolviendo (código, stdout, stderr)."""
    entorno = os.environ.copy()
    if solo_lectura:
        entorno["GIT_OPTIONAL_LOCKS"] = "0"
    r = subprocess.run(
        ["git", "-C", ruta, "-c", "core.quotepath=off", *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=entorno,
    )
    return r.returncode, (r.stdout or "").rstrip("\r\n"), (r.stderr or "").strip()


def _resumen_status(ruta):
    """Devuelve (rama, staged, modificados, sin_seguimiento, error)."""
    cod_b, rama, err_b = _git(ruta, "rev-parse", "--abbrev-ref", "HEAD")
    if cod_b != 0:
        return None, 0, 0, 0, err_b or "no accesible"
    cod_s, salida, err_s = _git(ruta, "status", "--porcelain")
    if cod_s != 0:
        return rama, 0, 0, 0, err_s or "error en status"
    staged = modif = untrack = 0
    for linea in salida.splitlines():
        if not linea:
            continue
        if linea.startswith("??"):
            untrack += 1
        else:
            if linea[0] != " ":
                staged += 1
            if len(linea) > 1 and linea[1] != " ":
                modif += 1
    return rama, staged, modif, untrack, None


def _listar_worktrees():
    """Parsea `git worktree list --porcelain` en solo lectura."""
    cod, salida, _ = _git(RAIZ, "worktree", "list", "--porcelain")
    if cod != 0:
        return []
    worktrees = []
    actual = {}
    for linea in salida.splitlines() + [""]:
        if not linea.strip():
            if actual.get("worktree"):
                worktrees.append(actual)
            actual = {}
            continue
        partes = linea.split(" ", 1)
        clave = partes[0]
        valor = partes[1].strip() if len(partes) > 1 else ""
        actual[clave] = valor
    return worktrees


def _necesita_reindexar():
    """Heurística de solo lectura: indica si hay cambios recientes en archivos de código."""
    cod, diff_reciente, _ = _git(RAIZ, "diff", "--name-only", "HEAD~1..HEAD")
    cod_wt, status_actual, _ = _git(RAIZ, "status", "--porcelain")
    archivos = []
    if cod == 0 and diff_reciente:
        archivos.extend(diff_reciente.splitlines())
    if cod_wt == 0 and status_actual:
        for linea in status_actual.splitlines():
            if len(linea) > 3:
                archivos.append(linea[3:].strip())
    codigo_tocado = [
        a for a in archivos
        if a.lower().endswith(EXTENSIONES_GRAFO) and not a.startswith(("specs/", "docs/"))
    ]
    return len(set(codigo_tocado))


def cmd_sync(rama_inbox=None):
    """Ejecuta sincronización en solo lectura y fetch opcional de rama inbox."""
    rama, st, mod, unt, err = _resumen_status(RAIZ)
    if err:
        print(f"[ERROR] Worktree actual: {err}")
        return 2

    estado_txt = "limpio" if (st == 0 and mod == 0 and unt == 0) else f"staged={st}, mod={mod}, sin_seg={unt}"
    print(f"Actual: {rama} ({estado_txt})")

    if rama_inbox:
        cod_f, _, err_f = _git(RAIZ, "fetch", "origin", rama_inbox, solo_lectura=False)
        if cod_f == 0:
            cod_c, conteo, _ = _git(RAIZ, "rev-list", "--count", f"HEAD..origin/{rama_inbox}")
            pendientes = conteo if cod_c == 0 else "?"
            print(f"Fetch {rama_inbox}: OK (commits adelante de HEAD: {pendientes})")
        else:
            motivo = err_f.splitlines()[0] if err_f else "sin conexión o remoto no disponible"
            print(f"Fetch {rama_inbox}: OMITIDO ({motivo})")

    print("Worktrees (solo lectura):")
    encontrados = {}
    for wt in _listar_worktrees():
        ruta_wt = wt["worktree"]
        nombre = os.path.basename(ruta_wt.rstrip("/\\"))
        encontrados[nombre] = wt

    for objetivo in WORKTREES_OBJETIVO:
        wt = encontrados.get(objetivo)
        if not wt:
            print(f"  - {objetivo}: no registrado")
            continue
        ruta_wt = wt["worktree"]
        if not os.path.isdir(ruta_wt):
            rama_ref = wt.get("branch", "").replace("refs/heads/", "") or "detached"
            print(f"  - {objetivo} [{rama_ref}]: carpeta no accesible en esta sesión")
            continue
        r_wt, s_wt, m_wt, u_wt, e_wt = _resumen_status(ruta_wt)
        if e_wt:
            print(f"  - {objetivo}: error lectura ({e_wt})")
        elif s_wt == 0 and m_wt == 0 and u_wt == 0:
            print(f"  - {objetivo} [{r_wt}]: limpio")
        else:
            print(f"  - {objetivo} [{r_wt}]: staged={s_wt}, mod={m_wt}, sin_seg={u_wt}")

    cod_n = _necesita_reindexar()
    if cod_n > 0:
        print(f"Grafo codebase-memory-mcp: conviene re-indexar ({cod_n} archivo(s) de código modificados/recientes).")
    else:
        print("Grafo codebase-memory-mcp: sin cambios recientes de código; no requiere re-indexar.")
    return 0


def _ejecutar_shell(comando):
    """Ejecuta un comando parametrizable devolviendo (código, salida_combinada)."""
    r = subprocess.run(
        comando,
        cwd=RAIZ,
        shell=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    salida = (r.stdout or "") + ("\n" + r.stderr if r.stderr else "")
    return r.returncode, salida.strip()


def cmd_verificar(cmd_pruebas=None, cmd_verificacion=None, con_verificacion=False):
    """Ejecuta `<COMANDO-PRUEBAS>` (y opcionalmente `<COMANDO-VERIFICACION>`) con salida compacta."""
    cfg = _cargar_config_local()
    pruebas = cmd_pruebas or cfg.get("testCommand") or "<COMANDO-PRUEBAS>"
    verif = cmd_verificacion or cfg.get("verifyCommand") or "<COMANDO-VERIFICACION>"

    if "<COMANDO-PRUEBAS>" in pruebas:
        print("✘ Configura `<COMANDO-PRUEBAS>` en `.pi/sdd.json` o pásalo con `--comando-pruebas`.")
        return 2

    cod_p, sal_p = _ejecutar_shell(pruebas)
    ok_p = cod_p == 0

    ok_v = True
    sal_v = ""
    if con_verificacion:
        if "<COMANDO-VERIFICACION>" in verif:
            print("✘ Configura `<COMANDO-VERIFICACION>` en `.pi/sdd.json` o pásalo con `--comando-verificacion`.")
            return 2
        cod_v, sal_v = _ejecutar_shell(verif)
        ok_v = cod_v == 0

    if ok_p and ok_v:
        print(f"✔ Pruebas en verde ({pruebas}).")
        if con_verificacion:
            print(f"✔ Verificación adicional en verde ({verif}).")
        return 0

    if not ok_p:
        print(f"✘ Fallo en pruebas (código {cod_p}):")
        lineas = [l for l in sal_p.splitlines() if l.strip()]
        print("\n".join(lineas[-30:]))

    if con_verificacion and not ok_v:
        print("✘ Hallazgos en verificación adicional:")
        lineas_v = [l for l in sal_v.splitlines() if l.strip()]
        print("\n".join(lineas_v[-20:]))

    return 1


def main():
    parser = argparse.ArgumentParser(
        description="Ciclo determinista local (0 tokens) para sync de worktrees y verificación compacta."
    )
    sub = parser.add_subparsers(dest="comando", required=True)

    p_sync = sub.add_parser("sync", help="Resumen de git status y estado de worktrees en solo lectura.")
    p_sync.add_argument("--rama-inbox", default=None, help="Rama remota opcional para ejecutar git fetch.")

    p_ver = sub.add_parser("verificar", help="Ejecuta pruebas y verificación adicional con salida compacta.")
    p_ver.add_argument("--comando-pruebas", default=None, help="Comando de pruebas (sobreescribe .pi/sdd.json).")
    p_ver.add_argument("--comando-verificacion", default=None, help="Comando de verificación previa a commit.")
    p_ver.add_argument(
        "--con-verificacion",
        action="store_true",
        help="Ejecuta también `<COMANDO-VERIFICACION>` además de `<COMANDO-PRUEBAS>`.",
    )

    args = parser.parse_args()
    if args.comando == "sync":
        sys.exit(cmd_sync(rama_inbox=args.rama_inbox))
    if args.comando == "verificar":
        sys.exit(
            cmd_verificar(
                cmd_pruebas=args.comando_pruebas,
                cmd_verificacion=args.comando_verificacion,
                con_verificacion=args.con_verificacion,
            )
        )


if __name__ == "__main__":
    main()
