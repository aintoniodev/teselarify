"""Comprobación real, con YouTube y Gemini de verdad. Gasta cuota: no va con las demás pruebas.

Recoge un vídeo, deja que Gemini lo vea, entrega por MCP un informe con un hallazgo visual y
enseña las notas, los enlaces a su minuto y lo gastado. Después busca la clave en todo lo guardado.
Los datos quedan en una carpeta temporal.

Uso: python3 pruebas/real_gemini.py ["título o tema del vídeo"]
"""

import os
import pathlib
import sqlite3
import sys
import time

import arnes

TEMA = "ATAJOS de TECLADO de EXCEL que NO CONOCES"


def donde_esta(clave, carpeta):
    """Los archivos que contienen la clave."""
    return [str(a) for a in carpeta.rglob("*") if a.is_file() and clave in a.read_bytes()]


class ServidorReal(arnes.Servidor):
    """Con los programas de verdad, en vez de los falsos."""

    def entorno(self, **cambios):
        entorno = {**os.environ, "TESELARIFY_PUERTO": "0", "TESELARIFY_DATOS": str(self.datos)}
        entorno.pop("TESELARIFY_PROGRAMAS", None)
        return {**entorno, **cambios}


def informe(numero, servidor):
    dicho = servidor.usar("leer_fuente", id=numero, numero=1)["tramos"]
    texto = " ".join(" ".join(t["texto"] for t in dicho[:8]).split()[:25])
    citas = [{"fuente": 1, "texto": texto}]
    notas = servidor.usar("leer_notas_de_video", id=numero, numero=1)["notas"]
    return notas, {
        "veredicto": {"texto": "Comprobación automática.", "citas": citas},
        "acciones": [{"titulo": "Ver", "recomendacion": "Ver el vídeo", "impacto_esperado": "Saber si sirve", "prioridad": "baja", "citas": citas}],
        "playbook": [{"paso": "Ver", "accion": "Abrir el vídeo", "motivo": "Comprobar", "citas": citas}],
        "consenso": [],
        "contrarias": [],
        "sintesis": [{"titulo": "Vídeo", "resumen": "Empieza así.", "citas": citas, "puntos": []}],
        "visuales": [
            {"hallazgo": n["texto"], "por_que_importa": "Se ve en pantalla", "citas": [{"fuente": 1, "texto": n["texto"]}]}
            for n in (notas[0], notas[len(notas) // 2])
        ],
        "siguientes": [{"tema": "Otro vídeo", "motivo": "Comprobar más"}],
    }


def main():
    tema = sys.argv[1] if len(sys.argv) > 1 else TEMA
    casa = pathlib.Path(os.environ.get("XDG_CONFIG_HOME") or pathlib.Path.home() / ".config")
    archivo = pathlib.Path(os.environ.get("TESELARIFY_GEMINI_CLAVE") or casa / "teselarify" / "gemini.clave")
    clave = archivo.read_bytes().strip()
    assert clave, "el archivo de la clave está vacío"

    servidor = ServidorReal().arrancar()
    print("Datos en", servidor.temporal, flush=True)
    try:
        antes = time.monotonic()
        numero = servidor.investigar(tema, max_fuentes=10, antiguedad="todo", videos=1)
        servidor.esperar_estado(numero, "viendo vídeos", "redactando", "incompleta", "fallida", segundos=300)
        recogida = time.monotonic()
        i = servidor.esperar_estado(numero, "redactando", "incompleta", "fallida", segundos=1500)
        print(f"Estado: {i['estado']}. Recoger: {recogida - antes:.0f} s. Ver: {time.monotonic() - recogida:.0f} s.")
        print("Vídeos:", i["videos"])
        if not i["videos"]["elegidos"] or not i["videos"]["elegidos"][0]["notas"]:
            return 1
        notas, contenido = informe(numero, servidor)
        for n in notas:
            print(f"  {n['inicio_ms'] // 60000}:{n['inicio_ms'] // 1000 % 60:02d}  {n['texto']}")
        servidor.usar("entregar_informe", id=numero, **contenido)
        for v in servidor.usar("leer_informe", id=numero)["informe"]["visuales"]:
            print("Hallazgo:", v["momentos"][0]["enlace"], "·", v["hallazgo"])
        pagina = servidor.ver(f"/investigaciones/{numero}").cuerpo
        assert clave not in pagina, "la clave sale en el panel"
    finally:
        servidor.parar()
        base = sqlite3.connect(servidor.datos / "teselarify.db")
        base.row_factory = sqlite3.Row
        for fila in base.execute("SELECT * FROM uso_de_gemini"):
            print("Uso:", dict(fila))
        base.close()
        fugas = donde_esta(clave, servidor.temporal)
        print("La clave aparece en:", fugas or "ningún archivo guardado")
    return 1 if fugas else 0


if __name__ == "__main__":
    sys.exit(main())
