#!/usr/bin/env python3
"""
Script determinista local de 0 tokens para tareas mecánicas del flujo SDD (Opción 3).

Subcomandos:
  python scripts/ciclo-local.py sync [--rama-inbox <rama>] [--sin-fetch]
      - Resumen corto de `git status` del worktree actual.
      - Opcionalmente ejecuta `git fetch origin <rama-inbox>` si se indica `--rama-inbox` (omitible con `--sin-fetch`).
      - Reporta el estado de los worktrees (`opencode-spec`, `qa-pruebas`, `claude-impl`,
        `claude-bugs`) en modo estrictamente de solo lectura (`GIT_OPTIONAL_LOCKS=0`).
      - Indica si conviene re-indexar `codebase-memory-mcp`.

  python scripts/ciclo-local.py verificar [--comando-pruebas "<cmd>"] [--comando-verificacion "<cmd>"] [--con-verificacion] [--impactadas]
      - Ejecuta `<COMANDO-PRUEBAS>` (desde flag o `.pi/sdd.json`) filtrando el ruido.
      - Con `--impactadas`, mapea los cambios de `git status` usando `localScripts.impactMap` en `.pi/sdd.json`.
      - Con `--con-verificacion`, ejecuta además `<COMANDO-VERIFICACION>` (revisión de privacidad/secretos).
      - Si todo pasa: imprime máximo 5 líneas de resumen.
      - Si algo falla: imprime únicamente los bloques/errores exactos del fallo.

  python scripts/ciclo-local.py auditar-spec <slug>
      - Audita specs/<slug>/ (existencia, truncado, referencias archivo:línea y patrones privados).

  python scripts/ciclo-local.py encargo <slug> <Tn> [--verificar-rojo]
      - Imprime un bloque compacto de encargo para una tarea de tasks.md.
      - Con --verificar-rojo exige que el comando puntual falle (TDD Rojo).

  python scripts/ciclo-local.py diff-contrato <slug>
      - Compara los cambios del árbol con el mapa de archivos de design.md (solo lectura).

  python scripts/ciclo-local.py inbox [--rama-inbox <rama>]
      - Resume requerimientos y bugs pendientes en `origin/<rama-inbox>` leyendo la referencia local (sin fetch).

  python scripts/ciclo-local.py cierre <slug>
      - Resume tareas hechas/pendientes, dudas y privacidad de `specs/<slug>/` (sin git ni red).

Garantías:
  - Solo usa la biblioteca estándar de Python (0 dependencias externas).
  - Nunca lee `.env` ni `<RUTAS-PRIVADAS>` ni modifica worktrees ajenos.
"""
import argparse
import json
import os
import re
import shlex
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


def cmd_sync(rama_inbox=None, sin_fetch=False):
    """Ejecuta sincronización en solo lectura y fetch opcional de rama inbox."""
    rama, st, mod, unt, err = _resumen_status(RAIZ)
    if err:
        print(f"[ERROR] Worktree actual: {err}")
        return 2

    estado_txt = "limpio" if (st == 0 and mod == 0 and unt == 0) else f"staged={st}, mod={mod}, sin_seg={unt}"
    print(f"Actual: {rama} ({estado_txt})")

    cfg = _cargar_config_local()
    objetivo_inbox = rama_inbox or cfg.get("inboxBranch")
    if sin_fetch:
        print(f"Fetch {objetivo_inbox or 'inbox'}: OMITIDO (--sin-fetch)")
    elif objetivo_inbox:
        cod_f, _, err_f = _git(RAIZ, "fetch", "origin", objetivo_inbox, solo_lectura=False)
        if cod_f == 0:
            cod_c, conteo, _ = _git(RAIZ, "rev-list", "--count", f"HEAD..origin/{objetivo_inbox}")
            pendientes = conteo if cod_c == 0 else "?"
            print(f"Fetch {objetivo_inbox}: OK (commits adelante de HEAD: {pendientes})")
        else:
            motivo = err_f.splitlines()[0] if err_f else "sin conexión o remoto no disponible"
            print(f"Fetch {objetivo_inbox}: OMITIDO ({motivo})")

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


