"""El canal de Instagram: temas, cuentas y enlaces sin navegador, y temas con él si cambia la consulta."""

import pathlib

from arnes import PruebaConServidor, esperar_a, video
from redes_falsas import (
    FICHA,
    INSTAGRAM_DATOS,
    direcciones,
    formularios,
    instagram_cambiado,
    instagram_codigo,
    instagram_cuenta,
    instagram_enlace,
    instagram_lista,
    instagram_publicacion,
    instagram_reel,
    instagram_tema,
    navegaciones,
    pedidas,
    poner_navegador,
    poner_red,
    tiktok_clave,
    tiktok_enlace,
    tiktok_video,
)

CUENTA = {"canal": "instagram", "cuenta": "@Sodio.Lab"}


TEMA = "https://www.instagram.com/popular/baterias-de-sodio/"


class ConInstagram(PruebaConServidor):
    # Lo que contesta la red si la prueba no dice otra cosa: el tema existe y no tiene reels.
    red = {**instagram_tema("baterias-de-sodio"), **instagram_lista("Baterías de sodio", [])}

    def investigar(self, paginas, estado="redactando", tema="Baterías de sodio", **resto):
        poner_red(self.servidor.programas, {**self.red, **paginas})
        numero = self.servidor.investigar(tema, **{"canales": ["instagram"], "max_fuentes": 10, **resto})
        return self.servidor.esperar_estado(numero, estado)

    def fuentes(self, i):
        return self.servidor.usar("listar_fuentes", id=i["id"])["fuentes"]


