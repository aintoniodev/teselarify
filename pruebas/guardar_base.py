"""Guarda una base de datos de la versión que se indique, para probar que las siguientes la abren.

    TESELARIFY_BINARIO=ruta/a/esa/version python3 pruebas/guardar_base.py

La deja en pruebas/datos/version-N.db.gz, donde N es su versión de los datos. La 1 está completa y
con informe. La 2 se cortó de golpe con una fuente leída y otra a medias. La de la versión 6 es otra: una
completa con notas de vídeo, para probar que el buscador las encuentra.
"""

import contextlib
import gzip
import pathlib
import signal
import sqlite3

from arnes import Servidor, con_subtitulos, esperar_a, video

VIDEOS = [
    con_subtitulos(video("aaaaaaaaaa1", "Baterías de sodio"), "es", [(0, 4000, "el sodio cuesta un 30 % menos que el litio")]),
    con_subtitulos(video("aaaaaaaaaa2", "Sodio en invierno"), "es", [(0, 4000, "aguanta el frío bastante mejor que el litio")]),
]
PRECIO = {"fuente": 1, "texto": "el sodio cuesta un 30 % menos"}
FRIO = {"fuente": 2, "texto": "aguanta el frío bastante mejor"}
INFORME = {
    "veredicto": {"texto": "El sodio compensa.", "citas": [PRECIO, FRIO]},
    "acciones": [{"titulo": "Pide precios", "recomendacion": "Compara", "impacto_esperado": "Ahorro", "prioridad": "alta", "citas": [PRECIO]}],
    "playbook": [{"paso": "Medir", "accion": "Mide el frío", "motivo": "Decide", "citas": [FRIO]}],
    "consenso": [],
    "contrarias": [],
    "sintesis": [{"titulo": "Coste", "resumen": "El precio manda", "citas": [PRECIO], "puntos": []}],
    "siguientes": [{"tema": "Reciclaje del sodio", "motivo": "Nadie lo trata"}],
}


def main():
    servidor = Servidor()
    try:
        servidor.programas.youtube(VIDEOS)
        servidor.arrancar()
        servidor.esperar_estado(servidor.investigar(), "redactando", segundos=60)
        servidor.usar("entregar_informe", id=1, **INFORME)
        servidor.programas.retener("aaaaaaaaaa2")
        servidor.investigar("Baterías de sodio en invierno")
        if not esperar_a(lambda: servidor.programas.veces_leido("aaaaaaaaaa2") == 2, 60):
            raise SystemExit("no llegó a leer el segundo vídeo")
        servidor.parar(signal.SIGKILL)
        with contextlib.closing(sqlite3.connect(servidor.datos / "teselarify.db")) as base:
            version = base.execute("PRAGMA user_version").fetchone()[0]
            base.execute("PRAGMA journal_mode = DELETE")
            base.execute("VACUUM")
        destino = pathlib.Path(__file__).parent / "datos" / f"version-{version}.db.gz"
        destino.parent.mkdir(exist_ok=True)
        destino.write_bytes(gzip.compress((servidor.datos / "teselarify.db").read_bytes(), mtime=0))
        print(destino)
    finally:
        servidor.borrar()


if __name__ == "__main__":
    main()
