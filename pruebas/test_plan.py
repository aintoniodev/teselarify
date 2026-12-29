"""Planificar una investigación: guardar, corregir, iniciar, repartir y buscar varias cosas."""

import unittest
import urllib.parse

from arnes import PruebaConServidor, video
from test_papers import de_openalex, poner_papers


def claves(letra, cuantas):
    return [f"{letra * 8}{n:03}" for n in range(cuantas)]


def entradas(lista):
    return [{"id": c, "title": f"Vídeo {c}"} for c in lista]


class ConPlan(PruebaConServidor):
    def rechazado(self, herramienta="planificar_investigacion", **argumentos):
        r = self.servidor.herramienta(herramienta, argumentos if "id" in argumentos else {"tema": "Sodio", **argumentos})
        self.assertTrue(r.get("isError"), r)
        return r["content"][0]["text"]

    def planificar(self, **argumentos):
        return self.servidor.usar("planificar_investigacion", **{"tema": "Baterías de sodio", **argumentos})

    def busquedas_hechas(self):
        """Lo que se ha buscado en YouTube, en orden."""
        direcciones = [urllib.parse.urlsplit(a[-1]) for a in self.servidor.programas.llamadas() if a != ["--version"]]
        return [urllib.parse.parse_qs(d.query)["search_query"][0] for d in direcciones if d.path == "/results"]

    def enlaces(self, numero):
        fuentes = self.servidor.usar("listar_fuentes", id=numero)["fuentes"]
        return [f["enlace"].removeprefix("https://www.youtube.com/watch?v=") for f in fuentes]


