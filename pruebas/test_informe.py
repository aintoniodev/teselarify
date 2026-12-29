"""El informe: qué citas se aceptan, qué recibe el agente si algo falla y qué enseña el panel."""

import copy
import json
import re
import unittest

from arnes import PruebaConServidor, con_subtitulos, video


def cita(fuente, texto):
    return {"fuente": fuente, "texto": texto}


SODIO = cita(1, "el sodio es mucho más barato que el litio")
FRIO = cita(2, "sodium cells keep working at minus twenty")


def informe(**cambios):
    """Un informe que vale con las fuentes de `Informes`."""
    base = {
        "veredicto": {"texto": "El sodio compensa si importa el precio.", "citas": [SODIO, FRIO]},
        "acciones": [
            {
                "titulo": "Pide precios",
                "recomendacion": "Compara una celda de sodio con una de litio.",
                "impacto_esperado": "Menos gasto",
                "prioridad": "alta",
                "citas": [SODIO],
            }
        ],
        "playbook": [{"paso": "Medir", "accion": "Mide el frío", "motivo": "El frío decide", "citas": [FRIO]}],
        "consenso": [{"afirmacion": "El sodio ya sirve", "explicacion": "Lo dicen los dos", "citas": [SODIO, FRIO]}],
        "contrarias": [{"opinion": "Pesa demasiado", "por_que_importa": "No vale para un móvil", "citas": [cita(1, "pero pesa bastante más")]}],
        "sintesis": [
            {
                "titulo": "Coste",
                "resumen": "El precio manda.",
                "citas": [SODIO],
                "puntos": [{"texto": "También aguanta el frío.", "citas": [FRIO]}],
            }
        ],
        "siguientes": [{"tema": "Reciclaje del sodio", "motivo": "Ninguna fuente lo trata"}],
    }
    base.update(cambios)
    return base


class Informes(PruebaConServidor):
    def preparar(self):
        self.servidor.programas.youtube(
            [
                con_subtitulos(
                    video("aaaaaaaaaa1", "Sodio frente a litio"),
                    "es",
                    [
                        (0, 1000, "Hola a todos, hoy hablamos de baterías."),
                        (61500, 1000, "Y resulta que el Sodio es"),
                        (62500, 1000, "mucho más"),
                        (63500, 1000, "barato que el litio, pero pesa bastante más."),
                    ],
                ),
                con_subtitulos(
                    video("aaaaaaaaaa2", "Sodium in winter", language="en"),
                    "en",
                    [(0, 1000, "Sodium cells keep working at minus twenty degrees, so they’re “great” for winter.")],
                ),
                video("aaaaaaaaaa3", "Sin subtítulos"),
            ]
        )

    def recogida(self, **resto):
        numero = self.servidor.investigar(max_fuentes=3, **resto)
        self.servidor.esperar_estado(numero, "redactando")
        return numero

    def rechazado(self, numero, contenido):
        """Entrega algo que no vale y devuelve sus errores."""
        r = self.servidor.herramienta("entregar_informe", {"id": numero, **contenido})
        self.assertTrue(r["isError"], r)
        self.assertEqual(json.loads(r["content"][0]["text"]), r["structuredContent"])
        return r["structuredContent"]["errores"]


class Entregar(Informes):
    def test_un_informe_valido_se_guarda_y_completa_la_investigacion(self):
        numero = self.recogida()
        entregado = self.servidor.usar("entregar_informe", id=numero, **informe())
        self.assertEqual((entregado["estado"], entregado["citas"]), ("completa", 9))
        self.assertEqual(self.servidor.usar("consultar_investigacion", id=numero)["estado"], "completa")

        self.servidor.parar()
        self.servidor.arrancar()
        leido = self.servidor.usar("leer_informe", id=numero)["informe"]
        self.assertEqual(leido["veredicto"]["texto"], "El sodio compensa si importa el precio.")
        self.assertEqual(leido["acciones"][0]["prioridad"], "alta")
        self.assertEqual(leido["sintesis"][0]["puntos"][0]["texto"], "También aguanta el frío.")
        self.assertEqual(leido["siguientes"], [{"tema": "Reciclaje del sodio", "motivo": "Ninguna fuente lo trata"}])
        # La cita guardada es el tramo exacto de la fuente, con sus mayúsculas, aunque cruce subtítulos.
        self.assertEqual(
            leido["veredicto"]["citas"][0],
            {
                "numero": 1,
                "fuente": 1,
                "texto": "el Sodio es mucho más barato que el litio",
                "inicio_ms": 61500,
                "tramo_inicio": 1,
                "desde": 14,
                "tramo_fin": 3,
                "hasta": 19,
            },
        )
        self.assertEqual(leido["sintesis"][0]["puntos"][0]["citas"][0]["numero"], 9)


