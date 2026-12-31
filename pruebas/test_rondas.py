"""Las rondas: abrir otra en una investigación ya recogida, sin perder nada de lo anterior."""

import json
import pathlib
import signal
import sqlite3
import unittest
import urllib.parse

from arnes import Servidor, con_subtitulos, esperar_a, video
from redes_falsas import poner_red, x_busqueda, x_clave, x_enlace, x_publicacion
from test_gemini import DIARIO, GRAFICA, TRES, UNO, DOS, ConGemini, notas
from test_informe import FRIO, SODIO, Informes, cita, informe, sin_resaltar
from test_lanzar import ESPERAR, ConAgentes, usar

HUECO = "¿Cuánto dura una celda de sodio?"
CICLOS = cita(4, "aguanta cinco mil ciclos sin perder capacidad")
PREGUNTAS = [
    {"pregunta": "¿Es más barato?", "estado": "contestada", "respuesta": "Sí, bastante.", "citas": [SODIO]},
    {"pregunta": "¿Aguanta el frío?", "estado": "a medias", "respuesta": "Hasta veinte bajo cero.", "falta": "Datos por debajo", "citas": [FRIO]},
    {"pregunta": HUECO, "estado": "abierta", "falta": "Ninguna fuente da ciclos"},
]
NUEVOS = [
    con_subtitulos(video("bbbbbbbbbb1", "Ciclos del sodio"), "es", [(0, 1000, "La celda aguanta cinco mil ciclos sin perder capacidad.")]),
    video("bbbbbbbbbb2", "Más ciclos"),
]
ANTIGUO = video("bbbbbbbbbb3", "Ciclos de hace un año", hace_dias=300)


def lista(videos):
    return [{"id": v["info"]["id"], "title": v["info"]["title"]} for v in videos]


def en_youtube(*busquedas, fuentes=2):
    return [{"canal": "youtube", "fuentes": fuentes, "busquedas": list(busquedas or ["ciclos sodio"])}]


class ConRondas(Informes):
    """La primera ronda da tres fuentes. «ciclos sodio» da una de ellas y dos nuevas, y «nada», nada."""

    def preparar(self):
        super().preparar()
        ConRondas.con_busquedas(self)

    def con_busquedas(self):
        guion = json.loads((self.servidor.programas.carpeta / "youtube.json").read_text())
        primeros = [json.loads(p.read_text()) for p in sorted(pathlib.Path(guion["videos"]).glob("*.json"))]
        busquedas = {
            "Baterías de sodio": lista(primeros),
            "ciclos sodio": lista([primeros[0], *NUEVOS]),
            "ciclos viejos": lista([ANTIGUO]),
            "nada": [],
        }
        self.servidor.programas.youtube([*primeros, *NUEVOS, ANTIGUO], busquedas=busquedas)

    def consultar(self, numero):
        return self.servidor.usar("consultar_investigacion", id=numero)

    def ampliar(self, numero, por_canal=None, **resto):
        return self.servidor.usar("ampliar_investigacion", id=numero, motivo=resto.pop("motivo", HUECO), por_canal=por_canal or en_youtube(), **resto)

    def no_amplia(self, numero, texto, por_canal=None, **resto):
        r = self.servidor.herramienta("ampliar_investigacion", {"id": numero, "motivo": HUECO, "por_canal": por_canal or en_youtube(), **resto})
        self.assertTrue(r.get("isError"), r)
        self.assertIn(texto, r["content"][0]["text"])

    def fuentes(self, numero, desde=1):
        return self.servidor.usar("listar_fuentes", id=numero, desde=desde)["fuentes"]

    def con_informe(self, **cambios):
        numero = self.recogida()
        self.servidor.usar("entregar_informe", id=numero, **informe(**cambios))
        return numero

    def pagina(self, numero, resto=""):
        return self.servidor.ver(f"/investigaciones/{numero}{resto}")

    def buscado(self):
        return [urllib.parse.parse_qs(urllib.parse.urlsplit(a[-1]).query)["search_query"][0] for a in self.servidor.programas.llamadas() if "/results?" in a[-1]]


