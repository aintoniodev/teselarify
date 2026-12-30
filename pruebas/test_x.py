"""El canal de X: se busca con You.com y se lee en FxTwitter, sin cuenta."""

import json

from arnes import PruebaConServidor, video
from redes_falsas import (
    X_LECTURA,
    YOU,
    YOU_CONTENIDO,
    YOU_LIMITE,
    direcciones,
    pedidas,
    poner_red,
    x_busqueda,
    x_clave,
    x_consulta,
    x_enlace,
    x_falta,
    x_publicacion,
    you_respuesta,
)

AYUDA = [
    "https://business.x.com/en/help/campaign-setup/creative-ad-specifications",
    "https://help.x.com/en/business/status/123456",
    "https://x.com/sodio_lab",
    "https://x.com/sodio_lab/status/",
    "https://x.com/sodio_lab/status/12a4",
    "https://x.com/i/article/2132338096029011968",
    "https://malo.example/sodio_lab/status/2132338096029011968",
    "https://x.com@malo.example/sodio_lab/status/2132338096029011968",
    "https://x.com/sodio_lab/article/2132338096029011968",
    "no es una dirección",
]


class ConX(PruebaConServidor):
    def investigar(self, paginas, estado="redactando", **resto):
        poner_red(self.servidor.programas, paginas)
        numero = self.servidor.investigar(**{"tema": "meta ads", "canales": ["x"], "max_fuentes": 10, **resto})
        return self.servidor.esperar_estado(numero, estado)

    def fuentes(self, i):
        return self.servidor.usar("listar_fuentes", id=i["id"])["fuentes"]

    def enlaces(self, i):
        return [f["enlace"] for f in self.fuentes(i)]

    def leidas(self):
        return [d.removeprefix(X_LECTURA) for d in direcciones(self.servidor.programas) if d.startswith(X_LECTURA)]

    def buscadas(self):
        """Las consultas a You.com, en orden."""
        return [p["clave"].removeprefix(YOU + "#") for p in self.consultas()]

    def consultas(self):
        ruta = self.servidor.programas.carpeta / "redes.jsonl"
        lineas = map(json.loads, ruta.read_text().splitlines()) if ruta.exists() else []
        return [p for p in lineas if "clave" in p]

    def cuota(self):
        [suya] = [c for c in self.servidor.usar("consultar_cuota")["cuotas"] if c["servicio"] == "You.com"]
        return suya["restante"]


def con_busquedas(*busquedas):
    return {"por_canal": [{"canal": "x", "busquedas": list(busquedas)}]}


