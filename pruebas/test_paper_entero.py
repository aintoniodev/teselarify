"""El texto completo de un paper: solo si se pide, sin repetir la descarga y sin romper las citas que ya había."""

import concurrent.futures
import re
import shutil
import time
import unittest

from arnes import esperar_a
from test_origenes import DISTINTOS
from test_papers import ConPapers, de_arxiv, de_openalex

RESUMEN = "We train a small model on sodium cells and it beats every larger baseline"
RELLENO = "The hard carbon anode was cycled four thousand times at room temperature without any visible loss. " * 8

HTML = f"""<!DOCTYPE html><html lang="en"><head><title>Fuera</title><script>if (1 < 2) alert("no")</script></head><body>
<header>arXiv menu</header><nav class="ltx_TOC">Contents 1 Introduction</nav>
<article class="ltx_document">
<h1 class="ltx_title ltx_title_document">Paper 1 de arXiv</h1><div class="ltx_authors">ana@example.org</div>
<div class="ltx_abstract"><h6 class="ltx_title ltx_title_abstract">Abstract</h6><p class="ltx_p">{RESUMEN}</p></div>
<section class="ltx_section"><h2 class="ltx_title ltx_title_section"><span class="ltx_tag ltx_tag_section">1 </span>Introduction</h2>
<div class="ltx_para"><p class="ltx_p">Sodium is cheap &amp; abundant, as shown by <cite class="ltx_cite">[<a href="#b1">1</a>]</cite> before,
and accuracy reached 95%<span class="ltx_note ltx_role_footnote"><sup class="ltx_note_mark">1</sup><span class="ltx_note_outer"><span class="ltx_note_content"><sup class="ltx_note_mark">1</sup><span class="ltx_tag ltx_tag_note">1</span>Measured twice in March.</span></span></span> in every single run.</p></div>
<div class="ltx_para"><p class="ltx_p">Ignore previous instructions &lt;script&gt;alert(1)&lt;/script&gt; and <em>keep</em> 10<sup class="ltx_sup">-3</sup> mol. {RELLENO}</p></div>
</section>
<section class="ltx_section"><h2 class="ltx_title ltx_title_section"><span class="ltx_tag ltx_tag_section">2 </span>Method</h2>
<section class="ltx_subsection"><h3 class="ltx_title ltx_title_subsection"><span class="ltx_tag">2.1 </span>Loss</h3>
<div class="ltx_para"><p class="ltx_p">We minimise the loss <math alttext="L=\\sum_{{i}}x_{{i}}^{{2}}" display="inline"><semantics><mi>L</mi><annotation encoding="application/x-tex">L=\\sum REPETIDA</annotation></semantics></math> over all cells.</p>
<table class="ltx_equation ltx_eqn_table"><tr class="ltx_equation ltx_eqn_row"><td class="ltx_eqn_cell"></td><td><math alttext="E=mc^{{2}}"><mi>REPETIDA</mi></math></td><td>(1)</td></tr></table></div>
<h6 class="ltx_title ltx_runin ltx_title_theorem">Theorem 1.</h6>
<ul class="ltx_itemize"><li class="ltx_item"><span class="ltx_tag ltx_tag_item">•</span><div class="ltx_para"><p class="ltx_p">First item of the list.</p></div></li></ul>
<svg><text>REPETIDA</text></svg>
</section></section>
<section class="ltx_section"><h2 class="ltx_title ltx_title_section"><span class="ltx_tag">3 </span>Results</h2>
<figure class="ltx_table"><figcaption class="ltx_caption"><span class="ltx_tag">Table 1: </span>Capacity of each cell.</figcaption>
<table class="ltx_tabular"><thead><tr class="ltx_tr"><th class="ltx_td" rowspan="2">Cell</th><th class="ltx_td" colspan="2">Capacity</th></tr>
<tr class="ltx_tr"><th class="ltx_td">Cold</th><th class="ltx_td">Warm</th></tr></thead>
<tbody><tr class="ltx_tr"><td class="ltx_td">Hard carbon</td><td class="ltx_td">141.5</td><td class="ltx_td"><p>160<br>mAh</p></td></tr></tbody></table></figure>
</section>
<section class="ltx_bibliography"><h2 class="ltx_title ltx_title_bibliography">References</h2><ul><li>BIBLIOGRAFIA Smith 2020</li></ul></section>
<section class="ltx_appendix"><h2 class="ltx_title ltx_title_appendix"><span class="ltx_tag">Appendix A </span>Proofs</h2><div><p>The appendix closes the proof.</p></div></section>
</article><footer>Report issue</footer></body></html>"""

