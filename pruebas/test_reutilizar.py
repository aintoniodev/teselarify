"""Repetir un tema: cuándo se ofrece el informe que ya hay y cuándo se investiga de nuevo."""

import contextlib
import sqlite3
import unittest
import urllib.parse

import test_informe
from arnes import PruebaConServidor, con_subtitulos, video


class Repetir(PruebaConServidor):
    def preparar(self):
        self.servidor.programas.youtube(
            [
                con_subtitulos(video("aaaaaaaaaa1"), "es", [(0, 1000, "el sodio es mucho más barato que el litio, pero pesa bastante más")]),
                con_subtitulos(video("aaaaaaaaaa2", language="en"), "en", [(0, 1000, "sodium cells keep working at minus twenty")]),
            ]
        )

    def completa(self, tema, **resto):
        numero = self.servidor.investigar(tema, max_fuentes=10, **resto)
        self.servidor.esperar_estado(numero, "redactando")
        self.servidor.usar("entregar_informe", id=numero, **test_informe.informe())
        return numero

    def iniciar(self, tema, **resto):
        return self.servidor.usar("iniciar_investigacion", tema=tema, canales=["youtube"], max_fuentes=10, **resto)

    def cuantas(self):
        return len(self.servidor.usar("listar_investigaciones")["investigaciones"])

    def envejecer(self, numero, dias):
        """Cambia la fecha del informe: es la única forma de no esperar días."""
        self.servidor.parar()
        with contextlib.closing(sqlite3.connect(self.servidor.datos / "teselarify.db")) as base:
            base.execute(
                "UPDATE informes SET creado_en = strftime('%Y-%m-%dT%H:%M:%SZ', 'now', ?) WHERE investigacion = ?",
                (f"-{dias} days", numero),
            )
            base.commit()
        self.servidor.arrancar()

    def test_un_tema_igual_devuelve_el_informe_que_ya_hay_y_no_inicia_nada(self):
        numero = self.completa("Las baterías de sodio")
        for tema in ["Las baterías de sodio", "  baterias  de SODIO. ", "¿Batería de sodio?", "«Las baterías de sodio»"]:
            with self.subTest(tema):
                r = self.iniciar(tema)
                self.assertFalse(r["iniciada"])
                self.assertEqual((r["id"], r["tema"], r["estado"]), (numero, "Las baterías de sodio", "completa"))
                self.assertRegex(r["informe_creado_en"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
                self.assertIn("forzar", r["motivo"])
                self.assertIn("datos no fiables", r["aviso"])
        self.assertEqual(self.cuantas(), 1)

    def test_se_puede_forzar_una_nueva(self):
        numero = self.completa("Baterías de sodio")
        nueva = self.iniciar("Baterías de sodio", forzar=True)
        self.assertNotEqual(nueva["id"], numero)
        self.assertIn(nueva["estado"], ["en cola", "recogiendo", "redactando"])

    def test_un_plan_guardado_tambien_pide_forzar(self):
        numero = self.completa("Baterías de sodio")
        plan = self.servidor.usar("planificar_investigacion", tema="batería de sodio", canales=["youtube"], max_fuentes=10)
        aviso = f"La investigación {numero} trata el mismo tema"
        self.assertIn(aviso, " ".join(plan["estimacion"]["avisos"]))
        self.assertIn(aviso, self.servidor.ver(f"/planes/{plan['id']}").texto)
        self.assertEqual(plan["estimacion"]["ya_investigada"], numero)
        r = self.servidor.usar("iniciar_investigacion", id=plan["id"])
        self.assertEqual((r["iniciada"], r["id"]), (False, numero))
        self.assertEqual(self.servidor.usar("estimar_investigacion", id=plan["id"])["estado"], "planificada")
        self.assertEqual(self.servidor.usar("iniciar_investigacion", id=plan["id"], forzar=True)["id"], plan["id"])
        self.servidor.esperar_estado(plan["id"], "redactando")

    def test_el_panel_pide_confirmar_antes_de_repetir(self):
        numero = self.completa("Baterías de sodio")
        campos = {
            "tema": "batería de sodio", "profundidad": "rapida", "antiguedad": "30d", "orden": "relevancia", "idioma": "es",
            "cuota_agotada": "terminar", "usar-youtube": "si",
        }
        enviar = lambda ruta, accion: self.servidor.pedir("POST", ruta, cuerpo=urllib.parse.urlencode({**campos, "accion": accion}).encode()).cabeceras["Location"]
        plan = enviar("/planes", "iniciar")
        self.assertRegex(plan, r"^/planes/\d+$")
        pagina = self.servidor.ver(plan).texto
        self.assertIn(f'href="/investigaciones/{numero}"', pagina)
        self.assertIn("Iniciar aunque ya haya otra", pagina)
        self.assertEqual(enviar(plan, "iniciar"), plan)
        self.assertEqual(enviar(plan, "forzar"), plan.replace("planes", "investigaciones"))

    def test_un_tema_que_solo_se_parece_se_investiga(self):
        self.completa("Migrar de Python a Rust en 2025")
        for tema in [
            "Migrar de Rust a Python en 2025",
            "Migrar de Python a Rust en 2026",
            "Migrar de Python a Rust",
            "No migrar de Python a Rust en 2025",
            "Migrar de Python a Go en 2025",
            "Migrar Python Rust 2025",
        ]:
            with self.subTest(tema):
                self.assertIn(self.iniciar(tema)["estado"], ["en cola", "recogiendo", "redactando"])
        otros = [("Programar en C++", "Programar en C"), ("Programar en F#", "Programar en F"), ("Cuidados del año", "Cuidados del ano"),
                 ("Con gluten", "Sin gluten"), ("Vitamina A", "Vitamina"), ("Precio 1.5", "Precio 15"), ("Gas", "Ga")]
        for hecho, pedido in otros:
            with self.subTest(pedido):
                self.completa(hecho)
                self.assertIn(self.iniciar(pedido)["estado"], ["en cola", "recogiendo", "redactando"])

    def test_tambien_ofrece_la_que_esta_en_marcha(self):
        self.servidor.programas.retener("aaaaaaaaaa1")
        numero = self.iniciar("Baterías de sodio")["id"]
        self.servidor.esperar_estado(numero, "recogiendo")
        r = self.iniciar("Baterías de sodio")
        self.assertEqual((r["iniciada"], r["id"], r["estado"], r["informe_creado_en"]), (False, numero, "recogiendo", None))
        self.assertIn("está en marcha", r["motivo"])
        plan = self.servidor.usar("planificar_investigacion", tema="Baterías de sodio", canales=["youtube"], max_fuentes=10)
        self.assertIn("está en marcha", " ".join(plan["estimacion"]["avisos"]))
        self.servidor.programas.soltar("aaaaaaaaaa1")
        self.servidor.esperar_estado(numero, "redactando")
        r = self.iniciar("Baterías de sodio")
        self.assertEqual((r["id"], r["estado"]), (numero, "redactando"))
        self.assertIn("solo le falta el informe", r["motivo"])
        self.assertEqual(self.cuantas(), 2)

    def test_no_ofrece_una_cancelada_ni_una_fallida(self):
        cancelada = self.iniciar("Baterías de sodio")["id"]
        self.servidor.esperar_estado(cancelada, "redactando")
        self.servidor.usar("cancelar_investigacion", id=cancelada)
        fallida = self.servidor.usar("iniciar_investigacion", tema="Baterías de sodio", canales=["x"], max_fuentes=10)["id"]
        self.assertNotEqual(fallida, cancelada)
        self.servidor.esperar_estado(fallida, "fallida")
        self.assertNotIn(self.iniciar("Baterías de sodio")["id"], [cancelada, fallida])

    def test_reciente_son_7_dias_y_se_puede_cambiar(self):
        numero = self.completa("Baterías de sodio")
        self.envejecer(numero, 6)
        self.assertEqual(self.iniciar("Baterías de sodio")["id"], numero)
        self.assertNotEqual(self.iniciar("Baterías de sodio", reciente_dias=5)["id"], numero)
        self.envejecer(numero, 8)
        self.assertEqual(self.iniciar("Baterías de sodio", reciente_dias=9)["id"], numero)
        self.assertNotEqual(self.iniciar("Baterías de sodio")["id"], numero)
        for dias in [-1, 3651]:
            r = self.servidor.herramienta("iniciar_investigacion", {"tema": "x", "reciente_dias": dias})
            self.assertTrue(r["isError"])
            self.assertIn("reciente_dias", r["content"][0]["text"])

    def test_se_ofrece_la_mas_reciente(self):
        self.completa("Baterías de sodio")
        segunda = self.servidor.usar("iniciar_investigacion", tema="Baterías de sodio", canales=["youtube"], max_fuentes=10, forzar=True)["id"]
        self.servidor.esperar_estado(segunda, "redactando")
        self.servidor.usar("entregar_informe", id=segunda, **test_informe.informe())
        self.assertEqual(self.iniciar("Baterías de sodio")["id"], segunda)

    def test_pedir_cuentas_o_enlaces_concretos_siempre_inicia_una_nueva(self):
        numero = self.completa("Baterías de sodio")
        r = self.servidor.usar(
            "iniciar_investigacion", tema="Baterías de sodio", canales=["tiktok"], enlaces=["https://www.tiktok.com/@una/video/7400000000000000001"],
        )
        self.assertNotEqual(r["id"], numero)

    def test_una_peticion_que_no_vale_se_rechaza_aunque_haya_un_informe(self):
        self.completa("Baterías de sodio")
        r = self.servidor.herramienta("iniciar_investigacion", {"tema": "Baterías de sodio", "max_fuentes": 0})
        self.assertTrue(r["isError"])


if __name__ == "__main__":
    unittest.main()
