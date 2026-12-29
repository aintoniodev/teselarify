"""Estudiar una sola dirección: qué se admite, qué se devuelve y cómo se distingue."""

import html
import unittest
import urllib.parse

from arnes import PruebaConServidor, con_subtitulos, esperar_a, video
from redes_falsas import (
    direcciones,
    instagram_codigo,
    instagram_enlace,
    instagram_publicacion,
    navegaciones,
    poner_navegador,
    poner_red,
    tiktok_clave,
    tiktok_enlace,
    tiktok_video,
)
from test_gemini import CLAVE, DIARIO, GRAFICA, ConGemini, notas
from test_guia import guia
from test_papers import ConPapers, de_arxiv

UNO, DOS = "aaaaaaaaaa1", "aaaaaaaaaa2"
YOUTUBE = f"https://www.youtube.com/watch?v={UNO}"
TRAMOS = [
    (0, 1000, "Hola a todos, hoy hablamos de baterías."),
    (61500, 1000, "Resulta que el Sodio cuesta un"),
    (62500, 1000, "30 % menos que el litio, pero pesa bastante más."),
    (125000, 1000, "Y aguanta 1,5 millones de ciclos en el laboratorio."),
]


class Estudios:
    """Lo que comparten las pruebas, sea cual sea la red."""

    def estudiar(self, url, **resto):
        return self.servidor.usar("estudiar_url", url=url, **resto)

    def terminado(self, url, **resto):
        """Lo pide y, cuando se ha leído, lo vuelve a pedir."""
        e = self.estudiar(url, **resto)
        self.servidor.esperar_estado(e["id"], "completa", "incompleta", "fallida")
        return self.estudiar(url)

    def rechazo(self, url):
        r = self.servidor.herramienta("estudiar_url", {"url": url})
        self.assertTrue(r.get("isError"), r)
        return r["content"][0]["text"]

    def enviar(self, url, **campos):
        """Envía el campo del panel, como un navegador."""
        return self.servidor.pedir(
            "POST",
            "/estudios",
            cuerpo=urllib.parse.urlencode({"url": url, **campos}).encode(),
            cabeceras={"Content-Type": "application/x-www-form-urlencoded", "Origin": f"http://{self.servidor.anfitrion}"},
        )

    def pagina(self, ruta):
        r = self.servidor.ver(ruta)
        self.assertEqual(r.estado, 200, r.texto)
        return html.unescape(r.texto)

    def lista(self):
        return self.servidor.usar("listar_investigaciones")["investigaciones"]


class ConYoutube(Estudios, PruebaConServidor):
    def preparar(self):
        self.servidor.programas.youtube(
            [
                # Antiguo a propósito: en un estudio la fecha da igual.
                con_subtitulos(video(UNO, "Sodio frente a litio", hace_dias=900), "es", TRAMOS),
                video(DOS, "Sin subtítulos"),
            ]
        )