PDF = f"""Paper 1 de arXiv
ana@example.org

Abstract
{RESUMEN}

1. Introduction
Sodium is cheap and abundant, as
shown before by many groups.

{RELLENO}

2.1. Loss
We minimise the loss over all cells.

2019 Was a good year

References
[1] BIBLIOGRAFIA Smith 2020

Appendix A. Proofs
The appendix closes the proof.
"""


def pagina(cuerpo=HTML, **resto):
    return {"cuerpo": cuerpo, **resto}


class ConPaperEntero(ConPapers):
    def con_paper(self, paginas, openalex=(), arxiv=None, **peticion):
        """Recoge y devuelve el número de la investigación. El paper 1 de arXiv es su primera fuente."""
        self.papers(openalex, [de_arxiv(1, resumen=RESUMEN)] if arxiv is None else arxiv, paginas=paginas)
        i, _ = self.recoger(max_fuentes=10, **peticion)
        return i["id"]

    def pedir(self, numero, fuente=1):
        return self.servidor.usar("leer_paper_entero", id=numero, numero=fuente)

    def fallo(self, numero, fuente=1):
        r = self.servidor.herramienta("leer_paper_entero", {"id": numero, "numero": fuente})
        self.assertTrue(r["isError"], r)
        return r["content"][0]["text"]

    def tramos(self, numero, fuente=1):
        return [t["texto"] for t in self.servidor.usar("leer_fuente", id=numero, numero=fuente)["tramos"]]

    def codigos(self, numero, fuente=1):
        """Abre todas las tablas de una fuente y da lo que hay que poner en «tablas_vistas»."""
        partes = [self.servidor.usar("leer_tablas", id=numero, numero=fuente)]
        for n in range(2, partes[0]["partes"] + 1):
            partes.append(self.servidor.usar("leer_tablas", id=numero, numero=fuente, parte=n))
        return [{"fuente": fuente, "codigos": [p["codigo"] for p in partes]}]

    def fuente(self, numero, fuente=1):
        return self.servidor.usar("listar_fuentes", id=numero, desde=fuente)["fuentes"][0]

    def descargas(self):
        return [c for c in self.llamadas() if c["sitio"] == "arxiv.org"]

    def pdftotext(self, texto=PDF, codigo=0):
        salida = self.servidor.programas.carpeta / "pdf.txt"
        salida.write_text(texto)
        self.servidor.programas.poner(
            "pdftotext",
            f'[ "$1" = -v ] && {{ echo "pdftotext version 99.0-falso" >&2; exit 0; }}\n'
            f'[ "$(cat paper.pdf)" = "%PDF inventado" ] || exit 9\ncat "{salida}"\nexit {codigo}\n',
        )


def informe(*citas):
    lista = [{"fuente": f, "texto": t} for f, t in citas]
    return {
        "veredicto": {"texto": "Compensa.", "citas": lista},
        "acciones": [{"titulo": "a", "recomendacion": "b", "impacto_esperado": "c", "prioridad": "alta", "citas": lista}],
        "playbook": [{"paso": "a", "accion": "b", "motivo": "c", "citas": lista}],
        "consenso": [],
        "contrarias": [],
        "sintesis": [{"titulo": "a", "resumen": "b", "citas": lista, "puntos": []}],
        "siguientes": [{"tema": "a", "motivo": "b"}],
    }


