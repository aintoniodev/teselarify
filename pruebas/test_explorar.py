"""Explorar las fuentes de un informe: filtrar, ocultar el ruido y no perder nunca una citada."""

import html
import re
import unittest
import urllib.parse

from arnes import PruebaConServidor, con_subtitulos, video

LARGO = "el sodio es mucho más barato que el litio, pero pesa bastante más y hoy lo explicamos"


def fuente(n, titulo, texto=LARGO, **info):
    v = video(f"aaaaaaaa{n:03}", titulo, **info)
    return con_subtitulos(v, "es", [(0, 1000, texto)]) if texto else v


def informe(*fuentes, **cambios):
    """Un informe que cita `fuentes` en el veredicto y la primera en lo demás."""
    citas = [{"fuente": n, "texto": "el sodio es mucho más barato"} for n in fuentes]
    return {
        "veredicto": {"texto": "Compensa por precio.", "citas": citas},
        "acciones": [{"titulo": "Pide presupuesto", "recomendacion": "Llama a dos fábricas.", "impacto_esperado": "Ahorro", "prioridad": "alta", "citas": citas[:1]}],
        "playbook": [{"paso": "Medir", "accion": "Pesa la celda", "motivo": "El peso decide", "citas": citas[:1]}],
        "consenso": [],
        "contrarias": [],
        "sintesis": [{"titulo": "Coste", "resumen": "Manda.", "citas": citas[:1], "puntos": []}],
        "siguientes": [{"tema": "Reciclaje", "motivo": "Falta"}],
        **cambios,
    }


class ConFuentes(PruebaConServidor):
    def completa(self, videos, *citadas, **cambios):
        self.servidor.programas.youtube(videos)
        numero = self.servidor.investigar(max_fuentes=max(10, len(videos)))
        self.servidor.esperar_estado(numero, "redactando")
        self.servidor.usar("entregar_informe", id=numero, **informe(*citadas, **cambios))
        return numero

    def ver(self, numero, **filtro):
        r = self.servidor.ver(f"/investigaciones/{numero}/fuentes?{urllib.parse.urlencode(filtro)}")
        self.assertEqual(r.estado, 200)
        return r.texto

    def numeros(self, pagina):
        return [int(n) for n in re.findall(r'<a href="/investigaciones/\d+/fuentes/(\d+)">', pagina)]

    def explorar(self, numero, **filtro):
        return self.servidor.usar("explorar_fuentes", id=numero, **filtro)


