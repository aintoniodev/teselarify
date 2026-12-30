"""Papers de OpenAlex y arXiv: qué se recoge, qué se pide y qué pasa si uno de los dos falla."""

import json
import shlex
import sys
import time
import unittest

from arnes import RAIZ, PruebaConServidor, esperar_a, video


def dia(hace_dias):
    return time.strftime("%Y-%m-%d", time.gmtime(time.time() - hace_dias * 86400))


def de_openalex(n, titulo=None, autores=("Ada Inventada",), resumen="Un resumen", hace_dias=2, arxiv=None, **resto):
    """Un paper inventado, con la forma que da OpenAlex (recortada)."""
    indice = {}
    for posicion, palabra in enumerate(resumen.split()):
        indice.setdefault(palabra, []).append(posicion)
    lugares = [{"landing_page_url": f"https://doi.org/10.5555/oa.{n}"}]
    if arxiv:
        lugares.append({"landing_page_url": f"http://arxiv.org/abs/{arxiv}"})
    return {
        "id": f"https://openalex.org/W{n}",
        "doi": f"https://doi.org/10.5555/oa.{n}",
        "display_name": titulo or f"Paper {n} de OpenAlex",
        "publication_date": dia(hace_dias),
        "authorships": [{"author": {"display_name": a}} for a in autores],
        "cited_by_count": n,
        "language": "en",
        "abstract_inverted_index": indice,
        "locations": lugares,
        **resto,
    }


def de_arxiv(n, titulo=None, autores=("Blas Inventado",), resumen="Otro resumen", hace_dias=2, **resto):
    """Un paper inventado, con lo que el programa falso necesita para escribir su Atom."""
    return {
        "id": f"http://arxiv.org/abs/9901.{n:05d}v2",
        "titulo": titulo or f"Paper {n} de arXiv",
        "autores": list(autores),
        "resumen": resumen,
        "publicado": f"{dia(hace_dias)}T10:00:00Z",
        **resto,
    }


def poner_papers(programas, openalex=(), arxiv=(), modo_openalex="", modo_arxiv="", desde_pagina=1, cuota=(), paginas=None):
    """Pone un curl que contesta como OpenAlex y arXiv. `cuota` es lo que queda, el límite y los segundos.

    `paginas` son las de arxiv.org: ver `papers_falso.py`.
    """
    guion = programas.carpeta / "papers.json"
    guion.write_text(
        json.dumps(
            {
                "openalex": {"papers": list(openalex), "modo": modo_openalex, "desde_pagina": desde_pagina, "cuota": cuota},
                "arxiv": {"papers": list(arxiv), "modo": modo_arxiv},
                "paginas": paginas or {},
            }
        )
    )
    falso = [sys.executable, "-I", str(RAIZ / "pruebas" / "papers_falso.py"), str(guion), str(programas.carpeta / "curl.jsonl")]
    programas.poner("curl", f'exec {shlex.join(falso)} "$@"\n')


class ConPapers(PruebaConServidor):
    def papers(self, openalex=(), arxiv=(), **resto):
        poner_papers(self.servidor.programas, openalex, arxiv, **resto)

    def llamadas(self, sitio=""):
        registro = self.servidor.programas.carpeta / "curl.jsonl"
        if not registro.exists():
            return []
        return [c for c in map(json.loads, registro.read_text().splitlines()) if sitio in c["sitio"]]

    def recoger(self, estado="redactando", **peticion):
        """Investiga hasta el final y devuelve la investigación y sus fuentes."""
        numero = self.servidor.investigar(**{"tema": "sodium battery", "canales": ["papers"], **peticion})
        i = self.servidor.esperar_estado(numero, "redactando", "fallida", segundos=40)
        self.assertEqual(i["estado"], estado, i["motivo"])
        return i, self.servidor.usar("listar_fuentes", id=numero)["fuentes"]

    def comprobar_que_sigue_con_el_otro(self, modo, motivo):
        for caido, otro in (("OpenAlex", "arXiv"), ("arXiv", "OpenAlex")):
            with self.subTest(caido=caido):
                diez = range(1, 11)
                self.papers([de_openalex(n) for n in diez], [de_arxiv(n) for n in diez], **{f"modo_{caido.lower()}": modo})
                i, fuentes = self.recoger(max_fuentes=10)
                [canal] = i["canales"]
                self.assertEqual(canal["estado"], "activo")
                self.assertIn(caido, canal["motivo"])
                self.assertIn(motivo, canal["motivo"])
                self.assertNotIn(otro, canal["motivo"])
                self.assertTrue(all(otro in f["titulo"] for f in fuentes), fuentes)
                self.assertIn(motivo, self.servidor.ver(f"/investigaciones/{i['id']}").texto)


