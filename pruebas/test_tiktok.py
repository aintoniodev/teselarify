"""El canal de TikTok: temas, cuentas y enlaces, sin cuenta propia."""

import pathlib

from arnes import PruebaConServidor, video
from redes_falsas import (
    direcciones,
    navegaciones,
    pedidas,
    poner_navegador,
    poner_red,
    tiktok_busqueda,
    tiktok_clave,
    tiktok_cuenta,
    tiktok_enlace,
    tiktok_video,
)

SUBTITULOS = "https://v16-webapp.tiktokcdn-eu.com/abc/video/?a=1988&l=2%201"
VTT = """WEBVTT


00:00:00.220 --> 00:00:01.620
El sodio\u00a0es
barato

01:01:01.500 --> 01:01:03.000 align:start
y pesa más
"""


class ConTikTok(PruebaConServidor):
    def investigar(self, paginas, estado="redactando", encuentra=(), **resto):
        """`encuentra` son las cuentas que salen al buscar. Sin ellas, solo las que ya se piden."""
        cuentas = [*encuentra, *(c["cuenta"].lstrip("@") for c in resto.get("cuentas", []))]
        if cuentas:
            poner_navegador(self.servidor.programas, cuerpo=tiktok_busqueda(cuentas))
        elif (self.servidor.programas.carpeta / "chromium").exists():
            self.servidor.programas.quitar("chromium")
        poner_red(self.servidor.programas, paginas)
        numero = self.servidor.investigar(**{"canales": ["tiktok"], "max_fuentes": 10, **resto})
        return self.servidor.esperar_estado(numero, estado)

    def fuentes(self, i):
        return self.servidor.usar("listar_fuentes", id=i["id"])["fuentes"]


