"""Cuántos orígenes hay detrás de cada consenso, quién ha unido las fuentes y qué no se sabe."""

import contextlib
import html
import json
import random
import sqlite3
import unittest

from arnes import PruebaConServidor, con_subtitulos, video
from redes_falsas import poner_red, tiktok_clave, tiktok_cuenta, tiktok_video

HILO = "https://x.com/inventada/status/1790000000000000001"

# Textos distintos sobre el mismo tema, con sus mismas palabras: no se pueden unir.
DISTINTOS = [
    "Hoy probamos las baterías de sodio en casa durante un invierno entero. Lo primero que se nota es el precio, porque la "
    "celda cuesta bastante menos que una de litio. A cambio pesa más y ocupa más sitio en el garaje. En las noches de helada "
    "siguió cargando sin calentarla, cosa que mi batería anterior no hacía. No la pondría en un coche pequeño, pero para "
    "guardar la energía de las placas solares me parece una compra razonable si tienes espacio de sobra.",
    "El mercado de las baterías de sodio crece deprisa en China. Dos fabricantes ya venden celdas para almacenar energía en la "
    "red y anuncian fábricas nuevas para el año que viene. Los analistas creen que el precio del litio decidirá la carrera: si "
    "vuelve a caer, el sodio pierde su ventaja principal. Europa llega tarde y depende de proyectos piloto con ayudas públicas. "
    "La densidad sigue siendo el punto débil, así que los coches de gran autonomía quedan fuera por ahora.",
    "¿Por qué el sodio aguanta mejor el frío? La explicación está en el electrolito y en el tamaño del ion. En este repaso de "
    "química vemos cómo se mueve la carga entre el ánodo de carbono duro y el cátodo, y qué ocurre cuando bajan los grados. "
    "También hablamos de los ciclos de vida, que en laboratorio superan los cuatro mil, y de por qué esas cifras no siempre se "
    "repiten fuera. Al final comparo las baterías de sodio con las de litio ferrofosfato en una tabla sencilla.",
    "Instalar baterías de sodio en una autocaravana tiene trampa. El cargador del alternador necesita otro perfil de voltaje y "
    "muchos inversores se apagan cuando la tensión baja de once voltios. Nosotros tuvimos que cambiar dos aparatos. Si vas a "
    "hacerlo, pide antes la hoja de datos y comprueba el rango completo. El ahorro en la compra se nos fue en adaptar la "
    "instalación, aunque la tranquilidad de no tener que calentar nada en la nieve también vale dinero.",
]


def clave(n):
    return f"fuente{n:05d}"


def fuente(n, texto=None, enlaces="", autor=None, idioma="es", **info):
    """Un vídeo con una frase propia, para poder citarlo, y el texto que se le dé."""
    v = video(clave(n), f"Vídeo {n}", language=idioma, channel=autor or f"Autora {n}", description=enlaces, **info)
    tramos = [(0, 1000, frase(n)), (1000, 1000, texto_propio(n) if texto is None else texto)]
    return con_subtitulos(v, idioma, tramos)


def texto_propio(n):
    """El mismo vocabulario en otro orden: se parece en las palabras, no en las frases."""
    return " ".join(random.Random(n).sample(" ".join(DISTINTOS).split(), 90))


def frase(n):
    return f"Esta es la frase propia de la fuente {n}."


def cita(n):
    return {"fuente": n, "texto": frase(n)}


def consenso(*fuentes, **resto):
    return {"afirmacion": "El sodio ya sirve", "explicacion": "Lo dicen", "citas": [cita(n) for n in fuentes], **resto}


def informe(*elementos, **resto):
    uno = [cita(1)]
    return {
        "veredicto": {"texto": "Compensa.", "citas": uno},
        "acciones": [{"titulo": "a", "recomendacion": "b", "impacto_esperado": "c", "prioridad": "alta", "citas": uno}],
        "playbook": [{"paso": "a", "accion": "b", "motivo": "c", "citas": uno}],
        "consenso": list(elementos),
        "contrarias": [],
        "sintesis": [{"titulo": "a", "resumen": "b", "citas": uno, "puntos": []}],
        "siguientes": [{"tema": "a", "motivo": "b"}],
        **resto,
    }