class Recoger(ConPapers):
    def test_recoge_papers_de_los_dos_sitios_con_su_resumen_marcado_como_resumen(self):
        self.papers(
            [
                de_openalex(
                    7,
                    "Sodium &amp; <i>hard</i> carbon",
                    ["Ada Uno", "Eva Dos", "Leo Tres", "Noa Cuatro", "Pau Cinco"],
                    "the sodium beats the lithium",
                )
            ],
            [de_arxiv(3, "Na$_3$ & more\n  cells", ["Blas Uno"], "First line\nsecond <line>", hace_dias=5)],
        )
        i, fuentes = self.recoger(max_fuentes=10)
        [canal] = i["canales"]
        self.assertEqual((canal["estado"], canal["recogidas"], canal["motivo"]), ("corto", 2, "Se recogieron 2 de 10 (0 descartadas, 0 con fallo). No hay más resultados."))
        self.assertEqual(
            fuentes[0],
            {
                "numero": 1,
                "canal": "papers",
                "titulo": "Sodium & hard carbon",
                "autor": "Ada Uno, Eva Dos, Leo Tres y 2 más",
                "enlace": "https://doi.org/10.5555/oa.7",
                "publicada_en": dia(2),
                "metricas": {"vistas": None, "me_gusta": None, "comentarios": None, "citas": 7},
                "duracion_s": None,
                "tipo_texto": "resumen",
                "idioma_texto": "en",
                "sin_texto": "",
                "ronda": 1,
            },
        )
        self.assertEqual(fuentes[1]["titulo"], "Na$_3$ & more cells")
        self.assertEqual(fuentes[1]["enlace"], "https://arxiv.org/abs/9901.00003")
        self.assertEqual(fuentes[1]["publicada_en"], f"{dia(5)}T10:00:00Z")
        self.assertEqual((fuentes[1]["tipo_texto"], fuentes[1]["metricas"]["citas"]), ("resumen", None))

        textos = [self.servidor.usar("leer_fuente", id=i["id"], numero=n)["tramos"] for n in (1, 2)]
        self.assertEqual(textos[0], [{"inicio_ms": None, "fin_ms": None, "texto": "the sodium beats the lithium"}])
        self.assertEqual([t["texto"] for t in textos[1]], ["First line second <line>"])
        ficha = self.servidor.ver(f"/investigaciones/{i['id']}/fuentes/1").texto
        self.assertIn("resumen (en)", ficha)
        self.assertIn("7 citas", ficha)
        self.assertNotIn("vistas", ficha)


    def test_pide_solo_las_palabras_del_tema_y_las_fechas(self):
        self.papers([de_openalex(1)], [de_arxiv(1)])
        i, _ = self.recoger(tema='Sodium-ion OR "solid (state)" & filter=x ñu', objetivo="Secreto", max_fuentes=10, antiguedad="7d")
        self.assertEqual(i["fuentes"], 2)
        [openalex] = self.llamadas("openalex")
        [arxiv] = self.llamadas("arxiv")
        # En minúsculas, «or» es una palabra más y no un operador.
        self.assertEqual(openalex["consulta"]["search.title_and_abstract"], "sodium ion or solid state filter x ñu")
        filtros = openalex["consulta"]["filter"].split(",")
        self.assertIn(f"from_publication_date:{dia(7)}", filtros)
        self.assertIn("is_retracted:false", filtros)
        palabras, fechas = arxiv["consulta"]["search_query"].split(" AND submittedDate:")
        self.assertEqual(
            palabras, " AND ".join(f"all:{p}" for p in ["sodium", "ion", "or", "solid", "state", "filter", "x", "ñu"])
        )
        self.assertTrue(fechas.startswith(f"[{dia(7).replace('-', '')}"))
        for llamada in (openalex, arxiv):
            junto = " ".join(llamada["argumentos"])
            self.assertNotIn("Secreto", junto)
            self.assertNotIn("mailto", junto)
            self.assertNotIn("@", junto)

    def test_sin_limite_de_antiguedad_no_filtra_por_fecha(self):
        self.papers([de_openalex(1, hace_dias=4000)], [de_arxiv(1, hace_dias=5000)])
        _, fuentes = self.recoger(antiguedad="todo")
        self.assertEqual(len(fuentes), 2)
        self.assertNotIn("publication_date:", self.llamadas("openalex")[0]["consulta"]["filter"])
        self.assertNotIn("submittedDate", self.llamadas("arxiv")[0]["consulta"]["search_query"])

    def test_descarta_lo_antiguo_aunque_llegue_en_la_busqueda(self):
        self.papers([de_openalex(1, hace_dias=9), de_openalex(2, hace_dias=6)], [de_arxiv(1, hace_dias=9)])
        i, fuentes = self.recoger(antiguedad="7d")
        self.assertEqual([f["titulo"] for f in fuentes], ["Paper 2 de OpenAlex"])
        self.assertEqual(i["canales"][0]["descartadas"], 2)

    def test_pide_varias_paginas_si_hacen_falta(self):
        self.papers([de_openalex(n) for n in range(1, 251)])
        i, fuentes = self.recoger(max_fuentes=230)
        self.assertEqual(i["fuentes"], 230)
        self.assertEqual([c["consulta"]["page"] for c in self.llamadas("openalex")], ["1", "2", "3"])
        self.assertEqual(fuentes[0]["titulo"], "Paper 1 de OpenAlex")

    def test_no_pide_a_arxiv_mas_de_una_vez_cada_tres_segundos(self):
        self.papers([de_openalex(1)], [de_arxiv(1)])
        self.recoger(max_fuentes=10)
        # Tampoco si se reinicia entre una y otra.
        self.servidor.parar()
        self.servidor.arrancar()
        self.recoger(max_fuentes=10)
        primera, segunda = self.llamadas("arxiv")
        self.assertGreaterEqual(segunda["hora"] - primera["hora"], 3)

    def test_solo_enlaza_a_sitios_conocidos_y_escapa_el_texto(self):
        malo = "<script>alert(1)</script>"
        self.papers(
            [
                de_openalex(1, malo, [malo], malo, doi="javascript:alert(1)"),
                de_openalex(2, doi='https://doi.org/10.5555/a"><b>?x#y'),
                de_openalex(3, doi=None, id="https://malo.example/W3"),
            ],
            [{**de_arxiv(1), "id": "javascript:alert(1)"}],
        )
        i, fuentes = self.recoger()
        self.assertEqual(
            [f["enlace"] for f in fuentes],
            ["https://openalex.org/W1", "https://doi.org/10.5555/a%22%3E%3Cb%3E%3Fx%23y"],
        )
        for ruta in (f"/investigaciones/{i['id']}", f"/investigaciones/{i['id']}/fuentes/1"):
            self.assertNotIn("<script>alert", self.servidor.ver(ruta).texto)

    def test_un_paper_sin_resumen_lo_dice(self):
        self.papers([de_openalex(1, abstract_inverted_index=None)])
        _, [fuente] = self.recoger()
        self.assertEqual((fuente["tipo_texto"], fuente["sin_texto"]), ("", "No se publica su resumen."))


