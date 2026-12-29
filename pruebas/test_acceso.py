"""Solo se acepta al propio ordenador y al propio panel."""

import socket
import unittest

from arnes import PruebaConServidor, Servidor

RUTAS = ["/", "/estilo.css", "/api/investigaciones", "/no-existe"]
LISTAR = {
    "jsonrpc": "2.0",
    "id": 1,
    "method": "tools/call",
    "params": {"name": "listar_investigaciones", "arguments": {}},
}


def direcciones_de_red():
    """La dirección de este ordenador en su red, si tiene."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("192.0.2.1", 9))  # no envía nada: solo elige la interfaz
        except OSError:
            return []
        return [s.getsockname()[0]]


class Acceso(PruebaConServidor):
    def test_solo_escucha_en_el_propio_ordenador(self):
        # 127.0.0.2 también es local: si contesta, escucha en todas las direcciones.
        for direccion in ["127.0.0.2", *direcciones_de_red()]:
            with self.subTest(direccion=direccion), self.assertRaises(OSError):
                socket.create_connection((direccion, self.servidor.puerto), timeout=2).close()

    def test_rechaza_un_host_que_no_es_el_suyo(self):
        puerto = self.servidor.puerto
        malos = [
            "malo.example",
            f"malo.example:{puerto}",
            f"127.0.0.1.malo.example:{puerto}",
            f"localhost.malo.example:{puerto}",
            "127.0.0.1",
            "127.0.0.1:1",
            f"0.0.0.0:{puerto}",
        ]
        for anfitrion in malos:
            for ruta in RUTAS:
                with self.subTest(host=anfitrion, ruta=ruta):
                    self.assertEqual(self.servidor.ver(ruta, cabeceras={"Host": anfitrion}).estado, 403)
            with self.subTest(host=anfitrion, ruta="/mcp"):
                r = self.servidor.mcp(LISTAR, cabeceras={"Host": anfitrion})
                self.assertEqual(r.estado, 403)
                self.assertNotIn("investigaciones", r.texto)

    def test_rechaza_peticiones_con_otro_origen(self):
        puerto = self.servidor.puerto
        malos = [
            "http://malo.example",
            f"http://malo.example:{puerto}",
            "http://127.0.0.1:1",
            "http://127.0.0.1",
            f"https://127.0.0.1:{puerto}",
            f"http://127.0.0.1:{puerto}.malo.example",
            f"http://localhost:{puerto}",  # el panel se abrió con 127.0.0.1
            "null",
            "",
        ]
        for origen in malos:
            for ruta in RUTAS:
                with self.subTest(origen=origen, ruta=ruta):
                    self.assertEqual(self.servidor.ver(ruta, cabeceras={"Origin": origen}).estado, 403)
            with self.subTest(origen=origen, ruta="/mcp"):
                self.assertEqual(self.servidor.mcp(LISTAR, cabeceras={"Origin": origen}).estado, 403)

    def test_acepta_el_propio_panel_con_sus_dos_nombres(self):
        puerto = self.servidor.puerto
        for anfitrion in [f"127.0.0.1:{puerto}", f"localhost:{puerto}", f"LOCALHOST:{puerto}"]:
            propio = {"Host": anfitrion, "Origin": f"http://{anfitrion.lower()}"}
            with self.subTest(host=anfitrion):
                self.assertEqual(self.servidor.ver("/", cabeceras={"Host": anfitrion}).estado, 200)
                self.assertEqual(self.servidor.ver("/api/investigaciones", cabeceras=propio).estado, 200)
                self.assertEqual(self.servidor.mcp(LISTAR, cabeceras=propio).estado, 200)

    def test_rechaza_lo_que_otra_web_pide_sin_decir_su_origen(self):
        # Una imagen o un script de otra web no lleva Origin, pero el navegador lo marca.
        for sitio in ["cross-site", "same-site"]:
            incrustada = {"Sec-Fetch-Site": sitio, "Sec-Fetch-Mode": "no-cors", "Sec-Fetch-Dest": "image"}
            marco = {"Sec-Fetch-Site": sitio, "Sec-Fetch-Mode": "navigate", "Sec-Fetch-Dest": "iframe"}
            enlace = {"Sec-Fetch-Site": sitio, "Sec-Fetch-Mode": "navigate", "Sec-Fetch-Dest": "document"}
            with self.subTest(sitio=sitio):
                self.assertEqual(self.servidor.ver("/api/investigaciones", cabeceras=incrustada).estado, 403)
                self.assertEqual(self.servidor.ver("/", cabeceras=marco).estado, 403)
                self.assertEqual(self.servidor.ver("/", cabeceras=enlace).estado, 200)

    def test_otra_web_no_inicia_programas_ni_con_un_enlace(self):
        self.servidor.programas.poner("yt-dlp", f"touch '{self.servidor.temporal}/iniciado'\n")
        for ruta in ["/programas", "/api/programas", "/investigaciones/1/exportar?formato=pdf"]:
            for sitio, estado in [("cross-site", 403), ("same-site", 403)]:
                enlace = {"Sec-Fetch-Site": sitio, "Sec-Fetch-Mode": "navigate", "Sec-Fetch-Dest": "document"}
                with self.subTest(ruta=ruta, sitio=sitio):
                    self.assertEqual(self.servidor.ver(ruta, cabeceras=enlace).estado, estado)
        self.assertFalse((self.servidor.temporal / "iniciado").exists())
        for sitio in ["none", "same-origin"]:
            propio = {"Sec-Fetch-Site": sitio, "Sec-Fetch-Mode": "navigate", "Sec-Fetch-Dest": "document"}
            self.assertEqual(self.servidor.ver("/api/programas", cabeceras=propio).estado, 200)

    def test_no_da_permiso_a_otras_webs_y_protege_las_paginas(self):
        r = self.servidor.pedir(
            "OPTIONS",
            "/mcp",
            cabeceras={"Origin": "http://malo.example", "Access-Control-Request-Method": "POST"},
        )
        self.assertEqual(r.estado, 403)
        for ruta in ["/", "/api/investigaciones", "/no-existe"]:
            cabeceras = self.servidor.ver(ruta).cabeceras
            with self.subTest(ruta=ruta):
                self.assertIsNone(cabeceras["Access-Control-Allow-Origin"])
                self.assertIn("default-src 'none'", cabeceras["Content-Security-Policy"])
                self.assertIn("frame-ancestors 'none'", cabeceras["Content-Security-Policy"])
                self.assertEqual(cabeceras["X-Content-Type-Options"], "nosniff")
                self.assertEqual(cabeceras["Cross-Origin-Resource-Policy"], "same-origin")

    def test_dos_cabeceras_host_u_origin_no_cuelan(self):
        propio = self.servidor.anfitrion
        casos = {
            "dos Host": f"Host: {propio}\r\nHost: malo.example\r\n",
            "dos Origin": f"Host: {propio}\r\nOrigin: http://{propio}\r\nOrigin: http://malo.example\r\n",
            "sin Host": "",
        }
        for nombre, cabeceras in casos.items():
            with self.subTest(nombre):
                self.assertIn(self.estado_crudo("/api/investigaciones", cabeceras), (400, 403))
        ajena = self.estado_crudo("http://malo.example/api/investigaciones", f"Host: {propio}\r\n")
        self.assertIn(ajena, (400, 403))

    def estado_crudo(self, destino, cabeceras):
        with socket.create_connection(("127.0.0.1", self.servidor.puerto), timeout=10) as s:
            s.sendall(f"GET {destino} HTTP/1.1\r\n{cabeceras}Connection: close\r\n\r\n".encode())
            return int(s.makefile("rb").readline().split()[1])


class VariasCopias(unittest.TestCase):
    def test_dos_copias_corren_a_la_vez_con_datos_distintos(self):
        copias = [Servidor(), Servidor()]
        for copia in copias:
            self.addCleanup(copia.borrar)
            copia.arrancar()
        self.assertNotEqual(copias[0].puerto, copias[1].puerto)
        for copia in copias:
            self.assertEqual(copia.ver("/api/investigaciones").estado, 200)


if __name__ == "__main__":
    unittest.main()
