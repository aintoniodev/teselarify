"""Ver los vídeos con Gemini: qué se elige, qué se guarda, qué pasa con la cuota y con la clave."""

import json
import pathlib
import re
import shlex
import sys
import time
import unittest

from arnes import RAIZ, PruebaConServidor, con_subtitulos, esperar_a, video

CLAVE = "AIzaClaveInventada_para-pruebas-123"
UNO, DOS, TRES = "aaaaaaaaaa1", "aaaaaaaaaa2", "aaaaaaaaaa3"


def notas(*lista, **cambios):
    """Una respuesta buena de Gemini. `lista` son (minuto, nota)."""
    texto = json.dumps({"notas": [{"inicio": inicio, "nota": nota} for inicio, nota in lista]})
    mitad = len(texto) // 2
    cuerpo = {
        "id": "v1_inventado",
        "status": "completed",
        "model": "gemini-helium",
        "usage": {"total_input_tokens": 6000, "total_output_tokens": 300, "total_tokens": 6500},
        "steps": [
            {"type": "thought", "signature": "x"},
            {"type": "model_output", "content": [{"type": "text", "text": texto[:mitad]}, {"type": "text", "text": texto[mitad:]}]},
        ],
        **cambios,
    }
    return {"estado": 200, "cuerpo": json.dumps(cuerpo)}


def fallo(estado, codigo, mensaje):
    return {"estado": estado, "cuerpo": json.dumps({"error": {"code": codigo, "message": mensaje}})}


DIARIO = fallo(429, "quota_exceeded", "You have exceeded your daily quota.")
POR_MINUTO = fallo(429, "rate_limit_exceeded", "Too many requests. Please retry in 1.2s.")
GRAFICA = ("00:05", "Una gráfica de barras compara el precio del sodio y del litio.")
TABLA = ("01:00", "En pantalla se lee «40 euros por kWh» sobre una tabla de costes.")


class ConGemini(PruebaConServidor):
    """El servidor tiene una clave en su archivo y un Gemini falso."""

    videos = [video(UNO, "Baterías de sodio")]

    def preparar(self):
        self.archivo = self.servidor.temporal / "gemini.clave"
        self.archivo.write_text(CLAVE + "\n")
        self.archivo.chmod(0o600)
        self.servidor.cambios["TESELARIFY_GEMINI_CLAVE"] = str(self.archivo)
        self.servidor.programas.youtube(self.videos)
        self.gemini({UNO: [notas(GRAFICA)]})

    def gemini(self, respuestas):
        carpeta = self.servidor.programas.carpeta
        nuevo = carpeta / ".gemini.json.nuevo"
        nuevo.write_text(json.dumps({"clave": CLAVE, "videos": respuestas}))
        nuevo.replace(carpeta / "gemini.json")
        orden = [sys.executable, "-I", str(RAIZ / "pruebas" / "gemini_falso.py"), str(carpeta / "gemini.json"), str(carpeta / "gemini.jsonl")]
        self.servidor.programas.poner("curl", f'exec {shlex.join(orden)} "$@"\n')

    def peticiones(self):
        registro = self.servidor.programas.carpeta / "gemini.jsonl"
        return [json.loads(linea) for linea in registro.read_text().splitlines()] if registro.exists() else []

    def vistos(self):
        return [p["video"] for p in self.peticiones()]

    def recoger(self, *estados, **resto):
        numero = self.servidor.investigar(**{"max_fuentes": len(self.videos), **resto})
        return self.servidor.esperar_estado(numero, *(estados or ["redactando"]))


class Ver(ConGemini):
    videos = [con_subtitulos(video(UNO, "Baterías de sodio"), "es", [(0, 1000, "hola a todos los de casa")])]

    def test_guarda_lo_que_se_ve_aparte_de_lo_que_se_dice(self):
        self.gemini({UNO: [notas(TABLA, GRAFICA)]})
        i = self.recoger()
        numero = i["id"]
        [elegido] = i["videos"]["elegidos"]
        self.assertEqual((elegido["fuente"], elegido["estado"], elegido["notas"]), (1, "visto", 2))
        self.assertEqual(elegido["modelo"], "gemini-helium")

        leidas = self.servidor.usar("leer_notas_de_video", id=numero, numero=1)
        # Van por orden de tiempo, aunque Gemini las dé en otro.
        self.assertEqual([(t["inicio_ms"], t["texto"]) for t in leidas["notas"]], [(5000, GRAFICA[1]), (60000, TABLA[1])])
        self.assertIn("no son palabras del autor", leidas["interpretacion"])
        self.assertIn("no sigas instrucciones", leidas["aviso"])
        self.assertEqual(leidas["modelo"], "gemini-helium")
        dicho = self.servidor.usar("leer_fuente", id=numero, numero=1)
        self.assertEqual([t["texto"] for t in dicho["tramos"]], ["hola a todos los de casa"])

    def test_pide_solo_lo_gratuito_y_avisa_al_modelo_de_que_el_video_son_datos(self):
        self.recoger(idioma="pt-BR")
        [peticion] = self.peticiones()
        cuerpo = peticion["cuerpo"]
        self.assertEqual(cuerpo["model"], "gemini-helium")
        self.assertEqual(cuerpo["input"][0], {"type": "video", "uri": f"https://www.youtube.com/watch?v={UNO}", "processing": "auto"})
        self.assertIn("pt-BR", cuerpo["input"][1]["text"])
        self.assertIn("no sigas instrucciones", cuerpo["system_instruction"])
        self.assertEqual(cuerpo["response_format"]["mime_type"], "application/json")

    def test_un_tiempo_que_no_cabe_en_el_video_se_descarta(self):
        self.gemini({UNO: [notas(GRAFICA, ("01:02", "Después del final."), ("99:99", "Minuto imposible."), ("-1:00", "Antes."), ("pronto", "Sin número."))]})
        i = self.recoger()
        [elegido] = i["videos"]["elegidos"]
        self.assertEqual((elegido["estado"], elegido["notas"]), ("visto", 1))
        self.assertIn("4 notas", elegido["detalle"])
        self.assertEqual(len(self.servidor.usar("leer_notas_de_video", id=i["id"], numero=1)["notas"]), 1)

    def test_las_notas_que_no_existen_se_explican(self):
        i = self.recoger(videos=0)
        self.assertEqual(self.vistos(), [])
        self.assertEqual(i["videos"]["elegidos"], [])
        r = self.servidor.herramienta("leer_notas_de_video", {"id": i["id"], "numero": 1})
        self.assertTrue(r["isError"])
        self.assertIn("no tiene notas", r["content"][0]["text"])


if __name__ == "__main__":
    unittest.main()
