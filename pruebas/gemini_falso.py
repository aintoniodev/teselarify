"""Un curl falso que hace de API de Gemini y contesta lo que diga un archivo JSON.

Se niega si la petición se sale del nivel gratuito, si la clave no llega por la entrada o si falta
una opción que la hace segura. Nunca guarda la clave: solo si era la esperada.

Uso: gemini_falso.py GUION.json REGISTRO [argumentos de curl]
"""

import json
import os
import pathlib
import re
import sys
import time

argumentos = sys.argv[3:]
if argumentos == ["--version"]:
    print("curl 99.0-falso")
    sys.exit(0)


def salir(mensaje, codigo):
    print(mensaje, file=sys.stderr)
    sys.exit(codigo)


def valor(opcion):
    return argumentos[argumentos.index(opcion) + 1] if opcion in argumentos else None


guion = json.loads(pathlib.Path(sys.argv[1]).read_text())
clave = guion["clave"]
entrada = sys.stdin.read()
cuerpo = json.loads(pathlib.Path(valor("--data-binary").removeprefix("@")).read_text())
[video] = [parte for parte in cuerpo["input"] if parte["type"] == "video"]
ident = re.fullmatch(r"https://www\.youtube\.com/watch\?v=([\w-]{11})", video["uri"]).group(1)

registro = pathlib.Path(sys.argv[2])
antes = [json.loads(linea) for linea in registro.read_text().splitlines()] if registro.exists() else []
with registro.open("a") as salida:
    fuga = clave in " ".join(argumentos) or clave in json.dumps(cuerpo) or any(clave in v for v in os.environ.values())
    salida.write(json.dumps({"video": ident, "cuerpo": cuerpo, "fuga": fuga, "hora": time.time(), "pid": os.getpid()}) + "\n")

if argumentos[0] != "--disable" or valor("--proto") != "=https" or {"--location", "-L", "--verbose", "-v"} & set(argumentos):
    salir("falso: opciones no seguras", 90)
if argumentos[-1] != "https://generativelanguage.googleapis.com/v1beta/interactions" or valor("--config") != "-":
    salir("falso: otra dirección o la clave no va por la entrada", 91)
if entrada.strip() != f'header = "x-goog-api-key: {clave}"':
    salir("falso: la clave no es la esperada", 92)
if {"tools", "service_tier", "background", "agent"} & set(cuerpo) or cuerpo["store"] is not False:
    salir("falso: pide algo que puede costar dinero o quedarse guardado", 93)

while pathlib.Path(sys.argv[1]).with_name(f"retener-{ident}").exists():
    time.sleep(0.02)

respuestas = guion["videos"][ident]
r = respuestas[min(sum(a["video"] == ident for a in antes), len(respuestas) - 1)]
sys.stdout.write(r["cuerpo"])
sys.stdout.flush()
sys.stderr.write(valor("--write-out").removeprefix("%{stderr}").replace("\\n", "\n").replace("%{http_code}", str(r["estado"])))
