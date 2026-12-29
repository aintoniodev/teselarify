"""El canal de Instagram: temas con un navegador sin ventana, y cuentas y enlaces sin él."""

import pathlib

from arnes import PruebaConServidor, esperar_a, video
from redes_falsas import (
    direcciones,
    instagram_codigo,
    instagram_cuenta,
    instagram_enlace,
    instagram_publicacion,
    navegaciones,
    poner_navegador,
    poner_red,
    tiktok_clave,
    tiktok_enlace,
    tiktok_video,
)

CUENTA = {"canal": "instagram", "cuenta": "@Sodio.Lab"}


class Instagram(PruebaConServidor):
    def investigar(self, paginas, estado="redactando", tema="Baterías de sodio", **resto):
        poner_red(self.servidor.programas, paginas)
        numero = self.servidor.investigar(tema, **{"canales": ["instagram"], "max_fuentes": 10, **resto})
        return self.servidor.esperar_estado(numero, estado)

    def fuentes(self, i):
        return self.servidor.usar("listar_fuentes", id=i["id"])["fuentes"]

    def test_busca_un_tema_y_recoge_los_reels_recientes(self):
        nuevo, viejo = instagram_codigo(2), instagram_codigo(90)
        poner_navegador(self.servidor.programas, [nuevo, viejo, "../../x", "corto"])
        i = self.investigar(
            instagram_publicacion(nuevo, "Tres <b>ideas</b>\n\n#sodio"), tema="¿Baterías de SODIO & 100% año?"
        )
        [visita] = navegaciones(self.servidor.programas)
        self.assertEqual(visita["direccion"], "https://www.instagram.com/popular/baterias-de-sodio-100-ano/")
        self.assertFalse(pathlib.Path(visita["perfil"]).exists())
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
                "metricas": {"vistas": 1200, "me_gusta": 34, "comentarios": 5, "citas": None},
                "duracion_s": 61,
                "tipo_texto": "descripción, sin transcripción",
                "idioma_texto": "sin indicar",
                "sin_texto": "",
            },
        )
        self.assertEqual(
            [t["texto"] for t in self.servidor.usar("leer_fuente", id=i["id"], numero=1)["tramos"]],
            ["Tres <b>ideas</b>", "#sodio"],
        )
        self.assertNotIn("<b>ideas", self.servidor.ver(f"/investigaciones/{i['id']}").texto)

    def test_la_fecha_sale_del_codigo(self):
        # Código inventado; la fecha está calculada aparte, a mano, con la fórmula de docs/redes.md.
        poner_navegador(self.servidor.programas)
        i = self.investigar(
            instagram_publicacion("DhAAAAAAAAA", is_video=False, video_view_count=None, video_duration=None),
            enlaces=["https://instagram.com/cuenta/reel/DhAAAAAAAAA?igsh=x"],
        )
        [fuente] = self.fuentes(i)
        self.assertEqual(fuente["publicada_en"], "2026-12-16T06:50:42Z")
        self.assertEqual(fuente["tipo_texto"], "descripción")
        self.assertEqual((fuente["metricas"]["vistas"], fuente["duracion_s"]), (None, None))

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
                poner_navegador(self.servidor.programas)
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
                self.assertEqual(len(direcciones(self.servidor.programas)) - antes, 3)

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

    def test_cancelar_cierra_el_navegador_y_borra_su_perfil(self):
        poner_navegador(self.servidor.programas, modo="colgado")
        numero = self.servidor.investigar(canales=["instagram"])
        self.assertTrue(esperar_a(lambda: navegaciones(self.servidor.programas)))
        self.servidor.usar("cancelar_investigacion", id=numero)
        perfil = pathlib.Path(navegaciones(self.servidor.programas)[0]["perfil"])
        self.assertTrue(esperar_a(lambda: not perfil.exists()))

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
