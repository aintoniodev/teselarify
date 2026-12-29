"""Hace de Claude Code y de Codex: contesta a las preguntas de Teselarify y sigue un guion.

Uso: agente_falso.py CARPETA claude|codex ARGUMENTOS...

Apunta en CARPETA/agentes.jsonl cómo lo han iniciado y qué le han contestado. El guion es
CARPETA/guion-PROGRAMA.json: `sesion`, `modelos` y una lista de `pasos` para cada intento.
"""

import json
import os
import pathlib
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request

carpeta = pathlib.Path(sys.argv[1])
programa = sys.argv[2]
args = sys.argv[3:]
guion = json.loads((carpeta / f"guion-{programa}.json").read_text())


def apuntar(**datos):
    with open(carpeta / "agentes.jsonl", "a") as f:
        f.write(json.dumps({"programa": programa, **datos}) + "\n")


def decir(**evento):
    print(json.dumps(evento), flush=True)


def preguntas():
    """Lo que se le pregunta antes de darle un encargo."""
    sesion = guion.get("sesion", "suscripcion")
    if args == ["--version"]:
        print("99.1-falso")
    elif args == ["auth", "status"]:
        metodo = {"suscripcion": "claude.ai", "clave": "api_key", "no": "none"}[sesion]
        print(json.dumps({"loggedIn": sesion != "no", "authMethod": metodo}, indent=2))
        sys.exit(sesion == "no")
    elif args == ["login", "status"]:
        frases = {"suscripcion": "Logged in using ChatGPT", "clave": "Logged in using an API key", "no": "Not logged in"}
        print(frases[sesion], file=sys.stderr)
        sys.exit(sesion == "no")
    elif args == ["features", "list"]:
        print("shell_tool   stable   true\nunified_exec   under development   false\nantigua   deprecated   false\nvieja   removed   true\ncode_mode_host   stable   true")
    elif args == ["debug", "models"]:
        base = {"visibility": "list", "apply_patch_tool_type": "freeform", "experimental_supported_tools": ["clock"], "multi_agent_version": "v2"}
        print(json.dumps({"models": [{"slug": m, **base} for m in guion.get("modelos", ["gpt-falso", "gpt-otro"])]}))
    else:
        return
    sys.exit(0)


def conexion():
    """La dirección y la cabecera de MCP, como las resolvería el programa de verdad."""
    if programa == "claude":
        s = json.loads(args[args.index("--mcp-config") + 1])["mcpServers"]["teselarify"]
        nombre, valor = next(iter(s["headers"].items()))
        return s["url"], nombre, os.environ[re.fullmatch(r"\$\{(\w+)\}", valor).group(1)]
    ajustes = dict(a.split("=", 1) for a in args if a.startswith("mcp_servers.teselarify."))
    nombre, variable = re.fullmatch(r'\{"(.+)"="(.+)"\}', ajustes["mcp_servers.teselarify.env_http_headers"]).groups()
    return json.loads(ajustes["mcp_servers.teselarify.url"]), nombre, os.environ[variable]


def mcp(metodo, parametros):
    url, nombre, clave = conexion()
    cuerpo = json.dumps({"jsonrpc": "2.0", "id": 1, "method": metodo, "params": parametros}).encode()
    peticion = urllib.request.Request(url, cuerpo, {"Content-Type": "application/json", "MCP-Protocol-Version": "2025-06-18", nombre: clave})
    try:
        with urllib.request.urlopen(peticion, timeout=30) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        return {"http": e.code}


def paso(p):
    match p["hacer"]:
        case "usar":
            r = mcp("tools/call", {"name": p["nombre"], "arguments": p.get("args", {})})
            apuntar(usado=p["nombre"], respuesta=r)
        case "listar":
            apuntar(herramientas=[t["name"] for t in mcp("tools/list", {})["result"]["tools"]])
        case "decir":
            decir(**p["evento"])
        case "errores":
            print(p["texto"], file=sys.stderr, flush=True)
        case "esperar":
            fin = time.monotonic() + 60
            while not (carpeta / p["archivo"]).exists() and time.monotonic() < fin:
                time.sleep(0.02)
        case "nieto":
            # En otra sesión: matar el grupo del agente no basta para acabar con él.
            n = subprocess.Popen(["sleep", "300"], start_new_session=True)
            apuntar(nieto=n.pid)
        case "salir":
            sys.exit(p["codigo"])


preguntas()
encargo = sys.stdin.read()
veces = carpeta / f"veces-{programa}"
intento = len(veces.read_text()) if veces.exists() else 0
veces.write_text("x" * (intento + 1))
apuntar(
    args=args,
    entorno=dict(os.environ),
    encargo=encargo,
    pid=os.getpid(),
    trabajo=os.getcwd(),
    archivos=os.listdir(),
    catalogo=next((json.loads(pathlib.Path(json.loads(a.split("=", 1)[1])).read_text()) for a in args if a.startswith("model_catalog_json=")), None),
)
if programa == "claude" and not guion.get("callado"):
    decir(type="system", subtype="init", tools=["mcp__teselarify__buscar", *guion.get("de_mas", [])], mcp_servers=[{"name": "teselarify", "status": "connected"}], apiKeySource="none")
pasos = guion["pasos"]
for p in pasos[min(intento, len(pasos) - 1)]:
    paso(p)
if programa == "claude":
    decir(type="result", subtype="success", is_error=False, result="He terminado", usage={"input_tokens": 100, "cache_read_input_tokens": 1000, "output_tokens": 42})
else:
    decir(type="turn.completed", usage={"input_tokens": 1100, "output_tokens": 42})