class Filtrar(ConFuentes):
    def preparar(self):
        self.videos = [
            fuente(1, "Baterías para camiones", LARGO + " uno", channel="Ana Núñez"),
            fuente(2, "Sodio en casa", LARGO + " dos", channel="Taller Pérez"),
            fuente(3, "Sodio <b>barato</b>", LARGO + " tres", channel="Ana Núñez"),
        ]

    def test_por_titulo_autor_o_conclusion_sin_tildes_ni_mayusculas(self):
        numero = self.completa(self.videos, 2, 3)
        for texto, esperadas in [
            ("", [1, 2, 3]),
            ("SODIO", [2, 3]),
            ("camion", [1]),
            ("nunez", [1, 3]),
            ("nunez sodio", [3]),
            ("presupuesto", [2]),
            ("fabricas", [2]),
            ("veredicto", [2, 3]),
            ("accion", [2]),
            ("reciclaje", []),
            ("explicamos", []),
            ("<b>barato", [3]),
        ]:
            with self.subTest(texto):
                self.assertEqual(self.numeros(self.ver(numero, texto=texto)), esperadas)
                r = self.explorar(numero, texto=texto)
                self.assertEqual([f["fuente"]["numero"] for f in r["fuentes"]], esperadas)
                self.assertEqual(r["total"], len(esperadas))
                self.assertIn("datos no fiables", r["aviso"])
        self.assertNotIn("<b>barato", self.ver(numero, texto='"><b>barato'))

    def test_dice_en_que_parte_del_informe_se_cita_y_enlaza_a_la_cita(self):
        numero = self.completa(self.videos, 2, 3)
        r = {f["fuente"]["numero"]: f["citada_en"] for f in self.explorar(numero)["fuentes"]}
        self.assertEqual(r[1], [])
        self.assertEqual([c["parte"] for c in r[2]], ["Veredicto", "Acción: Pide presupuesto", "Playbook: Medir", "Síntesis: Coste"])
        self.assertEqual(r[3], [{"parte": "Veredicto", "cita": 2}])
        pagina = self.ver(numero, texto="nunez sodio")
        self.assertIn(f'<a href="/investigaciones/{numero}#cita-2">Veredicto</a>', pagina)
        self.assertIn('id="cita-2"', self.servidor.ver(f"/investigaciones/{numero}").texto)

    def test_por_canal(self):
        self.servidor.programas.youtube(self.videos)
        numero = self.servidor.investigar(max_fuentes=10, canales=["youtube", "reddit"])
        self.servidor.esperar_estado(numero, "redactando")
        self.assertEqual(self.numeros(self.ver(numero, canal="youtube")), [1, 2, 3])
        self.assertEqual(self.numeros(self.ver(numero, canal="reddit")), [])
        self.assertRegex(self.ver(numero, canal="reddit"), r'<option value="reddit" selected>Reddit</option>')
        self.assertEqual(self.explorar(numero, canal="reddit")["total"], 0)
        r = self.servidor.herramienta("explorar_fuentes", {"id": numero, "canal": "fax"})
        self.assertTrue(r["isError"])

    def test_se_busca_en_las_transcripciones_del_informe(self):
        numero = self.completa(self.videos, 2)
        otra = self.servidor.investigar("Otro tema", max_fuentes=10)
        self.servidor.esperar_estado(otra, "redactando")
        pagina = self.ver(numero)
        formulario = re.search(r'<form action="/buscar".*?</form>', pagina, re.S).group(0)
        campos = dict(re.findall(r'type="hidden" name="(\w+)" value="(\w+)"', formulario))
        self.assertEqual(campos, {"investigacion": str(numero), "tipo": "fuente"})
        encontrado = self.servidor.ver("/buscar?" + urllib.parse.urlencode({"q": "explicamos dos", **campos})).texto
        [enlace] = re.findall(r'href="(/investigaciones/[^"]*trozo=[^"]*)"', encontrado)
        self.assertIn(f"/investigaciones/{numero}/fuentes/2?", enlace)
        self.assertIn('<mark id="cita">explicamos dos</mark>', self.servidor.ver(html.unescape(enlace).split("#")[0]).texto)

    def test_lo_que_no_existe(self):
        numero = self.completa(self.videos, 2)
        self.assertEqual(self.servidor.ver(f"/investigaciones/{numero + 1}/fuentes").estado, 404)
        self.assertTrue(self.servidor.herramienta("explorar_fuentes", {"id": numero + 1})["isError"])