class Citas(Informes):
    def errores_de(self, numero, *citas):
        """Entrega un informe cuyo veredicto lleva esas citas y devuelve los errores."""
        return self.rechazado(numero, informe(veredicto={"texto": "x", "citas": list(citas)}))

    def test_perdona_espacios_mayusculas_y_comillas(self):
        numero = self.recogida()
        citas = [
            cita(1, "  EL  sodio\nes mucho\u00a0más barato"),
            cita(2, "so they're \"GREAT\" for winter"),
            cita(2, "«so they’re 'great' for winter»"),
        ]
        self.servidor.usar("entregar_informe", id=numero, **informe(veredicto={"texto": "x", "citas": citas}))
        guardadas = self.servidor.usar("leer_informe", id=numero)["informe"]["veredicto"]["citas"]
        self.assertEqual(
            [c["texto"] for c in guardadas],
            ["el Sodio es mucho más barato", "so they’re “great” for winter", "so they’re “great” for winter"],
        )

    def test_rechaza_cualquier_cambio_de_palabras_y_dice_por_que(self):
        numero = self.recogida()
        casos = [
            ("inventada", cita(1, "el sodio explota siempre en invierno"), "No aparece"),
            ("una palabra cambiada", cita(1, "el sodio es mucho más caro que el litio"), "«el sodio es mucho más»"),
            ("una palabra quitada", cita(1, "el sodio es más barato que el litio"), "No aparece"),
            ("traducida", cita(2, "las celdas de sodio siguen funcionando"), "No aparece"),
            ("recortada con puntos", cita(1, "el sodio es ... barato que el litio"), "No aparece"),
            ("sin tilde", cita(1, "el sodio es mucho mas barato"), "No aparece"),
            ("de otra fuente", cita(2, SODIO["texto"]), "No aparece"),
            ("fuente que no existe", cita(9, SODIO["texto"]), "No existe la fuente 9"),
            ("fuente sin número", {"texto": SODIO["texto"]}, "No existe la fuente 0"),
            ("fuente sin texto", cita(3, SODIO["texto"]), "El vídeo no tiene subtítulos"),
            ("corta", cita(1, "el sodio"), "demasiado corta"),
            ("corta con adornos", cita(1, "a ... , y !!!!!!!!!!!!"), "demasiado corta"),
            ("vacía", cita(1, " "), "demasiado corta"),
            ("larguísima", cita(1, "sodio " * 400), "demasiado larga"),
        ]
        errores = self.errores_de(numero, *[c for _, c, _ in casos])
        self.assertEqual([e["cita"] for e in errores], list(range(1, len(casos) + 1)))
        for (nombre, _, motivo), error in zip(casos, errores):
            with self.subTest(nombre):
                self.assertEqual(error["seccion"], "veredicto")
                self.assertIn(motivo, error["motivo"])
        self.assertEqual(errores[0]["texto"], "el sodio explota siempre en invierno")
        self.assertEqual(errores[0]["fuente"], 1)

    def test_da_todos_los_errores_a_la_vez_y_no_guarda_nada_hasta_que_se_corrigen(self):
        numero = self.recogida()
        malo = copy.deepcopy(informe())
        inventada = cita(1, "esto no lo dice nadie en ninguna parte")
        malo["acciones"][0]["citas"].append(inventada)
        malo["acciones"][0]["prioridad"] = "urgente"
        malo["playbook"][0]["motivo"] = " "
        malo["consenso"][0]["citas"] = [SODIO, SODIO]
        malo["contrarias"][0]["citas"] = []
        malo["sintesis"][0]["puntos"][0]["citas"] = [inventada]
        del malo["siguientes"]
        malo["resumen_final"] = "x"
        errores = self.rechazado(numero, malo)
        self.assertEqual(
            sorted((e["seccion"], e["elemento"], e["punto"], e["cita"]) for e in errores if e["cita"]),
            [("acciones", 1, None, 2), ("sintesis", 1, 1, 1)],
        )
        motivos = {(e["seccion"], e["elemento"]): e["motivo"] for e in errores if not e["cita"]}
        self.assertEqual(len(errores), 8)
        self.assertIn("alta, media o baja", motivos["acciones", 1])
        self.assertIn("motivo", motivos["playbook", 1])
        self.assertIn("dos fuentes distintas", motivos["consenso", 1])
        self.assertIn("cita", motivos["contrarias", 1])
        self.assertIn("Falta", motivos["siguientes", None])
        self.assertIn("No existe esta sección", motivos["resumen_final", None])

        self.assertEqual(self.servidor.usar("consultar_investigacion", id=numero)["estado"], "redactando")
        self.assertTrue(self.servidor.herramienta("leer_informe", {"id": numero})["isError"])
        self.servidor.usar("entregar_informe", id=numero, **informe())
        self.assertEqual(self.servidor.usar("consultar_investigacion", id=numero)["estado"], "completa")

    def test_sin_consenso_ni_opiniones_contrarias_se_puede_entregar(self):
        numero = self.recogida()
        self.servidor.usar("entregar_informe", id=numero, **informe(consenso=[], contrarias=[]))

    def test_lo_que_no_tiene_la_forma_de_un_informe_se_explica(self):
        numero = self.recogida()
        for contenido, campo in [
            (informe(acciones="ninguna"), "acciones"),
            (informe(veredicto={"texto": "x", "citas": [{"fuente": "uno", "texto": "x"}]}), "fuente"),
        ]:
            with self.subTest(campo):
                r = self.servidor.herramienta("entregar_informe", {"id": numero, **contenido})
                self.assertTrue(r["isError"])
                self.assertIn(campo, r["content"][0]["text"])
        vacio = self.rechazado(numero, {})
        self.assertEqual({e["seccion"] for e in vacio}, set(informe()))
        sin_nada = self.rechazado(numero, {**informe(), "acciones": [], "veredicto": {}})
        self.assertEqual({e["seccion"] for e in sin_nada}, {"acciones", "veredicto"})

    def test_solo_se_entrega_cuando_toca(self):
        self.assertTrue(self.servidor.herramienta("entregar_informe", {"id": 99, **informe()})["isError"])
        numero = self.recogida()
        self.servidor.usar("entregar_informe", id=numero, **informe())
        otra = self.servidor.herramienta("entregar_informe", {"id": numero, **informe(siguientes=[])})
        self.assertIn("ya tiene informe", otra["content"][0]["text"])
        self.assertEqual(len(self.servidor.usar("leer_informe", id=numero)["informe"]["siguientes"]), 1)

        cancelada = self.recogida()
        self.servidor.usar("cancelar_investigacion", id=cancelada)
        r = self.servidor.herramienta("entregar_informe", {"id": cancelada, **informe()})
        self.assertIn("cancelada", r["content"][0]["text"])