class Abrir(ConRondas):
    def test_solo_recoge_lo_nuevo_y_lo_numera_a_continuacion(self):
        numero = self.con_informe()
        antes = self.fuentes(numero)
        i = self.ampliar(numero)
        self.assertIn(i["estado"], ["en cola", "recogiendo"])
        i = self.servidor.esperar_estado(numero, "redactando")
        despues = self.fuentes(numero)
        self.assertEqual(despues[:3], antes)
        self.assertEqual([(f["numero"], f["titulo"], f["ronda"]) for f in despues[3:]], [(4, "Ciclos del sodio", 2), (5, "Más ciclos", 2)])
        # Ni repite la búsqueda anterior ni vuelve a leer lo que ya tenía.
        self.assertEqual(self.buscado(), ["Baterías de sodio", "ciclos sodio"])
        self.assertEqual(self.servidor.programas.veces_leido("aaaaaaaaaa1"), 1)
        self.assertEqual((i["fuentes"], i["max_fuentes"], i["ronda"], i["informe_ronda"]), (5, 12, 2, 1))
        [canal] = i["canales"]
        self.assertEqual((canal["pedidas"], canal["recogidas"], canal["estado"]), (12, 5, "corto"))

    def test_cada_ronda_guarda_su_motivo_su_peticion_y_lo_que_trajo(self):
        numero = self.con_informe()
        self.ampliar(numero, antiguedad="365d", videos=0)
        una, dos = self.servidor.esperar_estado(numero, "redactando")["rondas"]
        self.assertEqual([una[c] for c in ("numero", "estado", "fuentes", "primera_fuente", "ultima_fuente", "pedidas")], [1, "terminada", 3, 1, 3, 10])
        self.assertEqual([dos[c] for c in ("numero", "estado", "fuentes", "primera_fuente", "ultima_fuente", "pedidas")], [2, "terminada", 2, 4, 5, 2])
        self.assertEqual((dos["motivo"], dos["antiguedad"], dos["videos"]), (HUECO, "365d", 0))
        self.assertEqual(dos["por_canal"][0]["busquedas"], ["ciclos sodio"])
        self.assertRegex(dos["creada_en"], r"^\d{4}-\d\d-\d\dT")
        pagina = self.pagina(numero).texto
        for texto in ["Ronda 2</strong> terminada", HUECO, "2 fuentes, de la 4 a la 5", "«ciclos sodio»", "· ronda 2 ·"]:
            self.assertIn(texto, pagina)

    def test_desde_una_fuente_tambien_en_una_sin_informe(self):
        numero = self.recogida()
        self.ampliar(numero, en_youtube(fuentes=1))
        i = self.servidor.esperar_estado(numero, "redactando")
        self.assertEqual((i["fuentes"], i["informe_ronda"]), (4, 0))

    def test_solo_con_enlaces_y_con_otra_antiguedad(self):
        numero = self.recogida()
        self.ampliar(numero, [{"canal": "youtube", "fuentes": 1, "busquedas": []}], enlaces=["https://www.youtube.com/watch?v=bbbbbbbbbb2"])
        self.servidor.esperar_estado(numero, "redactando")
        self.assertEqual([f["titulo"] for f in self.fuentes(numero, 4)], ["Más ciclos"])
        self.assertEqual(self.buscado(), ["Baterías de sodio"])
        self.ampliar(numero, en_youtube("ciclos viejos"), antiguedad="365d")
        i = self.servidor.esperar_estado(numero, "redactando")
        self.assertEqual([(f["titulo"], f["ronda"]) for f in self.fuentes(numero, 5)], [("Ciclos de hace un año", 3)])
        self.assertEqual(i["ronda"], 3)

    def test_admite_un_canal_que_no_se_habia_usado(self):
        numero = self.con_informe()
        self.assertIn("x", [c["canal"] for c in self.consultar(numero)["sin_usar"]])
        clave = x_clave(n=1)
        poner_red(self.servidor.programas, {**x_busqueda("site:x.com ciclos sodio", [x_enlace("sodio_lab", clave)]), **x_publicacion(clave, "cinco mil ciclos medidos")})
        self.ampliar(numero, [{"canal": "x", "fuentes": 3, "busquedas": ["ciclos sodio"]}])
        i = self.servidor.esperar_estado(numero, "redactando")
        self.assertEqual([(f["numero"], f["canal"], f["ronda"]) for f in self.fuentes(numero, 4)], [(4, "x", 2)])
        self.assertNotIn("x", [c["canal"] for c in i["sin_usar"]])
        # Los topes de X son de la investigación entera.
        self.no_amplia(numero, "ya se han gastado 1 y esta pide 5", [{"canal": "x", "fuentes": 1, "busquedas": list("abcde")}])
        self.no_amplia(numero, "ya se han leído 1 y esta pide 30", [{"canal": "x", "fuentes": 30, "busquedas": ["a"]}])

    def test_rechaza_lo_que_no_vale_sin_cambiar_nada(self):
        numero = self.con_informe()
        antes = self.consultar(numero)
        self.no_amplia(numero, "Falta el motivo", motivo="  ")
        self.no_amplia(numero, "Falta qué buscar", [{"canal": "youtube", "fuentes": 1, "busquedas": []}])
        self.no_amplia(numero, "Falta cuántas fuentes", [{"canal": "youtube", "busquedas": ["a"]}])
        self.no_amplia(numero, "No existe el canal", [{"canal": "nada", "fuentes": 1, "busquedas": ["a"]}])
        self.no_amplia(numero, "Reddit no se puede usar", [{"canal": "reddit", "fuentes": 1, "busquedas": ["a"]}])
        self.no_amplia(numero, "ya hay 3 y esta pide 998", en_youtube(fuentes=998))
        self.no_amplia(numero, "tienen que estar entre 1 y 1000", en_youtube(fuentes=0))
        self.no_amplia(numero, "antiguedad", antiguedad="ayer")
        self.no_amplia(numero, "No existe el campo «busquedas»", busquedas=["a"])
        self.no_amplia(99, "No existe la investigación 99")
        self.assertEqual(self.consultar(numero), antes)

    def test_no_se_abre_mientras_hay_algo_en_marcha(self):
        self.servidor.programas.retener("aaaaaaaaaa2")
        numero = self.servidor.investigar(max_fuentes=10)
        self.no_amplia(numero, "todavía está reuniendo sus fuentes")
        self.servidor.programas.soltar("aaaaaaaaaa2")
        self.servidor.esperar_estado(numero, "redactando")
        self.servidor.programas.retener("bbbbbbbbbb1")
        self.ampliar(numero)
        self.no_amplia(numero, "ya tiene una ronda en marcha")
        self.servidor.programas.soltar("bbbbbbbbbb1")
        self.servidor.esperar_estado(numero, "redactando")
        estudio = self.servidor.usar("estudiar_url", url="https://www.youtube.com/watch?v=aaaaaaaaaa1")["id"]
        self.servidor.esperar_estado(estudio, "completa")
        self.no_amplia(estudio, "es el estudio de una sola fuente")
        cancelada = self.servidor.usar("planificar_investigacion", tema="Otra", canales=["youtube"])["id"]
        self.no_amplia(cancelada, "está planificada")

    def test_un_canal_que_falla_reparte_su_parte_solo_dentro_de_la_ronda(self):
        numero = self.recogida()
        # La red falsa no sabe contestar a X: YouTube cubre lo suyo.
        poner_red(self.servidor.programas, {})
        self.ampliar(numero, [{"canal": "x", "fuentes": 1, "busquedas": ["ciclos"]}, *en_youtube(fuentes=1)])
        i = self.servidor.esperar_estado(numero, "redactando")
        self.assertEqual((i["fuentes"], i["rondas"][1]["estado"]), (5, "terminada"))