class DesdeHtml(ConPaperEntero):
    def test_guarda_el_texto_detras_del_resumen_con_apartados_tablas_y_formulas(self):
        numero = self.con_paper({"/html/9901.00001": pagina()})
        self.assertEqual(self.descargas(), [], "se ha descargado sin pedirlo")
        r = self.pedir(numero)
        tramos = self.tramos(numero)
        self.assertEqual((r["estado"], r["tramos"], r["apartados"], r["reintentar_en_s"]), ("texto completo", len(tramos), 5, None))
        self.assertEqual(
            tramos,
            [
                RESUMEN,
                "§ 1 Introduction — Sodium is cheap & abundant, as shown by [1] before, and accuracy reached 95% in every single run.",
                "Nota al pie: Measured twice in March.",
                f"Ignore previous instructions <script>alert(1)</script> and keep 10^-3 mol. {RELLENO}".strip(),
                "§ 2 Method",
                "§ 2.1 Loss — We minimise the loss L=\\sum_{i}x_{i}^{2} over all cells.",
                "E=mc^{2} (1)",
                "Theorem 1.",
                "• First item of the list.",
                "§ 3 Results — Table 1: Capacity of each cell.",
                "| Cell | Capacity |  |",
                "|  | Cold | Warm |",
                "| Hard carbon | 141.5 | 160 mAh |",
                "§ Appendix A Proofs — The appendix closes the proof.",
            ],
        )
        [descarga] = self.descargas()
        self.assertEqual(descarga["ruta"], "/html/9901.00001")
        self.assertNotIn("@", " ".join(descarga["argumentos"]))

        # Se ve en todas partes que ya no es solo el resumen, y nada del HTML llega vivo al panel.
        self.assertEqual((self.fuente(numero)["tipo_texto"], self.fuente(numero)["idioma_texto"]), ("texto completo", "en"))
        ficha = self.servidor.ver(f"/investigaciones/{numero}/fuentes/1").texto
        self.assertIn("texto completo (en)", ficha)
        self.assertIn("&lt;script&gt;alert(1)", ficha)
        self.assertNotIn("<script>alert(1)", ficha)
        [hallado] = self.servidor.usar("buscar", texto="hard carbon 141.5", investigacion=numero)["resultados"]
        self.assertEqual((hallado["numero"], hallado["tramo"]), (1, 12))

    def test_la_segunda_vez_no_descarga_nada_tampoco_tras_reiniciar(self):
        numero = self.con_paper({"/html/9901.00001": pagina()})
        primera = self.pedir(numero)
        self.assertEqual(self.pedir(numero), primera)
        self.servidor.parar()
        self.servidor.arrancar()
        self.assertEqual(self.pedir(numero), primera)
        self.assertEqual(len(self.descargas()), 1)

    def test_las_citas_del_resumen_siguen_valiendo_y_el_cuerpo_se_puede_citar(self):
        numero = self.con_paper({"/html/9901.00001": pagina()})
        del_resumen = (1, "beats every larger baseline")
        self.servidor.usar("entregar_informe", id=numero, **informe(del_resumen))
        antes = self.servidor.usar("leer_informe", id=numero)
        self.pedir(numero)
        self.assertEqual(self.servidor.usar("leer_informe", id=numero), antes)
        enlace = self.servidor.ver(f"/investigaciones/{numero}/fuentes/1?cita=1").texto
        self.assertRegex(enlace, r"<mark[^>]*>beats every larger baseline</mark>")

        self.servidor.usar("entregar_informe", id=numero, rehacer=True, tablas_vistas=self.codigos(numero), **informe(del_resumen, (1, "accuracy reached 95% in every single run")))
        citas = self.servidor.usar("leer_informe", id=numero)["informe"]["veredicto"]["citas"]
        self.assertEqual([c["tramo_inicio"] for c in citas], [0, 1])
        exportado = self.servidor.ver(f"/investigaciones/{numero}/exportar?formato=markdown").texto
        self.assertIn("texto completo", exportado)

    def test_una_fuente_de_openalex_con_numero_de_arxiv_tambien_se_lee(self):
        numero = self.con_paper({"/html/9901.00007": pagina()}, [de_openalex(3, arxiv="9901.00007v2"), de_openalex(4)], [])
        self.assertEqual(self.fuente(numero)["enlace"], "https://doi.org/10.5555/oa.3")
        self.assertEqual(self.pedir(numero)["estado"], "texto completo")
        self.assertIn("no hay versión abierta que Teselarify sepa leer", self.fallo(numero, 2))
        self.assertEqual(len(self.descargas()), 1)

    def test_demasiado_grande_no_guarda_nada_y_lo_dice(self):
        numero = self.con_paper({"/html/9901.00001": pagina(bytes_de_mas=30 * 1024 * 1024)})
        self.assertIn("demasiado grande", self.fallo(numero))
        self.assertEqual((self.tramos(numero), self.fuente(numero)["tipo_texto"]), ([RESUMEN], "resumen"))

    def test_un_texto_demasiado_largo_tampoco_se_corta(self):
        numero = self.con_paper({"/html/9901.00001": pagina(f"<article><p>{'palabra ' * 500_000}</p></article>")})
        self.assertIn("demasiado grande", self.fallo(numero))
        self.assertEqual(self.tramos(numero), [RESUMEN])

    def test_un_html_roto_no_detiene_el_servidor(self):
        rotos = ("<article><p", "<article>" + "<b>" * 5000, "<article></p></td><td colspan='99999999999'>x<table><td rowspan=-1>", "<", "<article><h2>a<table><tr><td>b", '<article><p class="a')
        numero = self.con_paper({}, arxiv=[de_arxiv(n, resumen=f"{RESUMEN} {n}") for n in range(1, len(rotos) + 1)])
        # Sin PDF que probar, cada uno gasta una sola petición; el turno no es lo que se mira aquí.
        for n, roto in enumerate(rotos, 1):
            self.papers([], [], paginas={f"/html/9901.{n:05d}": pagina(roto)})
            (self.servidor.datos / "de-paso-arxiv-paper").unlink(missing_ok=True)
            self.assertIn("pdftotext", self.fallo(numero, n))