class Origenes(PruebaConServidor):
    def recogida(self, *videos):
        self.servidor.programas.youtube(list(videos))
        numero = self.servidor.investigar(max_fuentes=len(videos))
        i = self.servidor.esperar_estado(numero, "redactando", segundos=60)
        self.assertEqual(i["fuentes"], len(videos))
        return numero

    def contar(self, numero, *elementos, **resto):
        """Entrega un informe con esos consensos y devuelve sus recuentos."""
        self.servidor.usar("entregar_informe", id=numero, **informe(*elementos, **resto))
        return [c["recuento"] for c in self.servidor.usar("leer_informe", id=numero)["informe"]["consenso"]]

    def rechazo(self, numero, *elementos, **resto):
        r = self.servidor.herramienta("entregar_informe", {"id": numero, **informe(*elementos, **resto)})
        self.assertTrue(r["isError"], r)
        return r["structuredContent"]["errores"]

    def grupos(self, recuento):
        return [g["fuentes"] for g in recuento["grupos"]]


class MismaPieza(Origenes):
    def test_diez_fuentes_que_repiten_un_hilo_cuentan_como_un_origen(self):
        variantes = [
            HILO, HILO + "?s=20&t=abc", "http://twitter.com/inventada/status/1790000000000000001",
            "https://mobile.twitter.com/inventada/status/1790000000000000001/photo/1", "https://x.com/i/web/status/1790000000000000001",
        ]
        copias = [fuente(n, enlaces=f"Lo saqué de aquí: {variantes[n % 5]}. ¡Suscríbete!") for n in range(1, 11)]
        numero = self.recogida(*copias, fuente(11, enlaces="https://x.com/otra/status/1790000000000000002"))
        [c] = self.contar(numero, consenso(*range(1, 12)))
        self.assertEqual((c["menciones"], c["origenes"]), (11, 2))
        self.assertEqual(self.grupos(c), [list(range(1, 11)), [11]])
        [union] = c["grupos"][0]["uniones"]
        self.assertEqual((union["fuentes"], union["propuesta_por"]), (list(range(1, 11)), "teselarify"))
        self.assertIn("1790000000000000001", union["motivo"])

    def test_se_reconoce_la_misma_pieza_en_cada_sitio(self):
        parejas = [
            ("https://youtu.be/dQw4w9WgXcQ?si=zz", "https://www.youtube.com/watch?t=9&v=dQw4w9WgXcQ"),
            ("https://www.reddit.com/r/bat/comments/1abcde/un_titulo/", "https://old.reddit.com/r/bat/comments/1abcde"),
            ("https://arxiv.org/abs/2601.01234v2", "https://doi.org/10.48550/arXiv.2601.01234"),
            ("https://doi.org/10.1000/ABC.1", "(https://revista.example/doi/10.1000/abc.1)"),
            ("https://www.diario.example/2026/11/sodio-barato/?utm_source=x", "https://diario.example/2026/11/sodio-barato#fin"),
            ("https://blog.example/por-que-el-sodio-gana?utm_medium=a", "http://blog.example/por-que-el-sodio-gana/."),
            ("https://www.tiktok.com/@uno/video/7300000000000000001?lang=es", "https://tiktok.com/@otro/video/7300000000000000001"),
            ("https://www.instagram.com/reel/CabcDEF123/?igsh=1", "https://instagram.com/uno/p/CabcDEF123/"),
        ]
        videos = [fuente(n + 1, enlaces=e) for n, e in enumerate(e for p in parejas for e in p)]
        numero = self.recogida(*videos)
        [c] = self.contar(numero, consenso(*range(1, len(videos) + 1)))
        self.assertEqual(self.grupos(c), [[n, n + 1] for n in range(1, len(videos), 2)])

    def test_una_fuente_y_las_que_la_enlazan_comparten_origen(self):
        numero = self.recogida(fuente(1), fuente(2, enlaces=f"Original: https://youtu.be/{clave(1)}?si=abc"), fuente(3))
        [c] = self.contar(numero, consenso(1, 2, 3))
        self.assertEqual(self.grupos(c), [[1, 2], [3]])

    def test_tambien_entre_canales_distintos(self):
        post = tiktok_clave()
        descripcion = f"Resumo en un minuto lo que cuenta este hilo {HILO}"
        poner_red(self.servidor.programas, {**tiktok_cuenta("sodio", [(post, descripcion)]), **tiktok_video("sodio", post, descripcion)})
        self.servidor.programas.youtube([fuente(1, enlaces=HILO), fuente(2)])
        numero = self.servidor.investigar(
            max_fuentes=3, canales=["tiktok", "youtube"], cuentas=[{"canal": "tiktok", "cuenta": "@sodio"}]
        )
        self.servidor.esperar_estado(numero, "redactando")
        numeros = {f["canal"] + f["titulo"][-1]: f["numero"] for f in self.servidor.usar("listar_fuentes", id=numero)["fuentes"]}
        [tiktok] = [n for t, n in numeros.items() if t.startswith("tiktok")]
        uno, dos = numeros["youtube1"], numeros["youtube2"]
        citas = [
            {"fuente": tiktok, "texto": "Resumo en un minuto lo que cuenta"},
            {"fuente": uno, "texto": frase(1)},
            {"fuente": dos, "texto": frase(2)},
        ]
        resto = informe()
        cuerpo = json.loads(json.dumps(resto).replace(json.dumps(cita(1)), json.dumps(citas[1])))
        cuerpo["consenso"] = [{"afirmacion": "a", "explicacion": "b", "citas": citas}]
        self.servidor.usar("entregar_informe", id=numero, **cuerpo)
        [c] = self.servidor.usar("leer_informe", id=numero)["informe"]["consenso"]
        self.assertEqual(self.grupos(c["recuento"]), [[tiktok, uno], [dos]])

    def test_lo_que_se_repite_en_muchas_descripciones_no_une(self):
        generico = " ".join(
            [
                "https://patrocinador.example", "https://patrocinador.example/oferta", "https://www.youtube.com/@canal",
                "https://www.youtube.com/channel/UCabcdefghijk", "https://www.youtube.com/playlist?list=PL123", "https://x.com/inventada",
                "https://www.instagram.com/inventada/", "https://www.tiktok.com/@inventada", "https://www.reddit.com/r/baterias/",
                "https://discord.gg/abcdef", "https://github.com/uno/herramienta", "https://amzn.to/3abcdef", "https://bit.ly/abc",
                "https://www.amazon.es/bateria-de-sodio-100-ah/dp/B0ABCDEFGH", "https://tienda.example/products/bateria-de-sodio-para-casa",
                "https://web.example/legal/politica-de-privacidad-y-cookies", "https://arxiv.org/list/cs/recent", "http://", "https://x.com/i/status/",
            ]
        )
        numero = self.recogida(*[fuente(n, enlaces=generico) for n in (1, 2, 3)])
        [c] = self.contar(numero, consenso(1, 2, 3))
        self.assertEqual((c["menciones"], c["origenes"]), (3, 3))