class CitasEngañosas(PruebaConServidor):
    """Trozos literales que dirían otra cosa que la fuente."""

    def test_una_cita_no_puede_partir_palabras_ni_cifras(self):
        texto = (
            "Es inviable para casi todos. We can't scale this thing. Sube un 1.500 por ciento al mes. "
            "Cae -5 grados cada noche. Es no-viable para el hogar. Al final cuesta 20,5"
        )
        self.servidor.programas.youtube([con_subtitulos(video("aaaaaaaaaa1"), "es", [(0, 1, texto), (1, 1, "millones de euros")])])
        numero = self.servidor.investigar(max_fuentes=1)
        self.servidor.esperar_estado(numero, "redactando")
        parten = [
            "viable para casi todos",
            "inviable para casi tod",
            "para casi todos. We can",
            "500 por ciento al mes",
            "this thing. Sube un 1",
            "this thing. Sube un 1.",
            "5 grados cada noche",
            "viable para el hogar",
            "Al final cuesta 20",
        ]
        enteras = [
            "inviable para casi todos",
            "We can't scale this",
            "Sube un 1.500 por ciento",
            "Cae -5 grados cada noche.",
            "no-viable para el hogar",
            "cuesta 20,5 millones de euros",
        ]
        contenido = informe(veredicto={"texto": "x", "citas": [cita(1, t) for t in parten + enteras]})
        errores = json.loads(
            self.servidor.herramienta("entregar_informe", {"id": numero, **contenido})["content"][0]["text"]
        )["errores"]
        del_veredicto = [e for e in errores if e["seccion"] == "veredicto"]
        self.assertEqual([e["texto"] for e in del_veredicto], parten)
        for e in del_veredicto:
            self.assertIn("a mitad", e["motivo"])

    def test_los_idiomas_sin_espacios_se_citan_igual_aunque_se_corten_los_subtitulos(self):
        self.servidor.programas.youtube(
            [con_subtitulos(video("aaaaaaaaaa1", language="ja"), "ja", [(0, 1, "ナトリウム電池は"), (1, 1, "とても安いです。")])]
        )
        numero = self.servidor.investigar(max_fuentes=1)
        self.servidor.esperar_estado(numero, "redactando")
        japones = cita(1, "ナトリウム電池はとても安い")
        def con(c):
            return informe(
                veredicto={"texto": "x", "citas": [c]},
                acciones=[{**informe()["acciones"][0], "citas": [c]}],
                playbook=[{**informe()["playbook"][0], "citas": [c]}],
                sintesis=[{"titulo": "x", "resumen": "x", "citas": [c], "puntos": []}],
                consenso=[],
                contrarias=[],
            )
        corta = self.servidor.herramienta("entregar_informe", {"id": numero, **con(cita(1, "安いです"))})
        self.assertIn("demasiado corta", corta["content"][0]["text"])
        self.servidor.usar("entregar_informe", id=numero, **con(japones))


if __name__ == "__main__":
    unittest.main()
