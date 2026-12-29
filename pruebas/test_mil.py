"""Una investigación con el máximo de fuentes, de punta a punta."""

import unittest

from arnes import PruebaConServidor, con_subtitulos, video
from test_papers import de_openalex, poner_papers

VIDEOS, PAPERS = 300, 700
FRASE = "las baterías de sodio cuestan menos y pesan más que las de litio según este análisis"


class Mil(PruebaConServidor):
    def memoria(self):
        """Lo más que ha ocupado Teselarify, en MB."""
        with open(f"/proc/{self.servidor.proceso.pid}/status") as estado:
            [pico] = [linea.split()[1] for linea in estado if linea.startswith("VmHWM")]
        return int(pico) / 1024

    def test_el_recorrido_con_mil_fuentes_llega_al_final(self):
        # Se dan algunas de más, repetidas entre búsquedas y con descartes.
        lista = [
            con_subtitulos(video(f"v{n:010}", f"Vídeo {n}"), "es", [(k * 4000, 4000, f"{k} {FRASE}") for k in range(100)])
            for n in range(VIDEOS + 20)
        ]
        for v in lista[:10]:
            v["info"]["title"] += " trading"
        entradas = [{"id": v["info"]["id"], "title": v["info"]["title"]} for v in lista]
        self.servidor.programas.youtube(
            lista, busquedas={"uno": entradas[:200], "dos": entradas[100:], "tres": entradas[50:250]}
        )
        poner_papers(self.servidor.programas, [de_openalex(n) for n in range(1, PAPERS + 50)])
        plan = self.servidor.usar(
            "planificar_investigacion",
            tema="Sodio",
            max_fuentes=1000,
            por_canal=[
                {"canal": "papers", "fuentes": PAPERS, "busquedas": ["sodium battery"]},
                {"canal": "youtube", "fuentes": VIDEOS, "busquedas": ["uno", "dos", "tres"]},
            ],
            excluidos=["trading"],
            videos=0,
        )
        self.assertEqual(sum(c["fuentes"] for c in plan["estimacion"]["canales"]), 1000)
        numero = self.servidor.usar("iniciar_investigacion", id=plan["id"])["id"]
        i = self.servidor.esperar_estado(numero, "redactando", "fallida", segundos=400)
        self.assertEqual({c["canal"]: c["recogidas"] for c in i["canales"]}, {"papers": PAPERS, "youtube": VIDEOS}, i)
        self.assertEqual(i["fuentes"], 1000)

        enlaces, desde = [], 1
        while fuentes := self.servidor.usar("listar_fuentes", id=numero, desde=desde)["fuentes"]:
            enlaces += [f["enlace"] for f in fuentes]
            desde = fuentes[-1]["numero"] + 1
        self.assertEqual((len(enlaces), len(set(enlaces))), (1000, 1000))
        self.assertEqual(self.servidor.usar("explorar_fuentes", id=numero, con_ruido=True)["total"], 1000)
        for ruta in (f"/investigaciones/{numero}", f"/investigaciones/{numero}/fuentes?pagina=20"):
            self.assertEqual(self.servidor.ver(ruta).estado, 200)
        self.assertLess(self.memoria(), 300)


if __name__ == "__main__":
    unittest.main()
