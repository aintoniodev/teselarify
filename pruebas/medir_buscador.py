"""Mide el buscador y el explorador con 1.000 fuentes de 9.000 palabras, una hora de vídeo cada una.

Uso: ./compilar && python3 pruebas/medir_buscador.py   (con N=100, diez veces menos fuentes)
"""
import sys, os, json, random, sqlite3, time, pathlib
from arnes import *
N=int(os.environ.get("N","1000")); P=int(os.environ.get("P","9000"))
random.seed(3)
voc=[''.join(random.choice(['ba','te','rí','so','dio','li','tio','ca','me','no','pa','que','ro','lu','ña','es','an'] ) for _ in range(random.randint(1,4))) for _ in range(40000)]
pesos=[1/(i+1) for i in range(len(voc))]
s=Servidor(); s.programas.youtube([video("aaaaaaaaaa1")]); s.arrancar(); n=s.investigar(max_fuentes=10); s.esperar_estado(n,"redactando"); s.parar()
b=sqlite3.connect(s.datos/"teselarify.db")
b.execute("DELETE FROM fuentes"); b.execute("DELETE FROM indexados")
for f in range(1,N+1):
    pal=random.choices(voc,pesos,k=P); pal[P//2:P//2+4]=["aguja","número",str(f),"única"]
    tr=[{"inicio_ms":i*400,"fin_ms":i*400+3000,"texto":' '.join(pal[i:i+8])} for i in range(0,P,8)]
    b.execute("INSERT INTO fuentes (investigacion,numero,canal,titulo,autor,enlace,publicada_en,metricas,duracion_s,tipo_texto,idioma_texto,sin_texto,tramos) VALUES (1,?,'youtube',?,?,'https://www.youtube.com/watch?v=a','2026-12-01','{\"vistas\":1000}',3600,'subtítulos','es','',?)",(f,f"Vídeo {f} "+' '.join(pal[:6]),f"Autor {f%40}",json.dumps(tr,ensure_ascii=False)))
c=[0]
def cita(k):
    r=[]
    for _ in range(k):
        c[0]+=1; r.append({"numero":c[0],"fuente":random.randint(1,N),"texto":"aguja número","inicio_ms":0,"tramo_inicio":P//16,"desde":0,"tramo_fin":P//16,"hasta":5})
    return r
inf={"veredicto":{"texto":"v","citas":cita(5)},"acciones":[{"titulo":f"Acción {i}","recomendacion":"r "*40,"impacto_esperado":"i","prioridad":"alta","citas":cita(4)} for i in range(20)],"playbook":[],"consenso":[],"contrarias":[],"sintesis":[{"titulo":f"S{i}","resumen":"r "*60,"citas":cita(4),"puntos":[{"texto":"p "*20,"citas":cita(3)} for _ in range(5)]} for i in range(20)],"siguientes":[]}
b.execute("INSERT INTO informes VALUES (1,'2026-12-28T00:00:00Z',?)",(json.dumps(inf),)); b.execute("UPDATE investigaciones SET estado='completa'")
b.execute("INSERT INTO por_indexar SELECT 'fuente', investigacion, numero FROM fuentes"); b.execute("INSERT INTO por_indexar VALUES ('informe', 1, 0)"); b.commit(); b.close()
def mb(): return round((s.datos/"teselarify.db").stat().st_size/1e6)
print("base sin índice",mb(),"MB; carga",os.getloadavg())
t=time.time(); s.arrancar(); print("arranque",round(time.time()-t,2),"s")
def med(nombre,f,k=3):
    v=[]
    for _ in range(k):
        t=time.perf_counter(); r=f(); v.append((time.perf_counter()-t)*1000)
    print(f"{nombre}: {min(v):.0f} ms (mejor de {k}; peor {max(v):.0f})",r)
med("página con índice a medias",lambda:len(s.ver("/investigaciones/1").cuerpo))
while True:
    r=s.usar("buscar",texto="aguja",tipo="informe")["sin_indexar"]
    if r==0 or time.time()-t>150: break
    time.sleep(.5)
print("indexar todo",round(time.time()-t,1),"s; quedan",r,"; base",mb(),"MB")
rss=lambda:[l for l in open(f"/proc/{s.proceso.pid}/status") if l.startswith("VmRSS")][0].split()[1]
q=lambda x,**k:(lambda r:(r["total"],r["hay_mas"],r["resultados"][0]["fragmento"][:30] if r["resultados"] else ""))(s.usar("buscar",texto=x,**k))
med("palabra rara",lambda:q("aguja número 777 única"))
med("palabra en todas",lambda:q("aguja número"))
med("la más común",lambda:q(voc[0]))
med("cinco comunes",lambda:q(' '.join(voc[:5])))
med("cinco comunes en una inv.",lambda:q(' '.join(voc[:5]),investigacion=1))
med("solo informes, común",lambda:q("r",tipo="informe"))
med("/buscar común",lambda:len(s.ver("/buscar?q="+__import__("urllib.parse").parse.quote(voc[0])).cuerpo))
med("página de la investigación",lambda:len(s.ver("/investigaciones/1").cuerpo))
med("explorador",lambda:len(s.ver("/investigaciones/1/fuentes").cuerpo))
med("explorador filtrado, última página",lambda:len(s.ver("/investigaciones/1/fuentes?texto=video&pagina=20").cuerpo))
med("página de una fuente",lambda:len(s.ver("/investigaciones/1/fuentes/500?trozo=1.0-1.3").cuerpo))
print("memoria",int(rss())//1024,"MB; carga",os.getloadavg()); print(s.errores()[-500:])
s.borrar()
