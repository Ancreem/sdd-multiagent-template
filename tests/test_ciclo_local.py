#!/usr/bin/env python3
"""Pruebas unitarias genéricas para los subcomandos de contrato de scripts/ciclo-local.py."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

RAIZ_PLANTILLA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT_ORIGEN = os.path.join(RAIZ_PLANTILLA, "scripts", "ciclo-local.py")


def _tiene_git():
    return shutil.which("git") is not None


class BasePlantillaTest(unittest.TestCase):
    def setUp(self):
        if not _tiene_git():
            raise unittest.SkipTest("git no está disponible en el entorno")
        self.tmp = tempfile.mkdtemp(prefix="sdd_tpl_")
        self.scripts = os.path.join(self.tmp, "scripts")
        os.makedirs(self.scripts, exist_ok=True)
        shutil.copy2(SCRIPT_ORIGEN, os.path.join(self.scripts, "ciclo-local.py"))
        os.makedirs(os.path.join(self.tmp, "src"), exist_ok=True)
        with open(os.path.join(self.tmp, "src", "app.py"), "w", encoding="utf-8", newline="\n") as f:
            f.write("def saludar():\n    return 'hola'\n")
        subprocess.run(["git", "-C", self.tmp, "init", "-q"], check=True)
        subprocess.run(["git", "-C", self.tmp, "config", "user.email", "ci@example.com"], check=True)
        subprocess.run(["git", "-C", self.tmp, "config", "user.name", "CI"], check=True)
        subprocess.run(["git", "-C", self.tmp, "add", "."], check=True)
        subprocess.run(["git", "-C", self.tmp, "commit", "-q", "-m", "init"], check=True)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _crear_spec(self, slug="demo-spec", extras=None):
        carpeta = os.path.join(self.tmp, "specs", slug)
        os.makedirs(carpeta, exist_ok=True)
        contenido = {
            "proposal.md": "# Propuesta\n\n" + ("Texto de ejemplo para la propuesta técnica del módulo. " * 6) + "\n",
            "requirements.md": "# Requisitos\n\n" + ("Criterio verificable de comportamiento observable. " * 6) + "\n",
            "design.md": (
                "# Diseño\n\n## Mapa de archivos\n\n"
                "| Archivo | Acción | Cambio |\n|---|---|---|\n"
                "| `src/app.py` | Modificar | Ajustar saludo |\n\n"
                "Referencia: `src/app.py:1-2`.\n" + ("Detalle de arquitectura. " * 5) + "\n"
            ),
            "tasks.md": (
                "# Tareas\n\n## T1 — Ajustar saludo · Responsable: Implementador\n\n"
                "**Archivos permitidos:** `src/app.py`\n"
                "**Comando puntual:** `python -c \"import sys; sys.exit(1)\"`\n\n"
                + ("Notas de la tarea. " * 8) + "\n"
            ),
        }
        if extras:
            contenido.update(extras)
        for nombre, texto in contenido.items():
            with open(os.path.join(carpeta, nombre), "w", encoding="utf-8", newline="\n") as f:
                f.write(texto)
        return carpeta

    def _correr(self, *args):
        return subprocess.run(
            [sys.executable, "-I", os.path.join(self.scripts, "ciclo-local.py"), *args],
            cwd=self.tmp,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )


class TestCicloLocalPlantilla(BasePlantillaTest):
    def test_auditar_spec_ok_y_cuenta_dudas(self):
        self._crear_spec(extras={
            "proposal.md": "# Propuesta\n\n[DUDA] ¿Confirmar formato?\n\n" + ("Texto de relleno válido. " * 10) + "\n"
        })
        r = self._correr("auditar-spec", "demo-spec")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("OK demo-spec", r.stdout)
        self.assertIn("dudas=1", r.stdout)

    def test_auditar_spec_detecta_referencia_invalida_y_privados(self):
        self._crear_spec(extras={
            "design.md": (
                "# Diseño\n\n## Mapa\n\n| Archivo | Acción |\n|---|---|\n| `src/app.py` | Modificar |\n\n"
                "Ref: `src/app.py:1-99` y ruta `" + "C:" + "\\Users\\ejemplo\\doc.txt`.\n"
                + ("Detalle técnico. " * 8) + "\n"
            )
        })
        r = self._correr("auditar-spec", "demo-spec")
        self.assertEqual(r.returncode, 1)
        self.assertIn("excede el total de líneas", r.stdout)
        self.assertIn("patrón privado", r.stdout)

    def test_encargo_y_verificar_rojo(self):
        self._crear_spec()
        r = self._correr("encargo", "demo-spec", "T1", "--verificar-rojo")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("ENCARGO demo-spec T1", r.stdout)
        self.assertIn("Rojo: verificado (código 1)", r.stdout)

    def test_diff_contrato_en_alcance_y_fuera_de_alcance(self):
        self._crear_spec()
        with open(os.path.join(self.tmp, "src", "app.py"), "a", encoding="utf-8", newline="\n") as f:
            f.write("# cambio permitido\n")
        r_ok = self._correr("diff-contrato", "demo-spec")
        self.assertEqual(r_ok.returncode, 0, r_ok.stdout + r_ok.stderr)
        self.assertIn("pruebas_intactas=si", r_ok.stdout)

        os.makedirs(os.path.join(self.tmp, "tests"), exist_ok=True)
        with open(os.path.join(self.tmp, "tests", "t.py"), "w", encoding="utf-8", newline="\n") as f:
            f.write("pass\n")
        r_fail = self._correr("diff-contrato", "demo-spec")
        self.assertEqual(r_fail.returncode, 1)
        self.assertIn("pruebas_intactas=no", r_fail.stdout)

    def test_sync_sin_fetch_omite_red(self):
        r = self._correr("sync", "--rama-inbox", "inbox", "--sin-fetch")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("OMITIDO (--sin-fetch)", r.stdout)

    def test_verificar_impactadas_y_deteccion_estricta_de_fallos(self):
        os.makedirs(os.path.join(self.tmp, ".pi"), exist_ok=True)
        cfg = {
            "localScripts": {
                "testCommand": f"{sys.executable} -c \"import sys; print(sys.argv[1:])\"",
                "impactMap": {"src/app.py": ["unit"]},
            }
        }
        with open(os.path.join(self.tmp, ".pi", "sdd.json"), "w", encoding="utf-8", newline="\n") as f:
            json.dump(cfg, f)

        # Solo docs/ -> sin suites impactadas
        os.makedirs(os.path.join(self.tmp, "docs"), exist_ok=True)
        with open(os.path.join(self.tmp, "docs", "nota.md"), "w", encoding="utf-8", newline="\n") as f:
            f.write("# Nota\n")
        r_sin = self._correr("verificar", "--impactadas")
        self.assertEqual(r_sin.returncode, 0, r_sin.stdout + r_sin.stderr)
        self.assertIn("sin suites impactadas", r_sin.stdout)

        # Cambio en src/app.py -> corre suite mapeada 'unit'
        with open(os.path.join(self.tmp, "src", "app.py"), "a", encoding="utf-8", newline="\n") as f:
            f.write("# cambio\n")
        r_imp = self._correr("verificar", "--impactadas")
        self.assertEqual(r_imp.returncode, 0, r_imp.stdout + r_imp.stderr)
        self.assertIn("impactadas: unit", r_imp.stdout)

        # Detección estricta de fallos: 'Error:' informativo no cuenta como fallo de bloque
        cmd_fallo = (
            f"{sys.executable} -c \"import sys; "
            "print('=== Suite OK ===\\nError: aviso informativo\\n=== Suite Rota ===\\nFAIL test_x'); "
            "sys.exit(1)\""
        )
        r_err = self._correr("verificar", "--comando-pruebas", cmd_fallo)
        self.assertEqual(r_err.returncode, 1)
        self.assertNotIn("=== Suite OK ===", r_err.stdout)
        self.assertIn("=== Suite Rota ===", r_err.stdout)

    def test_inbox_sin_remoto_y_con_referencia_local(self):
        r_miss = self._correr("inbox", "--rama-inbox", "inbox")
        self.assertEqual(r_miss.returncode, 2)
        self.assertIn("no disponible", r_miss.stdout)

        # Crear rama remota simulada origin/inbox en el repo temporal
        remoto = tempfile.mkdtemp(prefix="sdd_remote_")
        try:
            subprocess.run(["git", "-C", remoto, "init", "--bare", "-q"], check=True)
            subprocess.run(["git", "-C", self.tmp, "remote", "add", "origin", remoto], check=True)
            subprocess.run(["git", "-C", self.tmp, "checkout", "-q", "-b", "inbox"], check=True)
            os.makedirs(os.path.join(self.tmp, "specs"), exist_ok=True)
            os.makedirs(os.path.join(self.tmp, "docs"), exist_ok=True)
            with open(os.path.join(self.tmp, "specs", "inbox.md"), "w", encoding="utf-8", newline="\n") as f:
                f.write(
                    "## REQ-001 — Pendiente\n- **Estado:** Pendiente\n\n"
                    "## REQ-002 — Cerrado\n- **Estado:** Cerrado\n"
                )
            with open(os.path.join(self.tmp, "docs", "BUGS.md"), "w", encoding="utf-8", newline="\n") as f:
                f.write("| ID | Tipo | Estado |\n|---|---|---|\n| BUG-001 | Bug real | Pendiente |\n| BUG-002 | Bug real | Cerrado |\n")
            subprocess.run(["git", "-C", self.tmp, "add", "specs/inbox.md", "docs/BUGS.md"], check=True)
            subprocess.run(["git", "-C", self.tmp, "commit", "-q", "-m", "inbox"], check=True)
            subprocess.run(["git", "-C", self.tmp, "push", "-q", "origin", "inbox"], check=True)
            subprocess.run(["git", "-C", self.tmp, "checkout", "-q", "-"], check=True)

            r_ok = self._correr("inbox", "--rama-inbox", "inbox")
            self.assertEqual(r_ok.returncode, 0, r_ok.stdout + r_ok.stderr)
            self.assertIn("req_sin_spec=1 bugs_sin_cierre=1", r_ok.stdout)
            self.assertIn("REQ-001", r_ok.stdout)
            self.assertIn("BUG-001", r_ok.stdout)
        finally:
            shutil.rmtree(remoto, ignore_errors=True)

    def test_cierre_resume_tareas_y_valida_slug(self):
        r_inv = self._correr("cierre", "../invalido")
        self.assertEqual(r_inv.returncode, 2)

        self._crear_spec(extras={
            "tasks.md": (
                "# Tareas\n\n"
                "## T1 — Primera · Responsable: Implementador\n- [x] Listo\n\n"
                "## T2 — Segunda · Responsable: Implementador\n- [ ] Pendiente\n\n"
                + ("Detalle de tareas. " * 6) + "\n"
            )
        })
        r_ok = self._correr("cierre", "demo-spec")
        self.assertEqual(r_ok.returncode, 0, r_ok.stdout + r_ok.stderr)
        self.assertIn("OK cierre demo-spec tareas=1/2 pendientes=1 dudas=0 privacidad=0", r_ok.stdout)
        self.assertIn("Pendientes: T2", r_ok.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
