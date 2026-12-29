"""Los filtros de una investigación: qué se pide a cada canal, qué se descarta y qué no se puede cumplir."""

import json
import unittest
import urllib.parse

from arnes import PruebaConServidor, con_subtitulos, video
from redes_falsas import (
    instagram_codigo,
    instagram_enlace,
    instagram_lista,
    instagram_reel,
    instagram_tema,
    poner_navegador,
    poner_red,
    tiktok_busqueda,
    tiktok_clave,
    tiktok_cuenta,
    tiktok_video,
)
from test_papers import de_arxiv, de_openalex, poner_papers

UNO, DOS, TRES, CUATRO, CINCO = (f"aaaaaaaaaa{n}" for n in range(1, 6))


class ConFiltros(PruebaConServidor):
    def recoger(self, *canales, **resto):
        numero = self.servidor.investigar(**{"canales": list(canales), "max_fuentes": 10, **resto})
        i = self.servidor.esperar_estado(numero, "redactando", "fallida")
        fuentes = self.servidor.usar("listar_fuentes", id=numero)["fuentes"]
        return i, [f["enlace"].rsplit("=" if "youtube" in f["enlace"] else "/", 1)[1] for f in fuentes]

    def descartes(self, i, canal=0):
        return {d["motivo"]: d["cuantas"] for d in i["canales"][canal]["descartes"]}

    def busqueda(self):
        [direccion] = [a[-1] for a in self.servidor.programas.llamadas() if "/results?" in a[-1]]
        return {k: v[0] for k, v in urllib.parse.parse_qs(urllib.parse.urlsplit(direccion).query).items()}

    def pedido_a_papers(self):
        registro = self.servidor.programas.carpeta / "curl.jsonl"
        lineas = [json.loads(linea) for linea in registro.read_text().splitlines()] if registro.exists() else []
        return {c["sitio"]: c["consulta"] for c in lineas}