class SinEstropearLoAnterior(ConRondas):
    """Una ronda que no trae nada, falla o se cancela deja la investigación como estaba."""

    def igual(self, numero, antes, fuentes, leido):
        despues = self.consultar(numero)
        for campo in ("estado", "motivo", "fuentes", "max_fuentes", "canales", "sin_usar", "videos", "faltan", "informe_ronda"):
            self.assertEqual(despues[campo], antes[campo], campo)
        self.assertEqual(self.fuentes(numero), fuentes)
        self.assertEqual(self.servidor.usar("leer_informe", id=numero), leido)
        return despues["rondas"][-1]

    def preparada(self):
        numero = self.con_informe()
        return numero, self.consultar(numero), self.fuentes(numero), self.servidor.usar("leer_informe", id=numero)

    def test_si_no_trae_nada(self):
        numero, *antes = self.preparada()
        self.ampliar(numero, en_youtube("nada"))
        self.servidor.esperar_estado(numero, "completa")
        ronda = self.igual(numero, *antes)
        self.assertEqual((ronda["estado"], ronda["fuentes"]), ("sin resultados", 0))
        self.assertIn("No ha traído ninguna fuente nueva", ronda["resultado"])
        pagina = self.pagina(numero).texto
        self.assertIn("La ronda 2 no encontró nada nuevo.", pagina)
        self.assertIn("Lo anterior no ha cambiado.", pagina)
        self.assertNotIn("Cancelar", pagina)
        # Se puede abrir otra, que ya es la 3.
        self.ampliar(numero)
        self.servidor.esperar_estado(numero, "redactando")
        self.assertEqual([f["ronda"] for f in self.fuentes(numero, 4)], [3, 3])
        self.assertNotIn("no encontró nada nuevo.", self.pagina(numero).texto)

    def test_si_falla(self):
        numero, *antes = self.preparada()
        self.servidor.programas.poner("yt-dlp", "echo 'ERROR: se ha roto' >&2; exit 1\n")
        self.ampliar(numero)
        self.servidor.esperar_estado(numero, "completa")
        ronda = self.igual(numero, *antes)
        self.assertEqual(ronda["estado"], "fallida")
        self.assertIn("La ronda 2 falló.", self.pagina(numero).texto)

    def test_si_se_cancela_antes_de_traer_nada(self):
        numero, *antes = self.preparada()
        self.servidor.programas.retener("bbbbbbbbbb1")
        self.ampliar(numero)
        self.assertTrue(esperar_a(lambda: self.servidor.programas.veces_leido("bbbbbbbbbb1")))
        self.assertIn("Cancelar la ronda", self.pagina(numero).texto)
        self.assertEqual(self.servidor.usar("cancelar_investigacion", id=numero)["estado"], "completa")
        self.assertEqual(self.igual(numero, *antes)["estado"], "cancelada")
        # Lo que se quedó a medias no aparece luego, tampoco si se abre otra enseguida.
        self.ampliar(numero, en_youtube("nada"))
        self.servidor.programas.soltar("bbbbbbbbbb1")
        self.servidor.esperar_estado(numero, "completa")
        self.assertEqual(self.igual(numero, *antes)["estado"], "sin resultados")

    def test_si_se_cancela_a_medias_se_queda_con_lo_que_trajo(self):
        numero = self.con_informe()
        leido = self.servidor.usar("leer_informe", id=numero)
        self.servidor.programas.retener("bbbbbbbbbb2")
        self.ampliar(numero)
        self.assertTrue(esperar_a(lambda: len(self.fuentes(numero)) == 4))
        i = self.servidor.usar("cancelar_investigacion", id=numero)
        self.assertEqual((i["estado"], i["fuentes"], i["max_fuentes"], i["rondas"][1]["fuentes"]), ("completa", 4, 11, 1))
        self.assertIn("Se queda", self.pagina(numero).texto)
        self.assertEqual(self.servidor.usar("leer_informe", id=numero)["informe"], leido["informe"])
        # Con esa fuente nueva se puede poner al día el informe.
        self.servidor.usar("entregar_informe", id=numero, **informe(veredicto={"texto": "Dura.", "citas": [CICLOS]}))
        self.assertEqual(self.consultar(numero)["estado"], "completa")

    def test_sin_informe_vuelve_a_esperarlo(self):
        numero = self.recogida()
        self.ampliar(numero, en_youtube("nada"))
        self.assertTrue(esperar_a(lambda: self.consultar(numero)["rondas"][1]["estado"] == "sin resultados"))
        self.assertEqual(self.consultar(numero)["estado"], "redactando")
        self.assertEqual(self.servidor.usar("entregar_informe", id=numero, **informe())["estado"], "completa")

    def test_dejar_el_informe_como_esta_no_cancela_la_investigacion(self):
        numero = self.con_informe()
        self.ampliar(numero)
        self.servidor.esperar_estado(numero, "redactando")
        self.assertIn("Dejar el informe como está", self.pagina(numero).texto)
        i = self.servidor.usar("cancelar_investigacion", id=numero)
        self.assertEqual((i["estado"], i["fuentes"], i["informe_ronda"]), ("completa", 5, 1))

    def test_un_corte_a_media_ronda_la_continua_sin_repetir_nada(self):
        numero = self.con_informe()
        leido = self.servidor.usar("leer_informe", id=numero)
        self.servidor.programas.retener("bbbbbbbbbb2")
        self.ampliar(numero)
        self.assertTrue(esperar_a(lambda: self.servidor.programas.veces_leido("bbbbbbbbbb2")))
        self.servidor.parar(signal.SIGKILL)
        self.servidor.programas.soltar("bbbbbbbbbb2")
        self.servidor.arrancar()
        i = self.servidor.esperar_estado(numero, "redactando")
        self.assertEqual([(f["numero"], f["ronda"]) for f in self.fuentes(numero)], [(1, 1), (2, 1), (3, 1), (4, 2), (5, 2)])
        self.assertEqual([self.servidor.programas.veces_leido(c) for c in ("aaaaaaaaaa1", "bbbbbbbbbb1", "bbbbbbbbbb2")], [1, 1, 2])
        self.assertEqual(self.buscado().count("ciclos sodio"), 1)
        self.assertEqual(i["rondas"][1]["estado"], "terminada")
        self.assertEqual(self.servidor.usar("leer_informe", id=numero)["informe"], leido["informe"])

    def test_un_corte_no_deja_cancelarla_sin_volver_a_lo_anterior(self):
        numero, *antes = self.preparada()
        self.servidor.programas.retener("bbbbbbbbbb1")
        self.ampliar(numero)
        self.assertTrue(esperar_a(lambda: self.servidor.programas.veces_leido("bbbbbbbbbb1")))
        self.servidor.parar(signal.SIGKILL)
        self.servidor.arrancar()
        self.servidor.usar("cancelar_investigacion", id=numero)
        self.assertEqual(self.igual(numero, *antes)["estado"], "cancelada")
        self.servidor.programas.soltar("bbbbbbbbbb1")
        self.servidor.parar()
        self.servidor.arrancar()
        self.igual(numero, *antes)


