"""El inicio, la lista y el resumen de un informe: de dónde salen sus cifras y qué dicen si no hay."""

import contextlib
import datetime
import html
import json
import re
import sqlite3
import unittest
import urllib.parse

from arnes import PruebaConServidor
from test_gemini import GRAFICA, UNO, ConGemini, cita, notas
from test_guia import guia, leccion
from test_informe import SODIO, Informes, informe
from test_panel_plan import Lector


def texto(pagina):
    """Lo que se lee, sin etiquetas ni saltos."""
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", pagina)).split())


def cifras(pagina):
    """Las cifras grandes de una página, por su nombre."""
    pares = re.findall(r"<dt>(.*?)</dt><dd><strong>(.*?)</strong>(.*?)</dd>", pagina, re.S)
    return {nombre: (valor, texto(detalle)) for nombre, valor, detalle in pares}


def columnas(pagina):
    return re.findall(r'<li title="([^:"]+): (\d+) fuentes">', pagina)


class Vacio(PruebaConServidor):
    def test_lo_primero_es_como_empezar_y_no_hay_cifras_inventadas(self):
        pagina = self.servidor.ver("/").texto
        self.assertLess(pagina.index('action="/planes/nuevo"'), pagina.index('action="/estudios"'))
        self.assertLess(pagina.index('action="/buscar"'), pagina.index("Todavía no hay investigaciones"))
        self.assertEqual((cifras(pagina), columnas(pagina)), ({}, []))
        self.assertIn("Todavía no hay investigaciones", self.servidor.ver("/investigaciones").texto)

    def test_si_no_se_puede_leer_lo_guardado_lo_dice(self):
        with contextlib.closing(sqlite3.connect(self.servidor.datos / "teselarify.db")) as base:
            base.execute("ALTER TABLE investigaciones RENAME TO otra")
            base.commit()
        for ruta in ("/", "/investigaciones"):
            with self.subTest(ruta=ruta):
                r = self.servidor.ver(ruta)
                self.assertEqual(r.estado, 500)
                self.assertIn("No se pudo leer lo guardado", texto(r.texto))
                self.assertIn('<nav', r.texto)


