"""Que el informe se lea sin esfuerzo: el orden, las acciones en su pregunta, el hilo y el resaltado por significado."""

import re

from test_informe import SODIO, Informes, informe
from test_panel_navegador import CONTRASTE, ConNavegador
from test_rondas import PREGUNTAS

ACCION = {"titulo": "Pide precios", "recomendacion": "Compara dos celdas solo si pesan igual", "impacto_esperado": "Ahorra un 12 % con LFP-X2", "prioridad": "alta", "citas": [SODIO]}
SUELTA = {**ACCION, "titulo": "Mide el frío"}
ENTRADAS = [
    {"seccion": "preguntas", "parte_de": "veredicto", "texto": "El veredicto deja abiertas estas dudas."},
    {"seccion": "consenso", "parte_de": "acciones-1", "texto": "Pedir precios se apoya en lo que comparten las fuentes."},
]
OBJETIVO = "Decidir si compensa poner baterías de sodio en una casa.\nParte 1: el precio.\nParte 2: cuánto duran de verdad."
CLASES = ("nombre", "cifra", "limite", "accion")


class Agrupado(Informes):
    def entregado(self, objetivo=OBJETIVO, **cambios):
        numero = self.recogida(objetivo=objetivo)
        self.servidor.usar("entregar_informe", id=numero, **informe(**{"preguntas": PREGUNTAS, "acciones": [SUELTA, {**ACCION, "pregunta": 1}], **cambios}))
        return numero

    def pagina(self, numero, resto=""):
        return self.servidor.ver(f"/investigaciones/{numero}{resto}").texto

    def en_orden(self, pagina, *trozos):
        sitios = [pagina.find(t) for t in trozos]
        self.assertNotIn(-1, sitios, trozos)
        self.assertEqual(sitios, sorted(sitios), trozos)

    def test_cada_accion_va_en_su_pregunta_y_las_demas_aparte(self):
        numero = self.entregado()
        pagina = self.pagina(numero)
        self.en_orden(pagina, "id=\"preguntas-1\"", "acciones-2", "id=\"preguntas-2\"", "<h2>Otras acciones</h2>", "Mide el frío")
        self.assertEqual(pagina.count("<span class='r-accion'>Pide precios</span>"), 1)
        for formato, titulo in [("html", "<h2>Otras acciones</h2>"), ("markdown", "## Otras acciones")]:
            texto = self.pagina(numero, f"/exportar?formato={formato}")
            texto = texto[texto.find("<main>") + 1:]
            self.en_orden(texto, PREGUNTAS[0]["pregunta"], "Pide precios", PREGUNTAS[1]["pregunta"], titulo, "Mide el frío")
        # Las citas se numeran como se leen.
        guardado = self.servidor.usar("leer_informe", id=numero)["informe"]
        self.assertLess(guardado["acciones"][1]["citas"][0]["numero"], guardado["preguntas"][1]["citas"][0]["numero"])
        self.assertGreater(guardado["acciones"][0]["citas"][0]["numero"], guardado["preguntas"][1]["citas"][0]["numero"])

    def test_si_todas_tienen_pregunta_no_queda_una_seccion_vacia(self):
        numero = self.entregado(acciones=[{**ACCION, "pregunta": 2}])
        for texto in (self.pagina(numero), self.pagina(numero, "/exportar?formato=html")):
            self.assertNotIn("id=\"acciones\"", texto)
            self.assertNotIn("#acciones'", texto)
            self.assertIn("Pide precios", texto)

    def test_una_pregunta_que_no_existe_se_rechaza(self):
        numero = self.recogida()
        for pregunta, cuantas in [(4, PREGUNTAS), (-1, PREGUNTAS), (1, [])]:
            [error] = self.rechazado(numero, informe(preguntas=cuantas, acciones=[{**ACCION, "pregunta": pregunta}]))
            self.assertEqual((error["seccion"], error["elemento"]), ("acciones", 1))
            self.assertIn("No existe la pregunta", error["motivo"])

    def test_las_entradas_enlazan_con_la_parte_de_la_que_vienen(self):
        numero = self.entregado(entradas=ENTRADAS)
        for texto in (self.pagina(numero), self.pagina(numero, "/exportar?formato=html")):
            self.assertRegex(texto, r"El veredicto deja abiertas estas dudas\. <a href='#veredicto'>Veredicto</a>")
            self.assertRegex(texto, r"<a href='#acciones-1'>Acción: Mide el frío</a>")
            for ancla in set(re.findall(r'''href=["']#([^"']+)["']''', texto)):
                self.assertRegex(texto, rf'''id=["']{ancla}["']''')
        self.assertIn("estas dudas", self.pagina(numero, "/exportar?formato=markdown"))

    def test_una_entrada_mal_puesta_se_rechaza(self):
        numero = self.recogida()
        for entradas, motivo in [
            ([{**ENTRADAS[0], "parte_de": "acciones-9"}], "No existe la parte"),
            ([{**ENTRADAS[0], "parte_de": "preguntas-1"}], "otra sección"),
            ([{**ENTRADAS[0], "seccion": "resumen"}], "tiene que ser una de estas"),
            ([{**ENTRADAS[0], "texto": " "}], "Falta «texto»"),
            ([ENTRADAS[0], ENTRADAS[0]], "ya tiene entrada"),
        ]:
            with self.subTest(motivo):
                [error] = self.rechazado(numero, informe(preguntas=PREGUNTAS, entradas=entradas))
                self.assertEqual(error["seccion"], "entradas")
                self.assertIn(motivo, error["motivo"])

    def test_lo_primero_es_el_veredicto_y_como_se_hizo_va_detras(self):
        numero = self.entregado()
        pagina = self.pagina(numero)
        self.en_orden(pagina, "<summary>Qué se quería saber</summary>", 'id="veredicto"', 'id="preguntas"', 'id="siguientes"', 'id="resumen"', 'class="recorrido"', 'id="canales"')
        html = self.pagina(numero, "/exportar?formato=html")
        self.en_orden(html, "<summary>Qué se quería saber</summary>", 'id="veredicto"', 'id="huecos"', "No incluye los textos completos")
        # Uno corto no estorba: se ve sin desplegar.
        self.assertNotIn("Qué se quería saber", self.pagina(self.entregado(objetivo="Decidir")))

    def test_marca_cada_clase_y_nunca_las_citas(self):
        texto = "Cuesta 3,5 euros y un 12 % menos con LFP-X2, solo si no hiela. Un solo vendedor, IMPORTANTE, en https://a.es/B2C <b>x</b>"
        # Texto de sobra para no pasar del 15 %.
        relleno = "Todo lo demás son palabras corrientes que no llevan ninguna marca porque hablan de cosas normales " * 20
        numero = self.entregado(sintesis=[{"titulo": "Coste", "resumen": texto, "citas": [SODIO], "puntos": [{"texto": relleno, "citas": [SODIO]}]}])
        for pagina in (self.pagina(numero), self.pagina(numero, "/exportar?formato=html")):
            for clase, trozo in [("cifra", "3,5"), ("cifra", "12 %"), ("nombre", "LFP-X2"), ("limite", "solo si"), ("limite", "no")]:
                self.assertIn(f"<span class='r-{clase}'>{trozo}</span>", pagina)
            self.assertIn("Un solo vendedor, IMPORTANTE, en https://a.es/B2C &lt;b&gt;x&lt;/b&gt;", pagina)
            self.assertIn("<span class='r-accion'>Pide precios</span>", pagina)
            for citado in re.findall(r"<q .*?</q>", pagina, re.S):
                self.assertNotIn("r-", re.sub(r"<q [^>]*>", "", citado))

    def test_si_hay_demasiado_que_marcar_sobran_las_cifras(self):
        numero = self.entregado(sintesis=[{"titulo": "Coste", "resumen": "10 20 30 40 50 60 70 80 90 " * 9, "citas": [SODIO], "puntos": []}])
        pagina = self.pagina(numero)
        self.assertNotIn("r-cifra", pagina)
        self.assertIn("r-accion", pagina)


