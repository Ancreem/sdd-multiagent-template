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


if __name__ == "__main__":
    unittest.main(verbosity=2)
