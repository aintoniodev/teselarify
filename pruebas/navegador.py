"""Un Chromium de verdad, sin ventana y sin salir de este ordenador, para los archivos exportados y el panel.

Habla con él por una tubería (`--remote-debugging-pipe`), así que no hacen falta paquetes.
"""

import base64
import json
import os
import pathlib
import select
import shutil
import subprocess
import tempfile
import time

CHROMIUM = shutil.which("chromium")


class Navegador:
    def __init__(self):
        self.temporal = tempfile.mkdtemp(prefix="teselarify-navegador-")
        ordenes_lee, self.ordenes = os.pipe()
        self.respuestas, respuestas_escribe = os.pipe()
        opciones = [
            "--headless", f"--user-data-dir={self.temporal}/perfil", "--disable-extensions", "--no-first-run",
            "--disable-background-networking", "--disable-component-update", "--password-store=basic",
            "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1", "--remote-debugging-pipe", "about:blank",
        ]
        self.proceso = subprocess.Popen(
            ["bash", "-c", f'exec "$@" 3<&{ordenes_lee} 4>&{respuestas_escribe}', "-", CHROMIUM, *opciones],
            pass_fds=(ordenes_lee, respuestas_escribe),
            env={"PATH": os.environ["PATH"], "HOME": self.temporal},
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        os.close(ordenes_lee)
        os.close(respuestas_escribe)
        self.pendiente, self.numero, self.sesion, self.sucesos = b"", 0, None, []

    def __enter__(self):
        return self

    def __exit__(self, *_):
        try:
            self.sesion = None
            self.pedir("Browser.close")
            self.proceso.wait(20)
        except Exception:
            self.proceso.kill()
            self.proceso.wait()
        os.close(self.ordenes)
        os.close(self.respuestas)
        for _ in range(20):
            shutil.rmtree(self.temporal, ignore_errors=True)
            if not os.path.exists(self.temporal):
                break
            time.sleep(0.1)

    def leer(self, tope):
        while b"\0" not in self.pendiente:
            if not select.select([self.respuestas], [], [], max(0, tope - time.monotonic()))[0]:
                raise TimeoutError("el navegador no contesta")
            trozo = os.read(self.respuestas, 1 << 20)
            if not trozo:
                raise EOFError("el navegador se ha cerrado")
            self.pendiente += trozo
        mensaje, self.pendiente = self.pendiente.split(b"\0", 1)
        return json.loads(mensaje)

    def pedir(self, metodo, segundos=90, **parametros):
        self.numero += 1
        mensaje = {"id": self.numero, "method": metodo, "params": parametros}
        if self.sesion:
            mensaje["sessionId"] = self.sesion
        os.write(self.ordenes, json.dumps(mensaje).encode() + b"\0")
        tope = time.monotonic() + segundos
        while True:
            r = self.leer(tope)
            if r.get("id") == self.numero:
                if "error" in r:
                    raise AssertionError(f"{metodo}: {r['error']}")
                return r["result"]
            self.sucesos.append(r)

    def abrir(self, archivo, segundos=90):
        """Abre un archivo del disco en una pestaña nueva, sin ninguna red, y espera a que cargue."""
        self.pestana()
        self.pedir("Network.emulateNetworkConditions", offline=True, latency=0, downloadThroughput=-1, uploadThroughput=-1)
        self.ir(pathlib.Path(archivo).resolve().as_uri(), segundos)

    def pestana(self, ancho=None, alto=900, tema="light"):
        """Una pestaña nueva. Con `ancho`, como una pantalla de esa medida; `tema` es el del sistema."""
        self.sesion = None
        pestana = self.pedir("Target.createTarget", url="about:blank")["targetId"]
        self.sesion = self.pedir("Target.attachToTarget", targetId=pestana, flatten=True)["sessionId"]
        for dominio in ("Page", "Network", "Runtime", "Log"):
            self.pedir(f"{dominio}.enable")
        if ancho:
            self.medida(ancho, alto)
            self.pedir("Emulation.setEmulatedMedia", features=[{"name": "prefers-color-scheme", "value": tema}])

    def medida(self, ancho, alto=900):
        self.pedir("Emulation.setDeviceMetricsOverride", width=ancho, height=alto, deviceScaleFactor=1, mobile=ancho < 600)

    def ir(self, direccion, segundos=90):
        """Va a una dirección en la pestaña abierta y espera a que cargue."""
        self.sucesos.clear()
        self.pedir("Page.navigate", url=direccion)
        self.cargar(segundos)

    def cargar(self, segundos=90):
        """Espera a que termine de cargar la página a la que se está yendo."""
        tope = time.monotonic() + segundos
        while not any(s.get("method") == "Page.loadEventFired" for s in self.sucesos):
            self.sucesos.append(self.leer(tope))

    def js(self, codigo):
        """Lo que da ese código, escrito como cuerpo de una función asíncrona."""
        r = self.pedir("Runtime.evaluate", expression=f"(async () => {{ {codigo} }})()", awaitPromise=True, returnByValue=True)
        if "exceptionDetails" in r:
            raise AssertionError(r["exceptionDetails"])
        return r["result"].get("value")

    def peticiones(self):
        """Las direcciones que ha pedido la página, incluida la suya."""
        return [s["params"]["request"]["url"] for s in self.sucesos if s.get("method") == "Network.requestWillBeSent"]

    def quejas(self):
        """Lo que ha escrito el navegador como error, como una orden que la política no deja."""
        return [s["params"]["entry"]["text"] for s in self.sucesos if s.get("method") == "Log.entryAdded" and s["params"]["entry"]["level"] == "error"] + [
            str(s["params"]["exceptionDetails"]) for s in self.sucesos if s.get("method") == "Runtime.exceptionThrown"
        ]

    def tecla(self, nombre, codigo):
        for tipo in ("keyDown", "keyUp"):
            self.pedir("Input.dispatchKeyEvent", type=tipo, key=nombre, code=nombre, windowsVirtualKeyCode=codigo)

    def captura(self, archivo, entera=True):
        datos = self.pedir("Page.captureScreenshot", captureBeyondViewport=entera, **({"clip": self.clip()} if entera else {}))["data"]
        pathlib.Path(archivo).write_bytes(base64.b64decode(datos))

    def clip(self):
        m = self.pedir("Page.getLayoutMetrics")["cssContentSize"]
        return {"x": 0, "y": 0, "width": m["width"], "height": min(m["height"], 12000), "scale": 1}
