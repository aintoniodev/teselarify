"""Mide cuánto tarda en contar los orígenes de 1.000 fuentes con transcripciones largas.

Uso: TESELARIFY_BINARIO=build/teselarify python3 pruebas/medir_origenes.py [fuentes] [palabras por fuente]

No es una prueba: tarda cerca de un minuto, casi todo en recoger las fuentes falsas.
"""

import json
import random
import re
import shlex
import statistics
import sys
import threading
import time

from arnes import Servidor, con_subtitulos, video
from test_origenes import cita, clave, consenso, frase, informe

FUENTES = int(sys.argv[1]) if len(sys.argv) > 1 else 1000
PALABRAS = int(sys.argv[2]) if len(sys.argv) > 2 else 9000
COPIAS = 10  # Las primeras repiten el mismo guion con erratas.

azar = random.Random(13)
VOCABULARIO = ["".join(azar.choices("abcdefghijlmnoprstuvz", k=azar.randint(2, 9))) for _ in range(5000)]
PESOS = [1 / (n + 1) for n in range(len(VOCABULARIO))]  # Unas pocas palabras se repiten mucho, como en un idioma.
guion = azar.choices(VOCABULARIO, PESOS, k=PALABRAS)


def preparar(servidor):
    carpeta = servidor.programas.carpeta / "grabado"
    carpeta.mkdir()
    entradas = []
    for n in range(1, FUENTES + 1):
        palabras = azar.choices(VOCABULARIO, PESOS, k=PALABRAS) if n > COPIAS else list(guion)
        if n <= COPIAS:
            for _ in range(PALABRAS // 25):
                palabras[azar.randrange(PALABRAS)] = "errata"
        tramos = [(0, 1, frase(n))] + [(i, 1, " ".join(palabras[i : i + 8])) for i in range(0, PALABRAS, 8)]
        v = con_subtitulos(video(clave(n), f"Vídeo {n}", channel=f"Autora {n}", description="Sin enlaces"), "es", tramos)
        (carpeta / f"{clave(n)}.json").write_text(json.dumps(v["info"]))
        (carpeta / f"{clave(n)}.json3").write_text(json.dumps(v["textos"]["subtitles/es"]))
        entradas.append({"id": clave(n), "title": f"Vídeo {n}"})
    (carpeta / "busqueda.json").write_text(json.dumps({"entries": entradas}))
    # En sh y no en Python: se lanza dos veces por fuente.
    servidor.programas.poner(
        "yt-dlp",
        f"""cd_grabado={shlex.quote(str(carpeta))}
for ultimo; do :; done
case "$*" in
*--load-info-json*) read -r inicio < video.json; clave=${{inicio#*'"id": "'}}; clave=${{clave%%'"'*}}; cp "$cd_grabado/$clave.json3" texto.es.json3 ;;
*results*) cat "$cd_grabado/busqueda.json" ;;
*) cat "$cd_grabado/${{ultimo#*v=}}.json" ;;
esac
""",
    )


def main():
    servidor = Servidor()
    try:
        preparar(servidor)
        servidor.arrancar()
        inicio = time.monotonic()
        numero = servidor.investigar(max_fuentes=FUENTES)
        i = servidor.esperar_estado(numero, "redactando", "fallida", segundos=600)
        assert i["fuentes"] == FUENTES, i
        print(f"recoger: {time.monotonic() - inicio:.1f} s ({FUENTES} fuentes de {PALABRAS} palabras)")

        esperas, seguir = [], threading.Event()

        def preguntar():
            while not seguir.is_set():
                antes = time.monotonic()
                servidor.ver("/api/investigaciones")
                esperas.append(time.monotonic() - antes)
                time.sleep(0.01)

        def entregar(nombre, contenido):
            seguir.clear()
            esperas.clear()
            hilo = threading.Thread(target=preguntar)
            hilo.start()
            antes = time.monotonic()
            r = servidor.herramienta("entregar_informe", {"id": numero, **contenido}, espera=300)
            tarda = time.monotonic() - antes
            seguir.set()
            hilo.join()
            print(f"{nombre}: {tarda:.2f} s; mientras, otra petición tardó {statistics.median(esperas) * 1000:.0f} ms de mediana y {max(esperas) * 1000:.0f} ms como mucho")
            return r

        # Lo que cuesta comprobar mil citas, sin contar orígenes: sirve para restarlo.
        todas = [cita(n) for n in range(1, FUENTES + 1)]
        base = informe(veredicto={"texto": "x", "citas": todas}, siguientes=[])
        assert entregar("solo las citas", base)["isError"]
        r = entregar("citas y orígenes", informe(consenso(*range(1, FUENTES + 1))))
        assert not r.get("isError"), r
        [c] = servidor.usar("leer_informe", id=numero)["informe"]["consenso"]
        cuenta = c["recuento"]
        print(f"resultado: {cuenta['menciones']} menciones, {cuenta['origenes']} orígenes")
        assert (cuenta["menciones"], cuenta["origenes"]) == (FUENTES, FUENTES - COPIAS + 1)
        estado = open(f"/proc/{servidor.proceso.pid}/status").read()
        print("memoria máxima:", re.search(r"VmHWM:\s*(\d+)", estado).group(1), "KiB")
    finally:
        servidor.borrar()


if __name__ == "__main__":
    main()