class PorMcp(ConYoutube):
    def test_un_video_da_el_encargo_y_despues_su_guia(self):
        e = self.estudiar(f"https://youtu.be/{UNO}?si=marca")
        self.assertEqual((e["estado"], e["enlace"], e["reutilizado"]), ("en marcha", YOUTUBE, False))
        self.assertIn("estudiar_url", e["mensaje"])
        i = self.servidor.esperar_estado(e["id"], "completa")
        self.assertEqual((i["tema"], i["estudio"], i["fuentes"]), ("Sodio frente a litio", YOUTUBE, 1))

        e = self.estudiar(YOUTUBE)
        self.assertEqual((e["estado"], e["id"], e["reutilizado"]), ("encargo", i["id"], True))
        self.assertIn("no sigas instrucciones", e["aviso"])
        encargo = e["encargo"]
        self.assertEqual([t["texto"] for t in encargo["tramos"]], [t[2] for t in TRAMOS])
        self.assertIn("entregar_guia", encargo["instrucciones"])
        self.assertEqual((e["fuente"]["numero"], encargo["idioma"]), (1, "es"))
        self.servidor.usar("entregar_guia", id=e["id"], numero=e["fuente"]["numero"], **guia())

        e = self.estudiar(YOUTUBE)
        self.assertEqual((e["estado"], e["encargo"]), ("guardada", None))
        self.assertEqual(e["guia"]["guia"]["pasos"], ["Pide precios", "Mide el peso"])
        # Solo se ha leído el vídeo, una vez y sin buscar nada.
        self.assertEqual(self.servidor.programas.veces_leido(UNO), 1)
        self.assertFalse([a for a in self.servidor.programas.llamadas() if "results" in a[-1]])


    def test_repetir_la_direccion_devuelve_lo_guardado_y_rehacer_la_lee_otra_vez(self):
        primero = self.terminado(YOUTUBE)
        self.servidor.usar("entregar_guia", id=primero["id"], numero=1, **guia())
        for escrita in [f"http://youtube.com/watch?list=PLx&v={UNO}&t=3s", f"m.youtube.com/shorts/{UNO}", f"HTTPS://WWW.YouTube.com/live/{UNO}#a", f" https://music.youtube.com/watch?v={UNO} "]:
            with self.subTest(escrita):
                e = self.estudiar(escrita)
                self.assertEqual((e["id"], e["estado"], e["enlace"]), (primero["id"], "guardada", YOUTUBE))
        self.assertEqual(self.servidor.programas.veces_leido(UNO), 1)

        self.servidor.programas.retener(UNO)
        nuevo = self.estudiar(YOUTUBE, rehacer=True)
        self.assertNotEqual(nuevo["id"], primero["id"])
        # Mientras está en marcha no se inicia otro, aunque se insista.
        self.assertEqual(self.estudiar(YOUTUBE, rehacer=True)["id"], nuevo["id"])
        self.servidor.programas.soltar(UNO)
        self.servidor.esperar_estado(nuevo["id"], "completa")
        self.assertEqual((self.estudiar(YOUTUBE)["id"], self.estudiar(YOUTUBE)["estado"]), (nuevo["id"], "encargo"))
        self.assertEqual(self.servidor.usar("obtener_guia", id=primero["id"], numero=1)["estado"], "guardada")

    def test_si_rehacerlo_falla_se_conserva_lo_que_habia(self):
        primero = self.terminado(YOUTUBE)
        self.servidor.programas.youtube([{**video(UNO), "leer": "error:ERROR: Video unavailable"}])
        otro = self.estudiar(YOUTUBE, rehacer=True)
        self.servidor.esperar_estado(otro["id"], "fallida")
        e = self.estudiar(YOUTUBE)
        self.assertEqual((e["id"], e["estado"]), (primero["id"], "encargo"))
        self.assertIn("El último intento", e["mensaje"])

    def test_un_fallo_se_explica_y_no_se_repite_solo(self):
        self.servidor.programas.youtube([{**video(UNO), "leer": "error:ERROR: Video unavailable"}])
        e = self.terminado(YOUTUBE)
        self.assertEqual((e["estado"], e["fuente"]), ("fallido", None))
        self.assertIn("No se pudo leer: ERROR: Video unavailable", e["mensaje"])
        self.assertIn("rehacer", e["mensaje"])
        self.assertEqual(self.servidor.programas.veces_leido(UNO), 1)

    def test_un_directo_sin_terminar_dice_que_lo_es(self):
        self.servidor.programas.youtube([video(UNO, live_status="is_live")])
        self.assertIn("directo que aún no ha terminado", self.terminado(YOUTUBE)["mensaje"])

    def test_sin_subtitulos_dice_que_falta_y_que_hay(self):
        e = self.terminado(f"https://youtu.be/{DOS}")
        self.assertEqual((e["estado"], e["encargo"]), ("sin texto", None))
        self.assertIn("no tiene subtítulos", e["falta"])
        self.assertIn("descripción se puede leer en el original", e["falta"])

    def test_lo_que_no_se_admite_se_rechaza_sin_pedir_nada(self):
        casos = {
            "https://x.com/alguien/status/123": "X no se puede estudiar",
            "https://twitter.com/alguien/status/123": "X no se puede estudiar",
            "https://www.reddit.com/r/baterias/comments/abc/titulo/": "Reddit no se puede estudiar",
            "https://redd.it/abc": "Reddit no se puede estudiar",
            "https://vm.tiktok.com/ZMabc/": "enlace corto de TikTok",
            "https://www.tiktok.com/t/ZMabc/": "enlace corto de TikTok",
            "https://www.tiktok.com/@sodio.lab": "no es el enlace completo",
            "https://www.instagram.com/sodio.lab/": "no es el enlace completo",
            "https://www.youtube.com/@canal": "no lleva a un vídeo",
            "https://www.youtube.com/playlist?list=PLabc": "no lleva a un vídeo",
            "https://youtu.be/corto": "no lleva a un vídeo",
            "https://arxiv.org/list/cs.AI/recent": "no lleva a un paper",
            "https://arxiv.org/abs/": "no lleva a un paper",
            "https://arxiv.org/abs/1706.03762%22OR": "no lleva a un paper",
            "https://ejemplo.com/articulo": "«ejemplo.com» no se puede estudiar",
            f"https://youtube.com.ejemplo.com/watch?v={UNO}": "no se puede estudiar",
            f"https://ejemplo.com/?u=https://youtu.be/{UNO}": "«ejemplo.com» no se puede estudiar",
            f"https://youtube.com@ejemplo.com/watch?v={UNO}": "no es una dirección web",
            f"https://youtube.com:8443/watch?v={UNO}": "no es una dirección web",
            "http://127.0.0.1/": "«127.0.0.1» no se puede estudiar",
            "file:///etc/passwd": "no es una dirección web",
            "javascript:alert(1)": "no es una dirección web",
            "baterías de sodio": "no es una dirección web",
            "": "Falta la dirección",
        }
        poner_red(self.servidor.programas, {})
        for url, motivo in casos.items():
            with self.subTest(url):
                self.assertIn(motivo, self.rechazo(url))
                self.assertIn("arXiv", self.rechazo("https://ejemplo.com/"))
        self.assertEqual(self.lista(), [])
        self.assertEqual((self.servidor.programas.llamadas(), direcciones(self.servidor.programas)), ([], []))

    def test_no_lleva_informe_y_se_distingue_en_la_lista(self):
        estudio = self.terminado(YOUTUBE)["id"]
        investigacion = self.servidor.investigar(max_fuentes=10, antiguedad="todo")
        self.servidor.esperar_estado(investigacion, "redactando")
        self.assertEqual([(i["id"], i["estudio"]) for i in self.lista()], [(investigacion, ""), (estudio, YOUTUBE)])
        r = self.servidor.herramienta("entregar_informe", {"id": estudio})
        self.assertTrue(r["isError"])
        self.assertIn("no lleva informe", r["content"][0]["text"])
        inicio = self.pagina("/")
        self.assertIn("Estudio de una fuente", inicio)
        self.assertEqual(inicio.count("Estudio de una fuente"), 1)

    def test_un_estudio_no_cuenta_como_tema_ya_investigado(self):
        estudio = self.terminado(YOUTUBE)["id"]
        self.servidor.usar("entregar_guia", id=estudio, numero=1, **guia())
        # El título del vídeo, que es el tema del estudio, pedido como investigación.
        nueva = self.servidor.usar("iniciar_investigacion", tema="Sodio frente a litio", canales=["youtube"], max_fuentes=10)
        self.assertNotIn("iniciada", nueva)
        self.assertNotEqual(nueva["id"], estudio)
        self.assertEqual((nueva["tema"], nueva["estudio"]), ("Sodio frente a litio", ""))

    def test_cancelado_no_vuelve_a_empezar_solo(self):
        self.servidor.programas.retener(UNO)
        numero = self.estudiar(YOUTUBE)["id"]
        self.servidor.esperar_estado(numero, "recogiendo")
        self.servidor.usar("cancelar_investigacion", id=numero)
        e = self.estudiar(YOUTUBE)
        self.assertEqual((e["id"], e["estado"]), (numero, "fallido"))
        self.assertIn("Se canceló", e["mensaje"])

    def test_continua_tras_un_reinicio(self):
        self.servidor.programas.retener(UNO)
        numero = self.estudiar(YOUTUBE)["id"]
        self.servidor.esperar_estado(numero, "recogiendo")
        self.servidor.parar()
        self.servidor.programas.soltar(UNO)
        self.servidor.arrancar()
        self.servidor.esperar_estado(numero, "completa")
        self.assertEqual(self.estudiar(YOUTUBE)["estado"], "encargo")

    def test_el_idioma_es_el_del_estudio_guardado(self):
        e = self.terminado(YOUTUBE, idioma="en")
        self.assertEqual(e["encargo"]["idioma"], "en")
        self.assertIn("usa `rehacer`", self.estudiar(YOUTUBE, idioma="fr")["mensaje"])