class YouTube(ConFiltros):
    def test_los_terminos_excluidos_van_en_la_busqueda_y_se_descarta_lo_que_se_cuele(self):
        self.servidor.programas.youtube(
            [
                video(UNO, "Curso de TRÁDING hoy"),
                video(DOS, "Baterías", channel="Trading Pro"),
                # Ni una parte de una palabra ni lo que se dice en el vídeo cuentan.
                con_subtitulos(video(TRES, "Tradings"), "es", [(0, 1, "esto no es trading")]),
                video(CUATRO, "Vendo sodio aquí mismo"),
            ]
        )
        i, claves = self.recoger("youtube", excluidos=["trading", "sodio aquí"], tema="baterias")
        self.assertEqual(self.busqueda()["search_query"], 'baterias -"trading" -"sodio aquí"')
        self.assertEqual(claves, [TRES])
        self.assertEqual(
            self.descartes(i), {"Lleva el término excluido «trading».": 2, "Lleva el término excluido «sodio aquí».": 1}
        )
        # Lo que se ve en el título se descarta sin leer el vídeo.
        self.assertEqual([self.servidor.programas.veces_leido(c) for c in (UNO, DOS, TRES, CUATRO)], [0, 1, 1, 0])
        panel = self.servidor.ver(f"/investigaciones/{i['id']}").texto
        self.assertIn("Lleva el término excluido «trading». (2)", panel)

    def test_descarta_otros_idiomas_y_la_poca_interaccion(self):
        self.servidor.programas.youtube(
            [
                video(UNO, language="es-419"),
                video(DOS, language="en"),
                con_subtitulos(video(TRES, language=None), "es-orig", [(0, 1, "hola")], automaticos=True),
                video(CUATRO, language=None),
                video(CINCO, like_count=20, comment_count=None),
            ]
        )
        i, claves = self.recoger("youtube", idioma_fuentes="es", interaccion_minima=39)
        self.assertEqual(claves, [UNO, TRES])
        self.assertEqual(
            self.descartes(i),
            {
                "Está en otro idioma (en).": 1,
                "No se sabe en qué idioma está.": 1,
                "Tiene menos interacción que la mínima.": 1,
            },
        )

    def test_ordena_por_interaccion_o_por_fecha(self):
        lista = [video(c) for c in (UNO, DOS, TRES, CUATRO)]
        busqueda = [
            {"id": UNO, "view_count": 5, "timestamp": 1_900_000_000},
            {"id": DOS, "view_count": 50, "timestamp": 1_900_000_009},
            {"id": TRES},
            {"id": CUATRO, "view_count": 20, "timestamp": 1_900_000_099},
        ]
        for orden, esperado, filtro in [
            ("relevancia", [UNO, DOS, TRES, CUATRO], "EgQIBBAB"),
            ("interaccion", [DOS, CUATRO, UNO, TRES], "CAMSBAgEEAE="),
            ("recientes", [CUATRO, DOS, UNO, TRES], "EgQIBBAB"),
        ]:
            with self.subTest(orden):
                self.servidor.programas.registro.unlink(missing_ok=True)
                self.servidor.programas.youtube(lista, busqueda=busqueda)
                _, claves = self.recoger("youtube", orden=orden)
                self.assertEqual(claves, esperado)
                self.assertEqual(self.busqueda()["sp"], filtro)

    def test_una_cuenta_con_muchas_vistas_no_tapa_las_busquedas(self):
        famosos = [f"famosa{n:05}" for n in range(12)]
        entradas = [{"id": c, "view_count": 10**6 - n} for n, c in enumerate(famosos)]
        self.servidor.programas.youtube(
            [video(c) for c in (*famosos, UNO, DOS, TRES)],
            busqueda=[{"id": UNO, "view_count": 5}, {"id": DOS, "view_count": 90}, {"id": TRES, "view_count": 7}],
            cuentas={"famosa": entradas},
        )
        _, claves = self.recoger("youtube", orden="interaccion", cuentas=[{"canal": "youtube", "cuenta": "famosa"}])
        self.assertEqual(claves[:6], [famosos[0], DOS, famosos[1], TRES, famosos[2], UNO])

    def test_recoge_cuentas_y_videos_propios(self):
        propio, antiguo, de_ana, de_blas, buscado = UNO, DOS, TRES, CUATRO, CINCO
        self.servidor.programas.youtube(
            [
                video(propio, "Trading"),
                video(antiguo, hace_dias=900, language="en", like_count=0, comment_count=0),
                *(video(c) for c in (de_ana, de_blas, buscado)),
            ],
            busqueda=[{"id": buscado}, {"id": de_ana}],
            cuentas={"ana-lab": [{"id": de_ana}], "blas": [{"id": de_blas}]},
        )
        i, claves = self.recoger(
            "youtube",
            cuentas=[{"canal": "youtube", "cuenta": c} for c in ("@Ana-Lab", "blas", "noexiste")],
            enlaces=[f"https://youtu.be/{propio}?t=3", f"https://m.youtube.com/watch?app=x&v={antiguo}&t=1s"],
            # Los propios entran siempre: los has elegido.
            excluidos=["trading"],
            idioma_fuentes="es",
            interaccion_minima=1,
            orden="recientes",
        )
        self.assertEqual(claves, [propio, antiguo, de_ana, de_blas, buscado])
        [falta] = i["faltan"]
        self.assertIn("@noexiste", falta["titulo"])
        self.assertIn("404", falta["motivo"])

    def test_rechaza_enlaces_y_cuentas_que_no_valen(self):
        for argumentos, motivo in [
            ({"enlaces": ["https://www.youtube.com/@ana"]}, "publicación"),
            ({"enlaces": ["https://www.youtube.com/watch?list=x"]}, "publicación"),
            ({"enlaces": ["https://www.youtube.com/watch?v=--exec"]}, "publicación"),
            ({"enlaces": ["https://youtube.com.malo.example/watch?v=aaaaaaaaaa1"]}, "dominio"),
            ({"cuentas": [{"canal": "youtube", "cuenta": "a/../b"}]}, "no es un nombre"),
        ]:
            with self.subTest(argumentos=str(argumentos)):
                r = self.servidor.herramienta("iniciar_investigacion", {"tema": "Sodio", **argumentos})
                self.assertTrue(r.get("isError"), r)
                self.assertIn(motivo, r["content"][0]["text"])