RE_FALLO = re.compile(r"^\s*(?:✘|FAIL(?:ED|URES)?\b|ERROR\b|AssertionError\b|Traceback\s*\(most recent call last\):)")
PREFIJOS_SIN_SUITE_DEFECTO = ("docs/", "specs/", ".claude/", ".github/", ".pi/")
ARCHIVOS_SIN_SUITE_DEFECTO = (".gitignore", ".cbmignore")


def _linea_indica_fallo(linea):
    """True si la línea empieza con un marcador real de fallo (un `Error:` informativo no cuenta)."""
    return RE_FALLO.match(linea) is not None


def _extraer_bloques_fallidos(salida_completa):
    """Divide la salida por `=== Título ===` y retorna solo las secciones con fallo real."""
    secciones = re.split(r"(?m)^(?==== .+ ===$)", salida_completa)
    fallidas = []
    for sec in secciones:
        s = sec.strip()
        if not s.startswith("=== "):
            continue
        if any(_linea_indica_fallo(l) for l in s.splitlines()):
            fallidas.append(s)
    return fallidas


def _suites_de_ruta(ruta, cfg):
    """Suites que cubre una ruta: tupla (vacía = ninguna) o None si no se sabe (conjunto completo)."""
    mapa = cfg.get("impactMap") or {}
    if ruta in mapa:
        val = mapa[ruta]
        return tuple(val) if isinstance(val, (list, tuple)) else (val,)
    for prefijo, val in mapa.items():
        if prefijo.endswith("/") and ruta.startswith(prefijo):
            return tuple(val) if isinstance(val, (list, tuple)) else (val,)
    sin_suite_pref = tuple(cfg.get("noImpactPrefixes", PREFIJOS_SIN_SUITE_DEFECTO))
    sin_suite_arch = tuple(cfg.get("noImpactFiles", ARCHIVOS_SIN_SUITE_DEFECTO))
    if ruta.startswith(sin_suite_pref) or ruta in sin_suite_arch or ruta.endswith(".md"):
        return ()
    return None


def _suites_impactadas(rutas, cfg):
    """Suites a correr para las rutas dadas: lista sin duplicados, [] si ninguna o None si todo el conjunto."""
    suites = []
    for ruta in rutas:
        de_ruta = _suites_de_ruta(ruta.replace("\\", "/"), cfg)
        if de_ruta is None:
            return None
        suites.extend(s for s in de_ruta if s not in suites)
    return suites