class UnaSolaVez(ConPapers):
    def test_un_paper_que_esta_en_los_dos_sitios_aparece_una_vez(self):
        self.papers(
            [
                de_openalex(1, "Título de la revista", arxiv="9901.00001v1"),
                de_openalex(2, "Otro título", doi="https://doi.org/10.48550/arXiv.9901.00002"),
                de_openalex(3, "Tercero"),
                de_openalex(4, "Müller’s  Sodium—Ion <sub>Cells</sub>", ["Müller, Eva"]),
                de_openalex(5, "Mismo título", ["Ada Uno"]),
            ],
            [
                de_arxiv(1, "Título del borrador"),
                de_arxiv(2, "Uno distinto"),
                de_arxiv(3, "Como preprint", doi="10.5555/OA.3"),
                de_arxiv(4, "Muller's sodium-ion cells", ["E. Muller", "Otra Persona"]),
                de_arxiv(5, "Mismo título", ["Blas Dos"]),
            ],
        )
        i, fuentes = self.recoger(max_fuentes=20)
        self.assertEqual(i["fuentes"], 6)
        # El texto y el enlace son los de arXiv, que se puede abrir sin pagar; las citas, de OpenAlex.
        self.assertEqual(
            [(f["enlace"].rsplit("/", 1)[1], f["metricas"]["citas"]) for f in fuentes],
            [("9901.00001", 1), ("9901.00002", 2), ("9901.00003", 3), ("9901.00004", 4), ("oa.5", 5), ("9901.00005", None)],
        )
        self.assertEqual(fuentes[0]["titulo"], "Título del borrador")

    def test_une_las_versiones_que_solo_se_relacionan_a_traves_de_la_otra(self):
        self.papers(
            [
                de_openalex(1, "Borrador", doi="https://doi.org/10.48550/arxiv.9901.00009"),
                de_openalex(2, "Versión de la revista"),
            ],
            [de_arxiv(1, "Ajeno"), de_arxiv(2, "Ajeno también"), de_arxiv(9, "El nexo", doi="10.5555/oa.2")],
        )
        i, fuentes = self.recoger(max_fuentes=20)
        self.assertEqual(sorted(f["titulo"] for f in fuentes), ["Ajeno", "Ajeno también", "El nexo"])