class Plan(ConPlan):
    def test_un_plan_se_guarda_sin_iniciar_y_se_inicia_despues(self):
        self.servidor.programas.youtube([video(c) for c in claves("a", 20)])
        plan = self.planificar(
            objetivo="Elegir batería",
            por_canal=[
                {"canal": "youtube", "motivo": "Hay  análisis", "fuentes": 10, "busquedas": ["sodium battery", " sodio \n frío "]}
            ],
        )
        self.assertEqual((plan["estado"], plan["tema"]), ("planificada", "Baterías de sodio"))
        self.assertEqual(plan["peticion"]["max_fuentes"], 10)
        self.assertEqual(plan["peticion"]["canales"], ["youtube"])
        self.assertEqual(plan["peticion"]["por_canal"][0]["busquedas"], ["sodium battery", "sodio frío"])
        self.assertEqual(plan["estimacion"]["canales"][0]["fuentes"], 10)

        # No empieza sola, ni al guardarla ni tras un reinicio.
        self.servidor.parar()
        self.servidor.arrancar()
        # La cola ya ha avanzado: si fuera a empezar sola, iría delante.
        self.servidor.esperar_estado(self.servidor.investigar("Otra", canales=["x"], max_fuentes=10), "fallida")
        self.assertEqual(self.servidor.usar("consultar_investigacion", id=plan["id"])["estado"], "planificada")
        self.assertEqual(self.servidor.programas.llamadas(), [])

        iniciada = self.servidor.usar("iniciar_investigacion", id=plan["id"])
        self.assertEqual(iniciada["id"], plan["id"])
        i = self.servidor.esperar_estado(plan["id"], "redactando")
        self.assertEqual((i["fuentes"], i["objetivo"]), (10, "Elegir batería"))
        self.assertEqual(self.busquedas_hechas(), ["sodium battery", "sodio frío"])

    def test_se_corrige_solo_lo_que_se_indica(self):
        plan = self.planificar(objetivo="Uno", antiguedad="7d", excluidos=["cripto"], canales=["youtube", "papers"])
        otro = self.servidor.usar("planificar_investigacion", id=plan["id"], objetivo="Dos", profundidad="rapida", videos=2)
        self.assertEqual(otro["id"], plan["id"])
        p = otro["peticion"]
        self.assertEqual((p["objetivo"], p["antiguedad"], p["excluidos"]), ("Dos", "7d", ["cripto"]))
        self.assertEqual((p["max_fuentes"], p["videos"], p["canales"]), (60, 2, ["youtube", "papers"]))
        self.assertEqual(self.servidor.usar("estimar_investigacion", id=plan["id"])["peticion"], p)

        # También al iniciarla.
        self.servidor.programas.youtube([])
        self.servidor.usar("iniciar_investigacion", id=plan["id"], canales=["youtube"], max_fuentes=25)
        i = self.servidor.esperar_estado(plan["id"], "fallida")
        self.assertEqual((i["max_fuentes"], [c["canal"] for c in i["canales"]]), (25, ["youtube"]))

    def test_un_plan_iniciado_o_cancelado_ya_no_se_cambia(self):
        self.servidor.programas.youtube([])
        iniciado = self.planificar(canales=["youtube"])["id"]
        self.servidor.usar("iniciar_investigacion", id=iniciado)
        self.servidor.esperar_estado(iniciado, "fallida")
        descartado = self.planificar()["id"]
        self.servidor.usar("cancelar_investigacion", id=descartado)
        for numero, estado in ((iniciado, "fallida"), (descartado, "cancelada")):
            for herramienta in ("planificar_investigacion", "iniciar_investigacion"):
                with self.subTest(estado=estado, herramienta=herramienta):
                    self.assertIn(estado, self.rechazado(herramienta, id=numero, objetivo="Otro"))
        self.assertIn("No existe", self.rechazado(id=99))

    def test_la_profundidad_pone_las_fuentes_y_el_maximo_manda(self):
        for argumentos, fuentes in [
            ({}, 180),
            ({"profundidad": "rapida"}, 60),
            ({"profundidad": "profunda"}, 300),
            ({"profundidad": "profunda", "max_fuentes": 10}, 10),
            ({"max_fuentes": 1000}, 1000),
            ({"por_canal": [{"canal": "youtube", "fuentes": 30}, {"canal": "papers", "fuentes": 15}]}, 45),
        ]:
            with self.subTest(argumentos=argumentos):
                self.assertEqual(self.planificar(**argumentos)["peticion"]["max_fuentes"], fuentes)

    def test_explica_lo_que_esta_mal_en_el_plan(self):
        youtube = {"canal": "youtube"}
        for argumentos, motivo in [
            ({"max_fuentes": 9}, "entre 10 y 1000"),
            ({"max_fuentes": 1001}, "entre 10 y 1000"),
            ({"profundidad": "abismal"}, "profundidad"),
            ({"orden": "azar"}, "orden"),
            ({"idioma_fuentes": "inglés"}, "idioma_fuentes"),
            ({"interaccion_minima": -1}, "interaccion_minima"),
            ({"videos": 26}, "videos"),
            ({"cuota_agotada": "pagar"}, "cuota_agotada"),
            ({"excluidos": ["¡!"]}, "término excluido"),
            ({"excluidos": [f"t{n}" for n in range(51)]}, "50"),
            ({"por_canal": [{"canal": "inventado"}]}, "No existe el canal"),
            ({"por_canal": [youtube, youtube]}, "repetido"),
            ({"por_canal": [youtube], "canales": ["papers"]}, "no está entre los canales"),
            ({"por_canal": [{**youtube, "fuentes": 0}]}, "entre 1 y 1000"),
            ({"por_canal": [{**youtube, "busquedas": [f"b{n}" for n in range(21)]}]}, "20"),
            ({"por_canal": [{**youtube, "busquedas": ["x" * 201]}]}, "demasiado larga"),
            ({"por_canal": [{"canal": "tiktok", "busquedas": ["sodio"]}]}, "TikTok no se puede buscar"),
            ({"por_canal": [{**youtube, "fuentes": 20}], "max_fuentes": 30}, "suma 20"),
            ({"por_canal": [{**youtube, "fuentes": 40}, {"canal": "papers"}], "max_fuentes": 30}, "suma 40"),
            ({"por_canal": [{**youtube, "fuentes": 30}, {"canal": "papers"}], "max_fuentes": 30}, "no deja fuentes"),
            # Un filtro mal escrito no puede quedarse sin aplicar.
            ({"exclusiones": ["x"]}, "No existe el campo «exclusiones»"),
            ({"por_canal": [{**youtube, "busqueda": "x"}]}, "No existe el campo «busqueda»"),
        ]:
            with self.subTest(argumentos=str(argumentos)[:80]):
                self.assertIn(motivo, self.rechazado(**argumentos))
        self.assertEqual(self.servidor.ver("/api/investigaciones").json, {"investigaciones": []})


    def test_no_admite_mas_enlaces_que_fuentes_en_un_canal(self):
        enlaces = [f"https://www.youtube.com/watch?v=aaaaaaaaaa{n}" for n in "0123456789"] + ["https://youtu.be/bbbbbbbbbb1"]
        # El repetido no cuenta. TikTok tampoco: no se puede usar y no se lleva parte.
        self.servidor.usar("planificar_investigacion", tema="Sodio", canales=["youtube", "tiktok"], max_fuentes=10, enlaces=[*enlaces[:10], enlaces[0] + "&t=3"])
        r = self.servidor.herramienta("planificar_investigacion", {"tema": "Sodio", "canales": ["youtube"], "max_fuentes": 10, "enlaces": enlaces})
        self.assertTrue(r.get("isError"), r)
        self.assertIn("Hay 11 enlaces de YouTube y le tocan 10 fuentes", r["content"][0]["text"])
        r = self.servidor.herramienta("planificar_investigacion", {"tema": "Sodio", "canales": ["papers", "youtube"], "max_fuentes": 10, "enlaces": enlaces[:6]})
        self.assertIn("Hay 6 enlaces de YouTube y le tocan 5 fuentes", r["content"][0]["text"])


