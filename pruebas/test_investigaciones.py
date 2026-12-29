import unittest

from arnes import PruebaConServidor, video


class ListaDeInvestigaciones(PruebaConServidor):
    def test_al_principio_el_panel_y_el_mcp_no_tienen_investigaciones(self):
        panel = self.servidor.ver("/")
        self.assertEqual(panel.estado, 200)
        self.assertIn('<html lang="es">', panel.texto)
        self.assertIn("Todavía no hay investigaciones", panel.texto)

        self.assertEqual(self.servidor.ver("/api/investigaciones").json, {"investigaciones": []})

        lista = self.servidor.herramienta("listar_investigaciones")
        self.assertEqual(lista["structuredContent"], {"investigaciones": []})

    def test_el_panel_y_el_mcp_leen_la_misma_lista_guardada_en_disco(self):
        self.servidor.programas.youtube([video("aaaaaaaaaa1")])
        temas = ["Baterías de sodio", "<script>alert(1)</script> & más"]
        for tema in temas:
            self.servidor.esperar_estado(self.servidor.investigar(tema, max_fuentes=10), "redactando")
        self.servidor.parar()
        self.servidor.arrancar()

        guardada = self.servidor.ver("/api/investigaciones").json
        self.assertEqual(
            [(i["id"], i["tema"], i["estado"]) for i in guardada["investigaciones"]],
            [(2, temas[1], "redactando"), (1, temas[0], "redactando")],
        )
        for i in guardada["investigaciones"]:
            self.assertRegex(i["creada_en"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
        lista = self.servidor.herramienta("listar_investigaciones")
        self.assertEqual(lista["structuredContent"], guardada)

        panel = self.servidor.ver("/").texto
        self.assertIn("Baterías de sodio", panel)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt; &amp; más", panel)
        self.assertNotIn("<script>alert", panel)
        self.assertNotIn("Todavía no hay investigaciones", panel)


if __name__ == "__main__":
    unittest.main()
