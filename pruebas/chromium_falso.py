"""Un Chromium falso que enseña una página grabada.

Se niega si no va sin ventana, con un perfil nuevo dentro de la carpeta de paso y sin ver la
carpeta personal del usuario, de donde el de verdad saca ajustes y extensiones.

Uso: chromium_falso.py GUION.json REGISTRO [argumentos de chromium]
"""

import json
import os
import pathlib
import sys
import time

guion = json.loads(pathlib.Path(sys.argv[1]).read_text())
argumentos = sys.argv[3:]


def salir(mensaje, codigo):
    print(mensaje, file=sys.stderr)
    sys.exit(codigo)


aqui = pathlib.Path.cwd()
[perfil] = [pathlib.Path(a.split("=", 1)[1]) for a in argumentos if a.startswith("--user-data-dir=")]
if not {"--headless", "--dump-dom", "--disable-extensions"} <= set(argumentos):
    salir("falso: tiene que ir sin ventana ni extensiones", 90)
if aqui.name != "de-paso" or aqui not in (aqui / perfil).resolve().parents or (aqui / perfil).exists():
    salir("falso: el perfil tiene que ser nuevo y de paso", 91)
if aqui not in pathlib.Path(os.environ["HOME"]).resolve().parents or any(n.startswith("XDG_") for n in os.environ):
    salir("falso: puede leer la carpeta personal del usuario", 92)
if "--no-sandbox" in argumentos or any("cookie" in a or a.startswith("--user-agent") for a in argumentos):
    salir("falso: ni disfraces ni menos protección", 93)
(aqui / perfil).mkdir()
(aqui / perfil / "Cookies").touch()
with open(sys.argv[2], "a") as registro:
    registro.write(json.dumps({"direccion": argumentos[-1], "perfil": str(aqui / perfil)}) + "\n")
if guion["modo"] == "colgado":
    time.sleep(300)
if guion["modo"] == "roto":
    salir("no arranca", 1)
print(guion["cuerpo"])