class Papers(ConFiltros):
    def test_pide_los_filtros_a_cada_sitio_y_dice_lo_que_no_se_puede(self):
        poner_papers(
            self.servidor.programas,
            [de_openalex(3), de_openalex(1), de_openalex(9), de_openalex(5, resumen="es sobre litio y sodio")],
            [de_arxiv(1)],
        )
        i, claves = self.recoger(
            "papers", tema="sodium battery", orden="interaccion", interaccion_minima=1000, idioma_fuentes="en", excluidos=["Litio y"]
        )
        self.assertEqual(claves, ["oa.9", "oa.3", "oa.1", "9901.00001"])
        self.assertEqual(self.descartes(i), {"Lleva el término excluido «Litio y».": 1})
        pedido = self.pedido_a_papers()
        openalex, arxiv = pedido["api.openalex.org"], pedido["export.arxiv.org"]
        self.assertEqual(openalex["search.title_and_abstract"], 'sodium battery NOT "litio y"')
        self.assertIn("language:en", openalex["filter"].split(","))
        self.assertEqual(openalex["sort"], "cited_by_count:desc")
        self.assertTrue(arxiv["search_query"].endswith(' ANDNOT all:"litio y"'), arxiv)
        motivo = i["canales"][0]["motivo"]
        self.assertIn("la interacción mínima no se aplica", motivo)
        self.assertIn("arXiv no las da", motivo)

    def test_en_otro_idioma_no_se_pregunta_a_arxiv(self):
        poner_papers(self.servidor.programas, [de_openalex(1, language="es"), de_openalex(2)], [de_arxiv(1)])
        i, claves = self.recoger("papers", idioma_fuentes="es", orden="recientes")
        self.assertEqual(claves, ["oa.1"])
        self.assertEqual(self.descartes(i), {"Está en otro idioma (en).": 1})
        pedido = self.pedido_a_papers()
        self.assertEqual(list(pedido), ["api.openalex.org"])
        self.assertEqual(pedido["api.openalex.org"]["sort"], "publication_date:desc")
        self.assertIn("en arXiv no se busca", i["canales"][0]["motivo"])

    def test_varias_busquedas_se_juntan_y_no_se_insiste_a_un_sitio_caido(self):
        poner_papers(self.servidor.programas, [de_openalex(n) for n in range(1, 13)], modo_arxiv="sin red")
        i, claves = self.recoger("papers", por_canal=[{"canal": "papers", "busquedas": ["sodium anode", "Na-ion", "¿?"]}])
        self.assertEqual(len(set(claves)), 10)
        registro = (self.servidor.programas.carpeta / "curl.jsonl").read_text().splitlines()
        sitios = [json.loads(linea)["sitio"] for linea in registro]
        self.assertEqual((sitios.count("api.openalex.org"), sitios.count("export.arxiv.org")), (2, 1))
        self.assertEqual(i["canales"][0]["motivo"].count("arXiv falló"), 1)


class Redes(ConFiltros):
    def test_tiktok_ordena_por_vistas_y_comprueba_el_idioma_si_lo_dice(self):
        poner_navegador(self.servidor.programas, cuerpo=tiktok_busqueda(["aa"]))
        a, b, c = tiktok_clave(1), tiktok_clave(2), tiktok_clave(3)
        cuenta = tiktok_cuenta("aa", [(a, "x"), (b, "x"), (c, "x")])
        [pagina] = cuenta.values()
        pagina["cuerpo"] = pagina["cuerpo"].replace('"playCount": 7', '"playCount": 70', 2).replace('"playCount": 70', '"playCount": 9', 1)
        subtitulos = "https://v16-webapp.tiktokcdn-eu.com/x"
        poner_red(
            self.servidor.programas,
            {
                **cuenta,
                **tiktok_video("aa", a),
                **tiktok_video("aa", b, subtitulos=[("ASR", "eng-US", subtitulos)]),
                **tiktok_video("aa", c, stats={"diggCount": 1, "commentCount": 1}),
                subtitulos: {"cuerpo": "WEBVTT\n\n00:00:00.000 --> 00:00:01.000\nhello\n"},
            },
        )
        i, claves = self.recoger(
            "tiktok", cuentas=[{"canal": "tiktok", "cuenta": "aa"}], orden="interaccion", idioma_fuentes="es", interaccion_minima=10
        )
        self.assertEqual(claves, [a])
        self.assertEqual(self.descartes(i), {"Está en otro idioma (en).": 1, "Tiene menos interacción que la mínima.": 1})
        self.assertIn("ordena por vistas", i["canales"][0]["motivo"])
        self.assertIn("solo se comprueba en los vídeos con subtítulos", i["canales"][0]["motivo"])

    def test_instagram_busca_varios_temas_y_dice_que_no_sabe_el_idioma(self):
        a, b = instagram_codigo(1), instagram_codigo(2)
        poner_red(
            self.servidor.programas,
            {
                **instagram_tema("sodio"),
                **instagram_lista("sodio", [instagram_reel(b)]),
                **instagram_lista("baterías baratas", [instagram_reel(b), instagram_reel(a, "Una idea\nCon spam dentro")]),
            },
        )
        i, claves = self.recoger(
            "instagram",
            por_canal=[{"canal": "instagram", "busquedas": ["sodio", "baterías baratas"]}],
            orden="recientes",
            idioma_fuentes="es",
            excluidos=["spam"],
        )
        self.assertEqual(claves, [instagram_enlace(b).rsplit("/", 1)[1]])
        self.assertEqual(self.descartes(i), {"Lleva el término excluido «spam».": 1})
        self.assertIn("Instagram no lo dice", i["canales"][0]["motivo"])


if __name__ == "__main__":
    unittest.main()