class TextoCasiIdentico(Origenes):
    def test_une_el_mismo_guion_aunque_cambien_los_cortes_y_algunas_palabras(self):
        palabras = DISTINTOS[0].split()
        con_erratas = " ".join("eh" if n % 14 == 7 else p for n, p in enumerate(palabras)).upper().replace(",", "")
        cortado = con_subtitulos(
            video(clave(2), "Copia", channel="Otra", description=""),
            "es",
            [(0, 1, frase(2))] + [(n, 1, " ".join(palabras[n : n + 5])) for n in range(0, len(palabras), 5)],
        )
        numero = self.recogida(fuente(1, DISTINTOS[0]), cortado, fuente(3, con_erratas), fuente(4, DISTINTOS[1]))
        [c] = self.contar(numero, consenso(1, 2, 3, 4))
        self.assertEqual(self.grupos(c), [[1, 2, 3], [4]])
        [union] = c["grupos"][0]["uniones"]
        self.assertIn("casi idéntico", union["motivo"])

    def test_no_une_textos_distintos_del_mismo_tema(self):
        saludo = "Hola a todos y bienvenidos un día más al canal, hoy hablamos de las baterías de sodio. "
        numero = self.recogida(*[fuente(n, saludo + DISTINTOS[n - 1]) for n in range(1, 5)])
        [c] = self.contar(numero, consenso(1, 2, 3, 4))
        self.assertEqual(self.grupos(c), [[1], [2], [3], [4]])

    def test_no_une_textos_tan_cortos_que_cualquiera_los_repite(self):
        numero = self.recogida(*[fuente(n, "[Música] " * 200) for n in (1, 2)])
        [c] = self.contar(numero, consenso(1, 2))
        self.assertEqual((c["origenes"], c["sin_confirmar"]), (2, 2))
        self.assertIn("corto", c["grupos"][0]["sin_confirmar"])

    def test_tambien_funciona_en_idiomas_sin_espacios(self):
        copia = "ナトリウム電池はリチウム電池よりも安く、寒い冬でもよく動くので、家庭用の蓄電池としてとても便利だと思います。"
        otra = "今日は中国の工場を見学して、新しい電池の作り方と、そこで働く人たちの一日を詳しく紹介していきたいと考えています。"
        numero = self.recogida(*[fuente(n, t, idioma="ja") for n, t in ((1, copia), (2, copia), (3, otra))])
        [c] = self.contar(numero, consenso(1, 2, 3))
        self.assertEqual(self.grupos(c), [[1, 2], [3]])