class PorTema(ConInstagram):
    def test_busca_un_tema_y_recoge_los_reels_recientes_sin_leerlos_uno_a_uno(self):
        nuevo, viejo = instagram_codigo(2), instagram_codigo(90)
        tema = "¿Baterías de SODIO & 100% año?"
        i = self.investigar(
            {
                **instagram_tema("baterias-de-sodio-100-ano"),
                **instagram_lista(
                    tema,
                    [instagram_reel(nuevo, "Tres <b>ideas</b>\n\n#sodio"), instagram_reel(viejo), instagram_reel("../../x")],
                ),
            },
            tema=tema,
        )
        [fuente] = self.fuentes(i)
        self.assertRegex(fuente.pop("publicada_en"), r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
        self.assertEqual(
            fuente,
            {
                "numero": 1,
                "canal": "instagram",
                "titulo": "Tres <b>ideas</b>",
                "autor": "@sodio.lab",
                "enlace": instagram_enlace(nuevo),
                "metricas": {"vistas": 1200, "me_gusta": None, "comentarios": None, "citas": None},
                "duracion_s": None,
                "tipo_texto": "descripción, sin transcripción",
                "idioma_texto": "sin indicar",
                "sin_texto": "",
                "ronda": 1,
            },
        )
        self.assertEqual(
            [t["texto"] for t in self.servidor.usar("leer_fuente", id=i["id"], numero=1)["tramos"]],
            ["Tres <b>ideas</b>", "#sodio"],
        )
        self.assertNotIn("<b>ideas", self.servidor.ver(f"/investigaciones/{i['id']}").texto)
        pagina = "https://www.instagram.com/popular/baterias-de-sodio-100-ano/"
        self.assertEqual(direcciones(self.servidor.programas), [pagina, INSTAGRAM_DATOS])
        self.assertEqual(navegaciones(self.servidor.programas), [])
        [enviado] = formularios(self.servidor.programas)
        self.assertEqual((enviado["variables"]["keyword"], enviado["variables"]["after"]), (tema, None))
        self.assertEqual(enviado["formulario"]["lsd"], FICHA)
        self.assertEqual(
            {c: enviado["cabeceras"][c] for c in ("x-fb-lsd", "x-csrftoken", "Referer", "Sec-Fetch-Site")},
            {"x-fb-lsd": FICHA, "x-csrftoken": "csrfInventado9", "Referer": pagina, "Sec-Fetch-Site": "same-origin"},
        )

    def test_lo_que_identifica_la_visita_no_queda_en_ningun_sitio(self):
        i = self.investigar(instagram_lista("Baterías de sodio", [instagram_reel(instagram_codigo())]))
        self.assertEqual(i["fuentes"], 1)
        self.assertNotIn(FICHA, str([p["argumentos"] for p in pedidas(self.servidor.programas)]))
        self.assertNotIn(FICHA, self.servidor.errores())
        archivos = [a for a in self.servidor.datos.rglob("*") if a.is_file()]
        self.assertEqual([a.name for a in archivos if "de-paso" in a.parts], [])
        self.assertEqual([a.name for a in archivos if FICHA.encode() in a.read_bytes()], [])

    def test_pasa_de_pagina_hasta_que_no_hay_mas_con_una_sola_visita_para_varias_busquedas(self):
        a, b, c, viejo = (instagram_codigo(d) for d in (1, 2, 3, 200))
        i = self.investigar(
            {
                **instagram_tema("sodio"),
                **instagram_lista("sodio", [instagram_reel(viejo), instagram_reel(a)], sigue="dos=="),
                **instagram_lista("sodio", [instagram_reel(a), instagram_reel(b)], cursor="dos=="),
                **instagram_lista("baterías baratas", [instagram_reel(c, None)]),
            },
            por_canal=[{"canal": "instagram", "busquedas": ["sodio", "baterías baratas"]}],
        )
        self.assertEqual([f["enlace"] for f in self.fuentes(i)], [instagram_enlace(x) for x in (a, c, b)])
        self.assertIn("no tiene descripción", self.fuentes(i)[1]["sin_texto"])
        self.assertEqual(
            direcciones(self.servidor.programas),
            ["https://www.instagram.com/popular/sodio/", *[INSTAGRAM_DATOS] * 3],
        )

    def test_no_pide_paginas_sin_fin(self):
        paginas = instagram_lista("Baterías de sodio", [instagram_reel(instagram_codigo(1))], sigue="1")
        for n in range(1, 9):
            paginas |= instagram_lista("Baterías de sodio", [instagram_reel(instagram_codigo(1, n))], cursor=str(n), sigue=str(n + 1))
        i = self.investigar(paginas)
        self.assertEqual(i["fuentes"], 4)
        self.assertEqual(len(direcciones(self.servidor.programas)), 5)

    def test_ordena_por_vistas_los_reels_de_un_tema(self):
        pocas, muchas = instagram_codigo(1), instagram_codigo(5)
        i = self.investigar(
            instagram_lista("Baterías de sodio", [instagram_reel(pocas, vistas=3), instagram_reel(muchas, vistas=900)]),
            orden="interaccion",
        )
        self.assertEqual([f["enlace"] for f in self.fuentes(i)], [instagram_enlace(muchas), instagram_enlace(pocas)])

    def test_con_una_interaccion_minima_lee_cada_reel_porque_la_lista_no_la_dice(self):
        a, b = instagram_codigo(1), instagram_codigo(2)
        i = self.investigar(
            {
                **instagram_lista("Baterías de sodio", [instagram_reel(a), instagram_reel(b)]),
                **instagram_publicacion(a),
                **instagram_publicacion(b, edge_liked_by={"count": 1}),
            },
            interaccion_minima=30,
        )
        [fuente] = self.fuentes(i)
        self.assertEqual((fuente["enlace"], fuente["metricas"]["me_gusta"]), (instagram_enlace(a), 34))

    def test_ante_un_bloqueo_para_y_no_prueba_con_el_navegador(self):
        poner_navegador(self.servidor.programas, [instagram_codigo()])
        for donde, bloqueo, motivo in [
            (TEMA, {"estado": 429}, "429"),
            (TEMA, {"estado": 302, "hacia": "https://www.instagram.com/accounts/login/?next=x"}, "iniciar sesión"),
            (TEMA, {"cuerpo": "<html>Log in</html>"}, "iniciar sesión"),
            (INSTAGRAM_DATOS, {"estado": 403}, "403"),
            (INSTAGRAM_DATOS, {"estado": 401, "cuerpo": '{"require_login":true}'}, "401"),
            (INSTAGRAM_DATOS, {"cuerpo": "<!DOCTYPE html><html>Instagram</html>"}, "iniciar sesión"),
            (INSTAGRAM_DATOS, {"cuerpo": '{"message":"Please wait a few minutes","require_login":true}'}, "iniciar sesión"),
            (INSTAGRAM_DATOS, {"estado": 400, "cuerpo": '{"message":"checkpoint_required"}'}, "iniciar sesión"),
            (INSTAGRAM_DATOS, {"cuerpo": '{"errors":[{"message":"Rate limit exceeded"}]}'}, "iniciar sesión"),
        ]:
            with self.subTest(donde=donde, bloqueo=str(bloqueo)):
                antes = len(direcciones(self.servidor.programas))
                i = self.investigar({donde: bloqueo, **instagram_cuenta("sodio.lab", [])}, estado="fallida", cuentas=[CUENTA])
                self.assertIn(motivo, i["motivo"])
                self.assertEqual(len(direcciones(self.servidor.programas)) - antes, 2 if donde == TEMA else 3)
        self.assertEqual(navegaciones(self.servidor.programas), [])

    def test_si_lo_bloquean_a_mitad_conserva_lo_que_ya_tenia_y_no_pide_mas(self):
        a = instagram_codigo(1)
        i = self.investigar(
            {
                **instagram_lista("Baterías de sodio", [instagram_reel(a)], sigue="dos"),
                f"{INSTAGRAM_DATOS}#Baterías de sodio#dos": {"estado": 429},
            },
        )
        self.assertEqual([f["enlace"] for f in self.fuentes(i)], [instagram_enlace(a)])
        [canal] = i["canales"]
        self.assertEqual(canal["estado"], "corto")
        self.assertIn("429", canal["motivo"])
        self.assertEqual(len(direcciones(self.servidor.programas)), 3)

    def test_si_bloquean_el_tema_no_busca_mas_pero_lee_lo_elegido(self):
        elegido, suya, otra = (instagram_codigo(d) for d in (400, 1, 2))
        lectura = instagram_enlace(suya) + "embed/captioned/"
        for bloqueada, recogidas, motivos in [(False, [elegido, suya, otra], ["429"]), (True, [elegido], ["429", "403"])]:
            with self.subTest(bloqueada=bloqueada):
                antes = len(direcciones(self.servidor.programas))
                i = self.investigar(
                    {
                        **instagram_cuenta("sodio.lab", [(suya, "x"), (otra, "x")]),
                        **instagram_publicacion(elegido),
                        **instagram_publicacion(suya),
                        **instagram_publicacion(otra),
                        **({lectura: {"estado": 403}} if bloqueada else {}),
                        "https://www.instagram.com/popular/uno/": {"estado": 429},
                    },
                    por_canal=[{"canal": "instagram", "busquedas": ["uno", "dos"]}],
                    cuentas=[CUENTA],
                    enlaces=[instagram_enlace(elegido)],
                )
                self.assertEqual([f["enlace"] for f in self.fuentes(i)], [instagram_enlace(c) for c in recogidas])
                for motivo in motivos:
                    self.assertIn(motivo, i["canales"][0]["motivo"])
                # La cuenta, el tema bloqueado y las lecturas: ni otro tema ni nada tras el segundo bloqueo.
                self.assertEqual(len(direcciones(self.servidor.programas)) - antes, 4 if bloqueada else 5)


class DeReserva(ConInstagram):
    """Con Chromium, cuando Instagram ya no conoce la consulta."""

    red = {**instagram_tema("baterias-de-sodio"), **instagram_cambiado()}

    def test_usa_el_navegador_si_cambia_la_consulta_o_la_pagina_y_lo_dice(self):
        nuevo, viejo = instagram_codigo(2), instagram_codigo(90)
        for cambio in (instagram_cambiado(), instagram_tema("baterias-de-sodio", token=None), {INSTAGRAM_DATOS: {"cuerpo": '{"data":{}}'}}):
            with self.subTest(str(cambio)):
                poner_navegador(self.servidor.programas, [nuevo, viejo, "../../x", "corto"])
                i = self.investigar({**cambio, **instagram_publicacion(nuevo)})
                visita = navegaciones(self.servidor.programas)[-1]
                self.assertEqual(visita["direccion"], TEMA)
                self.assertFalse(pathlib.Path(visita["perfil"]).exists())
                [fuente] = self.fuentes(i)
                self.assertEqual((fuente["enlace"], fuente["metricas"]["me_gusta"]), (instagram_enlace(nuevo), 34))
                self.assertIn("Chromium", i["canales"][0]["motivo"])

    def test_sin_chromium_funciona_con_cuentas_y_enlaces_y_lo_dice(self):
        self.servidor.programas.quitar("chromium")
        elegido, a, b, viejo = (instagram_codigo(d) for d in (400, 1, 2, 300))
        i = self.investigar(
            {
                **instagram_cuenta("sodio.lab", [(viejo, "fijada"), (a, "x"), (b, "x")]),
                **instagram_publicacion(elegido),
                **instagram_publicacion(a),
                **instagram_publicacion(b),
            },
            max_fuentes=10,
            cuentas=[CUENTA],
            enlaces=[instagram_enlace(elegido)],
        )
        self.assertEqual([f["enlace"] for f in self.fuentes(i)], [instagram_enlace(c) for c in (elegido, a, b)])
        [falta] = i["faltan"]
        self.assertIn("Chromium no está instalado", falta["motivo"])
        self.assertIn("Chromium no está instalado", self.servidor.ver(f"/investigaciones/{i['id']}").texto)

    def test_sin_chromium_ni_cuentas_queda_desactivado_y_los_demas_siguen(self):
        self.servidor.programas.quitar("chromium")
        self.servidor.programas.youtube([video("aaaaaaaaaa1")])
        i = self.investigar({}, canales=["instagram", "youtube"], max_fuentes=10)
        instagram, youtube = i["canales"]
        self.assertEqual(instagram["estado"], "desactivado")
        self.assertIn("Chromium", instagram["motivo"])
        self.assertIn("cuentas", instagram["motivo"])
        self.assertEqual(youtube["recogidas"], 1)

    def test_si_la_pagina_del_tema_no_se_ve_para_y_no_insiste(self):
        for cuerpo in ('<input name="password"><a href="/reel/x">', "<html>HTTP ERROR 429</html>", ""):
            with self.subTest(cuerpo):
                poner_navegador(self.servidor.programas, cuerpo=cuerpo)
                antes = len(navegaciones(self.servidor.programas))
                i = self.investigar(instagram_cuenta("sodio.lab", []), estado="fallida", cuentas=[CUENTA])
                self.assertIn("iniciar sesión", i["motivo"])
                self.assertEqual(len(navegaciones(self.servidor.programas)) - antes, 1)

    def test_si_el_tema_no_da_reels_o_el_navegador_falla_siguen_las_cuentas(self):
        codigo = instagram_codigo()
        for modo, motivo in (("", "ningún reel"), ("roto", "Chromium falló")):
            with self.subTest(modo):
                poner_navegador(self.servidor.programas, modo=modo)
                i = self.investigar(
                    {**instagram_cuenta("sodio.lab", [(codigo, "x")]), **instagram_publicacion(codigo)}, cuentas=[CUENTA]
                )
                self.assertEqual(i["fuentes"], 1)
                self.assertIn(motivo, i["faltan"][0]["motivo"])

    def test_lo_que_no_se_puede_leer_no_detiene_lo_demas(self):
        borrada, distinta, bien = (instagram_codigo(d) for d in (1, 2, 3))
        poner_navegador(self.servidor.programas, [borrada, distinta, bien])
        i = self.investigar(
            {
                **instagram_cuenta("noexiste", None),
                **instagram_publicacion(borrada, existe=False),
                **instagram_publicacion(distinta, shortcode="otra"),
                **instagram_publicacion(bien, "", edge_liked_by={"count": -1}),
            },
            cuentas=[{"canal": "instagram", "cuenta": "noexiste"}],
        )
        [canal] = i["canales"]
        self.assertEqual((canal["estado"], canal["recogidas"], canal["fallidas"]), ("corto", 1, 3))
        self.assertIn("no existe", i["faltan"][0]["motivo"])
        self.assertIn("borrada", i["faltan"][1]["motivo"])
        [fuente] = self.fuentes(i)
        self.assertIsNone(fuente["metricas"]["me_gusta"])
        self.assertIn("no tiene descripción", fuente["sin_texto"])

    def test_cancelar_cierra_el_navegador_y_borra_su_perfil(self):
        poner_navegador(self.servidor.programas, modo="colgado")
        poner_red(self.servidor.programas, self.red)
        numero = self.servidor.investigar(canales=["instagram"])
        self.assertTrue(esperar_a(lambda: navegaciones(self.servidor.programas)))
        self.servidor.usar("cancelar_investigacion", id=numero)
        perfil = pathlib.Path(navegaciones(self.servidor.programas)[0]["perfil"])
        self.assertTrue(esperar_a(lambda: not perfil.exists()))


class CuentasYEnlaces(ConInstagram):
    def test_la_fecha_sale_del_codigo(self):
        # Código inventado; la fecha está calculada aparte, a mano, con la fórmula de docs/redes.md.
        i = self.investigar(
            instagram_publicacion("DhAAAAAAAAA", is_video=False, video_view_count=None, video_duration=None),
            enlaces=["https://instagram.com/cuenta/reel/DhAAAAAAAAA?igsh=x"],
        )
        [fuente] = self.fuentes(i)
        self.assertEqual(fuente["publicada_en"], "2026-12-16T06:50:42Z")
        self.assertEqual(fuente["tipo_texto"], "descripción")
        self.assertEqual((fuente["metricas"]["vistas"], fuente["duracion_s"]), (None, None))

    def test_ante_un_bloqueo_para_lo_dice_y_no_insiste(self):
        uno, dos, tres = (instagram_codigo(d) for d in (1, 2, 3))
        lista = [(c, "") for c in (uno, dos, tres)]
        for bloqueo, motivo in [
            ({"estado": 429}, "429"),
            ({"estado": 401}, "401"),
            ({"estado": 302, "hacia": "https://www.instagram.com/accounts/login/?next=x"}, "iniciar sesión"),
            ({"cuerpo": "<html>Log in</html>"}, "iniciar sesión"),
        ]:
            with self.subTest(motivo=motivo, bloqueo=str(bloqueo)):
                self.servidor.programas.youtube([video("aaaaaaaaaa1")])
                antes = len(direcciones(self.servidor.programas))
                i = self.investigar(
                    {
                        **instagram_cuenta("sodio.lab", lista),
                        **instagram_publicacion(uno),
                        instagram_enlace(dos) + "embed/captioned/": bloqueo,
                    },
                    canales=["instagram", "youtube"],
                    cuentas=[CUENTA],
                )
                self.assertEqual(i["canales"][0]["estado"], "corto")
                self.assertIn(motivo, i["canales"][0]["motivo"])
                self.assertEqual(i["canales"][1]["recogidas"], 1)
                self.assertEqual(len(direcciones(self.servidor.programas)) - antes, 5)

    def test_cada_enlace_va_a_su_canal(self):
        codigo, clave = instagram_codigo(), tiktok_clave()
        self.servidor.programas.quitar("chromium")
        i = self.investigar(
            {**instagram_publicacion(codigo), **tiktok_video("aa", clave)},
            canales=["tiktok", "instagram"],
            max_fuentes=10,
            enlaces=[instagram_enlace(codigo), tiktok_enlace("aa", clave)],
        )
        self.assertEqual([f["canal"] for f in self.fuentes(i)], ["tiktok", "instagram"])

    def test_rechaza_cuentas_y_enlaces_que_no_valen(self):
        for argumentos, motivo in [
            ({"cuentas": [{"canal": "instagram", "cuenta": "x" * 31}]}, "no es un nombre"),
            ({"cuentas": [{"canal": "instagram", "cuenta": "a/b"}]}, "no es un nombre"),
            ({"enlaces": ["https://www.instagram.com/sodio.lab/"]}, "publicación"),
            ({"enlaces": ["https://www.instagram.com/p/../"]}, "publicación"),
            ({"enlaces": ["https://www.instagram.com/p/zzzzzzzzzzz/"]}, "publicación"),
            ({"enlaces": ["https://www.instagram.com/stories/a/DhAAAAAAAAA/"]}, "publicación"),
        ]:
            with self.subTest(argumentos=str(argumentos)):
                r = self.servidor.herramienta("iniciar_investigacion", {"tema": "Sodio", **argumentos})
                self.assertTrue(r.get("isError"), r)
                self.assertIn(motivo, r["content"][0]["text"])
