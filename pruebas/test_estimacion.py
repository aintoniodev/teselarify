"""Cuánto tardará, qué cuota usará y de qué se avisa."""

import unittest

from arnes import PruebaConServidor, esperar_a, video
from test_gemini import DIARIO, DOS, GRAFICA, UNO, ConGemini, notas
from test_papers import de_openalex, poner_papers


class ConEstimacion(PruebaConServidor):
    def estimar(self, **argumentos):
        return self.servidor.usar("planificar_investigacion", **{"tema": "sodium battery", **argumentos})["estimacion"]

    def cuota(self, servicio, estimacion):
        [c] = [c for c in estimacion["cuotas"] if c["cuota"]["servicio"] == servicio]
        return c

    def panel(self, **argumentos):
        plan = self.servidor.usar("planificar_investigacion", **{"tema": "sodium battery", **argumentos})
        return self.servidor.ver(f"/planes/{plan['id']}").texto


class Estimar(ConEstimacion):
    def test_reparte_y_suma_el_tiempo_de_cada_canal(self):
        e = self.estimar(
            canales=["reddit", "papers", "youtube"],
            por_canal=[
                {"canal": "papers", "fuentes": 20, "busquedas": ["a", "b"]},
                {"canal": "youtube", "fuentes": 60, "busquedas": ["a", "b", "c"]},
            ],
            max_fuentes=100,
            videos=0,
        )
        canales = {c["canal"]: c for c in e["canales"]}
        # Lo de Reddit pasa a los demás, en proporción a 20 y 60.
        self.assertEqual({c: v["fuentes"] for c, v in canales.items()}, {"reddit": 0, "papers": 25, "youtube": 75})
        self.assertIn("Búsqueda desactivada", canales["reddit"]["desactivado"])
        self.assertEqual((canales["papers"]["segundos"], canales["youtube"]["segundos"]), (10, 3 * 5 + 75 * 7))
        self.assertEqual(e["segundos"], 10 + 540)
        self.assertEqual(e["videos"], {"cuantos": 0, "automatico": False, "segundos": 0})

    def test_tiktok_se_puede_buscar_y_cuenta_las_cuentas_que_abre(self):
        por_canal = [{"canal": "tiktok", "busquedas": ["sodio", "litio"], "fuentes": 10}]
        [c] = self.estimar(por_canal=por_canal, cuentas=[{"canal": "tiktok", "cuenta": "ana"}])["canales"]
        self.assertEqual((c["desactivado"], c["busquedas"], c["fuentes"]), ("", ["sodio", "litio"], 10))
        # Dos búsquedas de una página y diez cuentas, más la cuenta pedida, a 3 s; y 10 vídeos a 5 s.
        self.assertEqual(c["segundos"], 23 * 3 + 50)
        self.assertIn("No son todos los vídeos de TikTok", self.panel(por_canal=por_canal))

    def test_x_cuenta_como_mucho_las_busquedas_que_hace(self):
        por_canal = [{"canal": "x", "busquedas": [f"b{n}" for n in range(12)], "fuentes": 10}]
        [c] = self.estimar(por_canal=por_canal, cuentas=[{"canal": "x", "cuenta": "ana"}])["canales"]
        self.assertEqual((c["desactivado"], c["segundos"]), ("", 5 * 11 + 45))
        pagina = self.panel(por_canal=por_canal)
        self.assertIn("You.com", pagina)
        self.assertIn("puede dejar de funcionar", pagina)

    def test_avisa_de_lo_que_no_va_a_llegar(self):
        for argumentos, aviso in [
            ({"canales": ["youtube"], "max_fuentes": 1000}, "300 vídeos por hora"),
            ({"canales": ["youtube"], "max_fuentes": 200}, "con 1 búsquedas es difícil llegar a 200"),
            ({"canales": ["instagram"], "max_fuentes": 60}, "unas 48 publicaciones"),
            ({"canales": ["tiktok"], "max_fuentes": 60}, "unas 10 publicaciones"),
            ({"canales": ["reddit"]}, "terminará sin fuentes"),
            ({"canales": ["x"], "max_fuentes": 60}, "unas 6 publicaciones"),
            ({"por_canal": [{"canal": "x", "busquedas": [f"b{n}" for n in range(20)]}], "max_fuentes": 60}, "unas 30 publicaciones"),
            ({"canales": ["instagram"], "idioma_fuentes": "es"}, "Instagram no lo dice"),
        ]:
            with self.subTest(aviso=aviso):
                self.assertIn(aviso, " ".join(self.estimar(**argumentos)["avisos"]))
                self.assertIn(aviso, self.panel(**argumentos))
        self.assertEqual(self.estimar(canales=["youtube"], max_fuentes=50, videos=1)["avisos"], [])

    def test_los_tiempos_se_corrigen_con_lo_que_se_tarda_de_verdad(self):
        self.servidor.programas.youtube([video(f"aaaaaaaaa{n:02}") for n in range(40)])
        antes = self.estimar(canales=["youtube"], max_fuentes=40, videos=0)["canales"][0]
        self.assertEqual(antes["fuentes_medidas"], 0)
        numero = self.servidor.investigar(canales=["youtube"], max_fuentes=40)
        self.servidor.esperar_estado(numero, "redactando", segundos=60)
        self.servidor.parar()
        self.servidor.arrancar()
        despues = self.estimar(canales=["youtube"], max_fuentes=40, videos=0)["canales"][0]
        self.assertEqual(despues["fuentes_medidas"], 40)
        # El programa falso tarda mucho menos que YouTube.
        self.assertLess(despues["segundos"], antes["segundos"] * 0.7)

    def test_estudiar_un_video_no_cambia_lo_que_se_estima(self):
        self.servidor.programas.youtube([video("aaaaaaaaaa1", duration=3 * 3600)])
        antes = self.estimar(canales=["youtube"], max_fuentes=10)
        numero = self.servidor.usar("estudiar_url", url="https://youtu.be/aaaaaaaaaa1")["id"]
        self.servidor.esperar_estado(numero, "completa")
        self.assertEqual(self.estimar(canales=["youtube"], max_fuentes=10), antes)