class PropuestasDelAgente(Origenes):
    def preparar(self):
        self.servidor.programas.youtube(
            [fuente(1, enlaces=HILO), fuente(2, enlaces=HILO), fuente(3), fuente(4), fuente(5, DISTINTOS[0] + " " + DISTINTOS[2])]
        )

    def lista(self):
        numero = self.servidor.investigar(max_fuentes=5)
        self.servidor.esperar_estado(numero, "redactando")
        return numero

    def test_el_agente_propone_un_origen_comun_y_queda_escrito_su_motivo(self):
        numero = self.lista()
        propuesta = {"fuentes": [3, 4, 4], "motivo": "Los dos resumen <b>el mismo</b> estudio."}
        [c] = self.contar(numero, consenso(1, 3, 4), origenes_comunes=[propuesta])
        self.assertEqual(self.grupos(c), [[1], [3, 4]])
        self.assertEqual(
            c["grupos"][1]["uniones"],
            [{"fuentes": [3, 4], "motivo": propuesta["motivo"], "propuesta_por": "agente"}],
        )
        self.servidor.parar()
        self.servidor.arrancar()
        guardado = self.servidor.usar("leer_informe", id=numero)["informe"]
        self.assertEqual(guardado["origenes_comunes"], [{"fuentes": [3, 4], "motivo": propuesta["motivo"]}])
        panel = self.servidor.ver(f"/investigaciones/{numero}").texto
        self.assertIn("Los dos resumen &lt;b&gt;el mismo&lt;/b&gt; estudio.", panel)
        self.assertIn("propuesto por el agente", panel)

    def test_dos_propuestas_que_se_solapan_son_un_origen(self):
        propuestas = [{"fuentes": [3, 5], "motivo": "Uno."}, {"fuentes": [5, 4], "motivo": "Dos."}]
        [c] = self.contar(self.lista(), consenso(1, 3, 4), origenes_comunes=propuestas)
        self.assertEqual(self.grupos(c), [[1], [3, 4]])

    def test_el_agente_no_puede_separar_ni_poner_sus_cifras(self):
        falso = {"menciones": 9, "origenes": 9, "sin_confirmar": 0, "explicacion": "Nueve", "grupos": []}
        propuestas = [{"fuentes": [2, 3], "motivo": "Esta va con la 3 y no con la 1."}]
        [c] = self.contar(self.lista(), consenso(1, 2, 3, 4, recuento=falso), origenes_comunes=propuestas)
        self.assertEqual((c["menciones"], c["origenes"]), (4, 2))
        self.assertEqual(self.grupos(c), [[1, 2, 3], [4]])
        self.assertEqual([u["propuesta_por"] for u in c["grupos"][0]["uniones"]], ["teselarify", "agente"])

    def test_una_propuesta_que_no_vale_se_explica(self):
        errores = self.rechazo(
            self.lista(),
            origenes_comunes=[{"fuentes": [1, 1], "motivo": "x"}, {"fuentes": [1, 99], "motivo": " "}],
        )
        self.assertEqual({e["seccion"] for e in errores}, {"origenes_comunes"})
        self.assertEqual([e["elemento"] for e in errores], [1, 2, 2])
        self.assertIn("dos fuentes", errores[0]["motivo"])
        self.assertIn("motivo", errores[1]["motivo"])
        self.assertIn("99", errores[2]["motivo"])

    def test_un_solo_origen_no_es_consenso(self):
        numero = self.lista()
        [comprobado] = self.rechazo(numero, consenso(1, 2))
        self.assertEqual((comprobado["seccion"], comprobado["elemento"]), ("consenso", 1))
        self.assertIn("un solo origen", comprobado["motivo"])
        self.assertIn("1790000000000000001", comprobado["motivo"])
        [propuesto] = self.rechazo(numero, consenso(1, 3), consenso(3, 4), origenes_comunes=[{"fuentes": [3, 4], "motivo": "Se copian."}])
        self.assertEqual(propuesto["elemento"], 2)
        self.assertIn("Se copian.", propuesto["motivo"])
        self.assertEqual(self.servidor.usar("consultar_investigacion", id=numero)["estado"], "redactando")

    def test_el_agente_sabe_que_puede_proponer(self):
        catalogo = self.servidor.mcp({"jsonrpc": "2.0", "id": 1, "method": "tools/list"}).json["result"]["tools"]
        [entregar] = [h for h in catalogo if h["name"] == "entregar_informe"]
        forma = entregar["inputSchema"]["properties"]["origenes_comunes"]
        self.assertEqual(set(forma["items"]["required"]), {"fuentes", "motivo"})
        self.assertNotIn("origenes_comunes", entregar["inputSchema"]["required"])
        self.assertIn("origenes_comunes", entregar["description"])