class ConVideos(ConGemini):
    videos = [video(UNO, "Baterías de sodio"), video(DOS, "Sodio en casa")]

    def preparar(self):
        super().preparar()
        busquedas = {"Baterías de sodio": lista(self.videos), "sodio nuevo": lista([video(TRES)])}
        self.servidor.programas.youtube([*self.videos, video(TRES, "Sodio nuevo")], busquedas=busquedas)
        self.gemini({UNO: [notas(GRAFICA)], DOS: [notas(GRAFICA)], TRES: [notas(GRAFICA)]})

    def ampliar(self, numero, **resto):
        self.servidor.usar("ampliar_investigacion", id=numero, motivo=HUECO, por_canal=en_youtube("sodio nuevo", fuentes=1), **resto)

    def test_solo_ve_los_videos_de_la_ronda(self):
        numero = self.recoger()["id"]
        self.ampliar(numero)
        i = self.servidor.esperar_estado(numero, "redactando")
        self.assertEqual(sorted(self.vistos()[:2]), sorted([UNO, DOS]))
        self.assertEqual(self.vistos()[2:], [TRES])
        self.assertEqual([(v["fuente"], v["ronda"], v["estado"]) for v in i["videos"]["elegidos"]][2:], [(3, 2, "visto")])

    def test_quien_no_quiso_videos_sigue_sin_ellos_salvo_que_los_pida(self):
        numero = self.recoger(videos=0)["id"]
        self.ampliar(numero)
        self.servidor.esperar_estado(numero, "redactando")
        self.assertEqual(self.vistos(), [])

    def test_sin_cuota_la_ronda_termina_con_sus_fuentes_y_sin_perder_nada(self):
        numero = self.recoger()["id"]
        self.gemini({TRES: [DIARIO]})
        self.ampliar(numero)
        i = self.servidor.esperar_estado(numero, "incompleta")
        self.assertIn("se vieron 0 de 1 vídeos", i["motivo"])
        self.assertEqual([v["estado"] for v in i["videos"]["elegidos"]], ["visto", "visto", "sin ver"])
        self.assertEqual((i["fuentes"], i["rondas"][1]["estado"]), (3, "terminada"))
        # Al volver a verlos entra solo el que faltó.
        self.gemini({TRES: [notas(GRAFICA)]})
        self.servidor.usar("volver_a_ver_videos", id=numero)
        i = self.servidor.esperar_estado(numero, "redactando")
        self.assertEqual([v["estado"] for v in i["videos"]["elegidos"]], ["visto"] * 3)

    def test_cancelar_mientras_espera_la_cuota_vuelve_a_lo_anterior(self):
        numero = self.recoger(cuota_agotada="esperar")["id"]
        antes = self.servidor.usar("consultar_investigacion", id=numero)
        self.gemini({TRES: [DIARIO]})
        self.ampliar(numero)
        self.assertTrue(esperar_a(lambda: self.servidor.usar("consultar_investigacion", id=numero)["videos"]["espera_hasta"]))
        i = self.servidor.usar("cancelar_investigacion", id=numero)
        self.assertEqual((i["estado"], i["fuentes"]), ("redactando", 3))
        self.assertEqual((i["videos"]["espera_hasta"], i["videos"]["aviso"]), (None, antes["videos"]["aviso"]))
        self.assertEqual([v["estado"] for v in i["videos"]["elegidos"]], ["visto", "visto", "sin ver"])


