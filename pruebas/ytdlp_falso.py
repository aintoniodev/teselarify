"""Un yt-dlp falso que contesta con lo que diga un archivo JSON.

Entiende solo las tres llamadas que hace Teselarify (buscar, leer un vídeo y descargar sus
subtítulos) y se niega si falta una opción que las hace seguras.

Uso: ytdlp_falso.py GUION.json REGISTRO [argumentos de yt-dlp]
"""

import json
import pathlib
import sys
import time
import urllib.parse

guion = json.loads(pathlib.Path(sys.argv[1]).read_text())
argumentos = sys.argv[3:]
with open(sys.argv[2], "a") as registro:
    registro.write(json.dumps(argumentos) + "\n")


def salir(mensaje, codigo=1):
    print(mensaje, file=sys.stderr)
    sys.exit(codigo)


def leer_video(clave):
    return json.loads((pathlib.Path(guion["videos"]) / f"{clave}.json").read_text())


def comportarse(modo, bueno=""):
    """Los fallos que una prueba puede pedir en cualquier llamada."""
    if modo == "colgado":
        time.sleep(300)
    if modo == "cortado":
        print(bueno[: len(bueno) // 2], end="")
        sys.exit(0)
    if modo and modo.startswith("error:"):
        salir(modo.removeprefix("error:"))


if argumentos == ["--version"]:
    print("2099.01.01-falso")
    sys.exit(0)
if "--ignore-config" not in argumentos or any("cookies" in a or "netrc" in a for a in argumentos):
    salir("falso: tiene que ir sin configuración y sin sesión", 90)

if "--load-info-json" in argumentos:
    if "--skip-download" not in argumentos:
        salir("falso: iba a descargar el vídeo", 91)
    info = json.loads(pathlib.Path(argumentos[argumentos.index("--load-info-json") + 1]).read_text())
    video = leer_video(info["id"])
    comportarse(video.get("subtitulos"))
    [idioma] = [a.removeprefix("--sub-langs=") for a in argumentos if a.startswith("--sub-langs=")]
    lista = "automatic_captions" if "--write-auto-subs" in argumentos else "subtitles"
    if idioma not in info[lista]:
        salir(f"falso: no hay {idioma} en {lista}", 92)
    contenido = json.dumps(video["textos"][f"{lista}/{idioma}"])
    if video.get("subtitulos") == "roto":
        contenido = contenido[: len(contenido) // 2]
    pathlib.Path(f"texto.{idioma}.json3").write_text(contenido)
    sys.exit(0)

if "-J" not in argumentos or argumentos[-2] != "--":
    salir("falso: la dirección tiene que ir detrás de --", 93)
direccion = urllib.parse.urlsplit(argumentos[-1])
if (direccion.scheme, direccion.netloc) != ("https", "www.youtube.com"):
    salir("falso: solo YouTube", 94)
consulta = urllib.parse.parse_qs(direccion.query)
if direccion.path == "/results" or direccion.path.endswith("/videos"):
    # Una búsqueda sin resultados propios da los de todas; una cuenta que no se conoce, un error.
    if direccion.path == "/results":
        lista = guion.get("busquedas", {}).get(consulta["search_query"][0].split(' -"')[0], guion["busqueda"])
    else:
        lista = guion.get("cuentas", {}).get(direccion.path.removesuffix("/videos").removeprefix("/@"))
        if lista is None:
            salir("ERROR: [youtube:tab] Unable to download API page: HTTP Error 404: Not Found")
    if isinstance(lista, str):
        comportarse(lista)
    [desde, hasta] = argumentos[argumentos.index("--playlist-items") + 1].split(":")
    entradas = json.dumps({"_type": "playlist", "entries": lista[int(desde) - 1 : int(hasta)]})
    comportarse(guion.get("buscar"), entradas)
    print(entradas)
elif direccion.path == "/watch":
    video = leer_video(consulta["v"][0])
    espera = pathlib.Path(sys.argv[1]).with_name("retener-" + consulta["v"][0])
    while espera.exists():
        time.sleep(0.02)
    info = json.dumps(video["info"])
    comportarse(video.get("leer"), info)
    print(info)
else:
    salir("falso: dirección desconocida", 95)