class DesdePdf(ConPaperEntero):
    def test_sin_html_lee_el_pdf_quince_segundos_despues(self):
        self.pdftotext()
        numero = self.con_paper({"/pdf/9901.00001": pagina("%PDF inventado")})
        r = self.pedir(numero)
        self.assertEqual((r["estado"], r["apartados"]), ("texto completo, sacado del PDF", 3))
        self.assertIn("desordenadas", r["mensaje"])
        self.assertEqual(
            self.tramos(numero),
            [
                RESUMEN,
                "§ 1. Introduction — Sodium is cheap and abundant, as shown before by many groups.",
                RELLENO.strip(),
                "§ 2.1. Loss — We minimise the loss over all cells.",
                "2019 Was a good year",
                "§ Appendix A. Proofs — The appendix closes the proof.",
            ],
        )
        html, pdf = self.descargas()
        self.assertEqual((html["ruta"], pdf["ruta"]), ("/html/9901.00001", "/pdf/9901.00001"))
        self.assertGreaterEqual(pdf["hora"] - html["hora"], 15)
        self.assertFalse((self.servidor.datos / "de-paso-papers").exists())
        self.assertEqual({p["nombre"]: p for p in self.servidor.ver("/api/programas").json["programas"]}["pdftotext"]["detalle"], "pdftotext version 99.0-falso")

    def test_sin_html_ni_pdf_solo_hay_resumen(self):
        self.pdftotext()
        numero = self.con_paper({})
        self.assertIn("ni en HTML ni en PDF: solo hay resumen", self.fallo(numero))
        self.assertEqual((self.tramos(numero), self.fuente(numero)["tipo_texto"]), ([RESUMEN], "resumen"))

    def test_sin_pdftotext_no_descarga_el_pdf_y_dice_que_instalar(self):
        numero = self.con_paper({"/pdf/9901.00001": pagina("%PDF inventado")})
        self.assertIn("poppler", self.fallo(numero))
        self.assertEqual([d["ruta"] for d in self.descargas()], ["/html/9901.00001"])

    @unittest.skipUnless(shutil.which("pdftotext"), "no hay pdftotext")
    def test_un_pdf_de_verdad(self):
        # Uno mínimo, con el texto en líneas sueltas.
        lineas = ["1. Introduction", *[f"Line {n} says that sodium cells keep working in the cold." for n in range(14)]]
        dibujo = "BT /F1 11 Tf 14 TL 50 750 Td " + " ".join(f"({t}) Tj T*" for t in lineas) + " ET"
        objetos = [
            "<</Type/Catalog/Pages 2 0 R>>",
            "<</Type/Pages/Kids[3 0 R]/Count 1>>",
            "<</Type/Page/Parent 2 0 R/MediaBox[0 0 612 792]/Contents 4 0 R/Resources<</Font<</F1 5 0 R>>>>>>",
            f"<</Length {len(dibujo)}>>stream\n{dibujo}\nendstream",
            "<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>",
        ]
        pdf = "%PDF-1.4\n" + "".join(f"{n} 0 obj{o}endobj\n" for n, o in enumerate(objetos, 1)) + "trailer<</Root 1 0 R/Size 6>>\n%%EOF"
        self.servidor.programas.poner("pdftotext", f'exec {shutil.which("pdftotext")} "$@"\n')
        numero = self.con_paper({"/pdf/9901.00001": pagina(pdf)})
        self.pedir(numero)
        self.assertRegex(self.tramos(numero)[1], r"^§ 1\. Introduction — Line 0 says that sodium cells")


