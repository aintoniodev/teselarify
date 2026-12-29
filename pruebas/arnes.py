"""Arranca el Teselarify de verdad y habla con él solo por HTTP y MCP.

Cada Servidor usa un puerto libre, una carpeta de datos temporal y una carpeta
de programas falsos, así que las pruebas pueden correr a la vez.
"""

import contextlib
import gzip
import http.client
import json
import os
import pathlib
import re
import select
import shlex
import shutil
import signal
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest

RAIZ = pathlib.Path(__file__).resolve().parent.parent
BINARIO = pathlib.Path(os.environ.get("TESELARIFY_BINARIO", RAIZ / "build" / "teselarify")).resolve()

VERSIONES_FALSAS = {
    "yt-dlp": "2099.01.01-falso",
    "curl": "curl 99.0-falso",
    "chromium": "Chromium 99.0-falso",
    "claude": "99.1-falso (Claude Code)",
    "codex": "codex-cli 99.2-falso",
}


class Respuesta:
    def __init__(self, estado, cabeceras, cuerpo):
        self.estado = estado
        self.cabeceras = cabeceras
        self.cuerpo = cuerpo

    @property
    def texto(self):
        return self.cuerpo.decode("utf-8")

    @property
    def json(self):
        return json.loads(self.cuerpo)


class ProgramasFalsos:
    """Carpeta con los únicos programas externos que verá el servidor."""

    def __init__(self, carpeta):
        self.carpeta = pathlib.Path(carpeta)
        self.carpeta.mkdir()
        for nombre, version in VERSIONES_FALSAS.items():
            self.responde(nombre, version + "\n")

    def poner(self, nombre, guion):
        """Sustituye un programa por un guion de sh."""
        ruta = self.carpeta / nombre
        nueva = self.carpeta / f".{nombre}.nuevo"
        nueva.write_text("#!/bin/sh\n" + guion)
        nueva.chmod(0o755)
        nueva.replace(ruta)

    def responde(self, nombre, salida, errores="", codigo=0):
        """Sustituye un programa por otro que devuelve una respuesta grabada."""
        grabada = self.carpeta / f"{nombre}.salida"
        grabada.write_text(salida)
        self.poner(
            nombre,
            f"cat {shlex.quote(str(grabada))}\n"
            f"printf %s {shlex.quote(errores)} >&2\n"
            f"exit {codigo}\n",
        )

    def quitar(self, nombre):
        (self.carpeta / nombre).unlink()

    # --- yt-dlp ---

    def youtube(self, videos, **resto):
        """Pone un yt-dlp que encuentra y lee estos vídeos (los de `video`)."""
        guion = self.carpeta / "youtube.json"
        nuevo = self.carpeta / ".youtube.json.nuevo"
        busqueda = [{"id": v["info"]["id"], "title": v["info"]["title"]} for v in videos]
        # Cada vídeo en su archivo: con mil, leerlos todos en cada llamada tardaría segundos.
        aparte = pathlib.Path(tempfile.mkdtemp(prefix="videos-", dir=self.carpeta))
        for v in videos:
            (aparte / f"{v['info']['id']}.json").write_text(json.dumps(v))
        nuevo.write_text(json.dumps({"busqueda": busqueda, "videos": str(aparte), **resto}))
        nuevo.replace(guion)
        falso = [sys.executable, "-I", str(RAIZ / "pruebas" / "ytdlp_falso.py"), str(guion), str(self.registro)]
        self.poner("yt-dlp", f'exec {shlex.join(falso)} "$@"\n')

    @property
    def registro(self):
        return self.carpeta / "llamadas.jsonl"

    def llamadas(self):
        """Los argumentos de cada llamada al yt-dlp falso, en orden."""
        if not self.registro.exists():
            return []
        return [json.loads(linea) for linea in self.registro.read_text().splitlines()]

    def veces_leido(self, clave):
        return sum(a[-1].endswith(f"watch?v={clave}") for a in self.llamadas())

    def retener(self, clave):
        """El vídeo no contesta hasta `soltar`."""
        (self.carpeta / f"retener-{clave}").touch()

    def soltar(self, clave):
        (self.carpeta / f"retener-{clave}").unlink()