class Inicio(Informes):
    def test_las_cifras_salen_de_lo_guardado_y_cuadran_con_lo_demas(self):
        uno, _ = self.recogida(), self.recogida(tema="Otro tema")
        self.servidor.usar("entregar_informe", id=uno, **informe())
        self.servidor.usar("planificar_investigacion", tema="Un plan", canales=["youtube"])
        self.servidor.usar("entregar_guia", id=uno, numero=1, **guia_corta(SODIO))
        pagina = self.servidor.ver("/").texto
        c = cifras(pagina)
        self.assertEqual({k: v[0] for k, v in c.items()}, {"Investigaciones": "2", "Informes": "1", "Fuentes recogidas": "6", "Vídeos vistos": "0", "Guías": "1"})
        self.assertIn("1 plan sin iniciar", c["Investigaciones"][1])
        recogidas = sum(self.servidor.usar("consultar_investigacion", id=n)["fuentes"] for n in (1, 2))
        self.assertEqual(recogidas, 6)
        self.assertEqual(sum(int(n) for _, n in columnas(pagina)), 6)
        self.assertEqual(len(columnas(pagina)), 12)
        self.assertIn("YouTube 6 100 % · en 2", texto(pagina))
        self.assertIn("Reddit 0 desactivado", texto(pagina))
        self.assertIn("Papers 0 sin fuentes", texto(pagina))
        # Los últimos, con su estado.
        ultimo = texto(pagina[pagina.index("<h2>Lo último") : pagina.index("<h2>Para seguir")])
        self.assertRegex(ultimo, r"Un plan Plan guardado, sin iniciar.*Otro tema Fuentes recogidas; falta el informe 3 de 10 fuentes.*Completa")

    def test_lo_antiguo_se_agrupa_por_meses_y_lo_que_no_cabe_se_dice(self):
        self.recogida(), self.recogida(tema="Otro"), self.recogida(tema="Tercero")
        self.servidor.parar()
        hoy = datetime.datetime.now(datetime.timezone.utc)
        with sqlite3.connect(self.servidor.datos / "teselarify.db") as db:
            for numero, dias in ((1, 800), (2, 150)):
                fecha = (hoy - datetime.timedelta(days=dias)).strftime("%Y-%m-%dT%H:%M:%SZ")
                db.execute("UPDATE investigaciones SET iniciada_en = ? WHERE id = ?", (fecha, numero))
        db.close()
        self.servidor.arrancar()
        pagina = self.servidor.ver("/").texto
        self.assertIn("Fuentes por mes", pagina)
        self.assertIn("Antes de eso hay 3 más", pagina)
        self.assertEqual([int(n) for _, n in columnas(pagina) if n != "0"], [3, 3])
        self.assertEqual(cifras(pagina)["Fuentes recogidas"][0], "9")

    def test_una_sugerencia_rellena_el_plan_y_no_inicia_nada(self):
        numero = self.recogida()
        malo = '"><script>alert(1)</script> & más'
        siguientes = [
            {"tema": malo, "motivo": "Nadie lo mide\ny + 100 %"},
            {"tema": "las baterías de sodio", "motivo": "Ya está hecha"},
            {"tema": "Reciclaje", "motivo": "Falta"},
        ]
        self.servidor.usar("entregar_informe", id=numero, **informe(siguientes=siguientes))
        pagina = self.servidor.ver("/").texto
        self.assertNotIn("<script>alert", pagina)
        rutas = [html.unescape(r) for r in re.findall(r'href="(/planes/nuevo\?[^"]*)"', pagina)]
        self.assertEqual(len(rutas), 2)
        self.assertIn(rutas[0], html.unescape(self.servidor.ver(f"/investigaciones/{numero}").texto))
        plan = self.servidor.ver(rutas[0])
        self.assertNotIn("<script>alert", plan.texto)
        campos = dict(Lector(plan.texto).campos)
        self.assertEqual((campos["tema"], campos["objetivo"]), (malo, siguientes[0]["motivo"]))
        self.assertEqual((campos["profundidad"], campos["usar-youtube"]), ("normal", "si"))
        self.assertEqual(len(self.servidor.ver("/api/investigaciones").json["investigaciones"]), 1)

        # Al guardar su plan deja de proponerse.
        self.servidor.usar("planificar_investigacion", tema="Reciclaje", canales=["youtube"])
        self.assertEqual(len(re.findall(r'href="/planes/nuevo\?', self.servidor.ver("/").texto)), 1)

    def test_la_direccion_del_plan_recorta_lo_que_no_cabe(self):
        largo = urllib.parse.urlencode({"tema": "ñ" * 300, "objetivo": "é" * 500})
        campos = dict(Lector(self.servidor.ver(f"/planes/nuevo?{largo}").texto).campos)
        self.assertLessEqual(len(campos["tema"].encode()), 510)

    def test_una_sugerencia_muy_larga_tambien_se_puede_abrir(self):
        numero = self.recogida()
        self.servidor.usar("entregar_informe", id=numero, **informe(siguientes=[{"tema": "ñ" * 900, "motivo": "é" * 9000}]))
        [ruta] = re.findall(r'href="(/planes/nuevo\?[^"]*)"', self.servidor.ver("/").texto)
        plan = self.servidor.ver(html.unescape(ruta))
        self.assertEqual(plan.estado, 200)
        self.assertTrue(dict(Lector(plan.texto).campos)["objetivo"].startswith("ééé"))

    def test_la_lista_se_filtra_por_tema_y_va_por_paginas(self):
        for n in range(52):
            self.servidor.usar("planificar_investigacion", tema=f"Plan número {n}", canales=["youtube"])
        self.servidor.usar("planificar_investigacion", tema="Energía eólica", canales=["youtube"])
        temas = lambda r: re.findall(r"<strong>([^<]*)</strong></a>", self.servidor.ver(r).texto)
        primera = self.servidor.ver("/investigaciones").texto
        self.assertIn("53 guardadas", primera)
        siguiente = html.unescape(re.search(r'href="([^"]*)" rel="next"', primera)[1])
        self.assertEqual((len(temas("/investigaciones")), temas(siguiente)), (50, ["Plan número 2", "Plan número 1", "Plan número 0"]))
        self.assertEqual(temas("/investigaciones?texto=EOLICA"), ["Energía eólica"])
        self.assertIn("Ninguna", self.servidor.ver("/investigaciones?texto=nada").texto)
        self.assertIn("Ver todo lo guardado (53)", self.servidor.ver("/").texto)