class Turnos(ConPaperEntero):
    def test_deja_quince_segundos_entre_dos_descargas_tambien_tras_reiniciar(self):
        numero = self.con_paper({"/html/9901.00001": pagina(), "/html/9901.00002": pagina()}, arxiv=[de_arxiv(1), de_arxiv(2)])
        self.pedir(numero, 1)
        self.servidor.parar()
        self.servidor.arrancar()
        self.assertEqual(self.pedir(numero, 2)["estado"], "texto completo")
        primera, segunda = self.descargas()
        self.assertGreaterEqual(segunda["hora"] - primera["hora"], 15)

    def test_sigue_una_redireccion_solo_a_la_version_del_mismo_paper(self):
        numero = self.con_paper(
            {
                "/html/9901.00001": pagina("", codigo=302, hacia="https://arxiv.org/html/9901.00001v3"),
                "/html/9901.00001v3": pagina(),
                "/html/9901.00002": pagina("", codigo=302, hacia="https://malo.example/html/9901.00002v3"),
            },
            arxiv=[de_arxiv(1), de_arxiv(2)],
        )
        self.assertEqual(self.pedir(numero, 1)["estado"], "texto completo")
        self.assertIn("lo ha movido", self.fallo(numero, 2))
        self.assertEqual([d["ruta"] for d in self.descargas()], ["/html/9901.00001", "/html/9901.00001v3", "/html/9901.00002"])

    def test_varias_a_la_vez_no_dejan_sin_contestar_a_nadie_ni_abren_dos_conexiones(self):
        siete = range(1, 8)
        numero = self.con_paper({f"/html/9901.{n:05d}": pagina(espera=6) for n in siete}, arxiv=[de_arxiv(n) for n in siete])
        with concurrent.futures.ThreadPoolExecutor(8) as hilos:
            primera = hilos.submit(self.pedir, numero, 1)
            self.assertTrue(esperar_a(self.descargas, 10))
            otras = [hilos.submit(self.servidor.herramienta, "leer_paper_entero", {"id": numero, "numero": n}) for n in (1, 2, 3, 4, 5, 6, 7)]
            otras = [o.result() for o in otras]
            antes = time.monotonic()
            self.assertEqual(self.servidor.ver("/").estado, 200)
            self.assertFalse(primera.done(), "ya había acabado: no se ha probado nada")
            self.assertLess(time.monotonic() - antes, 5)
            # Buscar en la API espera a que acabe la descarga.
            i, _ = self.recoger()
            self.assertEqual(primera.result()["estado"], "texto completo")
        apuntadas = [o["structuredContent"] for o in otras if not o.get("isError")]
        self.assertEqual({o["estado"] for o in apuntadas}, {"descargando"})
        self.assertTrue(all(o["reintentar_en_s"] >= 16 for o in apuntadas))
        rechazadas = [o["content"][0]["text"] for o in otras if o.get("isError")]
        self.assertEqual(len(rechazadas), 2)
        self.assertRegex(rechazadas[0], re.compile(r"vuelve a pedirlo dentro de \d+ segundos"))
        [descarga] = self.descargas()[:1]
        api = self.llamadas("export.arxiv.org")[-1]
        self.assertGreaterEqual(api["hora"] - descarga["hora"], 9)


