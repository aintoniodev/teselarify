"""El MCP visto por un agente: saludo, catálogo y errores del protocolo."""

import unittest

from arnes import PruebaConServidor


def saludo(version):
    return {
        "jsonrpc": "2.0",
        "id": "hola",
        "method": "initialize",
        "params": {
            "protocolVersion": version,
            "capabilities": {},
            "clientInfo": {"name": "prueba", "version": "1"},
        },
    }


class Mcp(PruebaConServidor):
    def test_un_agente_saluda_y_descubre_las_herramientas(self):
        for version in ["2025-06-18", "2025-11-25"]:
            with self.subTest(version=version):
                r = self.servidor.mcp(saludo(version), cabeceras={"MCP-Protocol-Version": version})
                self.assertEqual(r.estado, 200)
                self.assertEqual(r.cabeceras["Content-Type"], "application/json")
                self.assertEqual(r.json["id"], "hola")
                self.assertEqual(r.json["result"]["protocolVersion"], version)
                self.assertEqual(r.json["result"]["serverInfo"]["name"], "teselarify")
                self.assertIn("tools", r.json["result"]["capabilities"])

                aviso = {"jsonrpc": "2.0", "method": "notifications/initialized"}
                r = self.servidor.mcp(aviso, cabeceras={"MCP-Protocol-Version": version})
                self.assertEqual((r.estado, r.cuerpo), (202, b""))

                listar = {"jsonrpc": "2.0", "id": 2, "method": "tools/list"}
                r = self.servidor.mcp(listar, cabeceras={"MCP-Protocol-Version": version})
                nombres = [h["name"] for h in r.json["result"]["tools"]]
                self.assertEqual(
                    nombres,
                    [
                        "planificar_investigacion",
                        "estimar_investigacion",
                        "iniciar_investigacion",
                        "consultar_investigacion",
                        "cancelar_investigacion",
                        "terminar_con_lo_que_haya",
                        "volver_a_ver_videos",
                        "ampliar_investigacion",
                        "listar_fuentes",
                        "leer_fuente",
                        "leer_paper_entero",
                        "leer_tablas",
                        "leer_notas_de_video",
                        "entregar_informe",
                        "leer_informe",
                        "exportar_informe",
                        "buscar",
                        "explorar_fuentes",
                        "listar_investigaciones",
                        "consultar_cuota",
                        "comprobar_programas",
                        "obtener_guia",
                        "entregar_guia",
                        "estudiar_url",
                        "listar_guias_pedidas",
                    ],
                )

    def test_un_agente_sin_saludo_previo_usa_la_version_de_2026(self):
        r = self.servidor.mcp(
            {
                "jsonrpc": "2.0",
                "id": 7,
                "method": "tools/call",
                "params": {
                    "name": "listar_investigaciones",
                    "arguments": {},
                    "_meta": {
                        "io.modelcontextprotocol/protocolVersion": "2026-07-28",
                        "io.modelcontextprotocol/clientCapabilities": {},
                    },
                },
            },
            cabeceras={"MCP-Protocol-Version": "2026-07-28"},
        )
        self.assertEqual(r.estado, 200)
        self.assertEqual(r.json["result"]["structuredContent"], {"investigaciones": []})

    def test_los_errores_del_agente_reciben_una_respuesta_clara(self):
        roto = self.servidor.pedir(
            "POST", "/mcp", cuerpo=b"{roto", cabeceras={"Content-Type": "application/json"}
        )
        self.assertEqual(roto.json["error"]["code"], -32700)

        desconocido = self.servidor.mcp({"jsonrpc": "2.0", "id": 1, "method": "no/existe"})
        self.assertEqual(desconocido.json["error"]["code"], -32601)

        inventada = self.servidor.mcp(
            {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "inventada"}}
        )
        self.assertTrue("error" in inventada.json or inventada.json["result"]["isError"])

        # Tras los errores sigue funcionando.
        self.servidor.herramienta("listar_investigaciones")

    def test_solo_acepta_json_por_post_y_versiones_conocidas(self):
        for metodo in ["GET", "DELETE"]:
            r = self.servidor.pedir(metodo, "/mcp", cabeceras={"Accept": "text/event-stream"})
            self.assertEqual(r.estado, 405)
            self.assertIn("POST", r.cabeceras["Allow"])
        listar = {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}
        self.assertEqual(self.servidor.mcp(listar, cabeceras={"Content-Type": "text/plain"}).estado, 415)
        self.assertEqual(self.servidor.mcp(listar, cabeceras={"MCP-Protocol-Version": "1999-01-01"}).estado, 400)


if __name__ == "__main__":
    unittest.main()