class InformeYRondas(ConRondas):
    def test_el_informe_se_lee_y_se_exporta_con_una_ronda_en_marcha(self):
        numero = self.con_informe()
        self.assertEqual(self.servidor.usar("leer_informe", id=numero)["nota"], "")
        self.servidor.programas.retener("bbbbbbbbbb1")
        self.ampliar(numero)
        self.assertTrue(esperar_a(lambda: self.servidor.programas.veces_leido("bbbbbbbbbb1")))
        aviso = "Hay una ronda nueva en marcha, la 2."
        self.assertIn(aviso, self.servidor.usar("leer_informe", id=numero)["nota"])
        self.assertIn(aviso, self.servidor.usar("exportar_informe", id=numero)["nota"])
        for ruta in ["", "/exportar?formato=html", "/exportar?formato=markdown"]:
            r = self.pagina(numero, ruta)
            self.assertEqual(r.estado, 200)
            self.assertIn("El sodio compensa si importa el precio.", r.texto)
            self.assertIn(aviso, r.texto)
        r = self.servidor.herramienta("entregar_informe", {"id": numero, "rehacer": True, **informe()})
        self.assertIn("tiene en marcha la ronda 2", r["content"][0]["text"])
        self.servidor.programas.soltar("bbbbbbbbbb1")
        self.servidor.esperar_estado(numero, "redactando")
        self.assertIn("Hay fuentes de una ronda posterior", self.servidor.usar("leer_informe", id=numero)["nota"])

    def test_tras_una_ronda_admite_otro_y_conserva_el_anterior(self):
        numero = self.con_informe()
        r = self.servidor.herramienta("entregar_informe", {"id": numero, **informe()})
        self.assertIn("ampliar_investigacion", r["content"][0]["text"])
        self.ampliar(numero)
        self.servidor.esperar_estado(numero, "redactando")
        nuevo = informe(veredicto={"texto": "Dura cinco mil ciclos.", "citas": [CICLOS]})
        self.assertEqual(self.servidor.usar("entregar_informe", id=numero, **nuevo)["estado"], "completa")
        leido = self.servidor.usar("leer_informe", id=numero)
        self.assertEqual((leido["ronda"], leido["nota"], leido["informe"]["veredicto"]["texto"]), (2, "", "Dura cinco mil ciclos."))
        # Sin nada nuevo, otra vez hace falta decirlo.
        self.assertTrue(self.servidor.herramienta("entregar_informe", {"id": numero, **nuevo})["isError"])

        pagina = self.pagina(numero).texto
        self.assertIn(f'href="/investigaciones/{numero}/informes/1"', pagina)
        self.assertRegex(pagina.split("Versiones del informe")[1], r"Versión 2</strong> la de ahora .*hasta la ronda 2")
        vieja = self.pagina(numero, "/informes/1")
        self.assertEqual(vieja.estado, 200)
        self.assertIn("El sodio compensa si importa el precio.", vieja.texto)
        self.assertNotIn("Dura cinco mil ciclos.", vieja.texto)
        self.assertNotIn("Abrir otra ronda", vieja.texto)
        # Sus citas llevan a lo que citaba ella, no a lo que ahora tiene ese número.
        self.assertIn("/fuentes/1?cita=1&amp;version=1#cita", vieja.texto)
        fuente = self.pagina(numero, "/fuentes/1?cita=1&version=1").texto
        self.assertIn('<mark id="cita">', fuente)
        self.assertIn(f"/investigaciones/{numero}/informes/1#cita-1", fuente)
        self.assertNotIn('<mark id="cita">', self.pagina(numero, "/fuentes/1?cita=1").texto)
        self.assertEqual(self.pagina(numero, "/informes/2").estado, 404)

        # Rehacerlo guarda otra versión más, y todo sigue tras reiniciar.
        self.servidor.usar("entregar_informe", id=numero, rehacer=True, **informe())
        self.servidor.parar()
        self.servidor.arrancar()
        self.assertIn("Dura cinco mil ciclos.", self.pagina(numero, "/informes/2").texto)
        self.assertEqual(self.pagina(numero, "/informes/1").texto, vieja.texto)

    def test_lo_que_llega_despues_del_informe_no_se_oculta_como_ruido(self):
        numero = self.con_informe()
        self.ampliar(numero)
        self.servidor.esperar_estado(numero, "redactando")
        vistas = [f["fuente"]["numero"] for f in self.servidor.usar("explorar_fuentes", id=numero)["fuentes"]]
        self.assertEqual(vistas, [1, 2, 4, 5])