class EnPantalla(ConNavegador):
    def test_el_veredicto_cabe_sin_bajar_y_las_clases_se_distinguen_sin_color(self):
        numero = self.recogida(objetivo=OBJETIVO)
        # Tan largo como el mayor de los de verdad.
        largo = ("El sodio compensa en una casa con LFP-X2 si dura 10 años, pero no en un piso, donde pesa más de lo que ahorra y ocupa un sitio que hace falta para otras cosas. " * 5).strip()
        self.servidor.usar("entregar_informe", id=numero, **informe(preguntas=PREGUNTAS, acciones=[{**ACCION, "pregunta": 1}], veredicto={"texto": largo, "citas": [SODIO]}))
        ruta = f"/investigaciones/{numero}"
        for tema in ("light", "dark"):
            self.n.pestana(1440, 900, tema)
            self.ir(ruta)
            self.assertLess(self.n.js("await document.fonts.ready; return document.querySelector('#veredicto > p').getBoundingClientRect().bottom"), 900)
            self.assertEqual(self.n.js(CONTRASTE), [])
            estilos = self.n.js(f"""return {list(CLASES)}.map((c) => {{ const e = document.querySelector(".r-" + c), s = getComputedStyle(e), p = getComputedStyle(e.parentElement);
              return [s.fontFamily !== p.fontFamily, s.fontWeight !== p.fontWeight, s.textDecorationStyle === "dotted", getComputedStyle(e, "::before").content !== "none"].join() }})""")
            self.assertEqual(len(set(estilos)), 4)
            self.assertNotIn("false,false,false,false", estilos)
            # La letra ancha es solo para títulos.
            self.assertEqual(self.n.js("""return [...document.querySelectorAll("main *")].filter((e) => getComputedStyle(e).fontFamily.includes("Ancha") && !e.closest("h1, h2, h3, h4, legend")).map((e) => e.outerHTML.slice(0, 80))"""), [])

    def test_el_indice_ensena_las_preguntas_senala_donde_se_va_y_en_el_movil_no_tapa_el_veredicto(self):
        numero = self.recogida(objetivo=OBJETIVO)
        self.servidor.usar("entregar_informe", id=numero, **informe(preguntas=PREGUNTAS))
        ruta = f"/investigaciones/{numero}"
        visible = """return document.querySelector(".indice a").checkVisibility({ contentVisibilityAuto: true })"""
        self.n.pestana(1440, 900)
        self.ir(ruta)
        self.assertTrue(self.n.js(visible))
        self.assertEqual(self.n.js("""return [...document.querySelectorAll(".indice .dentro a")].map((e) => e.textContent)"""), [p["pregunta"] for p in PREGUNTAS])
        ahora = """return [...document.querySelectorAll(".indice [aria-current]")].map((e) => e.hash)"""
        self.assertEqual(self.n.js(ahora), ["#veredicto"])
        self.assertEqual(self.n.js("""document.getElementById("preguntas-2").scrollIntoView(); await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))); """ + ahora), ["#preguntas-2"])
        self.n.pestana(390, 844)
        self.ir(ruta)
        self.assertFalse(self.n.js(visible))
        self.assertLess(self.n.js("""return document.querySelector("#veredicto").getBoundingClientRect().top"""), 844)
        self.assertTrue(self.n.js("""document.querySelector(".indice summary").click(); await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))); """ + visible))