def cmd_verificar(cmd_pruebas=None, cmd_verificacion=None, con_verificacion=False, impactadas=False):
    """Ejecuta `<COMANDO-PRUEBAS>` (y opcionalmente `<COMANDO-VERIFICACION>`) con salida compacta."""
    cfg = _cargar_config_local()
    pruebas = cmd_pruebas or cfg.get("testCommand") or "<COMANDO-PRUEBAS>"
    verif = cmd_verificacion or cfg.get("verifyCommand") or "<COMANDO-VERIFICACION>"

    if "<COMANDO-PRUEBAS>" in pruebas:
        print("✘ Configura `<COMANDO-PRUEBAS>` en `.pi/sdd.json` o pásalo con `--comando-pruebas`.")
        return 2

    resumen_verde = None
    if impactadas:
        cambios = _cambios_git()
        if cambios is None:
            print("✘ No se pudo leer git status.")
            return 1
        suites = _suites_impactadas(cambios, cfg)
        if suites == []:
            print("✔ Verificación: sin suites impactadas.")
            return 0
        if suites:
            pruebas = pruebas + " " + " ".join(shlex.quote(s) for s in suites)
        resumen_verde = "impactadas: %s; %d archivo(s) cambiado(s)" % (
            ", ".join(suites) if suites else "conjunto completo", len(cambios))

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
        if resumen_verde:
            print(f"✔ Verificación en verde ({resumen_verde}).")
        else:
            print(f"✔ Pruebas en verde ({pruebas}).")
        if con_verificacion:
            print(f"✔ Verificación adicional en verde ({verif}).")
        return 0

    if not ok_p:
        print(f"✘ Fallo en pruebas (código {cod_p}):")
        bloques = _extraer_bloques_fallidos(sal_p)
        if bloques:
            for b in bloques:
                print(b)
        else:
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
    p_sync.add_argument("--sin-fetch", action="store_true", help="Omite el fetch de la rama inbox (sin red).")

    p_ver = sub.add_parser("verificar", help="Ejecuta pruebas y verificación adicional con salida compacta.")
    p_ver.add_argument("--comando-pruebas", default=None, help="Comando de pruebas (sobreescribe .pi/sdd.json).")
    p_ver.add_argument("--comando-verificacion", default=None, help="Comando de verificación previa a commit.")
    p_ver.add_argument(
        "--con-verificacion",
        action="store_true",
        help="Ejecuta también `<COMANDO-VERIFICACION>` además de `<COMANDO-PRUEBAS>`.",
    )
    p_ver.add_argument(
        "--impactadas",
        action="store_true",
        help="Corre solo las suites mapeadas en `impactMap` para los cambios de `git status`.",
    )

    p_aud = sub.add_parser("auditar-spec", help="Audita specs/<slug>/: existencia, truncado, referencias y patrones privados.")
    p_aud.add_argument("slug")

    p_enc = sub.add_parser("encargo", help="Bloque compacto de encargo de una tarea de tasks.md.")
    p_enc.add_argument("slug")
    p_enc.add_argument("tarea", help="Identificador de la tarea, por ejemplo T1.")
    p_enc.add_argument("--verificar-rojo", action="store_true",
                       help="Ejecuta el comando puntual y exige que falle (TDD Rojo).")

    p_dif = sub.add_parser("diff-contrato", help="Compara los cambios del árbol con el mapa de archivos de design.md.")
    p_dif.add_argument("slug")

    p_inb = sub.add_parser("inbox", help="Resumen de requerimientos y bugs pendientes en origin/<rama-inbox> (sin fetch).")
    p_inb.add_argument("--rama-inbox", default=None, help="Rama remota de inbox (por defecto `inboxBranch` o `inbox`).")

    p_cie = sub.add_parser("cierre", help="Resumen de cierre de specs/<slug>/: tareas, dudas y privacidad (sin git).")
    p_cie.add_argument("slug")

    args = parser.parse_args()
    if args.comando == "cierre":
        sys.exit(cmd_cierre(args.slug))
    if args.comando == "inbox":
        sys.exit(cmd_inbox(rama_inbox=args.rama_inbox))
    if args.comando == "auditar-spec":
        sys.exit(cmd_auditar_spec(args.slug))
    if args.comando == "encargo":
        sys.exit(cmd_encargo(args.slug, args.tarea, verificar_rojo=args.verificar_rojo))
    if args.comando == "diff-contrato":
        sys.exit(cmd_diff_contrato(args.slug))
    if args.comando == "sync":
        sys.exit(cmd_sync(rama_inbox=args.rama_inbox, sin_fetch=args.sin_fetch))
    if args.comando == "verificar":
        sys.exit(
            cmd_verificar(
                cmd_pruebas=args.comando_pruebas,
                cmd_verificacion=args.comando_verificacion,
                con_verificacion=args.con_verificacion,
                impactadas=args.impactadas,
            )
        )


# --- Contratos de spec (auditar-spec, encargo, diff-contrato) -----------------------
ARCHIVOS_SPEC = ("proposal.md", "requirements.md", "design.md", "tasks.md")
EXT_RUTA = r"(?:py|js|ts|tsx|jsx|html|css|md|json|sql|toml|yml|yaml|go|rs|java)"
RE_REFERENCIA = re.compile(r"([A-Za-z0-9_.\-/]+\.%s):(\d+)(?:-(\d+))?" % EXT_RUTA)
RE_ENCABEZADO = re.compile(r"^(#{1,6})\s+(.*?)\s*$")
RE_ENCABEZADO_TAREA = re.compile(r"^(#{2,4})\s+(T\d+)\b(.*)$")
RE_BACKTICKS = re.compile(r"`([^`\n]+)`")
TERCEROS_CONOCIDOS = ("requests", "numpy", "pandas", "flask", "django", "yaml", "dotenv",
                      "playwright", "bs4", "reportlab", "fitz")