class PreguntasDelInforme(ConRondas):
    def test_se_guardan_se_ensenan_y_se_exportan(self):
        numero = self.recogida()
        r = self.servidor.usar("entregar_informe", id=numero, **informe(preguntas=PREGUNTAS))
        self.assertEqual((r["citas"], r["preguntas_sin_cerrar"]), (11, 2))
        guardadas = self.servidor.usar("leer_informe", id=numero)["informe"]["preguntas"]
        self.assertEqual([p["estado"] for p in guardadas], ["contestada", "a medias", "abierta"])
        self.assertEqual(guardadas[0]["citas"][0]["inicio_ms"], 61500)
        pagina = self.pagina(numero).texto
        self.assertIn("Completa</strong></span> <a href='#preguntas'>Quedan 2 preguntas sin cerrar</a>", pagina)
        self.assertLess(pagina.index('<section id="veredicto">'), pagina.index('<section id="preguntas">'))
        self.assertLess(pagina.index('<section id="preguntas">'), pagina.index('<section id="acciones">'))
        self.assertIn("Quedan 2 preguntas sin cerrar de 3.", pagina)
        for formato in ["html", "markdown"]:
            texto = sin_resaltar(self.pagina(numero, f"/exportar?formato={formato}").texto)
            for trozo in ["Quedan 2 preguntas sin cerrar de 3", HUECO, "Ninguna fuente da ciclos", "a medias"]:
                self.assertIn(trozo, texto)
        [hallado] = self.servidor.usar("buscar", texto="ninguna fuente da ciclos", tipo="informe")["resultados"][:1]
        self.assertIn("Pregunta", json.dumps(hallado, ensure_ascii=False))

    def test_dice_que_le_falta_a_cada_una(self):
        numero = self.recogida()
        casos = [
            ({"pregunta": "¿?", "estado": "contestada", "respuesta": "Sí"}, "Falta al menos una cita"),
            ({"pregunta": "¿?", "estado": "a medias", "respuesta": "Sí", "falta": "algo"}, "Falta al menos una cita"),
            ({"pregunta": "¿?", "estado": "a medias", "respuesta": "Sí", "citas": [SODIO]}, "Falta «falta»"),
            ({"pregunta": "¿?", "estado": "contestada", "citas": [SODIO]}, "Falta «respuesta»"),
            ({"pregunta": "¿?", "estado": "abierta"}, "Falta «falta»"),
            ({"pregunta": "", "estado": "abierta", "falta": "algo"}, "Falta «pregunta»"),
            ({"pregunta": "¿?", "estado": "quizá", "respuesta": "Sí", "falta": "algo", "citas": [SODIO]}, "contestada, a medias o abierta"),
            ({"pregunta": "¿?", "estado": "abierta", "falta": "algo", "citas": [cita(1, "esto no lo dice nadie nunca")]}, "aparece"),
        ]
        for pregunta, motivo in casos:
            with self.subTest(pregunta):
                [error] = self.rechazado(numero, informe(preguntas=[pregunta]))
                self.assertEqual((error["seccion"], error["elemento"]), ("preguntas", 1))
                self.assertIn(motivo, error["motivo"])

    def test_sin_ellas_todo_sigue_igual(self):
        numero = self.con_informe()
        for ruta in ["", "/exportar?formato=markdown"]:
            pagina = self.pagina(numero, ruta).texto
            self.assertNotIn("Preguntas", pagina)
            self.assertNotIn("sin cerrar", pagina)