class Fallos(ConPapers):
    def test_sigue_con_el_otro_si_uno_llega_cortado(self):
        self.comprobar_que_sigue_con_el_otro("cortado", "cortada")

    def test_sigue_con_el_otro_si_no_se_puede_conectar_con_uno(self):
        self.comprobar_que_sigue_con_el_otro("sin red", "Could not resolve host")

    def test_sigue_con_el_otro_si_uno_limita_las_peticiones(self):
        self.comprobar_que_sigue_con_el_otro("http:429:{}", "limitando")

    def test_sigue_con_el_otro_si_uno_da_un_error(self):
        self.comprobar_que_sigue_con_el_otro("http:500:<html>", "error 500")

    def test_explica_que_openalex_ha_gastado_el_uso_gratuito_del_dia(self):
        self.papers([], [de_arxiv(1)], modo_openalex='http:429:{"reason":"daily_budget"}')
        i, _ = self.recoger(max_fuentes=10)
        self.assertIn("uso gratuito de hoy", i["canales"][0]["motivo"])

    def test_explica_por_que_arxiv_rechaza_una_busqueda(self):
        self.papers([de_openalex(1)], [{**de_arxiv(1, "Error", resumen="Invalid query"), "id": "https://arxiv.org/api/errors"}])
        i, fuentes = self.recoger(max_fuentes=10)
        self.assertEqual(len(fuentes), 1)
        self.assertIn("Invalid query", i["canales"][0]["motivo"])

    def test_si_falla_a_mitad_conserva_las_paginas_que_ya_tenia(self):
        self.papers([de_openalex(n) for n in range(1, 251)], modo_openalex="sin red", desde_pagina=2)
        i, _ = self.recoger(max_fuentes=150)
        [canal] = i["canales"]
        self.assertEqual((canal["estado"], canal["recogidas"]), ("corto", 100))
        self.assertIn("Could not resolve host", canal["motivo"])
        self.assertIn("100 de 150", canal["motivo"])

    def test_si_fallan_los_dos_el_canal_falla_y_dice_los_dos_motivos(self):
        self.papers(modo_openalex="sin red", modo_arxiv="http:500:x")
        i, _ = self.recoger("fallida")
        self.assertEqual(i["canales"][0]["estado"], "fallido")
        self.assertIn("OpenAlex", i["motivo"])
        self.assertIn("arXiv", i["motivo"])

        self.servidor.programas.quitar("curl")
        i, _ = self.recoger("fallida")
        self.assertEqual(i["motivo"].count("curl no está instalado"), 1)

    def test_un_tema_sin_palabras_no_se_busca(self):
        self.papers([de_openalex(1)])
        i, _ = self.recoger("fallida", tema="¿?")
        self.assertIn("ninguna palabra", i["motivo"])
        self.assertEqual(self.llamadas(), [])


class Colgado(ConPapers):
    def preparar(self):
        self.servidor.espera = 3

    def test_sigue_con_el_otro_si_uno_no_contesta(self):
        self.comprobar_que_sigue_con_el_otro("colgado", "no contestó")