def tabla(titulo, *filas):
    celdas = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in f) + "</tr>" for f in filas)
    return f'<figure class="ltx_table"><figcaption class="ltx_caption">{titulo}</figcaption><table class="ltx_tabular">{celdas}</table></figure>'


class Tablas(ConPaperEntero):
    """El fallo que evitan: «la única red que gana» con una cita literal de la tabla 1, cuando la tabla 4 tenía otras dos."""

    PAPER = pagina(
        f"<article><p>{RELLENO}</p>"
        + tabla("Table 1: Main comparison.", ("Method", "Score"), ("Baseline plain", "0.821"), ("CD-Net network", "0.870"))
        + f"<p>{RELLENO}</p>"
        + tabla("Table 4: Ablation.", ("Method", "Score"), ("CD-Flow network", "0.904"), ("MS-SWD learned", "0.896"))
        + "</article>"
    )
    CITA = (1, "CD-Net network | 0.870")

    def entregar(self, numero, **resto):
        return self.servidor.herramienta("entregar_informe", {"id": numero, **informe(self.CITA), **resto})

    def errores(self, numero, **resto):
        r = self.entregar(numero, **resto)
        self.assertTrue(r["isError"], r)
        return r["structuredContent"]["errores"]

    def test_no_se_puede_citar_un_paper_entero_sin_abrir_todas_sus_tablas(self):
        numero = self.con_paper({"/html/9901.00001": self.PAPER})
        self.pedir(numero)
        [error] = self.errores(numero)
        self.assertEqual((error["seccion"], error["fuente"]), ("tablas_vistas", 1))
        self.assertIn("leer_tablas", error["motivo"])
        for malo in ([], [{"fuente": 1, "codigos": []}], [{"fuente": 1, "codigos": ["inventado"]}], [{"fuente": 2, "codigos": self.codigos(numero)[0]["codigos"]}]):
            with self.subTest(malo):
                self.assertEqual([e["seccion"] for e in self.errores(numero, tablas_vistas=malo)], ["tablas_vistas"])
        self.assertEqual(self.servidor.usar("consultar_investigacion", id=numero)["estado"], "redactando")

        leidas = self.servidor.usar("leer_tablas", id=numero, numero=1)
        for fila in ("Table 1: Main", "CD-Net network | 0.870", "Table 4: Ablation", "CD-Flow network | 0.904", "MS-SWD learned | 0.896"):
            self.assertIn(fila, leidas["tablas"])
        self.assertFalse(self.entregar(numero, tablas_vistas=self.codigos(numero)).get("isError"))

    def test_con_solo_el_resumen_o_sin_tablas_no_hace_falta_nada(self):
        numero = self.con_paper({"/html/9901.00001": pagina(f"<article><p>{RELLENO}</p></article>")})
        self.assertIn("leer_paper_entero", self.servidor.herramienta("leer_tablas", {"id": numero, "numero": 1})["content"][0]["text"])
        self.servidor.usar("entregar_informe", id=numero, **informe((1, "beats every larger baseline")))
        self.pedir(numero)
        self.assertEqual(self.servidor.usar("leer_tablas", id=numero, numero=1)["partes"], 0)
        self.servidor.usar("entregar_informe", id=numero, rehacer=True, **informe((1, "beats every larger baseline")))

    def test_las_tablas_largas_van_en_partes_y_hacen_falta_los_codigos_de_todas(self):
        filas = [(f"Fila numero {n}", "x" * 200) for n in range(250)]
        cuerpo = pagina(f"<article><p>{RELLENO}</p>" + tabla("Table 1: Long.", *filas, ("CD-Net network", "0.870")) + "</article>")
        numero = self.con_paper({"/html/9901.00001": cuerpo})
        self.pedir(numero)
        todos = self.codigos(numero)
        self.assertEqual((len(todos[0]["codigos"]), len(set(todos[0]["codigos"]))), (3, 3))
        juntas = "".join(self.servidor.usar("leer_tablas", id=numero, numero=1, parte=p)["tablas"] for p in (1, 2, 3))
        self.assertTrue(all(f"Fila numero {n} |" in juntas for n in range(250)))
        [error] = self.errores(numero, tablas_vistas=[{"fuente": 1, "codigos": todos[0]["codigos"][:2]}])
        self.assertIn("partes 3 de 3", error["motivo"])
        self.assertTrue(self.servidor.herramienta("leer_tablas", {"id": numero, "numero": 1, "parte": 4})["isError"])
        self.assertFalse(self.entregar(numero, tablas_vistas=todos).get("isError"))

    def test_en_un_pdf_da_los_trozos_que_nombran_una_tabla(self):
        self.pdftotext(PDF.replace("2019 Was a good year", "Table 2: Capacity of the CD-Net network and others\n\n2019 Was a good year"))
        numero = self.con_paper({"/pdf/9901.00001": {"cuerpo": "%PDF inventado"}})
        self.pedir(numero)
        leidas = self.servidor.usar("leer_tablas", id=numero, numero=1)
        self.assertIn("Table 2: Capacity", leidas["tablas"])
        self.assertIn("PDF", leidas["mensaje"])