class PorTema(ConTikTok):
    def test_busca_cuentas_y_se_queda_con_sus_videos_que_hablan_del_tema(self):
        si, etiqueta, otro, viejo, suelta = (tiktok_clave(d, n) for n, d in enumerate((1, 2, 1, 300, 3)))
        i = self.investigar(
            {
                # Se llama como el tema y habla de otra cosa.
                **tiktok_cuenta("meta.ads.ia", [(otro, "Vídeos virales con IA"), (viejo, "Meta ads en 2025")]),
                **tiktok_cuenta("ana", [(suelta, "Meta: vender más. Subo ads"), (si, "Primera línea\nCómo uso Meta  Ads")]),
                **tiktok_cuenta("blas", [(etiqueta, "Prueba esto #MetaAds")]),
                **{k: v for c, n in (("ana", si), ("ana", suelta), ("blas", etiqueta)) for k, v in tiktok_video(c, n).items()},
            },
            encuentra=["meta.ads.ia", "ana", "Ana", "blas", "a%2Fb", "x" * 40],
            tema="Meta ads & más",
            por_canal=[{"canal": "tiktok", "busquedas": ["los meta ads"]}],
        )
        self.assertEqual(
            [f["enlace"] for f in self.fuentes(i)],
            [tiktok_enlace("ana", si), tiktok_enlace("ana", suelta), tiktok_enlace("blas", etiqueta)],
        )
        [visita] = navegaciones(self.servidor.programas)
        self.assertEqual(visita["direccion"], "https://www.tiktok.com/search/user?q=los%20meta%20ads")
        self.assertFalse(pathlib.Path(visita["perfil"]).exists())
        self.assertEqual(len(direcciones(self.servidor.programas)), 6)
        self.assertIn("solo deja buscar cuentas", i["canales"][0]["motivo"])
        self.assertIn("solo deja buscar cuentas", self.servidor.ver(f"/investigaciones/{i['id']}").texto)

    def test_una_palabra_corta_no_vale_dentro_de_otra(self):
        a, b = tiktok_clave(1), tiktok_clave(2)
        i = self.investigar(
            {**tiktok_cuenta("ana", [(a, "La historia de España"), (b, "Noticias de IA")]), **tiktok_video("ana", b)},
            encuentra=["ana"],
            tema="IA",
        )
        self.assertEqual([f["enlace"] for f in self.fuentes(i)], [tiktok_enlace("ana", b)])

    def test_si_ninguno_habla_del_tema_lo_dice(self):
        i = self.investigar(
            {**tiktok_cuenta("sodio", [(tiktok_clave(), "Vídeos virales")]), "https://www.tiktok.com/embed/@rota": {"estado": 400}},
            estado="fallida",
            encuentra=["sodio", "rota"],
        )
        self.assertIn("Se miraron 1 cuentas parecidas de TikTok y ningún vídeo suyo", i["motivo"])

    def test_varias_busquedas_no_leen_dos_veces_la_misma_cuenta_ni_repiten_videos(self):
        a, b = tiktok_clave(1), tiktok_clave(2)
        i = self.investigar(
            {**tiktok_cuenta("ana", [(a, "Sodio y litio"), (b, "Solo litio")]), **tiktok_video("ana", a), **tiktok_video("ana", b)},
            encuentra=["ana"],
            por_canal=[{"canal": "tiktok", "busquedas": ["sodio", "litio"]}],
        )
        self.assertEqual([f["enlace"] for f in self.fuentes(i)], [tiktok_enlace("ana", a), tiktok_enlace("ana", b)])
        self.assertEqual(len(navegaciones(self.servidor.programas)), 2)
        self.assertEqual(len(direcciones(self.servidor.programas)), 3)

    def test_deja_de_mirar_cuentas_cuando_ya_tiene_de_sobra(self):
        videos = [(tiktok_clave(1, n), "Baterías de sodio") for n in range(13)]
        paginas = {k: v for n in range(5) for k, v in tiktok_cuenta(f"c{n}", [(str(int(c) + n * 100), t) for c, t in videos]).items()}
        for n in range(5):
            for c, _ in videos:
                paginas |= tiktok_video(f"c{n}", str(int(c) + n * 100))
        i = self.investigar(paginas, encuentra=[f"c{n}" for n in range(5)])
        self.assertEqual(i["fuentes"], 10)
        self.assertEqual([d for d in direcciones(self.servidor.programas) if "/embed/" in d], [f"https://www.tiktok.com/embed/@c{n}" for n in range(2)])

    def test_ante_un_reto_o_un_inicio_de_sesion_para_aunque_se_vean_cuentas(self):
        for cuerpo in (
            tiktok_busqueda(["ana"], '<div id="captcha-verify-container-main-page">Drag the slider</div>'),
            tiktok_busqueda(["ana"], '<div id="login-modal">Log in to TikTok</div>'),
            tiktok_busqueda([]),
            "",
        ):
            with self.subTest(cuerpo[-60:]):
                poner_navegador(self.servidor.programas, cuerpo=cuerpo)
                poner_red(self.servidor.programas, {})
                antes = len(navegaciones(self.servidor.programas))
                numero = self.servidor.investigar(canales=["tiktok"], por_canal=[{"canal": "tiktok", "busquedas": ["uno", "dos"]}])
                self.assertIn("no se eluden", self.servidor.esperar_estado(numero, "fallida")["motivo"])
                self.assertEqual(len(navegaciones(self.servidor.programas)) - antes, 1)
        self.assertEqual(direcciones(self.servidor.programas), [])

    def test_si_bloquean_el_tema_no_busca_mas_pero_lee_lo_elegido(self):
        elegido, suyo, otro = (tiktok_clave(d) for d in (400, 1, 2))
        poner_navegador(self.servidor.programas, cuerpo=tiktok_busqueda(["bb"], '<div id="captcha-verify-image">x</div>'))
        for bloqueado, recogidos, motivos in [
            (False, [("zz", elegido), ("aa", suyo), ("aa", otro)], ["no se eluden"]),
            (True, [("zz", elegido)], ["no se eluden", "403"]),
        ]:
            with self.subTest(bloqueado=bloqueado):
                antes = len(direcciones(self.servidor.programas)), len(navegaciones(self.servidor.programas))
                poner_red(
                    self.servidor.programas,
                    {
                        **tiktok_cuenta("aa", [(suyo, "x"), (otro, "x")]),
                        **tiktok_video("zz", elegido),
                        **tiktok_video("aa", suyo),
                        **tiktok_video("aa", otro),
                        **({tiktok_enlace("aa", suyo): {"estado": 403}} if bloqueado else {}),
                    },
                )
                numero = self.servidor.investigar(
                    canales=["tiktok"],
                    max_fuentes=10,
                    por_canal=[{"canal": "tiktok", "busquedas": ["uno", "dos"]}],
                    cuentas=[{"canal": "tiktok", "cuenta": "aa"}],
                    enlaces=[tiktok_enlace("zz", elegido)],
                )
                i = self.servidor.esperar_estado(numero, "redactando", "fallida")
                self.assertEqual([f["enlace"] for f in self.fuentes(i)], [tiktok_enlace(*r) for r in recogidos])
                for motivo in motivos:
                    self.assertIn(motivo, i["canales"][0]["motivo"])
                self.assertEqual(len(direcciones(self.servidor.programas)) - antes[0], 3 if bloqueado else 4)
                self.assertEqual(len(navegaciones(self.servidor.programas)) - antes[1], 1)

    def test_un_bloqueo_al_mirar_las_cuentas_encontradas_para(self):
        i = self.investigar({"https://www.tiktok.com/embed/@aa": {"estado": 429}}, estado="fallida", encuentra=["aa", "bb"])
        self.assertIn("429", i["motivo"])
        self.assertEqual(len(direcciones(self.servidor.programas)), 1)


