"""Una investigación con YouTube: qué recoge, qué falla y cómo sigue."""

import signal
import unittest
import urllib.parse

from arnes import PruebaConServidor, con_subtitulos, esperar_a, video

LIMITADO = "ERROR: [youtube] x: Sign in to confirm you’re not a bot."


def videos(cuantos):
    return [video(f"aaaaaaaaaa{n}", f"Vídeo {n}") for n in range(1, cuantos + 1)]


class Recoger(PruebaConServidor):
    def test_recoge_los_videos_de_un_tema_con_sus_metricas_y_su_transcripcion(self):
        primero = con_subtitulos(
            video("aaaaaaaaaa1", "Sodio <b>frente</b> a litio", timestamp=None, upload_date="20990102"),
            "es",
            [(0, 1500, "Hola\u00a0\na todos"), (61500, 2000, "el sodio es barato")],
        )
        segundo = con_subtitulos(
            video("aaaaaaaaaa2", "Sodium", language="en-US", like_count=None),
            "en-orig",
            [(100, 900, "sodium is"), (900, 100, "\n"), (1000, 900, "cheap")],
            automaticos=True,
        )
        tercero = video("aaaaaaaaaa3", "Sin subtítulos")
        self.servidor.programas.youtube([primero, segundo, tercero])

        numero = self.servidor.investigar(objetivo="Elegir batería", max_fuentes=10)
        i = self.servidor.esperar_estado(numero, "redactando")

        self.assertEqual(i["tema"], "Baterías de sodio")
        self.assertEqual(i["objetivo"], "Elegir batería")
        self.assertEqual(i["fuentes"], 3)
        self.assertEqual(
            i["canales"],
            [
                {
                    "canal": "youtube",
                    "estado": "corto",
                    "motivo": "Se recogieron 3 de 10 (0 descartadas, 0 con fallo). No hay más resultados.",
                    "terminado": True,
                    "pedidas": 10,
                    "recogidas": 3,
                    "descartadas": 0,
                    "descartes": [],
                    "fallidas": 0,
                }
            ],
        )

        fuentes = self.servidor.usar("listar_fuentes", id=numero)["fuentes"]
        self.assertEqual([f["numero"] for f in fuentes], [1, 2, 3])
        self.assertEqual(
            fuentes[0],
            {
                "numero": 1,
                "canal": "youtube",
                "titulo": "Sodio <b>frente</b> a litio",
                "autor": "Canal inventado",
                "enlace": "https://www.youtube.com/watch?v=aaaaaaaaaa1",
                "publicada_en": "2099-01-02",
                "metricas": {"vistas": 1200, "me_gusta": 34, "comentarios": 5, "citas": None},
                "duracion_s": 61,
                "tipo_texto": "subtítulos",
                "idioma_texto": "es",
                "sin_texto": "",
                "ronda": 1,
            },
        )
        self.assertRegex(fuentes[1]["publicada_en"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
        self.assertIsNone(fuentes[1]["metricas"]["me_gusta"])
        self.assertEqual(fuentes[2]["sin_texto"], "El vídeo no tiene subtítulos.")

        leida = self.servidor.usar("leer_fuente", id=numero, numero=1)
        self.assertEqual(
            leida["tramos"],
            [
                {"inicio_ms": 0, "fin_ms": 1500, "texto": "Hola a todos"},
                {"inicio_ms": 61500, "fin_ms": 63500, "texto": "el sodio es barato"},
            ],
        )
        segunda = self.servidor.usar("leer_fuente", id=numero, numero=2)
        self.assertEqual(segunda["fuente"]["tipo_texto"], "subtítulos automáticos")
        self.assertEqual(segunda["fuente"]["idioma_texto"], "en")
        self.assertEqual([t["texto"] for t in segunda["tramos"]], ["sodium is", "cheap"])

    def test_el_tema_llega_a_youtube_como_texto_y_no_como_opcion(self):
        self.servidor.programas.youtube(videos(1))
        tema = '--exec "touch /tmp/x" & sp=1 #ñ 100%'
        self.servidor.esperar_estado(self.servidor.investigar(tema, max_fuentes=10), "redactando")
        busqueda = self.servidor.programas.llamadas()[0]
        self.assertEqual(busqueda[-2], "--")
        consulta = urllib.parse.parse_qs(urllib.parse.urlsplit(busqueda[-1]).query)
        self.assertEqual(consulta["search_query"], [tema])
        self.assertEqual(consulta["sp"], ["EgQIBBAB"])

    def test_no_pide_lo_que_no_parece_un_video(self):
        raros = [{"id": "--exec"}, {"id": "../../../aa"}, {"id": None}, {"title": "sin clave"}, {"id": "aaaaaaaaaa1"}]
        self.servidor.programas.youtube(videos(1), busqueda=raros)
        i = self.servidor.esperar_estado(self.servidor.investigar(max_fuentes=10), "redactando")
        self.assertEqual(i["fuentes"], 1)
        self.assertEqual(i["canales"][0]["estado"], "corto")
        self.assertEqual(len(self.servidor.programas.llamadas()), 2)

    def test_prefiere_lo_escrito_a_mano_en_el_idioma_hablado(self):
        def con(clave, hablado, escritos=(), automaticos=()):
            v = video(clave, language=hablado)
            for idioma in escritos:
                con_subtitulos(v, idioma, [(0, 1, idioma)])
            for idioma in automaticos:
                con_subtitulos(v, idioma, [(0, 1, idioma)], automaticos=True)
            return v

        self.servidor.programas.youtube(
            [
                con("aaaaaaaaaa1", "en-US", ["es", "en-GB", "en-US"], ["es", "en-orig"]),
                con("aaaaaaaaaa2", "en", ["es", "en-GB"], ["en-orig", "en"]),
                con("aaaaaaaaaa3", "en", ["es"], ["ab", "en-orig", "en"]),
                con("aaaaaaaaaa4", None, ["live_chat", "de"], ["en-orig", "en"]),
                con("aaaaaaaaaa5", None, [".*", "fr"]),
            ]
        )
        numero = self.servidor.investigar(max_fuentes=10)
        self.servidor.esperar_estado(numero, "redactando")
        fuentes = self.servidor.usar("listar_fuentes", id=numero)["fuentes"]
        self.assertEqual(
            [(f["tipo_texto"], f["idioma_texto"]) for f in fuentes],
            [
                ("subtítulos", "en-US"),
                ("subtítulos", "en-GB"),
                ("subtítulos automáticos", "en"),
                ("subtítulos automáticos", "en"),
                ("subtítulos", "fr"),
            ],
        )

    def test_no_toma_por_original_la_pista_de_un_doblaje(self):
        """YouTube da una pista «-orig» por cada idioma al que ha doblado el vídeo."""

        def doblado(clave, hablado, pistas, audios):
            v = video(clave, language=hablado, formats=[{"language": a} for a in [None, *audios]])
            for pista in pistas:
                con_subtitulos(v, pista, [(0, 1000, f"texto de {pista}")], automaticos=True)
            return v

        self.servidor.programas.youtube(
            [
                doblado("aaaaaaaaaa1", "en-US", ["ar-orig", "en-orig", "es-orig"], ["ar", "en-US", "es-US"]),
                # Se habla en urdu y solo hay pista del doblaje al inglés: no es lo que se dijo.
                doblado("aaaaaaaaaa2", "ur", ["en-orig"], ["en-US", "ur"]),
                # Sin doblajes, la única pista es la original aunque el idioma lleve otro nombre.
                doblado("aaaaaaaaaa3", "he", ["iw-orig"], ["he"]),
                # Sin saber en qué idioma se habla no se puede elegir entre varias.
                doblado("aaaaaaaaaa4", None, ["ar-orig", "en-orig"], ["ar", "en-US"]),
            ]
        )
        numero = self.servidor.investigar(max_fuentes=10)
        self.servidor.esperar_estado(numero, "redactando")
        fuentes = self.servidor.usar("listar_fuentes", id=numero)["fuentes"]
        self.assertEqual([f["idioma_texto"] for f in fuentes], ["en", "", "iw", ""])
        self.assertIn("idioma en que se habla", fuentes[1]["sin_texto"])

    def test_descarta_lo_antiguo_y_los_directos_sin_acabar(self):
        self.servidor.programas.youtube(
            [
                video("aaaaaaaaaa1", hace_dias=8),
                video("aaaaaaaaaa2", live_status="is_upcoming"),
                video("aaaaaaaaaa3", timestamp=None),
                video("aaaaaaaaaa4", hace_dias=6),
            ]
        )
        numero = self.servidor.investigar(max_fuentes=10, antiguedad="7d")
        i = self.servidor.esperar_estado(numero, "redactando")
        [canal] = i["canales"]
        self.assertEqual((canal["estado"], canal["recogidas"], canal["descartadas"]), ("corto", 1, 3))
        self.assertIn("1 de 10", canal["motivo"])
        self.assertEqual(
            {d["motivo"]: d["cuantas"] for d in canal["descartes"]},
            {
                "Es un directo que aún no ha terminado.": 1,
                "No se sabe cuándo se publicó.": 1,
                "Se publicó antes de lo pedido.": 1,
            },
        )
        [fuente] = self.servidor.usar("listar_fuentes", id=numero)["fuentes"]
        self.assertTrue(fuente["enlace"].endswith("aaaaaaaaaa4"))

    def test_el_agente_lee_un_texto_largo_por_partes(self):
        largo = con_subtitulos(video("aaaaaaaaaa1"), "es", [(n * 1000, 1000, f"{n} " + "x" * 90) for n in range(1000)])
        self.servidor.programas.youtube([largo])
        numero = self.servidor.investigar(max_fuentes=10)
        self.servidor.esperar_estado(numero, "redactando")
        leidos, desde, partes = [], 0, 0
        while desde is not None:
            parte = self.servidor.usar("leer_fuente", id=numero, numero=1, desde=desde)
            self.assertLess(sum(len(t["texto"]) for t in parte["tramos"]), 21_000)
            leidos += [t["inicio_ms"] for t in parte["tramos"]]
            desde, partes = parte["siguiente"], partes + 1
        self.assertEqual(leidos, [n * 1000 for n in range(1000)])
        self.assertGreater(partes, 1)
        self.assertEqual(self.servidor.usar("leer_fuente", id=numero, numero=1, desde=5000)["tramos"], [])


class Colgados(PruebaConServidor):
    def preparar(self):
        # Da tiempo a contestar a los que no se cuelgan, aunque la máquina esté cargada.
        self.servidor.espera = 4

    def test_un_video_que_falla_no_detiene_los_demas_y_se_dice_por_que(self):
        lista = videos(7)
        lista[0]["leer"] = "error:ERROR: [youtube] x: Private <b>video</b>"
        lista[1]["leer"] = "cortado"
        lista[2]["leer"] = "colgado"
        lista[3]["leer"] = "error:ERROR: [youtube] x: Sign in to confirm your age."
        for v in lista[4:6]:
            con_subtitulos(v, "es", [(0, 1, "hola")])
        lista[4]["subtitulos"] = "colgado"
        lista[5]["subtitulos"] = "roto"
        self.servidor.programas.youtube(lista)

        numero = self.servidor.investigar(max_fuentes=10)
        i = self.servidor.esperar_estado(numero, "redactando", segundos=60)
        [canal] = i["canales"]
        self.assertEqual((canal["estado"], canal["recogidas"], canal["fallidas"]), ("corto", 3, 4))
        self.assertEqual([f["titulo"] for f in i["faltan"]], ["Vídeo 1", "Vídeo 2", "Vídeo 3", "Vídeo 4"])
        motivos = [f["motivo"] for f in i["faltan"]]
        self.assertIn("Private <b>video</b>", motivos[0])
        self.assertIn("cortados", motivos[1])
        self.assertIn("no contestó en 4 segundos", motivos[2])
        self.assertIn("confirm your age", motivos[3])
        fuentes = self.servidor.usar("listar_fuentes", id=numero)["fuentes"]
        self.assertIn("no contestó", fuentes[0]["sin_texto"])
        self.assertIn("cortados", fuentes[1]["sin_texto"])

        panel = self.servidor.ver(f"/investigaciones/{numero}").texto
        self.assertIn("Private &lt;b&gt;video&lt;/b&gt;", panel)
        self.assertNotIn("<b>video", panel)

    def test_si_la_busqueda_no_contesta_termina_fallida(self):
        self.servidor.programas.youtube(videos(2), buscar="colgado")
        i = self.servidor.esperar_estado(self.servidor.investigar(), "fallida", segundos=60)
        self.assertIn("No se ha recogido ninguna fuente", i["motivo"])
        self.assertIn("no contestó", i["motivo"])
        self.assertEqual(i["canales"][0]["estado"], "fallido")


class Fallos(PruebaConServidor):
    def test_si_no_se_puede_buscar_termina_fallida_y_explica_por_que(self):
        for modo, motivo in [
            ("cortado", "cortada"),
            (LIMITADO.replace("ERROR", "error:ERROR", 1), "limitando"),
        ]:
            with self.subTest(modo):
                self.servidor.programas.youtube(videos(2), buscar=modo)
                i = self.servidor.esperar_estado(self.servidor.investigar(), "fallida")
                self.assertIn("No se ha recogido ninguna fuente", i["motivo"])
                self.assertIn(motivo, i["motivo"])
                self.assertEqual(i["canales"][0]["estado"], "fallido")

        self.servidor.programas.quitar("yt-dlp")
        i = self.servidor.esperar_estado(self.servidor.investigar(), "fallida")
        self.assertIn("yt-dlp no está instalado", i["motivo"])

    def test_un_tema_sin_resultados_termina_fallida_y_lo_dice(self):
        self.servidor.programas.youtube([])
        i = self.servidor.esperar_estado(self.servidor.investigar(), "fallida")
        self.assertIn("No hay más resultados", i["motivo"])

    def test_si_youtube_limita_las_peticiones_deja_de_insistir(self):
        for donde in ["leer", "subtitulos"]:
            with self.subTest(donde):
                lista = videos(5)
                con_subtitulos(lista[1], "es", [(0, 1, "hola")])
                lista[1][donde] = "error:" + LIMITADO
                self.servidor.programas.youtube(lista)
                antes = len(self.servidor.programas.llamadas())
                i = self.servidor.esperar_estado(self.servidor.investigar(max_fuentes=10), "redactando")
                [canal] = i["canales"]
                self.assertEqual(canal["estado"], "corto")
                self.assertIn("limitando", canal["motivo"])
                self.assertEqual(i["fuentes"], 1 if donde == "leer" else 2)
                # Buscar, el primer vídeo, el segundo y, si llegó a pedirlos, sus subtítulos.
                self.assertEqual(
                    len(self.servidor.programas.llamadas()) - antes, 3 if donde == "leer" else 4
                )

    def test_con_muchos_fallos_seguidos_no_prueba_todos_los_videos(self):
        lista = videos(9)
        for v in lista:
            v["leer"] = "error:ERROR: sin red"
        self.servidor.programas.youtube(lista)
        i = self.servidor.esperar_estado(self.servidor.investigar(max_fuentes=10), "fallida")
        self.assertIn("5 fallos seguidos", i["motivo"])
        self.assertIn("sin red", i["motivo"])
        self.assertEqual(i["canales"][0]["fallidas"], 5)

    def test_unos_enlaces_caidos_no_dejan_sin_fuentes_al_canal(self):
        self.servidor.programas.youtube(videos(8))
        caidos = [f"https://www.youtube.com/watch?v=caidocaido{n}" for n in range(6)]
        i = self.servidor.esperar_estado(self.servidor.investigar(max_fuentes=10, enlaces=caidos), "redactando", "fallida")
        self.assertEqual((i["estado"], i["fuentes"], i["canales"][0]["fallidas"]), ("redactando", 8, 6))

    def test_se_eligen_los_canales_y_se_rechazan_los_que_no_valen(self):
        self.servidor.programas.youtube(videos(1))
        numero = self.servidor.investigar(max_fuentes=10, canales=["youtube"])
        i = self.servidor.esperar_estado(numero, "redactando")
        self.assertEqual([c["canal"] for c in i["canales"]], ["youtube"])

        for canales, motivo in ((["inventado"], "No existe el canal"), (["youtube", "youtube"], "repetido")):
            with self.subTest(canales=canales):
                r = self.servidor.herramienta("iniciar_investigacion", {"tema": "Sodio", "canales": canales})
                self.assertTrue(r["isError"])
                self.assertIn(motivo, r["content"][0]["text"])
        self.assertEqual(len(self.servidor.usar("listar_investigaciones")["investigaciones"]), 1)

    def test_explica_lo_que_esta_mal_en_la_peticion(self):
        for argumentos, motivo in [
            ({}, "tema"),
            ({"tema": " \n "}, "Falta el tema"),
            ({"tema": "x" * 501}, "demasiado largo"),
            ({"tema": "x", "max_fuentes": 0}, "max_fuentes"),
            ({"tema": "x", "max_fuentes": 1001}, "max_fuentes"),
            ({"tema": "x", "max_fuentes": "diez"}, "max_fuentes"),
            ({"tema": "x", "antiguedad": "ayer"}, "antiguedad"),
        ]:
            with self.subTest(argumentos=str(argumentos)[:40]):
                r = self.servidor.herramienta("iniciar_investigacion", argumentos)
                self.assertTrue(r["isError"])
                self.assertIn(motivo, r["content"][0]["text"])
        for nombre in ["consultar_investigacion", "cancelar_investigacion", "listar_fuentes"]:
            self.assertTrue(self.servidor.herramienta(nombre, {"id": 99})["isError"])
        self.assertTrue(self.servidor.herramienta("leer_fuente", {"id": 99, "numero": 1})["isError"])
        self.assertEqual(self.servidor.ver("/api/investigaciones").json, {"investigaciones": []})


class Seguir(PruebaConServidor):
    def empezar_y_parar_en(self, clave, cuantos=4):
        """Una investigación detenida mientras lee ese vídeo."""
        self.servidor.programas.youtube(videos(cuantos), busquedas={"Otro": [{"id": "aaaaaaaaaa1"}]})
        self.servidor.programas.retener(clave)
        numero = self.servidor.investigar(max_fuentes=10)
        self.assertTrue(esperar_a(lambda: self.servidor.programas.veces_leido(clave) == 1))
        return numero

    def test_el_avance_se_ve_mientras_recoge_y_no_ocupa_a_los_demas(self):
        numero = self.empezar_y_parar_en("aaaaaaaaaa3")
        en_cola = [self.servidor.investigar(f"Otro {n}", max_fuentes=10) for n in range(5)]
        i = self.servidor.usar("consultar_investigacion", id=numero)
        self.assertEqual((i["estado"], i["fuentes"]), ("recogiendo", 2))
        self.assertEqual(i["canales"][0]["terminado"], False)
        panel = self.servidor.ver(f"/investigaciones/{numero}").texto
        self.assertIn("<b>2</b> de 10 fuentes", panel)
        self.assertIn('data-en-marcha="si"', panel)
        self.assertIn('src="/panel.js"', panel)
        self.assertIn("data-en-marcha", self.servidor.ver("/panel.js").texto)
        self.assertEqual(self.servidor.usar("consultar_investigacion", id=en_cola[0])["estado"], "en cola")
        # Todo se ha contestado con el vídeo aún sin leer.
        self.assertEqual(self.servidor.usar("consultar_investigacion", id=numero)["fuentes"], 2)

        self.servidor.programas.soltar("aaaaaaaaaa3")
        self.servidor.esperar_estado(numero, "redactando")
        self.assertIn('data-en-marcha="no"', self.servidor.ver(f"/investigaciones/{numero}").texto)
        for n in en_cola:
            self.servidor.esperar_estado(n, "redactando")

    def test_cancelar_corta_lo_que_estaba_leyendo_y_conserva_lo_recogido(self):
        numero = self.empezar_y_parar_en("aaaaaaaaaa3")
        siguiente = self.servidor.investigar("Otro", max_fuentes=10)
        self.assertEqual(self.servidor.usar("cancelar_investigacion", id=numero)["estado"], "cancelada")
        # Pasa a la siguiente aunque el vídeo siga sin contestar.
        self.servidor.esperar_estado(siguiente, "redactando", segundos=5)
        self.servidor.programas.soltar("aaaaaaaaaa3")

        self.servidor.parar()
        self.servidor.arrancar()
        # La cola ya ha avanzado: si la cancelada fuera a seguir, iría delante.
        self.servidor.esperar_estado(self.servidor.investigar("Otro", max_fuentes=10), "redactando")
        i = self.servidor.usar("consultar_investigacion", id=numero)
        self.assertEqual((i["estado"], i["fuentes"]), ("cancelada", 2))
        self.assertEqual(self.servidor.programas.veces_leido("aaaaaaaaaa4"), 0)
        self.assertEqual(self.servidor.usar("cancelar_investigacion", id=numero)["estado"], "cancelada")

    def test_se_cancela_desde_el_panel_pero_no_desde_otra_web(self):
        numero = self.empezar_y_parar_en("aaaaaaaaaa1")
        ruta = f"/investigaciones/{numero}/cancelar"
        self.assertIn(f'action="{ruta}"', self.servidor.ver(f"/investigaciones/{numero}").texto)
        ajena = self.servidor.pedir("POST", ruta, cuerpo=b"", cabeceras={"Origin": "http://malo.example"})
        self.assertEqual(ajena.estado, 403)
        self.assertEqual(self.servidor.usar("consultar_investigacion", id=numero)["estado"], "recogiendo")

        propia = {"Origin": f"http://{self.servidor.anfitrion}", "Content-Type": "application/x-www-form-urlencoded"}
        r = self.servidor.pedir("POST", ruta, cuerpo=b"", cabeceras=propia)
        self.assertEqual((r.estado, r.cabeceras["Location"]), (303, f"/investigaciones/{numero}"))
        panel = self.servidor.ver(f"/investigaciones/{numero}").texto
        self.assertIn("Cancelada", panel)
        self.assertNotIn("<form", panel)

    def test_no_se_cancela_lo_que_ya_termino(self):
        self.servidor.programas.youtube([])
        numero = self.servidor.investigar()
        self.servidor.esperar_estado(numero, "fallida")
        r = self.servidor.herramienta("cancelar_investigacion", {"id": numero})
        self.assertTrue(r["isError"])
        self.assertEqual(self.servidor.usar("consultar_investigacion", id=numero)["estado"], "fallida")

    def test_tras_reiniciar_continua_sin_repetir_lo_recogido(self):
        for senal in [signal.SIGTERM, signal.SIGKILL]:
            with self.subTest(senal.name):
                self.servidor.programas.registro.unlink(missing_ok=True)
                numero = self.empezar_y_parar_en("aaaaaaaaaa3")
                antes = self.servidor.usar("listar_fuentes", id=numero)["fuentes"]
                self.assertEqual(len(antes), 2)
                self.servidor.parar(senal)
                self.servidor.programas.soltar("aaaaaaaaaa3")
                self.servidor.arrancar()

                i = self.servidor.esperar_estado(numero, "redactando")
                self.assertEqual((i["fuentes"], i["canales"][0]["fallidas"]), (4, 0))
                fuentes = self.servidor.usar("listar_fuentes", id=numero)["fuentes"]
                self.assertEqual(fuentes[:2], antes)
                self.assertEqual([f["numero"] for f in fuentes], [1, 2, 3, 4])
                veces = [self.servidor.programas.veces_leido(f"aaaaaaaaaa{n}") for n in range(1, 5)]
                self.assertEqual(veces, [1, 1, 2, 1])
                busquedas = [a for a in self.servidor.programas.llamadas() if "/results?" in a[-1]]
                self.assertEqual(len(busquedas), 1)


class Panel(PruebaConServidor):
    def test_las_paginas_escapan_lo_que_viene_de_fuera(self):
        malo = "<script>alert(1)</script>"
        v = con_subtitulos(video("aaaaaaaaaa1", malo, channel=malo), "es", [(61500, 10, malo)])
        self.servidor.programas.youtube([v])
        numero = self.servidor.investigar(malo, objetivo=malo, max_fuentes=10)
        self.servidor.esperar_estado(numero, "redactando")
        for ruta in ["/", f"/investigaciones/{numero}", f"/investigaciones/{numero}/fuentes/1"]:
            with self.subTest(ruta):
                texto = self.servidor.ver(ruta).texto
                self.assertIn("&lt;script&gt;alert(1)", texto)
                self.assertNotIn("<script>alert", texto)
        ficha = self.servidor.ver(f"/investigaciones/{numero}/fuentes/1").texto
        self.assertIn("1:01", ficha)
        self.assertIn('href="https://www.youtube.com/watch?v=aaaaaaaaaa1"', ficha)
        self.assertIn("1200 vistas", ficha)

    def test_lo_que_no_existe_da_404(self):
        for ruta in ["/investigaciones/1", "/investigaciones/x", "/investigaciones/1/fuentes/1"]:
            self.assertEqual(self.servidor.ver(ruta).estado, 404)


if __name__ == "__main__":
    unittest.main()