class DesdeElPanel(ConAgentes, ConRondas):
    def test_cada_pregunta_abierta_lleva_al_formulario_ya_relleno(self):
        numero = self.con_informe(preguntas=PREGUNTAS)
        ruta = f"/investigaciones/{numero}/rondas/nueva?"
        enlaces = [t.split("'")[0].split('"')[0] for t in self.pagina(numero).texto.replace("&amp;", "&").split(ruta)[1:]]
        self.assertEqual([urllib.parse.parse_qs(e)["motivo"][0] for e in enlaces], ["¿Aguanta el frío? Falta: Datos por debajo", f"{HUECO} Falta: Ninguna fuente da ciclos"])
        antes = self.consultar(numero)
        pagina = self.pagina(numero, f"/rondas/nueva?{enlaces[1]}").texto
        for texto in [f'required>{HUECO} Falta: Ninguna fuente da ciclos</textarea>', f"required>{HUECO}</textarea>", 'name="usar-youtube" value="si" checked>', 'name="usar-x" value="si">', "a partir de la 4"]:
            self.assertIn(texto, pagina)
        # Abrir el formulario no inicia nada.
        self.assertEqual(self.consultar(numero), antes)

    def test_abre_la_ronda_y_reparte_las_fuentes(self):
        numero = self.con_informe()
        ruta = f"/investigaciones/{numero}/rondas"
        campos = {"motivo": HUECO, "busquedas": "ciclos sodio\nnada", "fuentes": "3", "usar-youtube": "si", "usar-papers": "si"}
        r = self.enviar(ruta, **campos)
        self.assertEqual((r.estado, r.cabeceras["Location"]), (303, f"/investigaciones/{numero}"))
        ronda = self.consultar(numero)["rondas"][1]
        self.assertEqual([(c["canal"], c["fuentes"], c["busquedas"]) for c in ronda["por_canal"]], [("papers", 2, ["ciclos sodio", "nada"]), ("youtube", 1, ["ciclos sodio", "nada"])])
        self.servidor.esperar_estado(numero, "redactando")

    def test_si_algo_no_vale_vuelve_lo_escrito(self):
        numero = self.con_informe()
        ruta = f"/investigaciones/{numero}/rondas"
        for campos, motivo in [
            ({"motivo": "Duda <b>", "busquedas": "a", "fuentes": "2"}, "Elige al menos un canal"),
            ({"motivo": "Duda <b>", "busquedas": "a", "fuentes": "muchas", "usar-youtube": "si"}, "tiene que ser un número"),
            ({"motivo": "Duda <b>", "busquedas": "a", "fuentes": "1", "usar-youtube": "si", "usar-papers": "si"}, "al menos una fuente por canal"),
            ({"motivo": "Duda <b>", "busquedas": "", "fuentes": "1", "usar-youtube": "si"}, "Falta qué buscar"),
        ]:
            with self.subTest(motivo):
                r = self.enviar(ruta, **campos)
                self.assertEqual(r.estado, 422)
                self.assertIn(motivo, r.texto)
                self.assertIn("Duda &lt;b&gt;</textarea>", r.texto)
        self.assertEqual(self.consultar(numero)["ronda"], 1)
        self.assertEqual(self.servidor.ver("/investigaciones/99/rondas/nueva").estado, 404)
        self.servidor.programas.retener("bbbbbbbbbb1")
        self.ampliar(numero)
        self.assertEqual(self.pagina(numero, "/rondas/nueva").estado, 422)
        self.assertNotIn("Abrir otra ronda", self.pagina(numero).texto)
        self.servidor.programas.soltar("bbbbbbbbbb1")

    def test_un_agente_pone_al_dia_el_informe_cuando_acaba_la_ronda_y_no_abre_otras(self):
        numero = self.con_informe()
        ruta = f"/investigaciones/{numero}"
        nuevo = informe(veredicto={"texto": "Dura cinco mil ciclos.", "citas": [CICLOS]})
        self.agente([{"hacer": "listar"}, usar("ampliar_investigacion", id=numero, motivo="x", por_canal=en_youtube("nada")), usar("entregar_informe", id=numero, **nuevo)])
        self.servidor.programas.retener("bbbbbbbbbb1")
        self.ampliar(numero)
        self.assertIn("Redactar el informe al terminar", self.pagina(numero).texto)
        self.encargar(f"{ruta}/agente")
        self.servidor.programas.soltar("bbbbbbbbbb1")
        i = self.servidor.esperar_estado(numero, "completa", segundos=30)
        self.assertEqual((i["ronda"], i["informe_ronda"]), (2, 2))
        self.assertIn("Dura cinco mil ciclos.", self.pagina(numero).texto)
        self.assertNotIn("ampliar_investigacion", self.apuntes("herramientas")[0]["herramientas"])

    def test_si_la_ronda_no_trae_nada_no_se_gasta_el_agente(self):
        numero = self.con_informe()
        self.agente([ESPERAR])
        self.servidor.programas.retener("bbbbbbbbbb1")
        self.ampliar(numero, en_youtube(fuentes=1))
        self.encargar(f"/investigaciones/{numero}/agente")
        self.servidor.usar("cancelar_investigacion", id=numero)
        self.servidor.programas.soltar("bbbbbbbbbb1")
        self.assertIn("Se detuvo a Claude Code", self.pagina(numero).texto)
        self.assertEqual(self.apuntes("pid"), [])
        # Con un agente en ello no se abre otra: escribiría con las fuentes a medias.
        self.encargar(f"/investigaciones/{numero}/agente")
        self.no_amplia(numero, "un agente está con el informe")