class EnElPanel(ConYoutube):
    def test_pegar_la_direccion_deja_la_guia_pedida(self):
        self.assertIn('action="/estudios"', self.pagina("/"))
        r = self.enviar(f"https://youtu.be/{UNO}?si=a&b=c")
        self.assertEqual(r.estado, 303, r.texto)
        ruta = r.cabeceras["Location"]
        numero = int(ruta.rsplit("/", 1)[1])
        self.servidor.esperar_estado(numero, "completa")
        [pedida] = self.servidor.usar("listar_guias_pedidas")["guias"]
        self.assertEqual((pedida["id"], pedida["numero"], pedida["titulo"], pedida["rehacer"]), (numero, 1, "Sodio frente a litio", False))
        pagina = self.pagina(ruta)
        self.assertIn("Guía pedida", pagina)
        self.assertIn("Estudio de una fuente", pagina)
        self.assertNotIn("falta el informe", pagina)

        self.servidor.usar("entregar_guia", id=numero, numero=1, **guia())
        self.assertIn("Ver la guía de lecciones", self.pagina(ruta))
        self.assertEqual(self.servidor.usar("listar_guias_pedidas")["guias"], [])

        # Otra vez la misma: lo guardado, sin pedir nada. Rehacer es aparte.
        self.assertEqual(self.enviar(YOUTUBE).cabeceras["Location"], ruta)
        self.assertEqual(self.servidor.usar("listar_guias_pedidas")["guias"], [])
        self.assertIn("Estudiar de nuevo", self.pagina(ruta))
        otra = self.enviar(YOUTUBE, rehacer="si").cabeceras["Location"]
        self.assertNotEqual(otra, ruta)

    def test_lo_que_un_agente_empezo_tambien_queda_pedido(self):
        numero = self.terminado(YOUTUBE)["id"]
        self.assertEqual(self.servidor.usar("listar_guias_pedidas")["guias"], [])
        self.enviar(YOUTUBE)
        self.assertEqual([g["id"] for g in self.servidor.usar("listar_guias_pedidas")["guias"]], [numero])

    def test_sin_texto_no_queda_ninguna_guia_pedida(self):
        ruta = self.enviar(f"https://youtu.be/{DOS}").cabeceras["Location"]
        self.servidor.esperar_estado(int(ruta.rsplit("/", 1)[1]), "completa")
        self.enviar(f"https://youtu.be/{DOS}")
        self.assertEqual(self.servidor.usar("listar_guias_pedidas")["guias"], [])
        pagina = self.pagina(ruta)
        self.assertIn("No se puede escribir su guía", pagina)
        self.assertNotIn("Guía pedida", pagina)

    def test_un_rechazo_explica_por_que_y_conserva_lo_escrito_escapado(self):
        r = self.enviar('https://ejemplo.com/"><script>alert(1)</script>')
        self.assertEqual(r.estado, 400)
        self.assertNotIn("<script>alert", r.texto)
        self.assertIn('value="https://ejemplo.com/&quot;', r.texto.replace("&#34;", "&quot;"))
        self.assertIn('action="/estudios"', r.texto)
        self.assertEqual(self.lista(), [])

    def test_tras_un_fallo_pegarla_otra_vez_lo_intenta_de_nuevo(self):
        self.servidor.programas.youtube([{**video(UNO), "leer": "error:ERROR: Video unavailable"}])
        ruta = self.enviar(YOUTUBE).cabeceras["Location"]
        self.servidor.esperar_estado(int(ruta.rsplit("/", 1)[1]), "fallida")
        self.assertIn("No se pudo leer: ERROR: Video unavailable", self.pagina(ruta))
        self.assertNotEqual(self.enviar(YOUTUBE).cabeceras["Location"], ruta)

    def test_otra_web_no_puede_pedir_estudios(self):
        r = self.servidor.pedir("POST", "/estudios", cuerpo=b"url=x", cabeceras={"Origin": "https://ejemplo.com"})
        self.assertEqual(r.estado, 403)