class Servidor:
    def __init__(self):
        self.temporal = pathlib.Path(tempfile.mkdtemp(prefix="teselarify-prueba-"))
        self.datos = self.temporal / "datos"
        self.programas = ProgramasFalsos(self.temporal / "programas")
        self.proceso = None
        self.puerto = None
        self.espera = 20
        self.pausa = 0
        # Variables de entorno de más, para las pruebas que las necesiten.
        self.cambios = {}

    def entorno(self, **cambios):
        entorno = {
            "PATH": os.environ["PATH"],
            "HOME": str(self.temporal / "casa"),
            "TESELARIFY_PUERTO": "0",
            "TESELARIFY_DATOS": str(self.datos),
            "TESELARIFY_PROGRAMAS": str(self.programas.carpeta),
            "TESELARIFY_ESPERA": str(self.espera),
            "TESELARIFY_PAUSA": str(self.pausa),
            **self.cambios,
        }
        entorno.update(cambios)
        return entorno

    def arrancar(self):
        self.registro = open(self.temporal / "errores.txt", "ab")
        self.proceso = subprocess.Popen(
            [str(BINARIO)],
            env=self.entorno(),
            cwd=self.temporal,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=self.registro,
        )
        listo, _, _ = select.select([self.proceso.stdout], [], [], 20)
        linea = self.proceso.stdout.readline().decode() if listo else ""
        direccion = re.search(r"http://127\.0\.0\.1:(\d+)/", linea)
        if not direccion:
            self.proceso.kill()
            self.proceso.wait()
            raise AssertionError(f"el servidor no arrancó: {linea!r} {self.errores()}")
        self.puerto = int(direccion.group(1))
        return self

    def usar_datos_de(self, version):
        """Empieza con los datos que guardó una versión anterior (`guardar_base.py`)."""
        self.datos.mkdir(exist_ok=True)
        for archivo in self.datos.glob("teselarify.db*"):
            archivo.unlink()
        guardada = RAIZ / "pruebas" / "datos" / f"version-{version}.db.gz"
        (self.datos / "teselarify.db").write_bytes(gzip.decompress(guardada.read_bytes()))

    @contextlib.contextmanager
    def guardado(self, reiniciar=True):
        """Abre lo guardado para cambiarlo a mano y vuelve a arrancar.

        Es la excepción a probar solo por HTTP y MCP: para lo que desde fuera no se puede provocar,
        como que pasen meses, datos de una versión anterior o un disco que falla.
        """
        if reiniciar:
            self.parar()
        with contextlib.closing(sqlite3.connect(self.datos / "teselarify.db")) as base, base:
            yield base
        if reiniciar:
            self.arrancar()

    def errores(self):
        return (self.temporal / "errores.txt").read_text(errors="replace")

    def parar(self, senal=signal.SIGTERM):
        """Para el servidor y devuelve su código de salida."""
        self.proceso.send_signal(senal)
        try:
            return self.proceso.wait(timeout=15)
        finally:
            self.cerrar_proceso()

    def cerrar_proceso(self):
        if self.proceso is None:
            return
        if self.proceso.poll() is None:
            self.proceso.kill()
            self.proceso.wait()
        self.proceso.stdout.close()
        self.registro.close()
        self.proceso = None

    def borrar(self):
        self.cerrar_proceso()
        shutil.rmtree(self.temporal)

    # --- HTTP ---

    @property
    def anfitrion(self):
        return f"127.0.0.1:{self.puerto}"

    def pedir(self, metodo, ruta, cuerpo=None, cabeceras=None, espera=30):
        """Petición HTTP. Una cabecera Host en `cabeceras` sustituye a la normal."""
        cabeceras = {"Host": self.anfitrion, **(cabeceras or {})}
        conexion = http.client.HTTPConnection("127.0.0.1", self.puerto, timeout=espera)
        try:
            conexion.putrequest(metodo, ruta, skip_host=True, skip_accept_encoding=True)
            for nombre, valor in cabeceras.items():
                conexion.putheader(nombre, valor)
            if cuerpo is not None:
                conexion.putheader("Content-Length", str(len(cuerpo)))
            conexion.endheaders(cuerpo)
            r = conexion.getresponse()
            return Respuesta(r.status, r.headers, r.read())
        finally:
            conexion.close()

    def ver(self, ruta, **resto):
        return self.pedir("GET", ruta, **resto)

    # --- MCP ---

    def mcp(self, mensaje, cabeceras=None, espera=30):
        """Envía un mensaje JSON-RPC tal cual y devuelve la respuesta HTTP."""
        return self.pedir(
            "POST",
            "/mcp",
            cuerpo=json.dumps(mensaje).encode(),
            cabeceras={
                "Content-Type": "application/json",
                "Accept": "application/json, text/event-stream",
                "MCP-Protocol-Version": "2025-06-18",
                **(cabeceras or {}),
            },
            espera=espera,
        )

    def herramienta(self, nombre, argumentos=None, espera=30):
        """Usa una herramienta MCP y devuelve su resultado."""
        r = self.mcp(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {"name": nombre, "arguments": argumentos or {}},
            },
            espera=espera,
        )
        if r.estado != 200 or "result" not in r.json:
            raise AssertionError(f"{nombre}: {r.estado} {r.texto}")
        return r.json["result"]


    def usar(self, nombre, **argumentos):
        """Usa una herramienta que tiene que ir bien y devuelve sus datos."""
        r = self.herramienta(nombre, argumentos)
        if r.get("isError"):
            raise AssertionError(f"{nombre}: {r['content']}")
        return r["structuredContent"]

    def investigar(self, tema="Baterías de sodio", **resto):
        """Inicia una investigación y devuelve su número.

        Si no se indica otra cosa, solo con YouTube y aunque ya haya un informe del mismo tema.
        """
        return self.usar("iniciar_investigacion", tema=tema, **{"canales": ["youtube"], "forzar": True, **resto})["id"]

    def esperar_estado(self, numero, *estados, segundos=15):
        """Espera a que la investigación llegue a uno de esos estados y la devuelve."""
        tope = time.monotonic() + segundos
        while True:
            i = self.usar("consultar_investigacion", id=numero)
            if i["estado"] in estados:
                return i
            if time.monotonic() > tope:
                raise AssertionError(f"sigue sin llegar a {estados}: {i}")
            time.sleep(0.03)


