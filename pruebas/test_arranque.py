"""Qué dice Teselarify cuando no puede arrancar."""

import contextlib
import sqlite3
import subprocess
import unittest

from arnes import BINARIO, Servidor


class Arranque(unittest.TestCase):
    def setUp(self):
        self.servidor = Servidor()
        self.addCleanup(self.servidor.borrar)

    def intentar(self, **cambios):
        return subprocess.run(
            [str(BINARIO)],
            env=self.servidor.entorno(**cambios),
            cwd=self.servidor.temporal,
            capture_output=True,
            text=True,
            timeout=15,
        )

    def test_rechaza_un_puerto_que_no_vale(self):
        for puerto in ["65536", "abc", "-1"]:
            with self.subTest(puerto=puerto):
                r = self.intentar(TESELARIFY_PUERTO=puerto)
                self.assertEqual(r.returncode, 1)
                self.assertIn("TESELARIFY_PUERTO", r.stderr)

    def test_rechaza_una_espera_que_no_vale(self):
        for espera in ["0", "abc", "3601"]:
            with self.subTest(espera=espera):
                r = self.intentar(TESELARIFY_ESPERA=espera)
                self.assertEqual(r.returncode, 1)
                self.assertIn("TESELARIFY_ESPERA", r.stderr)

    def test_avisa_si_el_puerto_esta_ocupado(self):
        self.servidor.arrancar()
        r = self.intentar(
            TESELARIFY_PUERTO=str(self.servidor.puerto),
            TESELARIFY_DATOS=str(self.servidor.temporal / "otros"),
        )
        self.assertEqual(r.returncode, 1)
        self.assertIn(f"el puerto {self.servidor.puerto} está ocupado", r.stderr)

    def test_dos_copias_no_comparten_la_carpeta_de_datos(self):
        self.servidor.arrancar()
        r = self.intentar()
        self.assertEqual(r.returncode, 1)
        self.assertIn("otra copia de Teselarify", r.stderr)
        self.assertEqual(self.servidor.ver("/api/investigaciones").estado, 200)

    def test_no_pisa_un_archivo_de_datos_que_no_entiende(self):
        self.servidor.datos.mkdir()
        archivo = self.servidor.datos / "teselarify.db"
        archivo.write_text("esto no es una base de datos\n" * 100)
        antes = archivo.read_bytes()
        r = self.intentar()
        self.assertEqual(r.returncode, 1)
        self.assertIn("teselarify.db", r.stderr)
        self.assertEqual(archivo.read_bytes(), antes)

    def test_no_abre_los_datos_de_una_version_mas_nueva(self):
        self.servidor.arrancar()
        self.servidor.parar()
        archivo = self.servidor.datos / "teselarify.db"
        with contextlib.closing(sqlite3.connect(archivo)) as base:
            base.execute("PRAGMA user_version = 99")
        antes = archivo.read_bytes()
        r = self.intentar()
        self.assertEqual(r.returncode, 1)
        self.assertIn("una versión más nueva de Teselarify", r.stderr)
        self.assertEqual(archivo.read_bytes(), antes)

    def test_sin_indicarla_guarda_los_datos_en_la_carpeta_del_usuario(self):
        self.servidor.datos = self.servidor.temporal / "casa/.local/share/teselarify"
        normal = self.servidor.entorno

        def sin_carpeta(**cambios):
            entorno = normal(**cambios)
            del entorno["TESELARIFY_DATOS"]
            return entorno

        self.servidor.entorno = sin_carpeta
        self.servidor.arrancar()
        self.assertTrue((self.servidor.datos / "teselarify.db").exists())


if __name__ == "__main__":
    unittest.main()