class CuotaDeOpenAlex(ConEstimacion):
    def test_no_se_conoce_hasta_que_lo_dice_y_avisa_si_no_cabe(self):
        self.assertIn("no se conoce cuánta queda de las 100", self.servidor.ver("/planes/nuevo").texto)
        c = self.cuota("OpenAlex", self.estimar(canales=["papers"], max_fuentes=10))
        self.assertEqual((c["cuota"]["restante"], c["cabe"]), (None, None))
        self.assertIn("No se sabe si cabe", self.panel(canales=["papers"], max_fuentes=10))

        poner_papers(
            self.servidor.programas,
            [de_openalex(n) for n in range(1, 12)],
            cuota=("0.002", "0.1", "3600"),
        )
        numero = self.servidor.investigar(canales=["papers"], max_fuentes=10)
        self.servidor.esperar_estado(numero, "redactando")
        e = self.estimar(canales=["papers"], por_canal=[{"canal": "papers", "busquedas": [f"b{n}" for n in range(9)]}])
        c = self.cuota("OpenAlex", e)
        self.assertEqual((c["cuota"]["restante"], c["cuota"]["limite"], c["cabe"]), (2, 100, False))
        self.assertGreater(c["necesita"], 2)
        self.assertIn("No cabe en la cuota gratuita de OpenAlex", " ".join(e["avisos"]))
        panel = self.servidor.ver("/planes/nuevo").texto
        self.assertIn("quedan 2 de 100 páginas de resultados", panel)
        [suya] = [c for c in self.servidor.usar("consultar_cuota")["cuotas"] if c["servicio"] == "OpenAlex"]
        self.assertEqual(suya["restante"], 2)

    def test_cuando_se_renueva_lo_que_dijo_openalex_ya_no_vale(self):
        poner_papers(self.servidor.programas, [de_openalex(n) for n in range(1, 12)], cuota=("0.002", "0.1", "1"))
        self.servidor.esperar_estado(self.servidor.investigar(canales=["papers"], max_fuentes=10), "redactando")
        self.assertTrue(esperar_a(lambda: "no se conoce cuánta queda" in self.servidor.ver("/planes/nuevo").texto, 15))


class CuotaDeGemini(ConEstimacion, ConGemini):
    videos = [video(UNO, duration=3 * 3600), video(DOS, duration=3 * 3600)]

    def test_resta_lo_visto_hoy_y_avisa_si_no_cabe(self):
        self.gemini({UNO: [notas(GRAFICA)], DOS: [DIARIO]})
        c = self.cuota("Gemini", self.estimar(canales=["youtube"]))
        self.assertEqual((c["cuota"]["restante"], c["cuota"]["limite"], c["necesita"], c["cabe"]), (480, 480, 60, True))
        self.assertIn("Google no dice", c["cuota"]["detalle"])

        self.recoger(videos=1)
        e = self.estimar(canales=["youtube"], videos=3)
        c = self.cuota("Gemini", e)
        # Los vídeos recogidos duran tres horas: es lo que se espera de los siguientes.
        self.assertEqual((c["cuota"]["restante"], c["necesita"], c["cabe"]), (300, 540, False))
        self.assertIn("No cabe en la cuota gratuita de Gemini", " ".join(e["avisos"]))
        # Elegidos solos, no pasan de dos horas.
        self.assertEqual(self.cuota("Gemini", self.estimar(canales=["youtube"]))["necesita"], 120)
        self.assertIn("quedan 300 de 480 minutos de vídeo", self.servidor.ver("/planes/nuevo").texto)

        # Si Gemini dice que se acabó, se acabó, aunque no se hayan visto ocho horas.
        self.gemini({UNO: [DIARIO], DOS: [DIARIO]})
        self.recoger("incompleta", videos=1)
        c = self.cuota("Gemini", self.estimar(canales=["youtube"]))
        self.assertEqual((c["cuota"]["restante"], c["cabe"]), (0, False))
        self.assertIn("Hoy ya se ha agotado", c["cuota"]["detalle"])


if __name__ == "__main__":
    unittest.main()
