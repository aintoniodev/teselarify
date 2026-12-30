"""Un curl falso que contesta como OpenAlex y arXiv con lo que diga un archivo JSON.

En `paginas`, cada dirección de arxiv.org (`/html/9901.00001`) lleva su `cuerpo` y, si hacen falta, su
`codigo`, a dónde lleva en `hacia` y los segundos de `espera`. La que no está da un 404.

Se niega si falta una opción que hace segura la llamada, o si va a otro sitio.

Uso: papers_falso.py GUION.json REGISTRO [argumentos de curl]
"""

import json
import pathlib
import re
import sys
import time
import urllib.parse
from xml.sax.saxutils import escape

guion = json.loads(pathlib.Path(sys.argv[1]).read_text())
argumentos = sys.argv[3:]


def salir(mensaje, codigo):
    print(mensaje, file=sys.stderr)
    sys.exit(codigo)


if argumentos == ["--version"]:
    print("curl 99.0-falso")
    sys.exit(0)


def opcion(nombre):
    if argumentos.count(nombre) != 1:
        salir(f"falso: falta {nombre} o está repetida", 90)
    return argumentos[argumentos.index(nombre) + 1]


if argumentos[0] not in ("-q", "--disable"):
    salir("falso: iba a leer la configuración del usuario", 91)
if opcion("--proto") != "=https":
    salir("falso: solo HTTPS", 92)
if "--globoff" not in argumentos or not 0 < int(opcion("--max-filesize")) <= 20 * 1024 * 1024:
    salir("falso: falta el tamaño máximo o una dirección podría convertirse en varias", 93)
if {"--location", "-L", "--cookie", "-b", "--netrc", "-n", "--user", "-u"} & set(argumentos):
    salir("falso: ni redirecciones ni sesiones", 97)

[direccion] = argumentos[argumentos.index("--") + 1 :]
url = urllib.parse.urlsplit(direccion)
consulta = {k: v[0] for k, v in urllib.parse.parse_qs(url.query, strict_parsing=bool(url.query)).items()}
with open(sys.argv[2], "a") as registro:
    registro.write(
        json.dumps({"argumentos": argumentos, "sitio": url.netloc, "ruta": url.path, "consulta": consulta, "hora": time.time()}) + "\n"
    )


def feed_de_arxiv(entradas):
    partes = []
    for e in entradas:
        doi = f"<arxiv:doi>{escape(e['doi'])}</arxiv:doi>" if e.get("doi") else ""
        autores = "".join(f"<author><name>{escape(a)}</name></author>" for a in e.get("autores", []))
        partes.append(
            f"<entry><id>{escape(e['id'])}</id><title>{escape(e['titulo'])}</title><updated>2099-01-01T00:00:00Z</updated>"
            f"<summary>{escape(e['resumen'])}</summary><published>{e['publicado']}</published>{doi}{autores}</entry>"
        )
    return (
        "<?xml version='1.0' encoding='UTF-8'?>\n"
        '<feed xmlns:arxiv="http://arxiv.org/schemas/atom" xmlns="http://www.w3.org/2005/Atom">'
        "<id>https://arxiv.org/api/x</id><title>arXiv Query</title>" + "".join(partes) + "</feed>\n"
    )


if (url.scheme, url.netloc, url.path) == ("https", "api.openalex.org", "/works"):
    parte = guion["openalex"]
    cuantos, pagina = int(consulta["per_page"]), int(consulta["page"])
    if cuantos > 100:
        salir("falso: OpenAlex da 100 como mucho", 94)
    cuerpo = json.dumps({"meta": {}, "results": parte["papers"][(pagina - 1) * cuantos : pagina * cuantos]})
elif (url.scheme, url.netloc, url.path) == ("https", "export.arxiv.org", "/api/query"):
    parte = guion["arxiv"]
    papers = parte["papers"]
    if "id_list" in consulta:
        papers = [p for p in papers if p["id"].split("/abs/")[1].rpartition("v")[0] == consulta["id_list"]]
    cuerpo = feed_de_arxiv(papers[: int(consulta["max_results"])])
elif url.scheme == "https" and url.netloc == "arxiv.org" and re.fullmatch(r"/(html|pdf)/[a-z0-9./-]+", url.path) and not url.query:
    parte = guion.get("paginas", {}).get(url.path, {"codigo": 404, "cuerpo": "No existe"})
    time.sleep(parte.get("espera", 0))
    cuerpo = parte.get("cuerpo", "")
    # Como curl: con --max-filesize deja de leer y termina con el código 63.
    if len(cuerpo.encode()) + parte.get("bytes_de_mas", 0) > int(opcion("--max-filesize")):
        salir("curl: (63) Exceeded the maximum allowed file size", 63)
else:
    salir("falso: dirección desconocida", 95)

modo = parte.get("modo", "")
desde = parte.get("desde_pagina", 1)
if int(consulta.get("page", 1)) < desde:
    modo = ""
codigo = parte.get("codigo", 200)
if modo == "colgado":
    time.sleep(300)
elif modo == "cortado":
    cuerpo = cuerpo[: len(cuerpo) // 2]
elif modo == "sin red":
    salir("curl: (6) Could not resolve host", 6)
elif modo.startswith("http:"):
    _, numero, cuerpo = modo.split(":", 2)
    codigo = int(numero)
sys.stdout.write(cuerpo)
sys.stdout.flush()
formato = opcion("--write-out")
if not formato.startswith("%{stderr}"):
    salir("falso: el código de respuesta se mezclaría con el contenido", 96)
formato = formato.removeprefix("%{stderr}").replace("\\n", "\n")
# Como curl, una cabecera que no ha llegado no escribe nada.
cabeceras = dict(zip(("x-ratelimit-remaining-usd", "x-ratelimit-limit-usd", "x-ratelimit-reset"), parte.get("cuota", ())))
formato = re.sub(r"%header\{([^}]*)\}", lambda m: str(cabeceras.get(m[1], "")), formato)
sys.stderr.write(formato.replace("%{http_code}", str(codigo)).replace("%{redirect_url}", parte.get("hacia", "")))
