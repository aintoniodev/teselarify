"""Un curl falso que contesta con las páginas que diga un archivo JSON.

Se niega si falta una opción que lo hace seguro, si va a seguir redirecciones o si la dirección no
está en el guion: así una prueba no puede pedir de más sin que se note.

Uso: redes_curl_falso.py GUION.json REGISTRO [argumentos de curl]
"""

import json
import pathlib
import sys
import time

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
if {"--location", "-L", "--cookie", "-b", "--netrc", "-n"} & set(argumentos):
    salir("falso: ni redirecciones ni sesiones", 94)

pagina = json.loads(pathlib.Path(sys.argv[1]).read_text()).get(direccion)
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
