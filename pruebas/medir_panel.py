"""Mide las páginas del panel con 200 investigaciones, una de ellas con 1.000 fuentes. No es una prueba.

Uso: TESELARIFY_BINARIO=build/teselarify python3 pruebas/medir_panel.py

Escribe en la base de datos en vez de recoger, que tardaría más que la medida.
"""

import datetime
import json
import random
import sqlite3
import statistics
import time

from arnes import Servidor, con_subtitulos, video
from navegador import CHROMIUM, Navegador

FRASE = "Esta es la frase propia de la fuente."
az = random.Random(1)
VOC = ["".join(az.choices("abcdefghilmnoprstuv", k=az.randint(2, 9))) for _ in range(4000)]


def frase(n):
    return " ".join(az.choices(VOC, k=n))


def citas(cuantas, fuentes):
    """Como quedan guardadas las de la frase que lleva cada fuente al principio."""
    return [{"fuente": az.randint(1, fuentes), "texto": FRASE, "tramo_inicio": 0, "desde": 0, "tramo_fin": 0, "hasta": len(FRASE)} for _ in range(cuantas)]


def informe(fuentes, partes):
    r = {
        "veredicto": {"texto": frase(60), "citas": citas(4, fuentes)},
        "acciones": [{"titulo": frase(6), "recomendacion": frase(50), "impacto_esperado": frase(12), "prioridad": "alta", "citas": citas(4, fuentes)} for _ in range(partes)],
        "consenso": [{"afirmacion": frase(12), "explicacion": frase(50), "citas": citas(6, fuentes)} for _ in range(partes)],
        "sintesis": [{"titulo": frase(6), "resumen": frase(90), "citas": citas(3, fuentes), "puntos": [{"texto": frase(25), "citas": citas(2, fuentes)} for _ in range(6)]} for _ in range(partes)],
        "siguientes": [{"tema": frase(6), "motivo": frase(15)}],
    }
    listas = [r["veredicto"], *r["acciones"], *r["consenso"], *r["sintesis"], *(p for s in r["sintesis"] for p in s["puntos"])]
    for n, c in enumerate((c for x in listas for c in x["citas"]), 1):
        c["numero"] = n
    return r


def insertar(db, tabla, filas):
    db.executemany(f"INSERT INTO {tabla} ({','.join(filas[0])}) VALUES ({','.join('?' * len(filas[0]))})", [list(f.values()) for f in filas])


def llenar(datos):
    db = sqlite3.connect(datos / "teselarify.db")
    db.row_factory = sqlite3.Row
    peticion = db.execute("SELECT peticion FROM investigaciones").fetchone()[0]
    fuente = {k: v for k, v in dict(db.execute("SELECT * FROM fuentes").fetchone()).items() if k != "id"}
    hoy = datetime.datetime.now(datetime.timezone.utc)
    for n in range(2, 201):
        cuantas = 1000 if n == 200 else 30
        cuando = (hoy - datetime.timedelta(days=(200 - n) * 0.4)).strftime("%Y-%m-%dT%H:%M:%SZ")
        insertar(db, "investigaciones", [{"id": n, "tema": frase(7), "estado": "completa", "creada_en": cuando, "iniciada_en": cuando, "peticion": json.dumps({**json.loads(peticion), "max_fuentes": cuantas})}])
        insertar(db, "canales", [{"investigacion": n, "orden": 0, "canal": "youtube", "terminado": 1, "pedidas": cuantas, "buscado": 1}])
        lista = []
        for k in range(1, cuantas + 1):
            tramos = [{"inicio_ms": 0, "texto": FRASE}] + [{"inicio_ms": i * 3000, "texto": frase(8)} for i in range(1, 190)]
            lista.append({**fuente, "investigacion": n, "numero": k, "titulo": frase(8), "enlace": f"https://www.youtube.com/watch?v=a{k:010}", "tramos": json.dumps(tramos)})
        insertar(db, "fuentes", lista)
        insertar(db, "candidatas", [{"investigacion": n, "canal": "youtube", "clave": f"a{f['numero']:010}", "titulo": f["titulo"], "enlace": f["enlace"], "datos": "", "estado": "recogida"} for f in lista])
        insertar(db, "informes", [{"investigacion": n, "creado_en": cuando, "contenido": json.dumps(informe(cuantas, 20 if n == 200 else 6))}])
    db.commit()
    db.close()


s = Servidor()
s.programas.youtube([con_subtitulos(video("aaaaaaaaaa1", "Uno"), "es", [(0, 1, FRASE)])])
s.arrancar()
try:
    s.esperar_estado(s.investigar(max_fuentes=10), "redactando")
    s.parar()
    llenar(s.datos)
    s.arrancar()
    rutas = ["/", "/investigaciones", "/investigaciones/200", "/investigaciones/200/fuentes?texto=a&pagina=9", "/investigaciones/200/fuentes/500", "/planes/nuevo", "/investigaciones/150"]
    for ruta in rutas:
        tiempos = []
        for _ in range(7):
            antes = time.monotonic()
            r = s.ver(ruta)
            tiempos.append((time.monotonic() - antes) * 1000)
            assert r.estado == 200, r.texto
        print(f"{ruta}: mediana {statistics.median(tiempos):.0f} ms, peor {max(tiempos):.0f} ms, {len(r.cuerpo) / 1024:.0f} KiB", flush=True)
    if CHROMIUM:
        with Navegador() as n:
            for ruta in ("/", "/investigaciones/200"):
                n.pestana(1440)
                n.ir(f"http://{s.anfitrion}{ruta}")
                print(ruta, "en Chromium, hasta cargar:", n.js("const t = performance.getEntriesByType('navigation')[0]; return Math.round(t.loadEventEnd)"), "ms")
finally:
    s.borrar()
