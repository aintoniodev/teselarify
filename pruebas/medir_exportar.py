"""Mide la exportación con muchas fuentes. No es una prueba.

Uso: TESELARIFY_BINARIO=build/teselarify python3 pruebas/medir_exportar.py [fuentes] [palabras por fuente] [PDF: sin, con o no]

Escribe las fuentes en la base de datos en vez de recogerlas, que tardaría más que la medida.
"""

import json
import random
import re
import sqlite3
import sys
import time

from arnes import Servidor, con_subtitulos, video
from test_origenes import informe
from navegador import CHROMIUM, Navegador

N, PAL, PDFS = int((sys.argv[1:2] or [1000])[0]), int((sys.argv[2:3] or [1500])[0]), (sys.argv[3:4] or ["sin"])[0].split(",")
az = random.Random(1)
VOC = ["".join(az.choices("abcdefghilmnoprstuv", k=az.randint(2, 9))) for _ in range(4000)]
s = Servidor()
s.programas.youtube([con_subtitulos(video("aaaaaaaaaa1", "Uno"), "es", [(0, 1, "Esta es la frase propia de la fuente 1.")])])
s.programas.poner("chromium", f'exec {CHROMIUM} "$@"\n'); s.arrancar()
try:
    n = s.investigar(max_fuentes=10); s.esperar_estado(n, "redactando"); s.parar()
    db = sqlite3.connect(s.datos / "teselarify.db"); db.row_factory = sqlite3.Row
    f = dict(db.execute("select * from fuentes").fetchone()); cols = [c for c in f if c != "id"]
    for k in range(2, N + 1):
        pal = az.choices(VOC, k=PAL); t = [{"inicio_ms": i * 400, "texto": " ".join(pal[i:i+8])} for i in range(0, PAL, 8)]
        t.insert(3, {"inicio_ms": 1500, "texto": f"Esta es la frase propia de la fuente {k}."})
        f.update(numero=k, titulo=f"Vídeo {k} " + " ".join(az.choices(VOC, k=8)), enlace=f"https://www.youtube.com/watch?v=a{k:010}", tramos=json.dumps(t), huella=None)
        db.execute(f"insert into fuentes ({','.join(cols)}) values ({','.join('?'*len(cols))})", [f[c] for c in cols])
    db.commit(); db.close(); s.arrancar()
    ct = [{"fuente": k, "texto": f"Esta es la frase propia de la fuente {k}."} for k in range(1, N + 1)]
    r = s.herramienta("entregar_informe", {"id": n, **informe(consenso=[], acciones=[{"titulo": f"Acción {j}", "recomendacion": "b", "impacto_esperado": "c", "prioridad": "alta", "citas": ct[j*10:j*10+10]} for j in range(N//10)])}, espera=300)
    assert not r.get("isError"), str(r)[:500]
    sal = s.temporal / "salida"; sal.mkdir()
    for x, extra in (("sin", ""), ("con", "&transcripciones=si")):
        for fm in ("html", "markdown", "pdf"):
            if fm == "pdf" and x not in PDFS: continue
            t0 = time.monotonic(); r = s.ver(f"/investigaciones/{n}/exportar?formato={fm}{extra}", espera=400); dt = time.monotonic() - t0
            (sal / f"{N}-{PAL}-{x}.{fm}").write_bytes(r.cuerpo)
            print(f"{x} textos, {fm}: estado {r.estado}, {dt:.2f} s, {len(r.cuerpo)/1e6:.2f} MB", flush=True)
            if r.estado != 200: print(re.sub("<[^>]+>", "", r.texto[-1500:]))
    print("memoria", re.search(r"VmHWM:\s*(\d+)", open(f"/proc/{s.proceso.pid}/status").read())[1], "KiB")
    s.parar()
    for x in ("sin", "con"):
        with Navegador() as v:
            t0 = time.monotonic(); v.abrir(sal / f"{N}-{PAL}-{x}.html", 200); t1 = time.monotonic()
            ms = v.js("const t=performance.now(); const b=document.getElementById('buscar'); b.value='video 77'; b.dispatchEvent(new Event('input')); document.body.offsetHeight; return [performance.now()-t, document.getElementById('cuenta').textContent]")
            t2 = time.monotonic(); v.js("document.querySelector('#cita-5 a').click(); await new Promise(r=>setTimeout(r)); document.body.offsetHeight; return 1")
            print(f"{x}: abrir {t1-t0:.2f} s, filtrar {ms}, ir a cita {time.monotonic()-t2:.2f} s", flush=True)
finally:
    s.borrar()