class DatosDeAntes(unittest.TestCase):
    """Lo que guardaron las versiones anteriores a las rondas."""

    def test_no_se_pierde_nada_y_se_puede_ampliar(self):
        for version in [6, 8, 9, 10]:
            with self.subTest(version):
                servidor = Servidor()
                self.addCleanup(servidor.borrar)
                servidor.usar_datos_de(version)
                tablas = ["investigaciones", "canales", "candidatas", "fuentes", "informes", "videos"]
                base = sqlite3.connect(servidor.datos / "teselarify.db")
                antes = {t: base.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in tablas}
                candidatas = base.execute("SELECT id, clave, estado FROM candidatas WHERE investigacion = 1 ORDER BY id").fetchall()
                [informe_antes] = base.execute("SELECT creado_en, contenido FROM informes WHERE investigacion = 1").fetchall()
                base.close()
                servidor.programas.youtube(NUEVOS, busquedas={"ciclos sodio": lista(NUEVOS)})
                servidor.arrancar()
                with servidor.guardado() as base:
                    self.assertEqual({t: base.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in tablas}, antes)
                    self.assertEqual(base.execute("SELECT id, clave, estado FROM candidatas WHERE investigacion = 1 ORDER BY id").fetchall(), candidatas)
                    self.assertEqual(base.execute("SELECT creado_en, contenido, ronda FROM informes WHERE investigacion = 1").fetchall(), [(*informe_antes, 1)])
                i = servidor.usar("consultar_investigacion", id=1)
                self.assertEqual((i["estado"], i["ronda"], i["informe_ronda"], i["rondas"][0]["fuentes"]), ("completa", 1, 1, i["fuentes"]))
                leido = servidor.usar("leer_informe", id=1)
                self.assertEqual(leido["informe"]["preguntas"], [])
                fuentes = servidor.usar("listar_fuentes", id=1)["fuentes"]
                servidor.usar("ampliar_investigacion", id=1, motivo=HUECO, por_canal=en_youtube(), videos=0)
                servidor.esperar_estado(1, "redactando", segundos=30)
                ahora = servidor.usar("listar_fuentes", id=1)["fuentes"]
                self.assertEqual(ahora[: len(fuentes)], fuentes)
                self.assertEqual([f["ronda"] for f in ahora[len(fuentes):]], [2, 2])
                self.assertEqual(servidor.usar("leer_informe", id=1)["informe"], leido["informe"])


if __name__ == "__main__":
    unittest.main()