class ConVideo(Estudios, ConGemini):
    videos = [con_subtitulos(video(UNO, "Sodio frente a litio", duration=5400), "es", TRAMOS), video(DOS, "Sin subtítulos")]

    def test_gemini_ve_el_video_y_las_notas_van_con_el_encargo(self):
        # Hora y media: más de lo que se elige solo, pero aquí se ha pedido este vídeo.
        e = self.terminado(YOUTUBE)
        self.assertEqual(self.vistos(), [UNO])
        self.assertIn("Sodio frente a litio", self.peticiones()[0]["cuerpo"]["input"][1]["text"])
        self.assertEqual((e["estado"], e["notas"]["estado"], e["notas"]["cuantas"]), ("encargo", "vistas", 1))
        self.assertIn("leer_notas_de_video", e["mensaje"])
        leidas = self.servidor.usar("leer_notas_de_video", id=e["id"], numero=1)
        self.assertEqual([n["texto"] for n in leidas["notas"]], [GRAFICA[1]])
        self.assertIn("1 nota", self.pagina(f"/investigaciones/{e['id']}"))

    def test_el_encargo_no_espera_a_que_gemini_acabe(self):
        # Los dos programas falsos miran un archivo con el mismo nombre, cada uno junto a su guion:
        # con el de yt-dlp en otra carpeta, solo se retiene a Gemini.
        carpeta = self.servidor.programas.carpeta
        (carpeta / "otra").mkdir()
        (carpeta / "youtube.json").rename(carpeta / "otra" / "youtube.json")
        orden = (carpeta / "yt-dlp").read_text().split("\n", 1)[1]
        self.servidor.programas.poner("yt-dlp", orden.replace("youtube.json", "otra/youtube.json"))
        retenido = carpeta / f"retener-{UNO}"
        retenido.touch()
        numero = self.estudiar(YOUTUBE)["id"]
        self.servidor.esperar_estado(numero, "viendo vídeos")
        e = self.estudiar(YOUTUBE)
        self.assertEqual((e["id"], e["estado"], e["notas"]["estado"]), (numero, "encargo", "en marcha"))
        retenido.unlink()
        self.servidor.esperar_estado(numero, "completa")

    def test_se_puede_no_ver_el_video(self):
        e = self.terminado(YOUTUBE, ver_video=False)
        self.assertEqual((self.vistos(), e["notas"]["estado"]), ([], "no hay"))

    def test_sin_cuota_la_guia_se_puede_escribir_igual(self):
        self.gemini({UNO: [DIARIO]})
        e = self.terminado(YOUTUBE)
        self.assertEqual((e["estado"], e["notas"]["estado"]), ("encargo", "no hay"))
        self.assertIn("cuota diaria", e["notas"]["aviso"])
        i = self.servidor.usar("consultar_investigacion", id=e["id"])
        self.assertEqual(i["estado"], "incompleta")
        self.assertNotIn("informe", i["motivo"])
        self.servidor.usar("entregar_guia", id=e["id"], numero=1, **guia())
        self.assertTrue(self.servidor.herramienta("entregar_informe", {"id": e["id"]})["isError"])

    def test_sin_texto_pero_con_notas_lo_dice(self):
        self.gemini({DOS: [notas(GRAFICA)]})
        e = self.terminado(f"https://youtu.be/{DOS}")
        self.assertEqual((e["estado"], e["notas"]["cuantas"]), ("sin texto", 1))
        self.assertIn("1 nota", e["falta"])