def video(clave, titulo="Un vídeo", hace_dias=2, **info):
    """Un vídeo inventado, con la forma que da yt-dlp (recortada)."""
    return {
        "info": {
            "id": clave,
            "title": titulo,
            "channel": "Canal inventado",
            "timestamp": int(time.time()) - hace_dias * 86400,
            "view_count": 1200,
            "like_count": 34,
            "comment_count": 5,
            "duration": 61,
            "language": "es",
            "live_status": "not_live",
            "subtitles": {},
            "automatic_captions": {},
            **info,
        },
        "textos": {},
    }


def con_subtitulos(v, idioma, tramos, automaticos=False):
    """Añade subtítulos a un vídeo. `tramos` son (inicio en ms, duración en ms, texto)."""
    lista = "automatic_captions" if automaticos else "subtitles"
    v["info"][lista][idioma] = [{"ext": "json3", "url": "https://www.youtube.com/inventado"}]
    v["textos"][f"{lista}/{idioma}"] = {
        "wireMagic": "pb3",
        "events": [
            {"tStartMs": inicio, "dDurationMs": duracion, "segs": [{"utf8": texto}]}
            for inicio, duracion, texto in tramos
        ],
    }
    return v


class PruebaConServidor(unittest.TestCase):
    """Cada prueba recibe un servidor propio, ya arrancado, en self.servidor."""

    def setUp(self):
        self.servidor = Servidor()
        self.addCleanup(self.servidor.borrar)
        self.preparar()
        self.servidor.arrancar()

    def preparar(self):
        """Para cambiar los programas falsos antes de arrancar."""


def esperar_a(condicion, segundos=5):
    """Espera a que se cumpla una condición externa, con tope."""
    tope = time.monotonic() + segundos
    while time.monotonic() < tope:
        if condicion():
            return True
        time.sleep(0.02)
    return False