MAX_BYTES_CONTENIDO = 1_000_000
IP_V4 = re.compile(r"(?<![\d.])((?:\d{1,3}\.){3}\d{1,3})(?![\d.])")
IP_DE_EJEMPLO = ("127.", "0.", "255.", "192.0.2.", "198.51.100.", "203.0.113.")
CARPETAS_PRIVADAS_DEFECTO = ("private_data", "local_backups", "secrets_local")
PATRONES_PRIVADOS_FIJOS = (
    ("extensión privada", re.compile(r"\.(?:db|sqlite3?|xlsx?|xlsm|pem|key|p12|pfx|crt)\b", re.I)),
    ("ruta de perfil de Windows", re.compile(r"[A-Za-z]:[\\/]+Users[\\/]+", re.I)),
    ("ruta de red UNC", re.compile(r"\\\\[A-Za-z0-9_.-]{3,}\\")),
    ("secuencia de móvil de 10 dígitos", re.compile(r"(?<!\d)3\d{9}(?!\d)")),
)


def _leer_texto(ruta):
    try:
        with open(ruta, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def _tabla_mapa(texto):
    """Filas de la primera tabla bajo el primer encabezado que contiene «mapa»; None si no hay."""
    lineas = texto.splitlines()
    for i, linea in enumerate(lineas):
        m = RE_ENCABEZADO.match(linea)
        if not (m and "mapa" in m.group(2).lower()):
            continue
        filas, dentro = [], False
        for sig in lineas[i + 1:]:
            if sig.lstrip().startswith("|"):
                dentro = True
                filas.append(sig)
            elif dentro:
                break
        return filas if filas else None
    return None


def _mapa_design(texto):
    """Rutas (entre comillas invertidas) de la primera celda de cada fila del mapa de archivos."""
    rutas = []
    for fila in _tabla_mapa(texto) or []:
        celdas = fila.strip().strip("|").split("|")
        if not celdas or re.fullmatch(r"[\s:\-]*", celdas[0]):
            continue
        m = RE_BACKTICKS.search(celdas[0])
        if m and m.group(1) not in rutas:
            rutas.append(m.group(1))
    return rutas


def _revisar_archivo(nombre, texto):
    problemas = []
    if len(texto.encode("utf-8")) < 200:
        problemas.append("%s: vacío o casi vacío" % nombre)
    if not texto.endswith("\n"):
        problemas.append("%s: truncado (sin salto de línea final)" % nombre)
    if sum(1 for l in texto.splitlines() if l.startswith("```")) % 2:
        problemas.append("%s: truncado (bloque de código sin cerrar)" % nombre)
    if nombre == "tasks.md" and not any(RE_ENCABEZADO_TAREA.match(l) for l in texto.splitlines()):
        problemas.append("tasks.md: truncado (sin tareas)")
    if nombre == "design.md" and _tabla_mapa(texto) is None:
        problemas.append("design.md: truncado (sin tabla de mapa)")
    return problemas


def _es_ruta_repo(token):
    if " " in token or ":" in token or "/" not in token:
        return False
    return re.search(r"\.%s$" % EXT_RUTA, token) is not None


def _tareas_tasks(texto):
    lineas = texto.splitlines()
    cabeceras = [(i, RE_ENCABEZADO_TAREA.match(l)) for i, l in enumerate(lineas)]
    cabeceras = [(i, m) for i, m in cabeceras if m]
    tareas = {}
    for i, m in cabeceras:
        nivel, clave, resto = len(m.group(1)), m.group(2), m.group(3)
        fin = len(lineas)
        for j in range(i + 1, len(lineas)):
            otro = RE_ENCABEZADO.match(lineas[j])
            if otro and len(otro.group(1)) <= nivel:
                fin = j
                break
        bloque = lineas[i + 1:fin]
        texto_bloque = "\n".join(bloque)
        resp = re.search(r"·\s*Responsable:\s*(.+)$", resto)
        if not resp:
            resp = re.search(r"\*\*Responsable:\*\*\s*(.+)$", texto_bloque, re.M)
        titulo = re.sub(r"\s*·\s*Responsable:.*$", "", resto)
        titulo = re.sub(r"^\s*(?:—|–|-|:)\s*", "", titulo).strip()
        linea_archivos = re.search(r"\*\*Archivos permitidos:\*\*(.*)$", texto_bloque, re.M)
        if linea_archivos:
            archivos = RE_BACKTICKS.findall(linea_archivos.group(1))
        else:
            archivos = [t for t in RE_BACKTICKS.findall(texto_bloque) if _es_ruta_repo(t)]
        comando = None
        linea_cmd = re.search(r"\*\*Comando puntual:\*\*(.*)$", texto_bloque, re.M)
        if linea_cmd:
            m_cmd = RE_BACKTICKS.search(linea_cmd.group(1))
            comando = m_cmd.group(1) if m_cmd else None
        else:
            for t in RE_BACKTICKS.findall(texto_bloque):
                if t.startswith(("python ", "python3 ", "node ", "npm ", "pytest ")):
                    comando = t
                    break
        tareas[clave] = {
            "titulo": titulo,
            "responsable": resp.group(1).strip() if resp else "sin asignar",
            "archivos": archivos,
            "comando": comando,
            "inicio": i + 1,
            "lineas": len(bloque),
        }
    return tareas


def _referencias(textos):
    """Referencias `archivo:inicio[-fin]` encontradas en los textos de la spec."""
    refs = []
    for texto in textos:
        for m in RE_REFERENCIA.finditer(texto):
            inicio = int(m.group(2))
            refs.append({"archivo": m.group(1), "inicio": inicio, "fin": int(m.group(3) or inicio)})
    return refs


def _enmascarar(valor):
    return (valor[:3] + "…(%d car.)" % len(valor)) if len(valor) > 4 else "…"


def _patrones_privados():
    cfg = _cargar_config_local()
    carpetas = cfg.get("privateDirs") or list(CARPETAS_PRIVADAS_DEFECTO)
    patrones = []
    if carpetas:
        alternancia = "|".join(re.escape(str(c)) for c in carpetas if c)
        if alternancia:
            patrones.append(("carpeta privada", re.compile(r"(?<![\w])(?:%s)(?![\w])" % alternancia, re.I)))
    patrones.extend(PATRONES_PRIVADOS_FIJOS)
    return patrones


def _privados_en(texto):
    """Lista de (motivo, fragmento enmascarado); como máximo un hallazgo por motivo."""
    hallazgos = []
    for motivo, patron in _patrones_privados():
        m = patron.search(texto)
        if m:
            hallazgos.append((motivo, _enmascarar(m.group(0))))
    for m in IP_V4.finditer(texto):
        ip = m.group(1)
        if all(int(o) <= 255 for o in ip.split(".")) and not ip.startswith(IP_DE_EJEMPLO):
            hallazgos.append(("IPv4 que no parece de ejemplo", _enmascarar(ip)))
            break
    return hallazgos


def parsear_spec(slug):
    """Lee specs/<slug>/ y devuelve su contrato; acumula los defectos en `problemas`, sin lanzar."""
    cfg = _cargar_config_local()
    marcador_duda = cfg.get("questionMarker", "[DUDA]")
    carpeta = os.path.join(RAIZ, "specs", slug)
    archivos, problemas, textos = {}, [], {}
    for nombre in ARCHIVOS_SPEC:
        ruta = os.path.join(carpeta, nombre)
        existe = os.path.isfile(ruta)
        texto = _leer_texto(ruta) if existe else ""
        textos[nombre] = texto
        archivos[nombre] = {"existe": existe, "bytes": len(texto.encode("utf-8")), "lineas": len(texto.splitlines())}
        if existe:
            problemas.extend(_revisar_archivo(nombre, texto))
        else:
            problemas.append("%s: no existe" % nombre)
    return {
        "slug": slug,
        "carpeta": carpeta,
        "archivos": archivos,
        "textos": textos,
        "problemas": problemas,
        "referencias": _referencias(textos.values()),
        "permitidos": _mapa_design(textos["design.md"]),
        "tareas": _tareas_tasks(textos["tasks.md"]),
        "dudas": sum(t.count(marcador_duda) for t in textos.values()),
    }


def _imprimir_falla(slug, problemas, extra=""):
    print("FALLA %s problemas=%d%s" % (slug, len(problemas), extra))
    for p in problemas:
        print("  - " + p)
    return 1


def cmd_auditar_spec(slug):
    """Auditoría mecánica de la spec: existencia, truncado, referencias y patrones privados."""
    datos = parsear_spec(slug)
    problemas = list(datos["problemas"])
    for ref in datos["referencias"]:
        ruta = os.path.join(RAIZ, ref["archivo"])
        if not os.path.isfile(ruta):
            problemas.append("%s:%d: archivo inexistente" % (ref["archivo"], ref["inicio"]))
            continue
        total = len(_leer_texto(ruta).splitlines())
        if ref["inicio"] < 1 or ref["fin"] > total:
            problemas.append("%s:%d-%d: excede el total de líneas (%d)" % (ref["archivo"], ref["inicio"], ref["fin"], total))
    for nombre in ARCHIVOS_SPEC:
        for motivo, fragmento in _privados_en(datos["textos"][nombre]):
            problemas.append("%s: patrón privado (%s): %s" % (nombre, motivo, fragmento))
    if problemas:
        return _imprimir_falla(slug, problemas)
    print("OK %s archivos=%d referencias=%d permitidos=%d dudas=%d" % (
        slug, len(ARCHIVOS_SPEC), len(datos["referencias"]), len(datos["permitidos"]), datos["dudas"]))
    return 0


def cmd_encargo(slug, tarea, verificar_rojo=False):
    """Bloque compacto de encargo para una tarea; con --verificar-rojo comprueba que el comando falla."""
    datos = parsear_spec(slug)
    t = datos["tareas"].get(tarea)
    if not t:
        print("FALLA %s %s: la tarea no existe en tasks.md" % (slug, tarea))
        return 1
    archivos = [a for a in t["archivos"] if a in datos["permitidos"]] or t["archivos"]
    if not archivos:
        print("FALLA %s %s: sin archivos permitidos" % (slug, tarea))
        return 1
    comando = t["comando"]
    if verificar_rojo and not comando:
        print("FALLA %s %s: sin comando puntual" % (slug, tarea))
        return 1
    rojo = "no verificado"
    if verificar_rojo:
        args = shlex.split(comando)
        if args and args[0] in ("python", "python3"):
            args[0] = sys.executable
        try:
            r = subprocess.run(args, cwd=RAIZ, capture_output=True, text=True, encoding="utf-8", errors="replace")
        except (OSError, ValueError) as e:
            print("FALLA %s %s: no se pudo lanzar el comando puntual (%s)" % (slug, tarea, e))
            return 1
        if r.returncode == 0:
            print("FALLA %s %s: el comando puntual ya pasa en verde; el Rojo no está confirmado" % (slug, tarea))
            return 1
        rojo = "verificado (código %d)" % r.returncode
    print("ENCARGO %s %s" % (slug, tarea))
    print("Tarea: %s" % t["titulo"])
    print("Responsable: %s" % t["responsable"])
    print("Archivos permitidos:")
    for a in archivos:
        print("  - %s" % a)
    print("Spec: specs/%s/" % slug)
    print("Comando puntual: %s" % (comando or "(no declarado)"))
    print("Rojo: %s" % rojo)
    return 0


def _cambios_git():
    """Rutas cambiadas según `git status --porcelain=v1 -z -uall` (solo lectura); None si falla."""
    entorno = {**os.environ, "GIT_OPTIONAL_LOCKS": "0"}
    r = subprocess.run(["git", "-C", RAIZ, "-c", "core.quotepath=off", "status", "--porcelain=v1", "-z", "-uall"],
                       capture_output=True, env=entorno)
    if r.returncode != 0:
        return None
    partes = r.stdout.decode("utf-8", errors="replace").split("\0")
    rutas, i = [], 0
    while i < len(partes):
        p = partes[i]
        i += 1
        if len(p) < 4:
            continue
        if p[0] in "RC":
            i += 1
        rutas.append(p[3:])
    return rutas


def _en_alcance(ruta, alcance):
    return any(ruta == a or (a.endswith("/") and ruta.startswith(a)) for a in alcance)


def cmd_diff_contrato(slug):
    """Compara los cambios del árbol de trabajo con el mapa de archivos de design.md (solo lectura)."""
    datos = parsear_spec(slug)
    if not datos["permitidos"]:
        print("FALLA %s: design.md no declara archivos permitidos" % slug)
        return 1
    cambios = _cambios_git()
    if cambios is None:
        print("FALLA %s: no se pudo leer git status" % slug)
        return 1
    cfg = _cargar_config_local()
    tests_dir = (cfg.get("testsDir") or "tests").rstrip("/") + "/"
    scripts_dir = (cfg.get("scriptsDir") or "scripts").rstrip("/") + "/"
    alcance = list(datos["permitidos"]) + ["specs/%s/" % slug]
    problemas, en_alcance, pruebas_tocadas = [], 0, False
    for ruta in cambios:
        ruta = ruta.replace("\\", "/")
        if _en_alcance(ruta, alcance):
            en_alcance += 1
        else:
            problemas.append("fuera de alcance: %s" % ruta)
        if ruta.startswith(tests_dir):
            pruebas_tocadas = True
            problemas.append("%s modificado: %s" % (tests_dir.rstrip("/"), ruta))
        if _privados_en(ruta):
            problemas.append("ruta con patrón privado: %s" % ruta)
        if ruta.startswith(scripts_dir) and ruta.endswith(".py") and _en_alcance(ruta, datos["permitidos"]):
            completa = os.path.join(RAIZ, ruta)
            try:
                if os.path.getsize(completa) > MAX_BYTES_CONTENIDO:
                    continue
                with open(completa, "rb") as f:
                    crudo = f.read()
            except OSError:
                continue
            if b"\0" in crudo:
                continue
            modulos = set(re.findall(r"(?m)^\s*(?:from|import)\s+([A-Za-z_]\w*)", crudo.decode("utf-8", errors="replace")))
            for modulo in sorted(modulos & set(TERCEROS_CONOCIDOS)):
                problemas.append("dependencia externa en %s: %s importa %s" % (scripts_dir.rstrip("/"), ruta, modulo))
    if problemas:
        return _imprimir_falla(slug, problemas, " pruebas_intactas=no" if pruebas_tocadas else "")
    print("OK %s archivos_cambiados=%d en_alcance=%d pruebas_intactas=si" % (slug, len(cambios), en_alcance))
    return 0


ESTADOS_REQ_TERMINADOS = ("cerrado", "implementado", "confirmado", "listo", "descartado", "movido a sdd")
ESTADOS_BUG_TERMINADOS = ("cerrado", "descartado")
RE_REQ_INBOX = re.compile(r"(?m)^##\s+(REQ-[A-Z0-9-]+)\s*[—-]\s*(.+)$")
RE_ESTADO_INBOX = re.compile(r"(?m)^\s*-\s+\*\*Estado:\*\*\s*(.+)$")
RE_FILA_BUG = re.compile(r"^\|\s*(BUG-\d+)\s*\|")


def _tiene_spec(prefijo):
    """True si existe specs/<prefijo>* (sin glob)."""
    try:
        return any(n.startswith(prefijo) for n in os.listdir(os.path.join(RAIZ, "specs")))
    except OSError:
        return False


def _requerimientos_pendientes(texto):
    coincidencias = list(RE_REQ_INBOX.finditer(texto))
    pendientes = []
    for i, m in enumerate(coincidencias):
        fin = coincidencias[i + 1].start() if i + 1 < len(coincidencias) else len(texto)
        e = RE_ESTADO_INBOX.search(texto[m.end():fin])
        estado = e.group(1).replace("`", "").strip().lower() if e else ""
        if not any(t in estado for t in ESTADOS_REQ_TERMINADOS) and not _tiene_spec(m.group(1).lower() + "-"):
            pendientes.append(m.group(1))
    return pendientes


def _bugs_pendientes(texto):
    pendientes = []
    for linea in texto.splitlines():
        m = RE_FILA_BUG.match(linea.strip())
        if not m:
            continue
        celdas = [c.strip().replace("`", "") for c in linea.strip().strip("|").split("|")]
        estado = celdas[-1].lower()
        if not any(t in estado for t in ESTADOS_BUG_TERMINADOS) and not _tiene_spec(m.group(1).lower() + "-"):
            pendientes.append(m.group(1))
    return pendientes


def _lista_corta(ids, maximo=3):
    if not ids:
        return "ninguno"
    texto = ", ".join(ids[:maximo])
    return texto + (" (+%d)" % (len(ids) - maximo) if len(ids) > maximo else "")


def cmd_inbox(rama_inbox=None):
    """Resume lo pendiente en origin/<rama_inbox> leyendo la referencia local (sin fetch)."""
    cfg = _cargar_config_local()
    rama = rama_inbox or cfg.get("inboxBranch") or "inbox"
    archivo_req = cfg.get("inboxFile") or "specs/inbox.md"
    archivo_bugs = cfg.get("bugsFile") or "docs/BUGS.md"
    codigo, texto_req, _ = _git(RAIZ, "show", f"origin/{rama}:{archivo_req}")
    if codigo != 0:
        print(f"INBOX origin/{rama} no disponible; ejecuta sync.")
        return 2
    codigo_b, texto_bug, _ = _git(RAIZ, "show", f"origin/{rama}:{archivo_bugs}")
    reqs = _requerimientos_pendientes(texto_req)
    bugs = _bugs_pendientes(texto_bug) if codigo_b == 0 else []
    lineas = [
        f"INBOX {rama}: req_sin_spec={len(reqs)} bugs_sin_cierre={len(bugs)}",
        "REQ pendientes: " + _lista_corta(reqs),
        "BUG pendientes: " + _lista_corta(bugs),
        f"Fuente: origin/{rama} ({archivo_req}, {archivo_bugs}); solo lectura.",
    ]
    for linea in lineas:
        # Solo se imprimen ids (no títulos); la guardia de privacidad igual se aplica por línea.
        print("(línea omitida por privacidad)" if _privados_en(linea) else linea)
    return 0


RE_CASILLA = re.compile(r"^\s*[-*]\s*\[( |x|X)\]")
RE_CASILLA_TAREA = re.compile(r"^\s*[-*]\s*\[( |x|X)\]\s*\*{0,2}(T\d+)\b")


def _resumen_tareas(texto):
    """(hechas, pendientes): ids de tareas de tasks.md, deduplicados y en orden de aparición."""
    lineas = texto.splitlines()
    estado = {}
    cabeceras = [(i, RE_ENCABEZADO_TAREA.match(l)) for i, l in enumerate(lineas)]
    cabeceras = [(i, m) for i, m in cabeceras if m]
    for n, (i, m) in enumerate(cabeceras):
        fin = cabeceras[n + 1][0] if n + 1 < len(cabeceras) else len(lineas)
        casillas = [RE_CASILLA.match(l) for l in lineas[i + 1:fin]]
        casillas = [c.group(1) for c in casillas if c]
        estado.setdefault(m.group(2), bool(casillas) and all(c != " " for c in casillas))
    for linea in lineas:
        m = RE_CASILLA_TAREA.match(linea)
        if m:
            estado.setdefault(m.group(2), m.group(1) != " ")
    return ([t for t, h in estado.items() if h], [t for t, h in estado.items() if not h])


def cmd_cierre(slug):
    """Resumen de cierre de una spec: tareas hechas/pendientes, dudas y privacidad (sin git ni red)."""
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,63}", slug):
        print("FALLA cierre: slug inválido.")
        return 2
    datos = parsear_spec(slug)
    hechas, pendientes = _resumen_tareas(datos["textos"]["tasks.md"])
    problemas = list(datos["problemas"])
    privados = 0
    for nombre in ARCHIVOS_SPEC:
        for motivo, fragmento in _privados_en(datos["textos"][nombre]):
            privados += 1
            problemas.append("%s: patrón privado (%s): %s" % (nombre, motivo, fragmento))
    resumen = "cierre %s tareas=%d/%d pendientes=%d dudas=%d privacidad=%d" % (
        slug, len(hechas), len(hechas) + len(pendientes), len(pendientes), datos["dudas"], privados)
    if problemas:
        print("FALLA " + resumen)
        for p in problemas:
            print("  - " + p)
        return 1
    print("OK " + resumen)
    if pendientes:
        print("Pendientes: " + ", ".join(pendientes))
    return 0


if __name__ == "__main__":
    main()