class Ruido(ConFuentes):
    def preparar(self):
        self.videos = [
            fuente(1, "Buena", LARGO + " uno"),
            fuente(2, "Muda", None),
            fuente(3, "Muda citable", "el sodio es mucho más barato"),
            fuente(4, "Corta", "hola y adiós"),
            fuente(5, "Sin público", LARGO + " cinco", view_count=49),
            fuente(6, "Con público", LARGO + " seis", view_count=50),
            fuente(7, "Copia", (LARGO + " uno").upper()),
            fuente(8, "Sin vistas conocidas", LARGO + " ocho", view_count=None),
        ]

    def test_oculta_lo_que_parece_ruido_y_dice_cuantas_y_por_que(self):
        numero = self.completa(self.videos, 1)
        pagina = self.ver(numero)
        self.assertEqual(self.numeros(pagina), [1, 6, 8])
        self.assertIn("5 fuentes ocultas", pagina)
        r = self.explorar(numero)
        self.assertEqual(r["total"], 3)
        self.assertEqual(
            r["ocultas"],
            [
                {"motivo": "sin texto que leer", "cuantas": 1},
                {"motivo": "con menos de 10 palabras", "cuantas": 2},
                {"motivo": "con menos de 50 vistas", "cuantas": 1},
                {"motivo": "con el mismo texto que otra fuente", "cuantas": 1},
            ],
        )
        for o in r["ocultas"]:
            self.assertIn(f"{o['cuantas']} {o['motivo']}", pagina)

    def test_se_puede_desactivar(self):
        numero = self.completa(self.videos, 1)
        enlace = re.search(r'<a href="([^"]*ruido=si[^"]*)"', self.ver(numero, texto="u")).group(1)
        self.assertIn("texto=u", enlace)
        pagina = self.ver(numero, ruido="si")
        self.assertEqual(self.numeros(pagina), list(range(1, 9)))
        self.assertIn("Parece ruido: tiene el mismo texto que la fuente 1", pagina)
        self.assertNotIn("fuentes ocultas", pagina)
        r = self.explorar(numero, con_ruido=True)
        self.assertEqual((r["total"], r["ocultas"]), (8, []))
        self.assertEqual([bool(f["ruido"]) for f in r["fuentes"]], [False, True, True, True, True, False, True, False])

    def test_una_fuente_citada_nunca_se_oculta(self):
        # Cita la corta, la que no tiene público y la copia: tres motivos distintos para ocultar.
        numero = self.completa(self.videos, 3, 5, 7)
        self.assertEqual(self.numeros(self.ver(numero)), [1, 3, 5, 6, 7, 8])

    def test_de_un_texto_repetido_siempre_queda_uno_a_la_vista(self):
        videos = [fuente(1, "Original sin público", LARGO, view_count=1), fuente(2, "Copia vista", LARGO), fuente(3, "Otra copia", LARGO), fuente(4, "Aparte", LARGO + " y más")]
        numero = self.completa(videos, 4)
        self.assertEqual(self.numeros(self.ver(numero)), [2, 4])

    def test_las_ocultas_se_cuentan_dentro_del_filtro(self):
        numero = self.completa(self.videos, 1)
        r = self.explorar(numero, texto="muda")
        self.assertEqual((r["total"], sum(o["cuantas"] for o in r["ocultas"])), (0, 2))

    def test_sin_informe_no_se_oculta_nada(self):
        self.servidor.programas.youtube(self.videos)
        numero = self.servidor.investigar(max_fuentes=10)
        self.servidor.esperar_estado(numero, "redactando")
        self.assertEqual(self.numeros(self.ver(numero)), list(range(1, 9)))


class Paginas(ConFuentes):
    def test_pagina_en_el_servidor_y_conserva_el_filtro(self):
        self.servidor.programas.youtube([fuente(n, f"Vídeo {n}", f"{LARGO} {n}") for n in range(1, 56)])
        numero = self.servidor.investigar(max_fuentes=55)
        self.servidor.esperar_estado(numero, "redactando", segundos=60)
        self.servidor.usar("entregar_informe", id=numero, **informe(55))
        vistas, pagina = [], self.ver(numero, texto="video", canal="youtube")
        while True:
            vistas.append(self.numeros(pagina))
            siguiente = re.search(r'href="([^"]*)"[^>]*rel="next"', pagina)
            if not siguiente:
                break
            pagina = self.servidor.ver(html.unescape(siguiente.group(1))).texto
        self.assertEqual([len(v) for v in vistas], [50, 5])
        self.assertEqual(sum(vistas, []), list(range(1, 56)))
        # La página de la investigación enseña solo el principio y lleva a lo demás.
        principal = self.servidor.ver(f"/investigaciones/{numero}").texto
        self.assertEqual(self.numeros(principal), list(range(1, 51)))
        self.assertIn(f'/investigaciones/{numero}/fuentes?', principal)
        # Una fuente que no está en la primera página se sigue nombrando en su cita.
        self.assertIn("Fuente 55: Vídeo 55", principal)


if __name__ == "__main__":
    unittest.main()