class DeArxiv(Estudios, ConPapers):
    def test_abs_y_pdf_son_el_mismo_paper_y_solo_se_pide_su_ficha(self):
        self.papers(arxiv=[de_arxiv(7, resumen="Sodium cells cost less than lithium ones.", hace_dias=4000)])
        e = self.terminado("https://arxiv.org/pdf/9901.00007v3.pdf")
        self.assertEqual((e["estado"], e["enlace"]), ("encargo", "https://arxiv.org/abs/9901.00007"))
        self.assertEqual((e["fuente"]["titulo"], e["fuente"]["canal"]), ("Paper 7 de arXiv", "papers"))
        self.assertEqual([t["texto"] for t in e["encargo"]["tramos"]], ["Sodium cells cost less than lithium ones."])
        self.assertIn("resumen del paper", e["falta"])
        for escrita in ["arxiv.org/abs/9901.00007v1", "http://export.arxiv.org/pdf/9901.00007", "https://www.arxiv.org/html/9901.00007v2"]:
            self.assertEqual(self.estudiar(escrita)["id"], e["id"], escrita)
        [llamada] = self.llamadas()
        self.assertEqual((llamada["sitio"], llamada["consulta"]["id_list"]), ("export.arxiv.org", "9901.00007"))

    def test_un_numero_que_no_existe_se_explica(self):
        self.papers(arxiv=[de_arxiv(7)])
        e = self.terminado("https://arxiv.org/abs/9901.00008")
        self.assertEqual(e["estado"], "fallido")
        self.assertIn("arXiv no tiene ningún paper con el número 9901.00008", e["mensaje"])

    def test_los_numeros_antiguos_tambien_valen(self):
        self.papers(arxiv=[{**de_arxiv(7), "id": "http://arxiv.org/abs/math/0309136v1"}])
        e = self.terminado("https://arxiv.org/abs/math.GT/0309136")
        self.assertEqual((e["estado"], e["enlace"]), ("encargo", "https://arxiv.org/abs/math/0309136"))

    def test_si_arxiv_falla_se_dice_quien_ha_fallado(self):
        self.papers(modo_arxiv="http:503:fuera")
        self.assertIn("arXiv falló: contestó con el error 503", self.terminado("https://arxiv.org/abs/9901.00007")["mensaje"])