class Resumen(Informes):
    def test_resume_el_informe_con_lo_que_hay_guardado(self):
        numero = self.recogida()
        self.servidor.usar("entregar_informe", id=numero, **informe())
        pagina = self.servidor.ver(f"/investigaciones/{numero}").texto
        c = cifras(pagina)
        self.assertEqual(c["Fuentes recogidas"], ("3", "de 10 pedidas"))
        self.assertEqual(c["Fuentes citadas"], ("2", "el 67 % de las recogidas"))
        self.assertEqual(c["Citas"][0], "9")
        self.assertEqual(c["Vídeos vistos"], ("0", ""))
        self.assertRegex(c["Duración"][0], r"^\d+ (s|min)$")
        todo = texto(pagina)
        self.assertIn("YouTube 3 fuentes, 100 % · 2 citadas · 1 sin texto", todo)
        self.assertIn("Se recogieron 7 fuentes menos de las pedidas.", todo)
        self.assertIn("Una fuente no tiene texto", todo)
        self.assertIn("Gemini : No consta ninguna petición.", todo)
        self.assertNotIn("OpenAlex", todo)
        [recuento] = [x["recuento"] for x in self.servidor.usar("leer_informe", id=numero)["informe"]["consenso"]]
        self.assertIn(f"El sodio ya sirve {recuento['menciones']} {recuento['origenes']} {recuento['sin_confirmar']}", todo)
        # Cada enlace del resumen y del índice lleva a algo que está en la página.
        for ancla in set(re.findall(r'''href=["']#([^"']+)["']''', pagina)):
            self.assertRegex(pagina, rf'''id=["']{ancla}["']''')

    def test_sin_consenso_lo_dice(self):
        numero = self.recogida()
        self.servidor.usar("entregar_informe", id=numero, **informe(consenso=[]))
        self.assertIn("no recoge ningún consenso", self.servidor.ver(f"/investigaciones/{numero}").texto)


class ResumenConVideos(ConGemini):
    def test_cuenta_los_videos_vistos_y_la_cuota_que_gastaron(self):
        self.gemini({UNO: [notas(GRAFICA)]})
        numero = self.servidor.investigar(max_fuentes=10, videos=1)
        self.servidor.esperar_estado(numero, "redactando", segundos=30)
        [fuente] = self.servidor.usar("listar_fuentes", id=numero)["fuentes"]
        visual = {"hallazgo": "x", "por_que_importa": "x", "citas": [cita(1, GRAFICA[1])]}
        vacio = {k: [] for k in ("acciones", "playbook", "consenso", "contrarias", "sintesis", "siguientes")}
        self.entregar(numero, visual, vacio)
        pagina = self.servidor.ver(f"/investigaciones/{numero}").texto
        self.assertEqual(cifras(pagina)["Vídeos vistos"], ("1", f"{fuente['duracion_s'] // 60} min de vídeo"))
        self.assertIn("Gemini : 1 petición y 1 min de vídeo. 6500 tokens.", texto(pagina))
        self.assertEqual(cifras(self.servidor.ver("/").texto)["Vídeos vistos"][0], "1")

    def entregar(self, numero, visual, vacio):
        # El vídeo inventado no tiene subtítulos: se guarda el informe como quedaría.
        self.servidor.parar()
        citada = {**visual["citas"][0], "numero": 1}
        contenido = {"veredicto": {"texto": "x", "citas": []}, **vacio, "visuales": [{**visual, "citas": [citada]}]}
        with sqlite3.connect(self.servidor.datos / "teselarify.db") as db:
            db.execute("INSERT INTO informes VALUES (?, '2099-01-01T00:00:00Z', ?)", (numero, json.dumps(contenido)))
            db.execute("UPDATE investigaciones SET estado = 'completa' WHERE id = ?", (numero,))
        db.close()
        self.servidor.arrancar()


def guia_corta(suya):
    return guia(
        idea_central={"texto": "Compensa.", "citas": [suya]}, lecciones=[leccion(1, citas=[suya])], por_que_menos="Es corta.", cifras=[], trampas=[]
    )


if __name__ == "__main__":
    unittest.main()