class Repartir(ConPlan):
    def test_las_busquedas_se_reparten_y_no_repiten_videos(self):
        a, b = claves("a", 30), claves("b", 30)
        # La segunda empieza con lo mismo que la primera: su turno pasa a lo siguiente que tenga.
        self.servidor.programas.youtube(
            [video(c) for c in a + b], busquedas={"uno": entradas(a), "dos": entradas(a[:3] + b)}
        )
        numero = self.servidor.investigar(
            max_fuentes=10, por_canal=[{"canal": "youtube", "busquedas": ["uno", "dos"]}], canales=["youtube"]
        )
        self.servidor.esperar_estado(numero, "redactando")
        # «dos» no puede dar a000, que ya salió, así que da a001; y así hasta llegar a lo suyo.
        esperado = [a[0], a[1], a[2], b[0], a[3], b[1], a[4], b[2], a[5], b[3]]
        self.assertEqual(self.enlaces(numero), esperado)

    def test_si_falla_una_busqueda_siguen_las_demas_y_se_dice(self):
        self.servidor.programas.youtube(
            [video(c) for c in claves("a", 12)], busquedas={"mala": "error:ERROR: sin red"}
        )
        numero = self.servidor.investigar(max_fuentes=10, por_canal=[{"canal": "youtube", "busquedas": ["mala", "buena"]}])
        i = self.servidor.esperar_estado(numero, "redactando")
        [canal] = [c for c in i["canales"] if c["canal"] == "youtube"]
        self.assertEqual((canal["estado"], canal["recogidas"]), ("activo", 10))
        self.assertIn("«mala» falló", canal["motivo"])
        self.assertIn("sin red", canal["motivo"])

    def test_cada_canal_da_lo_que_se_le_pide_y_lo_que_falta_lo_cubren_los_demas(self):
        self.servidor.programas.youtube([video(c) for c in claves("a", 40)])
        for hay, papers, youtube in ((30, 8, 22), (2, 2, 28)):
            with self.subTest(papers=hay):
                poner_papers(self.servidor.programas, [de_openalex(n) for n in range(1, hay + 1)])
                numero = self.servidor.investigar(
                    canales=["papers", "x", "youtube"],
                    por_canal=[
                        {"canal": "papers", "fuentes": 5, "busquedas": ["sodium battery"]},
                        {"canal": "youtube", "fuentes": 15},
                    ],
                    max_fuentes=30,
                )
                # X no tiene número: le tocaban las 10 que quedan y está desactivado.
                i = self.servidor.esperar_estado(numero, "redactando", segundos=30)
                recogidas = {c["canal"]: c["recogidas"] for c in i["canales"]}
                # Esas 10 van a los otros dos, en proporción a 5 y 15.
                self.assertEqual(recogidas, {"papers": papers, "x": 0, "youtube": youtube})


if __name__ == "__main__":
    unittest.main()
