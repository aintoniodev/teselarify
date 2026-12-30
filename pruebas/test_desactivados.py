"""Reddit: un canal que existe pero está desactivado porque pide cuenta."""

import unittest

from arnes import PruebaConServidor, esperar_a, video

MOTIVO_REDDIT = (
    "Búsqueda desactivada: sin cuenta, Reddit pide un captcha hasta en un navegador normal (probado el 30-12-2026), "
    "así que su parte de fuentes pasa a los demás canales. Lo que sí puedes hacer es pegar tú el texto de un hilo."
)


class Desactivados(PruebaConServidor):
    def preparar(self):
        # Si algún canal desactivado lanzara un programa, quedaría anotado aquí.
        self.pedidos = self.servidor.temporal / "pedidos"
        for programa in ("yt-dlp", "curl"):
            self.servidor.programas.poner(programa, f"echo {programa} >> '{self.pedidos}'\nexit 1\n")

    def test_si_solo_se_pide_un_canal_desactivado_termina_fallida_con_el_motivo_y_sin_pedir_nada(self):
        numero = self.servidor.investigar(canales=["reddit"])
        i = self.servidor.esperar_estado(numero, "fallida")

        self.assertEqual(
            [(c["canal"], c["estado"], c["motivo"], c["terminado"], c["recogidas"]) for c in i["canales"]],
            [("reddit", "desactivado", MOTIVO_REDDIT, True, 0)],
        )
        self.assertEqual(i["fuentes"], 0)
        self.assertEqual(i["motivo"], f"No se ha recogido ninguna fuente. Reddit: {MOTIVO_REDDIT}")

        panel = self.servidor.ver(f"/investigaciones/{numero}").texto
        self.assertIn("<strong>Reddit</strong> desactivado", panel)
        self.assertIn(MOTIVO_REDDIT, panel)
        self.assertFalse(self.pedidos.exists(), "un canal desactivado lanzó un programa")

    def test_youtube_absorbe_su_parte_aunque_se_pida_antes(self):
        self.servidor.programas.youtube([video(f"aaaaaaaaaa{n}", f"Vídeo {n}") for n in range(10)])
        self.servidor.programas.retener("aaaaaaaaaa1")

        numero = self.servidor.investigar(canales=["youtube", "reddit"], max_fuentes=10)

        # El motivo se ve desde el principio, sin esperar a que termine YouTube.
        def estados():
            i = self.servidor.usar("consultar_investigacion", id=numero)
            return [(c["canal"], c["estado"], c["motivo"]) for c in i["canales"]]

        cerrados = [("youtube", "activo", ""), ("reddit", "desactivado", MOTIVO_REDDIT)]
        self.assertTrue(esperar_a(lambda: estados() == cerrados), estados())

        self.servidor.programas.soltar("aaaaaaaaaa1")
        i = self.servidor.esperar_estado(numero, "redactando")
        self.assertEqual(i["fuentes"], 10)
        self.assertEqual((i["canales"][0]["pedidas"], i["canales"][0]["recogidas"]), (10, 10))

    def test_un_agente_sabe_que_esta_desactivado_y_por_que(self):
        r = self.servidor.mcp({"jsonrpc": "2.0", "id": 1, "method": "tools/list"}).json
        [iniciar] = [h for h in r["result"]["tools"] if h["name"] == "iniciar_investigacion"]
        self.assertIn("Reddit (canal «reddit») tiene la búsqueda desactivada porque pide cuenta", iniciar["description"])
        self.assertIn("X (canal «x») da unas 6 publicaciones por búsqueda", iniciar["description"])

        # Sin elegir canales entran también, así que el motivo queda a la vista.
        numero = self.servidor.usar("iniciar_investigacion", tema="Baterías de sodio")["id"]
        i = self.servidor.esperar_estado(numero, "redactando", "fallida")
        motivos = {c["canal"]: (c["estado"], c["motivo"]) for c in i["canales"]}
        self.assertNotEqual(motivos["x"][0], "desactivado")
        self.assertEqual(motivos["reddit"], ("desactivado", MOTIVO_REDDIT))


if __name__ == "__main__":
    unittest.main()