class CuentasYEnlaces(ConTikTok):
    def test_recoge_los_videos_de_una_cuenta_con_sus_metricas_y_su_transcripcion(self):
        clave = tiktok_clave()
        i = self.investigar(
            {
                **tiktok_cuenta("sodio.lab", [(clave, "Tres ideas")]),
                **tiktok_video(
                    "sodio.lab",
                    clave,
                    "Tres ideas <b>de</b> baterías\n#sodio",
                    [
                        ("MT", "spa-ES", "https://v16-webapp.tiktokcdn-eu.com/traducido"),
                        ("ASR", "eng-US", SUBTITULOS),
                    ],
                ),
                SUBTITULOS: {"cuerpo": VTT},
            },
            cuentas=[{"canal": "tiktok", "cuenta": "@sodio.lab"}],
        )
        [fuente] = self.fuentes(i)
        self.assertRegex(fuente.pop("publicada_en"), r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
        self.assertEqual(
            fuente,
            {
                "numero": 1,
                "canal": "tiktok",
                "titulo": "Tres ideas <b>de</b> baterías",
                "autor": "Cuenta inventada (@sodio.lab)",
                "enlace": tiktok_enlace("sodio.lab", clave),
                "metricas": {"vistas": 1200, "me_gusta": 34, "comentarios": 5, "citas": None},
                "duracion_s": 61,
                "tipo_texto": "descripción y subtítulos automáticos",
                "idioma_texto": "eng-US",
                "sin_texto": "",
                "ronda": 1,
            },
        )
        self.assertEqual(
            self.servidor.usar("leer_fuente", id=i["id"], numero=1)["tramos"],
            [
                {"inicio_ms": None, "fin_ms": None, "texto": "Tres ideas <b>de</b> baterías"},
                {"inicio_ms": None, "fin_ms": None, "texto": "#sodio"},
                {"inicio_ms": 220, "fin_ms": 1620, "texto": "El sodio es barato"},
                {"inicio_ms": 3661500, "fin_ms": 3663000, "texto": "y pesa más"},
            ],
        )
        panel = self.servidor.ver(f"/investigaciones/{i['id']}").texto
        self.assertIn("<strong>TikTok</strong>", panel)
        self.assertNotIn("<b>de", panel)

    def test_los_enlaces_van_primero_y_valen_aunque_sean_antiguos(self):
        antiguo, viejo, a1, a2, b1 = (tiktok_clave(d, n) for n, d in enumerate((400, 300, 1, 2, 3)))
        i = self.investigar(
            {
                **tiktok_video("otra", antiguo),
                **tiktok_cuenta("aa", [(viejo, "fijado"), (a2, "x"), (a1, "x"), (tiktok_clave(1, 9), "privado")]),
                **tiktok_cuenta("bb", [(b1, "x")]),
                **tiktok_video("aa", a1),
                **tiktok_video("aa", a2),
                **tiktok_video("bb", b1),
            },
            max_fuentes=10,
            enlaces=[f"https://tiktok.com/@otra/video/{antiguo}/?is_from_webapp=1#x"],
            cuentas=[{"canal": "tiktok", "cuenta": "aa"}, {"canal": "tiktok", "cuenta": "bb"}],
        )
        self.assertEqual(
            [f["enlace"] for f in self.fuentes(i)],
            [
                tiktok_enlace("otra", antiguo),
                tiktok_enlace("aa", a1),
                tiktok_enlace("bb", b1),
                tiktok_enlace("aa", a2),
            ],
        )
        self.assertEqual(self.fuentes(i)[0]["tipo_texto"], "descripción, sin transcripción")

    def test_sin_chromium_ni_cuentas_queda_desactivado_y_los_demas_siguen(self):
        self.servidor.programas.youtube([video("aaaaaaaaaa1")])
        i = self.investigar({}, canales=["tiktok", "youtube"], max_fuentes=10)
        tiktok, youtube = i["canales"]
        self.assertEqual((tiktok["estado"], tiktok["terminado"]), ("desactivado", True))
        self.assertIn("cuentas", tiktok["motivo"])
        self.assertIn("enlaces", tiktok["motivo"])
        self.assertEqual(youtube["recogidas"], 1)
        self.assertEqual(direcciones(self.servidor.programas), [])
        self.assertIn("Chromium no está instalado", self.servidor.ver(f"/investigaciones/{i['id']}").texto)

    def test_ante_un_bloqueo_para_lo_dice_y_no_insiste(self):
        uno, dos, tres = (tiktok_clave(d) for d in (1, 2, 3))
        for nombre, bloqueo, motivo in [
            ("limite", {"estado": 429}, "429"),
            ("rechazo", {"estado": 403}, "403"),
            ("reto", {"cuerpo": "<html>Drag the slider to fit the puzzle</html>"}, "reto"),
            ("sesion", {"estado": 302, "hacia": "https://www.tiktok.com/login?x=1"}, "iniciar sesión"),
        ]:
            with self.subTest(nombre):
                self.servidor.programas.youtube([video("aaaaaaaaaa1")])
                antes = len(direcciones(self.servidor.programas))
                i = self.investigar(
                    {
                        **tiktok_cuenta("aa", [(uno, ""), (dos, ""), (tres, "")]),
                        **tiktok_video("aa", uno),
                        tiktok_enlace("aa", dos): bloqueo,
                    },
                    canales=["tiktok", "youtube"],
                    cuentas=[{"canal": "tiktok", "cuenta": "aa"}],
                )
                self.assertEqual(i["canales"][0]["estado"], "corto")
                self.assertIn(motivo, i["canales"][0]["motivo"])
                self.assertEqual(i["canales"][1]["recogidas"], 1)
                self.assertEqual(len(direcciones(self.servidor.programas)) - antes, 3)

    def test_un_bloqueo_al_mirar_una_cuenta_no_prueba_las_demas(self):
        i = self.investigar(
            {"https://www.tiktok.com/embed/@aa": {"estado": 403}},
            estado="fallida",
            cuentas=[{"canal": "tiktok", "cuenta": "aa"}, {"canal": "tiktok", "cuenta": "bb"}],
        )
        self.assertIn("403", i["motivo"])
        self.assertEqual(len(direcciones(self.servidor.programas)), 1)

    def test_lo_que_no_se_puede_leer_no_detiene_lo_demas(self):
        borrado, cortado, distinto, bien = (tiktok_clave(d) for d in (1, 2, 3, 4))
        i = self.investigar(
            {
                "https://www.tiktok.com/embed/@noexiste": {"estado": 400},
                **tiktok_cuenta("aa", [(borrado, "a"), (cortado, "b"), (distinto, "c"), (bien, "d")]),
                **tiktok_video("aa", borrado, codigo=10204),
                tiktok_enlace("aa", cortado): {
                    "cuerpo": '<script id="__UNIVERSAL_DATA_FOR_REHYDRATION__">{"__DEFAULT_SC</script>'
                },
                **tiktok_video("aa", distinto, id="1"),
                **tiktok_video("aa", bien, "", stats={"playCount": "muchas", "diggCount": -1}),
            },
            cuentas=[{"canal": "tiktok", "cuenta": "noexiste"}, {"canal": "tiktok", "cuenta": "aa"}],
        )
        [canal] = i["canales"]
        self.assertEqual((canal["estado"], canal["recogidas"], canal["fallidas"]), ("corto", 1, 4))
        self.assertIn("@noexiste", i["faltan"][0]["titulo"])
        self.assertIn("no existe", i["faltan"][0]["motivo"])
        self.assertIn("10204", i["faltan"][1]["motivo"])
        [fuente] = self.fuentes(i)
        self.assertEqual(fuente["metricas"], {"vistas": None, "me_gusta": None, "comentarios": None, "citas": None})
        self.assertIn("no tiene descripción", fuente["sin_texto"])

    def test_no_sigue_direcciones_raras_que_vengan_en_una_pagina(self):
        malas = [
            "http://v16-webapp.tiktokcdn-eu.com/x",
            "https://tiktokcdn-eu.com.malo.example/x",
            "https://malo.example/tiktok.com",
            "https://v16.tiktok.com@malo.example/x",
            "https://127.0.0.1/x",
            "--output=/tmp/x",
        ]
        claves = [tiktok_clave(1, n) for n in range(len(malas))]
        paginas = {}
        for clave, mala in zip(claves, malas):
            paginas |= tiktok_video("aa", clave, subtitulos=[("ASR", "eng-US", mala)])
        i = self.investigar(paginas, max_fuentes=10, enlaces=[tiktok_enlace("aa", c) for c in claves])
        self.assertEqual(i["fuentes"], len(malas))
        self.assertEqual(direcciones(self.servidor.programas), [tiktok_enlace("aa", c) for c in claves])
        self.assertTrue(all("sin transcripción" in f["tipo_texto"] for f in self.fuentes(i)))

    def test_si_limita_al_pedir_los_subtitulos_guarda_la_fuente_y_para(self):
        uno, dos = tiktok_clave(1), tiktok_clave(2)
        i = self.investigar(
            {
                **tiktok_video("aa", uno, subtitulos=[("ASR", "eng-US", SUBTITULOS)]),
                SUBTITULOS: {"estado": 429},
            },
            enlaces=[tiktok_enlace("aa", uno), tiktok_enlace("aa", dos)],
        )
        self.assertEqual(i["fuentes"], 1)
        self.assertIn("429", i["canales"][0]["motivo"])
        self.assertIn("sin transcripción", self.fuentes(i)[0]["tipo_texto"])


class Pausas(PruebaConServidor):
    def preparar(self):
        self.servidor.pausa = 400
        # Da tiempo a contestar al que no se cuelga, aunque la máquina esté cargada.
        self.servidor.espera = 4

    def test_espacia_las_peticiones_y_no_espera_para_siempre(self):
        uno, dos = tiktok_clave(1), tiktok_clave(2)
        poner_red(
            self.servidor.programas,
            {**tiktok_video("aa", uno), tiktok_enlace("aa", dos): {"colgado": True}},
        )
        self.servidor.programas.quitar("chromium")
        numero = self.servidor.investigar(
            canales=["tiktok"], enlaces=[tiktok_enlace("aa", uno), tiktok_enlace("aa", dos)], max_fuentes=10
        )
        i = self.servidor.esperar_estado(numero, "redactando")
        self.assertIn("no contestó en 4 segundos", i["faltan"][1]["motivo"])
        primera, segunda = (p["hora"] for p in pedidas(self.servidor.programas))
        self.assertGreater(segunda - primera, 0.35)


class Peticion(PruebaConServidor):
    def test_rechaza_cuentas_y_enlaces_que_no_valen(self):
        clave = tiktok_clave()
        for argumentos, motivo in [
            ({"cuentas": [{"canal": "tiktok", "cuenta": "../login"}]}, "no es un nombre"),
            ({"cuentas": [{"canal": "tiktok", "cuenta": ".."}]}, "no es un nombre"),
            ({"cuentas": [{"canal": "tiktok", "cuenta": "@"}]}, "no es un nombre"),
            ({"cuentas": [{"canal": "tiktok", "cuenta": "a b"}]}, "no es un nombre"),
            ({"cuentas": [{"canal": "tiktok", "cuenta": "x" * 40}]}, "no es un nombre"),
            ({"cuentas": [{"canal": "papers", "cuenta": "x"}]}, "no admite cuentas"),
            ({"cuentas": [{"canal": "inventado", "cuenta": "x"}]}, "no admite cuentas"),
            ({"cuentas": [{"cuenta": "x"}]}, "canal"),
            ({"cuentas": ["@x"]}, "cuentas"),
            ({"cuentas": [{"canal": "tiktok", "cuenta": c} for c in ("@Uno", "uno")]}, "repetida"),
            ({"cuentas": [{"canal": "tiktok", "cuenta": f"c{n}"} for n in range(51)]}, "50"),
            ({"cuentas": [{"canal": "tiktok", "cuenta": "x"}], "canales": ["youtube"]}, "no está entre los canales"),
            ({"enlaces": [tiktok_enlace("aa", clave)], "canales": ["youtube"]}, "no está entre los canales"),
            ({"enlaces": [tiktok_enlace("aa", clave).replace("https", "http")]}, "https"),
            ({"enlaces": ["--config=/tmp/x"]}, "https"),
            ({"enlaces": [f"https://malo.example/@aa/video/{clave}"]}, "dominio"),
            ({"enlaces": [f"https://www.tiktok.com.malo.example/@aa/video/{clave}"]}, "dominio"),
            ({"enlaces": [f"https://www.tiktok.com@malo.example/@aa/video/{clave}"]}, "dominio"),
            ({"enlaces": [f"https://www.tiktok.com:8443/@aa/video/{clave}"]}, "dominio"),
            ({"enlaces": ["https://www.tiktok.com/@aa"]}, "publicación"),
            ({"enlaces": ["https://www.tiktok.com/@aa/video/99999999999999999999999"]}, "publicación"),
            ({"enlaces": [f"https://www.tiktok.com/@a%2Fa/video/{clave}"]}, "publicación"),
            ({"enlaces": [tiktok_enlace("aa", clave)] * 201}, "200"),
        ]:
            with self.subTest(argumentos=str(argumentos)[:80]):
                r = self.servidor.herramienta("iniciar_investigacion", {"tema": "Sodio", **argumentos})
                self.assertTrue(r.get("isError"), r)
                self.assertIn(motivo, r["content"][0]["text"])
        self.assertEqual(self.servidor.ver("/api/investigaciones").json, {"investigaciones": []})
