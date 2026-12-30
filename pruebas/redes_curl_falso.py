"""Un curl falso que contesta con las páginas que diga un archivo JSON.

Se niega si falta una opción que lo hace seguro, si va a seguir redirecciones o si la dirección no
está en el guion: así una prueba no puede pedir de más sin que se note.

Uso: redes_curl_falso.py GUION.json REGISTRO [argumentos de curl]
"""

import json
import pathlib
import sys
import time
import urllib.parse

argumentos = sys.argv[3:]
if argumentos == ["--version"]:
    print("curl 99.0-falso")
    sys.exit(0)

[direccion] = argumentos[argumentos.index("--") + 1 :]
with open(sys.argv[2], "a") as registro:
    registro.write(json.dumps({"direccion": direccion, "hora": time.time(), "argumentos": argumentos}) + "\n")


def salir(mensaje, codigo):
    print(mensaje, file=sys.stderr)
    sys.exit(codigo)


def valor(opcion):
    return argumentos[argumentos.index(opcion) + 1] if opcion in argumentos else None


if argumentos[0] != "--disable":
    salir("falso: leería la configuración del usuario", 90)
if valor("--proto") != "=https" or not direccion.startswith("https://"):
    salir("falso: solo HTTPS", 91)
if not 0 < int(valor("--max-filesize") or 0) <= 10_000_000:
    salir("falso: falta el tamaño máximo", 92)
if "--globoff" not in argumentos:
    salir("falso: una dirección podría convertirse en varias", 93)
if {"--location", "-L", "-b", "-c", "--netrc", "-n"} & set(argumentos):
    salir("falso: ni redirecciones ni sesiones", 94)

paginas = json.loads(pathlib.Path(sys.argv[1]).read_text())
pagina = paginas.get(direccion)
if "--cookie" in argumentos or "--cookie-jar" in argumentos:
    # Solo las de una visita anónima, en un archivo de la carpeta de paso.
    galletas = pathlib.Path(valor("--cookie-jar") or "")
    if pathlib.Path.cwd().name != "de-paso" or len(galletas.parts) != 1 or valor("--cookie") != str(galletas):
        salir("falso: las cookies tienen que ser de paso", 97)
    if not direccion.startswith("https://www.instagram.com/"):
        salir("falso: nadie más necesita cookies", 98)
    galletas.touch()
if valor("--config") == "-":
    # Lo que va por la entrada: cabeceras y formulario, como los entiende curl.
    ajustes = [linea.split(" = ", 1) for linea in sys.stdin.read().splitlines()]
    cabeceras = dict(json.loads(v).split(": ", 1) for n, v in ajustes if n == "header")
    [(tipo, datos)] = [(n, json.loads(v)) for n, v in ajustes if n != "header"]
    if tipo == "data-raw":
        # Un cuerpo JSON. La página se distingue por lo que se busca; una lista da una respuesta cada vez.
        cuerpo = json.loads(datos)
        clave = f"{direccion}#{cuerpo['params']['arguments']['query']}"
        antes = pathlib.Path(sys.argv[2]).read_text().splitlines()
        veces = sum(json.loads(linea).get("clave") == clave for linea in antes)
        with open(sys.argv[2], "a") as registro:
            registro.write(json.dumps({"cabeceras": cabeceras, "clave": clave, "cuerpo": cuerpo}) + "\n")
        pagina = paginas.get(clave)
        if isinstance(pagina, list):
            pagina = pagina[min(veces, len(pagina) - 1)]
        if pagina is None:
            salir(f"falso: nadie esperaba {clave}", 95)
        datos = None
if valor("--config") == "-" and datos is not None:
    formulario = dict(urllib.parse.parse_qsl(datos, strict_parsing=True))
    variables = json.loads(formulario["variables"])
    with open(sys.argv[2], "a") as registro:
        registro.write(json.dumps({"cabeceras": cabeceras, "formulario": formulario, "variables": variables}) + "\n")
    if pagina is None:
        pagina = paginas.get(f"{direccion}#{variables['keyword']}#{variables['after'] or ''}")
if pagina is None:
    salir(f"falso: nadie esperaba {direccion}", 95)
if pagina.get("colgado"):
    time.sleep(300)
if "error" in pagina:
    salir(pagina["error"], 6)
sys.stdout.write(pagina.get("cuerpo", ""))
sys.stdout.flush()
formato = valor("--write-out")
if not formato.startswith("%{stderr}"):
    salir("falso: el resultado se mezclaría con la página", 96)
sys.stderr.write(
    formato.removeprefix("%{stderr}")
    .replace("\\n", "\n")
    .replace("%{http_code}", str(pagina.get("estado", 200)))
    .replace("%{redirect_url}", pagina.get("hacia", ""))
)
