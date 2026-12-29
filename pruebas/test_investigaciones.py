import sqlite3
import unittest

from arnes import PruebaConServidor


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
        self.servidor.parar()
        # Aún no hay forma de crear investigaciones: se escriben en la base ya preparada.
        with sqlite3.connect(self.servidor.datos / "teselarify.db") as base:
            base.executemany(
                "INSERT INTO investigaciones (tema, estado, creada_en) VALUES (?, ?, ?)",
                [
                    ("Baterías de sodio", "completa", "2026-03-01T10:00:00Z"),
                    ("<script>alert(1)</script> & más", "planificada", "2026-03-02T10:00:00Z"),
                ],
            )
        base.close()
        self.servidor.arrancar()

        esperada = {
            "investigaciones": [
                {
                    "id": 2,
                    "tema": "<script>alert(1)</script> & más",
                    "estado": "planificada",
                    "creada_en": "2026-03-02T10:00:00Z",
                },
                {
                    "id": 1,
                    "tema": "Baterías de sodio",
                    "estado": "completa",
                    "creada_en": "2026-03-01T10:00:00Z",
                },
            ]
        }
        self.assertEqual(self.servidor.ver("/api/investigaciones").json, esperada)
        lista = self.servidor.herramienta("listar_investigaciones")
        self.assertEqual(lista["structuredContent"], esperada)

        panel = self.servidor.ver("/").texto
        self.assertIn("Baterías de sodio", panel)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt; &amp; más", panel)
        self.assertNotIn("<script>alert", panel)
        self.assertNotIn("Todavía no hay investigaciones", panel)


if __name__ == "__main__":
    unittest.main()