class ConOtrosCanales(ConPapers):
    def videos(self, cuantos, **resto):
        self.servidor.programas.youtube([video(f"aaaaaaaaa{n:02}", f"Vídeo {n}") for n in range(cuantos)], **resto)

    def repartidas(self, i):
        return {c["canal"]: (c["estado"], c["recogidas"]) for c in i["canales"]}

    def test_un_canal_que_falla_no_detiene_a_los_demas_y_su_parte_la_cubren_los_otros(self):
        sin_red = "error:ERROR: sin red"
        for canales in (["youtube", "papers"], ["papers", "youtube"]):
            with self.subTest("falla YouTube", canales=canales):
                self.videos(12, buscar=sin_red)
                self.papers([de_openalex(n) for n in range(1, 13)])
                i, _ = self.recoger(max_fuentes=10, canales=canales)
                self.assertEqual(self.repartidas(i), {"youtube": ("fallido", 0), "papers": ("activo", 10)})
            with self.subTest("fallan los papers", canales=canales):
                self.videos(12)
                self.papers(modo_openalex="sin red", modo_arxiv="sin red")
                i, fuentes = self.recoger(max_fuentes=10, canales=canales)
                self.assertEqual(self.repartidas(i), {"youtube": ("activo", 10), "papers": ("fallido", 0)})
                self.assertEqual([f["numero"] for f in fuentes], list(range(1, 11)))

    def test_la_parte_que_un_canal_da_a_medias_tambien_se_cubre(self):
        for canales in (["youtube", "papers"], ["papers", "youtube"]):
            with self.subTest(canales=canales):
                self.videos(12)
                self.papers([de_openalex(1)])
                i, _ = self.recoger(max_fuentes=10, canales=canales)
                self.assertEqual(self.repartidas(i), {"youtube": ("activo", 9), "papers": ("corto", 1)})

    def test_no_vuelve_a_un_canal_que_pidio_parar(self):
        self.videos(4)
        [guion] = self.servidor.programas.carpeta.glob("videos-*/aaaaaaaaa01.json")
        guion.write_text(json.dumps({**json.loads(guion.read_text()), "leer": "error:ERROR: HTTP Error 429: Too Many Requests"}))
        self.papers(modo_openalex="sin red", modo_arxiv="sin red")
        i, _ = self.recoger(max_fuentes=10, canales=["youtube", "papers"])
        self.assertEqual(self.repartidas(i), {"youtube": ("corto", 1), "papers": ("fallido", 0)})
        self.assertEqual(self.servidor.programas.veces_leido("aaaaaaaaa01"), 1)
        self.assertEqual(self.servidor.programas.veces_leido("aaaaaaaaa02"), 0)

    def test_tras_reiniciar_no_repite_la_busqueda_ni_olvida_el_aviso(self):
        self.videos(12)
        self.papers([de_openalex(1)], modo_arxiv="sin red")
        self.servidor.programas.retener("aaaaaaaaa01")
        numero = self.servidor.investigar(max_fuentes=10, canales=["papers", "youtube"])
        self.assertTrue(esperar_a(lambda: self.servidor.programas.veces_leido("aaaaaaaaa01"), 20))
        self.servidor.parar()
        self.servidor.programas.soltar("aaaaaaaaa01")
        self.servidor.arrancar()
        i = self.servidor.esperar_estado(numero, "redactando")
        self.assertEqual(self.repartidas(i), {"papers": ("corto", 1), "youtube": ("activo", 9)})
        self.assertIn("arXiv", i["canales"][0]["motivo"])
        self.assertEqual(len(self.llamadas()), 2)

    def test_busca_mas_en_el_canal_que_se_queda_sin_candidatas_antes_de_cargar_en_otro(self):
        # Los 70 primeros llevan un término excluido: la primera búsqueda no pasa de ahí.
        malos = [video(f"maloaaaaa{n:02}", f"Sorteo {n}") for n in range(70)]
        buenos = [video(f"buenoaaaa{n:02}", f"Vídeo {n}") for n in range(30)]
        self.servidor.programas.youtube(malos + buenos)
        # A YouTube le faltan 18: se reparten como en el plan, y los suyos salen de buscar más.
        self.papers([de_openalex(n) for n in range(1, 31)])
        por_canal = [{"canal": "papers", "fuentes": 2}, {"canal": "youtube", "fuentes": 18}]
        i, _ = self.recoger(max_fuentes=20, canales=["papers", "youtube"], por_canal=por_canal, excluidos=["sorteo"])
        self.assertEqual(self.repartidas(i), {"papers": ("activo", 4), "youtube": ("activo", 16)})

    def test_la_parte_de_un_canal_caido_se_reparte_como_en_el_plan(self):
        self.videos(40)
        self.papers([de_openalex(n) for n in range(1, 31)])
        por_canal = [{"canal": "papers", "fuentes": 2}, {"canal": "youtube", "fuentes": 8}, {"canal": "instagram", "fuentes": 10}]
        i, _ = self.recoger(max_fuentes=20, canales=["papers", "youtube", "instagram"], por_canal=por_canal)
        self.assertEqual({c: n for c, (_, n) in self.repartidas(i).items()}, {"papers": 4, "youtube": 16, "instagram": 0})


if __name__ == "__main__":
    unittest.main()