class LoQueNoSeSabe(Origenes):
    def test_dice_cuantos_origenes_no_ha_podido_comparar_y_por_que(self):
        ingles = "This winter we tested sodium cells in a cabin and wrote down every single charge, because nobody else had "
        ingles += "published numbers from a real house with real people cooking and heating water during the coldest nights of January."
        numero = self.recogida(
            fuente(1, autor="Ana"),
            fuente(2, autor="Berta"),
            fuente(3, autor="ana "),
            fuente(4, ingles, idioma="en"),
            fuente(5, "Muy breve."),
        )
        [c] = self.contar(numero, consenso(1, 2, 3, 4, 5))
        self.assertEqual((c["origenes"], c["sin_confirmar"]), (5, 3))
        motivos = [g["sin_confirmar"] for g in c["grupos"]]
        self.assertEqual(motivos[:2], ["", ""])
        for motivo, esperado in zip(motivos[2:], ["mismo autor", "otro idioma", "demasiado corto"]):
            self.assertIn(esperado, motivo)
        self.assertIn("no se ha podido confirmar que 3 lo sean", c["explicacion"])
        # Tampoco se da por probado que los otros dos lo sean.
        self.assertIn("no demuestra", c["explicacion"])
        panel = html.unescape(self.servidor.ver(f"/investigaciones/{numero}").texto)
        self.assertIn(c["explicacion"], panel)
        self.assertIn("mismo autor", panel)

    def test_sin_descripcion_no_se_sabe_que_enlaza(self):
        sin = fuente(2)
        del sin["info"]["description"]
        [c] = self.contar(self.recogida(fuente(1), sin), consenso(1, 2))
        self.assertEqual(c["sin_confirmar"], 1)
        self.assertIn("enlaces", c["grupos"][1]["sin_confirmar"])

    def test_no_encontrar_relacion_no_se_presenta_como_prueba(self):
        numero = self.recogida(fuente(1), fuente(2), fuente(3))
        [c] = self.contar(numero, consenso(1, 2, 3))
        self.assertEqual((c["origenes"], c["sin_confirmar"]), (3, 0))
        self.assertIn("Hasta 3", c["explicacion"])
        self.assertIn("no demuestra", c["explicacion"])
        panel = html.unescape(self.servidor.ver(f"/investigaciones/{numero}").texto)
        self.assertRegex(panel, r"3 menciones")
        self.assertIn(c["explicacion"], panel)


class DatosAnteriores(Origenes):
    def test_una_base_de_datos_de_la_version_anterior_sigue_sirviendo(self):
        """Quita lo que añadió esta versión, como si se hubiera guardado con la anterior."""
        numero = self.recogida(fuente(1, DISTINTOS[0]), fuente(2, DISTINTOS[0]), fuente(3, DISTINTOS[1]))
        cerrado = self.recogida(fuente(1), fuente(2))
        self.contar(cerrado, consenso(1, 2))
        self.servidor.parar()
        with contextlib.closing(sqlite3.connect(self.servidor.datos / "teselarify.db")) as db, db:
            db.execute("ALTER TABLE fuentes DROP COLUMN enlaces")
            db.execute("ALTER TABLE fuentes DROP COLUMN huella")
            [viejo] = db.execute("SELECT contenido FROM informes").fetchone()
            viejo = json.loads(viejo)
            del viejo["consenso"][0]["recuento"], viejo["origenes_comunes"]
            db.execute("UPDATE informes SET contenido = ?", [json.dumps(viejo)])
            db.execute("PRAGMA user_version = 3")
        self.servidor.arrancar()
        self.assertIn("anterior al recuento", self.servidor.ver(f"/investigaciones/{cerrado}").texto)
        [c] = self.contar(numero, consenso(1, 2, 3))
        self.assertEqual(self.grupos(c), [[1, 2], [3]])
        self.assertEqual(c["sin_confirmar"], 2)


if __name__ == "__main__":
    unittest.main()