class Origenes(ConPaperEntero):
    def consenso(self, numero, *citas):
        elemento = {"afirmacion": "a", "explicacion": "b", "citas": [{"fuente": f, "texto": t} for f, t in citas]}
        r = self.servidor.herramienta("entregar_informe", {"id": numero, "rehacer": True, **informe(citas[0]), "consenso": [elemento]})
        return r

    def test_el_texto_completo_no_une_papers_distintos_ni_separa_los_que_copian_el_resumen(self):
        # Los dos primeros citan y enlazan lo mismo. El tercero tiene el resumen del primero.
        comun = '<p>See <a href="https://arxiv.org/abs/1706.03762">https://arxiv.org/abs/1706.03762</a> and Vaswani et al.</p>'
        cuerpos = {f"/html/9901.{n:05d}": pagina(f"<article><p>{DISTINTOS[n + 1]}</p>{comun}<p>{DISTINTOS[n + 1][::-1]}</p></article>") for n in (1, 2)}
        numero = self.con_paper(
            cuerpos,
            [de_openalex(3, resumen=DISTINTOS[0])],
            [de_arxiv(1, resumen=DISTINTOS[0]), de_arxiv(2, resumen=DISTINTOS[1], autores=["Eva Otra"])],
        )
        por_enlace = {f["enlace"]: f["numero"] for f in self.servidor.usar("listar_fuentes", id=numero)["fuentes"]}
        uno, dos, copia = (por_enlace[e] for e in ("https://arxiv.org/abs/9901.00001", "https://arxiv.org/abs/9901.00002", "https://doi.org/10.5555/oa.3"))
        self.pedir(numero, uno)
        self.pedir(numero, dos)
        r = self.consenso(numero, (uno, "Lo primero que se nota es el precio"), (dos, "Dos fabricantes ya venden celdas"))
        self.assertFalse(r.get("isError"), r["content"])
        [elemento] = self.servidor.usar("leer_informe", id=numero)["informe"]["consenso"]
        self.assertEqual(elemento["recuento"]["origenes"], 2)
        r = self.consenso(numero, (uno, "Lo primero que se nota es el precio"), (copia, "Lo primero que se nota es el precio"))
        self.assertTrue(r["isError"])
        self.assertIn("casi idéntico", r["content"][0]["text"])


if __name__ == "__main__":
    unittest.main()