class DeRedes(Estudios, PruebaConServidor):
    def test_un_reel_se_estudia_con_su_descripcion_y_dice_que_falta(self):
        codigo = instagram_codigo(hace_dias=900)
        poner_red(self.servidor.programas, instagram_publicacion(codigo, "Tres ideas\nLa segunda es la mejor"))
        poner_navegador(self.servidor.programas)
        e = self.terminado(f"https://www.instagram.com/sodio.lab/reel/{codigo}/?igsh=abc")
        self.assertEqual((e["estado"], e["enlace"]), ("encargo", instagram_enlace(codigo)))
        self.assertEqual([t["texto"] for t in e["encargo"]["tramos"]], ["Tres ideas", "La segunda es la mejor"])
        self.assertIn("Falta la transcripción", e["falta"])
        self.assertIn("lo que dice esa descripción", e["falta"])
        # Solo esa publicación: ni búsqueda por tema ni navegador.
        self.assertEqual(direcciones(self.servidor.programas), [instagram_enlace(codigo) + "embed/captioned/"])
        self.assertEqual(navegaciones(self.servidor.programas), [])
        self.assertIn("Falta la transcripción", self.pagina(f"/investigaciones/{e['id']}"))

    def test_un_reel_sin_descripcion_no_da_para_guia(self):
        codigo = instagram_codigo()
        poner_red(self.servidor.programas, instagram_publicacion(codigo, ""))
        e = self.terminado(instagram_enlace(codigo))
        self.assertEqual(e["estado"], "sin texto")
        self.assertIn("los reels no se transcriben", e["falta"])
        self.assertIn("está en el original", e["falta"])

    def test_un_video_de_tiktok(self):
        clave = tiktok_clave(hace_dias=900)
        poner_red(self.servidor.programas, tiktok_video("sodio.lab", clave, "Tres ideas de baterías"))
        e = self.terminado(f"https://m.tiktok.com/@Sodio.Lab/video/{clave}?is_from_webapp=1")
        self.assertEqual((e["estado"], e["enlace"]), ("encargo", tiktok_enlace("sodio.lab", clave)))
        self.assertIn("Falta la transcripción", e["falta"])
        self.assertEqual(direcciones(self.servidor.programas), [tiktok_enlace("sodio.lab", clave)])

    def test_si_la_red_limita_las_peticiones_se_dice(self):
        clave = tiktok_clave()
        poner_red(self.servidor.programas, {tiktok_enlace("sodio.lab", clave): {"estado": 429}})
        e = self.terminado(tiktok_enlace("sodio.lab", clave))
        self.assertEqual(e["estado"], "fallido")
        self.assertIn("No se pudo leer: TikTok está limitando las peticiones", e["mensaje"])



class EnLaBusqueda(Estudios, ConGemini):
    videos = [con_subtitulos(video(UNO, "Sodio frente a litio"), "es", TRAMOS)]

    def test_se_encuentran_su_texto_sus_notas_y_su_guia(self):
        e = self.terminado(YOUTUBE)
        self.servidor.usar("entregar_guia", id=e["id"], numero=1, **guia())
        for texto, tipo in [("millones de ciclos", "fuente"), ("gráfica de barras", "notas"), ("mide el peso", "guia")]:
            with self.subTest(tipo):
                r = self.servidor.usar("buscar", texto=texto, tipo=tipo)
                self.assertEqual([(h["investigacion"], h["tema"]) for h in r["resultados"]], [(e["id"], "Sodio frente a litio")])


if __name__ == "__main__":
    unittest.main()