class PorTema(ConX):
    def test_se_queda_con_las_publicaciones_y_las_lee_con_sus_metricas(self):
        a, b, vieja = x_clave(1), x_clave(2), x_clave(300)
        i = self.investigar(
            {
                **x_busqueda(
                    "site:x.com meta ads & más",
                    [*AYUDA, x_enlace("Sodio_Lab", a), f"https://twitter.com/otra/status/{b}/photo/1?s=20", x_enlace("otra", vieja)],
                ),
                **x_publicacion(a, "Tres ideas <b>de</b> anuncios\n\nMira https://ejemplo.com/una-guia-de-anuncios-buenos"),
                **x_publicacion(b, "Otra"),
            },
            **con_busquedas("meta ads & más"),
        )
        self.assertEqual(self.enlaces(i), [x_enlace("sodio_lab", a), x_enlace("otra", b)])
        fuente = self.fuentes(i)[0]
        self.assertRegex(fuente.pop("publicada_en"), r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
        self.assertEqual(
            fuente,
            {
                "numero": 1,
                "canal": "x",
                "titulo": "Tres ideas <b>de</b> anuncios",
                "autor": "Cuenta inventada (@Sodio_Lab)",
                "enlace": x_enlace("sodio_lab", a),
                "metricas": {"vistas": 1200, "me_gusta": 34, "comentarios": 5, "citas": None},
                "duracion_s": None,
                "tipo_texto": "publicación",
                "idioma_texto": "es",
                "sin_texto": "",
                "ronda": 1,
            },
        )
        self.assertEqual(
            [t["texto"] for t in self.servidor.usar("leer_fuente", id=i["id"], numero=1)["tramos"]],
            ["Tres ideas <b>de</b> anuncios", "Mira https://ejemplo.com/una-guia-de-anuncios-buenos"],
        )
        self.assertEqual((len(self.buscadas()), self.leidas()), (1, [a, b]))
        panel = self.servidor.ver(f"/investigaciones/{i['id']}").texto
        self.assertIn("<strong>X</strong>", panel)
        self.assertNotIn("<b>de", panel)

    def test_varias_busquedas_se_reparten_por_turnos_y_no_repiten(self):
        a, b, c = x_clave(1), x_clave(2), x_clave(3)
        i = self.investigar(
            {
                **x_busqueda("site:x.com uno", [x_enlace("aa", a), x_enlace("aa", b)]),
                **x_busqueda("site:x.com dos", [x_enlace("AA", a), x_enlace("cc", c)]),
                **{k: v for n in (a, b, c) for k, v in x_publicacion(n).items()},
            },
            **con_busquedas("uno", "dos"),
        )
        self.assertEqual(self.enlaces(i), [x_enlace("aa", a), x_enlace("cc", c), x_enlace("aa", b)])
        self.assertEqual(self.leidas(), [a, c, b])

    def test_si_no_encuentra_nada_lo_dice(self):
        for enlaces, motivo in [
            ([], "no encontró ninguna publicación"),
            (AYUDA, "no encontró ninguna publicación"),
            ([x_enlace("aa", x_clave(300))], "más antiguas de lo pedido (1)"),
        ]:
            with self.subTest(motivo=motivo, enlaces=len(enlaces)):
                i = self.investigar(x_busqueda("site:x.com meta ads", enlaces), estado="fallida")
                self.assertIn(motivo, i["motivo"])
        self.assertEqual(self.leidas(), [])

    def test_solo_pide_lo_justo_y_no_guarda_nada_de_lo_que_cuenta_you(self):
        clave = x_clave(1)
        i = self.investigar({**x_busqueda("site:x.com meta \\ \"ads\"", [*AYUDA, x_enlace("aa", clave)]), **x_publicacion(clave)}, **con_busquedas("meta \\ \"ads\""))
        [c] = self.consultas()
        self.assertEqual(c["cabeceras"], {"content-type": "application/json", "accept": "application/json, text/event-stream"})
        self.assertEqual((c["cuerpo"]["method"], c["cuerpo"]["params"]["name"]), ("tools/call", "you-search"))
        argumentos = c["cuerpo"]["params"]["arguments"]
        self.assertRegex(argumentos.pop("freshness"), r"^\d{4}-\d\d-\d\dto\d{4}-\d\d-\d\d$")
        self.assertEqual(argumentos, {"query": 'site:x.com meta \\ "ads"', "count": 20})
        # Lo que se busca no se ve en los argumentos del programa.
        self.assertNotIn("ads", json.dumps(pedidas(self.servidor.programas)[0]["argumentos"]))
        self.assertEqual((i["fuentes"], self.cuota()), (1, 19))
        self.servidor.parar()
        for archivo in self.servidor.temporal.rglob("*"):
            # Los programas falsos llevan su guion; lo demás es de Teselarify.
            if archivo.is_file() and self.servidor.programas.carpeta not in archivo.parents:
                self.assertNotIn(YOU_CONTENIDO.encode(), archivo.read_bytes(), archivo)
        self.servidor.arrancar()

    def test_sin_antiguedad_no_se_piden_fechas(self):
        clave = x_clave(900)
        self.investigar({**x_busqueda("site:x.com meta ads", [x_enlace("aa", clave)]), **x_publicacion(clave)}, antiguedad="todo")
        self.assertNotIn("freshness", self.consultas()[0]["cuerpo"]["params"]["arguments"])

    def test_ante_un_limite_espera_y_repite_una_sola_vez(self):
        a, b = x_clave(1), x_clave(2)
        dos = x_busqueda("site:x.com dos", [x_enlace("aa", b)])[x_consulta("site:x.com dos")]
        i = self.investigar(
            {**x_busqueda("site:x.com uno", [x_enlace("aa", a)]), x_consulta("site:x.com dos"): [YOU_LIMITE, dos], **x_publicacion(a), **x_publicacion(b)},
            **con_busquedas("uno", "dos"),
        )
        self.assertEqual((self.buscadas(), i["fuentes"], self.cuota()), (["site:x.com uno", "site:x.com dos", "site:x.com dos"], 2, 17))

    def test_un_bloqueo_a_mitad_deja_de_buscar_y_lee_lo_encontrado(self):
        a = x_clave(1)
        otras = {
            "limite": (YOU_LIMITE, 3),
            "limite marcado como error": (you_respuesta("Rate limited", isError=True), 3),
            "limite con 429": ({"estado": 429}, 3),
            "rechazo": ({"estado": 403}, 2),
        }
        for nombre, (bloqueo, veces) in otras.items():
            with self.subTest(nombre):
                self.servidor.programas.youtube([video(f"aaaaaaaaaa{n}") for n in range(10)])
                antes = len(self.buscadas()), len(self.leidas())
                i = self.investigar(
                    {
                        **x_busqueda("site:x.com uno", [x_enlace("aa", a)]),
                        x_consulta("site:x.com dos"): bloqueo,
                        **x_publicacion(a),
                    },
                    canales=["x", "youtube"],
                    por_canal=[{"canal": "x", "busquedas": ["uno", "dos", "tres"]}, {"canal": "youtube"}],
                )
                x, youtube = i["canales"]
                self.assertEqual((x["estado"], x["recogidas"]), ("corto", 1))
                self.assertIn("Se dejó de buscar por tema: You.com", x["motivo"])
                # Lo que falta lo cubre el otro canal.
                self.assertEqual(youtube["recogidas"], 9)
                self.assertEqual((len(self.buscadas()) - antes[0], len(self.leidas()) - antes[1]), (veces, 1))

    def test_un_error_que_no_es_un_limite_no_se_repite_ni_se_guarda(self):
        a = x_clave(1)
        for nombre, error in {
            "herramienta": you_respuesta(YOU_CONTENIDO, isError=True),
            "protocolo": {"cuerpo": json.dumps({"jsonrpc": "2.0", "id": 1, "error": {"code": -1, "message": YOU_CONTENIDO}})},
            "html": {"cuerpo": f"<html>{YOU_CONTENIDO}</html>"},
        }.items():
            with self.subTest(nombre):
                antes = len(self.buscadas())
                i = self.investigar(
                    {x_consulta("site:x.com uno"): error, **x_busqueda("site:x.com dos", [x_enlace("aa", a)]), **x_publicacion(a)},
                    **con_busquedas("uno", "dos"),
                )
                self.assertEqual((i["fuentes"], len(self.buscadas()) - antes), (1, 2))
                self.assertRegex(i["faltan"][0]["motivo"], "You.com (contestó|rechazó)")
                self.assertIn("You.com", i["faltan"][0]["motivo"])
                self.assertNotIn(YOU_CONTENIDO, json.dumps(i, ensure_ascii=False))

    def test_un_limite_en_la_primera_busqueda_para_el_canal(self):
        i = self.investigar({x_consulta("site:x.com uno"): YOU_LIMITE}, estado="fallida", **con_busquedas("uno", "dos"))
        self.assertIn("eso no se elude", i["motivo"])
        self.assertEqual(self.buscadas(), ["site:x.com uno"] * 2)

    def test_no_hace_mas_de_5_busquedas(self):
        busquedas = [f"tema {n}" for n in range(7)]
        clave = x_clave(1)
        paginas = {k: v for b in busquedas for k, v in x_busqueda(f"site:x.com {b}", [x_enlace("aa", clave)]).items()}
        i = self.investigar({**paginas, **x_publicacion(clave)}, **con_busquedas(*busquedas))
        self.assertEqual(self.buscadas(), [f"site:x.com tema {n}" for n in range(5)])
        self.assertIn("quedaron 2 sin hacer", i["canales"][0]["motivo"])

    def test_el_tope_del_dia_se_guarda_y_se_respeta_tras_reiniciar(self):
        clave = x_clave(1)
        paginas = {**x_publicacion(clave)}
        for b in ("uno", "dos"):
            paginas |= x_busqueda(f"site:x.com {b}", [x_enlace("aa", clave)])
        self.investigar(paginas, **con_busquedas("uno"))
        with self.servidor.guardado() as base:
            base.execute("UPDATE cuotas SET restante = 1 WHERE servicio = 'you'")
        e = self.servidor.usar("planificar_investigacion", tema="Otro", **con_busquedas("uno", "dos"))["estimacion"]
        self.assertIn("No cabe en la cuota gratuita de You.com", " ".join(e["avisos"]))
        i = self.investigar(paginas, **con_busquedas("uno", "dos"))
        self.assertIn("20 búsquedas en You.com que Teselarify se permite", i["canales"][0]["motivo"])
        self.assertEqual((i["fuentes"], self.buscadas(), self.cuota()), (1, ["site:x.com uno"] * 2, 0))
        # Pasadas las 24 horas, vuelve a haber.
        with self.servidor.guardado() as base:
            base.execute("UPDATE cuotas SET hasta = 1 WHERE servicio = 'you'")
        self.assertEqual(self.cuota(), 20)

    def test_no_lee_mas_de_30_publicaciones_y_el_resto_pasa_a_los_demas(self):
        claves = [x_clave(1, n) for n in range(35)]
        self.servidor.programas.youtube([video(f"aaaaaaaaa{n:02}") for n in range(40)])
        i = self.investigar(
            {**x_busqueda("site:x.com meta ads", [x_enlace("aa", c) for c in claves]), **{k: v for c in claves for k, v in x_publicacion(c).items()}},
            canales=["x", "youtube"],
            por_canal=[{"canal": "x", "fuentes": 40}, {"canal": "youtube", "fuentes": 10}],
            max_fuentes=50,
        )
        self.assertEqual({c["canal"]: c["recogidas"] for c in i["canales"]}, {"x": 30, "youtube": 20})
        self.assertEqual(self.leidas(), claves[:30])


class CuentasYEnlaces(ConX):
    def test_los_enlaces_van_primero_luego_las_cuentas_y_luego_el_tema(self):
        antiguo, suya, ajena, tema = x_clave(900), x_clave(1), x_clave(2), x_clave(3)
        i = self.investigar(
            {
                **x_busqueda("site:x.com/sodio_lab sodio_lab", [x_enlace("Sodio_Lab", suya), x_enlace("sodio_lab2", ajena)]),
                **x_busqueda("site:x.com meta ads", [x_enlace("otra", tema)]),
                **{k: v for n in (antiguo, suya, tema) for k, v in x_publicacion(n).items()},
            },
            cuentas=[{"canal": "x", "cuenta": "@Sodio_Lab"}],
            enlaces=[f"https://x.com/i/web/status/{antiguo}?s=20"],
        )
        self.assertEqual(self.enlaces(i), [x_enlace("i", antiguo), x_enlace("sodio_lab", suya), x_enlace("otra", tema)])

    def test_si_bloquean_la_busqueda_se_leen_los_enlaces(self):
        clave = x_clave(900)
        i = self.investigar(
            {x_consulta("site:x.com/aa aa"): YOU_LIMITE, **x_publicacion(clave)},
            cuentas=[{"canal": "x", "cuenta": c} for c in ("aa", "bb")],
            enlaces=[x_enlace("zz", clave)],
        )
        self.assertEqual(self.enlaces(i), [x_enlace("zz", clave)])
        self.assertEqual(self.buscadas(), ["site:x.com/aa aa"] * 2)
        self.assertIn("Se siguió con las cuentas y los enlaces", i["canales"][0]["motivo"])

    def test_rechaza_lo_que_no_vale(self):
        clave = x_clave()
        for argumentos, motivo in [
            ({"cuentas": [{"canal": "x", "cuenta": "a b"}]}, "no es un nombre"),
            ({"cuentas": [{"canal": "x", "cuenta": "x" * 16}]}, "no es un nombre"),
            ({"enlaces": ["https://x.com/aa"]}, "publicación"),
            ({"enlaces": ["https://x.com/aa/article/2132338096029011968"]}, "publicación"),
            ({"enlaces": ["https://x.com/aa/status/99999999999999999999"]}, "publicación"),
            ({"enlaces": [f"https://x.com/a%2Fa/status/{clave}"]}, "publicación"),
            ({"enlaces": [f"https://x.com.malo.example/aa/status/{clave}"]}, "dominio"),
            ({"enlaces": [x_enlace("aa", x_clave(1, n)) for n in range(31)], "max_fuentes": 100}, "Caben 30 enlaces de X"),
        ]:
            with self.subTest(argumentos=str(argumentos)[:80]):
                r = self.servidor.herramienta("iniciar_investigacion", {"tema": "Sodio", "canales": ["x"], **argumentos})
                self.assertTrue(r.get("isError"), r)
                self.assertIn(motivo, r["content"][0]["text"])

    def test_se_puede_estudiar_una_publicacion(self):
        clave = x_clave(900)
        poner_red(self.servidor.programas, x_publicacion(clave, "Una idea entera"))
        e = self.servidor.usar("estudiar_url", url=f"twitter.com/Sodio_Lab/status/{clave}?s=20")
        self.servidor.esperar_estado(e["id"], "completa")
        self.assertEqual(self.enlaces(e), [x_enlace("sodio_lab", clave)])
        self.assertEqual(self.buscadas(), [])


class Leer(ConX):
    def leer(self, paginas, claves, **resto):
        return self.investigar(
            {**x_busqueda("site:x.com meta ads", [x_enlace("aa", c) for c in claves]), **paginas}, **resto
        )

    def test_de_un_articulo_largo_guarda_su_texto_y_sus_enlaces(self):
        entero, principio, vacio = x_clave(1), x_clave(2), x_clave(3)
        suelto = "https://x.com/i/article/2132338096029011968"
        articulo = {
            "title": "Mi manual de anuncios",
            "preview_text": "Principio.",
            "content": {
                "blocks": [{"type": "unstyled", "text": "Primera línea."}, {"type": "atomic", "text": " "}, {"type": "header-two", "text": "Segunda."}],
                "entityMap": [{"key": "0", "value": {"type": "LINK", "data": {"url": "https://ejemplo.com/a"}}}, {"key": "1", "value": {"type": "TWEET", "data": {"tweetId": "1"}}}],
            },
        }
        i = self.leer(
            {
                **x_publicacion(entero, suelto, article=articulo, lang=None),
                **x_publicacion(principio, suelto, article={"title": "Otro", "preview_text": "Solo el principio."}, lang="zxx"),
                **x_publicacion(vacio, suelto),
            },
            [entero, principio, vacio],
        )
        self.assertEqual(
            [(f["titulo"], f["tipo_texto"]) for f in self.fuentes(i)],
            [("Mi manual de anuncios", "artículo"), ("Otro", "principio del artículo"), (x_enlace("aa", vacio), "")],
        )
        self.assertIn("no tiene texto", self.fuentes(i)[2]["sin_texto"])
        self.assertEqual(self.fuentes(i)[1]["idioma_texto"], "sin indicar")
        self.assertEqual(
            [t["texto"] for t in self.servidor.usar("leer_fuente", id=i["id"], numero=1)["tramos"]], ["Primera línea.", "Segunda."]
        )
        with self.servidor.guardado() as base:
            [(enlaces,)] = base.execute("SELECT enlaces FROM fuentes WHERE numero = 1")
        self.assertIn("https://ejemplo.com/a", enlaces)

    def test_un_video_dice_que_falta_su_transcripcion(self):
        clave = x_clave()
        i = self.leer(x_publicacion(clave, media={"videos": [{"type": "video", "duration": 61}]}, views=None), [clave])
        [fuente] = self.fuentes(i)
        self.assertEqual((fuente["tipo_texto"], fuente["duracion_s"]), ("descripción, sin transcripción", 61))
        self.assertIsNone(fuente["metricas"]["vistas"])

    def test_lo_que_no_se_puede_leer_no_detiene_lo_demas(self):
        borrada, en_cuerpo, privada, lapida, otra, rota, bien = (x_clave(1, n) for n in range(7))
        i = self.leer(
            {
                **x_falta(borrada, 404),
                **x_falta(en_cuerpo, 404, estado=200),
                **x_falta(privada, 401),
                **x_falta(lapida, 200, status={"type": "tombstone", "reason": "suspended"}),
                X_LECTURA + otra: x_publicacion(bien)[X_LECTURA + bien],
                X_LECTURA + rota: {"cuerpo": "<html>"},
                **x_publicacion(bien),
            },
            # El que va bien está en medio: a los cinco fallos seguidos se deja el canal.
            [borrada, en_cuerpo, privada, bien, lapida, otra, rota],
        )
        self.assertEqual(self.enlaces(i), [x_enlace("aa", bien)])
        motivos = [f["motivo"] for f in i["faltan"]]
        for motivo, esperado in zip(motivos, ["borrada", "borrada", "privada", "privada", "otra publicación", "no se entiende"], strict=True):
            self.assertIn(esperado, motivo)

    def test_si_fxtwitter_limita_para_y_no_insiste(self):
        for limite in ({"estado": 429}, {"estado": 200, "cuerpo": '{"code":429}'}, {"estado": 403}):
            with self.subTest(limite):
                a, b, c = x_clave(1), x_clave(2), x_clave(3)
                antes = len(self.leidas())
                i = self.leer({**x_publicacion(a), X_LECTURA + b: limite, **x_publicacion(c)}, [a, b, c])
                self.assertEqual((i["fuentes"], len(self.leidas()) - antes), (1, 2))
                self.assertIn("FxTwitter", i["canales"][0]["motivo"])

    def test_filtra_por_idioma_y_por_interaccion(self):
        ingles, poca, bien = x_clave(1), x_clave(2), x_clave(3)
        i = self.leer(
            {**x_publicacion(ingles, lang="en"), **x_publicacion(poca, likes=1, replies=0), **x_publicacion(bien)},
            [ingles, poca, bien],
            idioma_fuentes="es",
            interaccion_minima=10,
        )
        self.assertEqual(self.enlaces(i), [x_enlace("aa", bien)])


class Pausas(PruebaConServidor):
    def preparar(self):
        self.servidor.pausa = 100

    def test_busca_mas_despacio_de_lo_que_lee(self):
        a, b = x_clave(1), x_clave(2)
        poner_red(
            self.servidor.programas,
            {**x_busqueda("site:x.com uno", [x_enlace("aa", a)]), **x_busqueda("site:x.com dos", [x_enlace("aa", b)]), **x_publicacion(a), **x_publicacion(b)},
        )
        self.servidor.esperar_estado(self.servidor.investigar(canales=["x"], max_fuentes=10, **con_busquedas("uno", "dos")), "redactando")
        uno, dos, *_ = (p["hora"] for p in pedidas(self.servidor.programas))
        self.assertGreater(dos - uno, 0.45)
