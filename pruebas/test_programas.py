"""Los programas externos: qué pasa cuando van bien, fallan, se cuelgan o escriben de más."""

import http.client
import threading
import time
import unittest

from arnes import PruebaConServidor, esperar_a


def vivo(pid):
    try:
        with open(f"/proc/{pid}/stat") as f:
            return f.read().rsplit(")", 1)[1].split()[0] != "Z"
    except FileNotFoundError:
        return False


class Programas(PruebaConServidor):
    def comprobar(self):
        r = self.servidor.ver("/api/programas")
        self.assertEqual(r.estado, 200)
        return {p["nombre"]: p for p in r.json["programas"]}

    def test_el_panel_y_el_mcp_dicen_que_programas_hay(self):
        self.servidor.programas.quitar("codex")
        esperado = {
            "programas": [
                {"nombre": "yt-dlp", "disponible": True, "detalle": "2099.01.01-falso"},
                {"nombre": "curl", "disponible": True, "detalle": "curl 99.0-falso"},
                {"nombre": "chromium", "disponible": True, "detalle": "Chromium 99.0-falso"},
                {"nombre": "claude", "disponible": True, "detalle": "99.1-falso (Claude Code)"},
                {"nombre": "codex", "disponible": False, "detalle": "no está instalado"},
                {"nombre": "bwrap", "disponible": False, "detalle": "no está instalado. Es opcional: solo hace falta para Codex, si tienes instrucciones globales en AGENTS.md"},
                {"nombre": "pdftotext", "disponible": False, "detalle": "no está instalado. Es opcional: solo hace falta para leer enteros los papers que arXiv no tiene en HTML"},
            ]
        }
        self.assertEqual(self.servidor.ver("/api/programas").json, esperado)
        self.assertEqual(
            self.servidor.herramienta("comprobar_programas")["structuredContent"], esperado
        )
        panel = self.servidor.ver("/programas").texto
        self.assertIn("2099.01.01-falso", panel)
        self.assertIn("no está instalado", panel)

    def test_un_programa_que_falla_no_afecta_a_los_demas(self):
        self.servidor.programas.responde("yt-dlp", "", errores="falta <python>\n", codigo=3)
        programas = self.comprobar()
        self.assertEqual(
            programas["yt-dlp"],
            {"nombre": "yt-dlp", "disponible": False, "detalle": "terminó con código 3: falta <python>"},
        )
        self.assertTrue(programas["curl"]["disponible"])

    def test_un_programa_colgado_se_corta_con_todo_lo_que_lanzo(self):
        pids = self.servidor.temporal / "pids"
        self.servidor.programas.poner(
            "yt-dlp", f"sleep 300 &\necho $$ $! > {pids}.tmp\nmv {pids}.tmp {pids}\nwait\n"
        )
        antes = time.monotonic()
        programas = self.comprobar()
        self.assertLess(time.monotonic() - antes, 10)
        self.assertEqual(programas["yt-dlp"]["detalle"], "no contestó en 5 segundos")
        self.assertTrue(programas["claude"]["disponible"])
        for pid in pids.read_text().split():
            self.assertTrue(esperar_a(lambda: not vivo(pid)), f"sigue vivo {pid}")

    def test_un_programa_que_escribe_sin_parar_se_corta(self):
        self.servidor.programas.poner("yt-dlp", "exec yes\n")
        self.servidor.programas.poner("curl", "exec yes >&2\n")
        programas = self.comprobar()
        for nombre in ["yt-dlp", "curl"]:
            self.assertFalse(programas[nombre]["disponible"])
            self.assertEqual(programas[nombre]["detalle"], "escribió más de lo permitido")

    def test_un_programa_con_texto_roto_no_rompe_la_respuesta(self):
        self.servidor.programas.poner("yt-dlp", "printf 'v1 \\377 <b>\\nsegunda\\n'\n")
        self.assertEqual(self.comprobar()["yt-dlp"]["detalle"], "v1 \ufffd <b>")
        self.assertIn("&lt;b&gt;", self.servidor.ver("/programas").texto)

    def test_un_programa_lento_no_para_el_panel(self):
        marca = self.servidor.temporal / "marca"
        self.servidor.programas.poner("yt-dlp", f"touch {marca}\nexec sleep 300\n")
        lenta = threading.Thread(target=self.comprobar)
        lenta.start()
        try:
            self.assertTrue(esperar_a(marca.exists))
            self.assertEqual(self.servidor.ver("/").estado, 200)
            self.assertEqual(
                self.servidor.herramienta("listar_investigaciones")["structuredContent"],
                {"investigaciones": []},
            )
            self.assertTrue(lenta.is_alive(), "ha esperado al programa")
        finally:
            lenta.join()

    def test_al_parar_el_servidor_se_cancelan_los_programas(self):
        pids = self.servidor.temporal / "pids"
        self.servidor.programas.poner(
            "yt-dlp", f"sleep 300 &\necho $$ $! > {pids}.tmp\nmv {pids}.tmp {pids}\nwait\n"
        )

        def pedir():
            try:
                self.servidor.ver("/api/programas")
            except (OSError, http.client.HTTPException):
                pass  # al parar, la conexión puede cortarse sin respuesta

        peticion = threading.Thread(target=pedir)
        peticion.start()
        self.assertTrue(esperar_a(pids.exists))
        antes = time.monotonic()
        self.assertEqual(self.servidor.parar(), 0)
        self.assertLess(time.monotonic() - antes, 4)
        peticion.join()
        for pid in pids.read_text().split():
            self.assertFalse(vivo(pid), f"sigue vivo {pid}")

    def test_los_programas_no_reciben_datos_del_servidor_por_su_entrada(self):
        self.servidor.programas.poner("yt-dlp", 'cat > /dev/null\necho "vacía"\n')
        self.assertEqual(self.comprobar()["yt-dlp"]["detalle"], "vacía")


if __name__ == "__main__":
    unittest.main()
