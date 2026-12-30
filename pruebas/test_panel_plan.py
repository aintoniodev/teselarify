"""El formulario del panel para crear, corregir, estimar e iniciar un plan."""

import html
import html.parser
import unittest
import urllib.parse

from arnes import PruebaConServidor, video

ENLACE = "https://www.youtube.com/watch?v=aaaaaaaaaa1"


class Lector(html.parser.HTMLParser):
    """Lee un formulario como lo enviaría el navegador."""

    def __init__(self, texto):
        super().__init__()
        self.campos, self.area = [], None
        self.feed(texto)

    def handle_starttag(self, etiqueta, atributos):
        a = dict(atributos)
        if etiqueta == "input" and (a.get("type") not in ("checkbox", "radio") or "checked" in a):
            self.campos.append((a["name"], a.get("value", "")))
        elif etiqueta == "textarea":
            self.area = [a["name"], ""]

    def handle_data(self, datos):
        if self.area:
            self.area[1] += datos

    def handle_endtag(self, etiqueta):
        if etiqueta == "textarea":
            self.campos.append(tuple(self.area))
            self.area = None


class ConFormulario(PruebaConServidor):
    def formulario(self, ruta="/planes/nuevo"):
        r = self.servidor.ver(ruta)
        self.assertEqual(r.estado, 200, r.texto)
        return dict(Lector(r.texto).campos)

    def enviar(self, ruta, campos, accion="guardar", **cabeceras):
        cuerpo = urllib.parse.urlencode([*campos.items(), ("accion", accion)]).encode()
        cabeceras = {"Content-Type": "application/x-www-form-urlencoded", **cabeceras}
        return self.servidor.pedir("POST", ruta, cuerpo=cuerpo, cabeceras=cabeceras)

    def guardar(self, ruta, campos, accion="guardar"):
        r = self.enviar(ruta, campos, accion)
        self.assertEqual(r.estado, 303, r.texto)
        destino = r.cabeceras["Location"]
        return destino, int(destino.rsplit("/", 1)[1])

    def plan(self, numero):
        return self.servidor.usar("estimar_investigacion", id=numero)


class Formulario(ConFormulario):
    def test_crea_un_plan_con_todos_los_campos_lo_corrige_y_lo_inicia(self):
        self.servidor.programas.youtube([video(f"aaaaaaaaaa{n}") for n in range(1, 10)] + [video("aaaaaaaaa10")])
        campos = self.formulario()
        self.assertEqual((campos["profundidad"], campos["antiguedad"], campos["max_fuentes"]), ("normal", "30d", ""))
        self.assertEqual([c for c in campos if c.startswith("usar-")], ["usar-tiktok", "usar-instagram", "usar-x", "usar-papers", "usar-youtube"])
        del campos["usar-tiktok"], campos["usar-instagram"], campos["usar-x"], campos["usar-papers"]
        campos |= {
            "tema": "Baterías & <sodio> + 100 %",
            "objetivo": "Una línea\r\ny otra",
            "profundidad": "rapida",
            "max_fuentes": "12",
            "antiguedad": "90d",
            "orden": "recientes",
            "idioma_fuentes": "es",
            "idioma": "en",
            "interaccion_minima": "5",
            "videos": "0",
            "cuota_agotada": "esperar",
            "excluidos": "cripto\r\n\r\n\"trading\" fácil",
            "enlaces": ENLACE,
            "usar-youtube": "si",
            "motivo-youtube": "Hay análisis",
            "busquedas-youtube": "sodium battery\r\nbatería sodio",
            "cuentas-youtube": "@ana\r\nblas",
        }
        destino, numero = self.guardar("/planes", campos)
        self.assertEqual(destino, f"/planes/{numero}")
        p = self.plan(numero)
        self.assertEqual((p["estado"], p["tema"]), ("planificada", campos["tema"]))
        esperado = {
            "profundidad": "rapida",
            "max_fuentes": 12,
            "antiguedad": "90d",
            "orden": "recientes",
            "idioma_fuentes": "es",
            "idioma": "en",
            "interaccion_minima": 5,
            "videos": 0,
            "cuota_agotada": "esperar",
            "excluidos": ["cripto", '"trading" fácil'],
            "enlaces": [ENLACE],
            "canales": ["youtube"],
            "cuentas": [{"canal": "youtube", "cuenta": "ana"}, {"canal": "youtube", "cuenta": "blas"}],
        }
        peticion = p["peticion"]
        # La primera vez, la cuenta se guarda como se escribió.
        peticion["cuentas"] = [{**c, "cuenta": c["cuenta"].lstrip("@")} for c in peticion["cuentas"]]
        self.assertEqual({k: peticion[k] for k in esperado}, esperado)
        self.assertEqual(peticion["objetivo"].splitlines(), ["Una línea", "y otra"])
        self.assertEqual(
            peticion["por_canal"],
            [{"canal": "youtube", "motivo": "Hay análisis", "fuentes": None, "busquedas": ["sodium battery", "batería sodio"]}],
        )

        # Guardar otra vez lo que enseña el panel no cambia nada.
        self.assertEqual(self.servidor.ver(f"/investigaciones/{numero}").cabeceras["Location"], destino)
        self.guardar(destino, self.formulario(destino))
        self.assertEqual(self.plan(numero)["peticion"], peticion)

        campos = self.formulario(destino)
        campos |= {"max_fuentes": "", "fuentes-youtube": "10", "enlaces": "", "cuentas-youtube": "", "excluidos": "", "orden": "relevancia"}
        self.assertEqual(self.guardar(destino, campos, "iniciar"), (f"/investigaciones/{numero}", numero))
        i = self.servidor.esperar_estado(numero, "redactando")
        self.assertEqual((i["max_fuentes"], i["fuentes"]), (10, 10))
        # Ya iniciado, su plan no se cambia.
        self.assertEqual(self.servidor.ver(destino).cabeceras["Location"], f"/investigaciones/{numero}")
        r = self.enviar(destino, campos)
        self.assertEqual(r.estado, 422)
        self.assertIn("ya no se puede cambiar", r.texto)

    def test_lo_que_no_se_toca_de_un_plan_de_un_agente_se_conserva(self):
        plan = self.servidor.usar(
            "planificar_investigacion",
            tema="Sodio",
            canales=["x", "youtube", "tiktok"],
            por_canal=[
                {"canal": "youtube", "motivo": 'Con "comillas" y <b>', "fuentes": 30, "busquedas": ["a", "b"]},
                {"canal": "x", "motivo": "Por si acaso", "fuentes": 5},
            ],
            cuentas=[{"canal": "tiktok", "cuenta": "ana"}],
            videos=7,
        )
        ruta = f"/planes/{plan['id']}"
        self.guardar(ruta, self.formulario(ruta))
        antes, despues = plan["peticion"], self.plan(plan["id"])["peticion"]
        for p in (antes, despues):
            p["por_canal"] = {c.pop("canal"): c for c in p["por_canal"]}
        self.assertEqual(despues["por_canal"].pop("tiktok"), {"motivo": "", "fuentes": None, "busquedas": []})
        self.assertEqual(despues, antes)

    def test_si_algo_no_vale_vuelve_con_lo_escrito_y_no_guarda(self):
        malo = '"><script>alert(1)</script>'
        for cambios, motivo in [
            ({"tema": "  "}, "Falta el tema"),
            ({"max_fuentes": "muchas"}, "El total de fuentes tiene que ser un número"),
            ({"max_fuentes": "1001"}, "entre 10 y 1000"),
            ({"fuentes-youtube": "99999999999999999999"}, "Las fuentes de YouTube"),
            ({"enlaces": f"https://malo.example/{malo}"}, "dominio"),
            ({"usar-tiktok": "si", "cuentas-tiktok": malo}, "no es un nombre de cuenta"),
            ({f"usar-{malo}": "si"}, "No existe el canal"),
            ({"profundidad": malo}, "profundidad"),
        ]:
            with self.subTest(motivo=motivo):
                campos = {**self.formulario(), "tema": "Sodio", "objetivo": f"</textarea>{malo}", **cambios}
                r = self.enviar("/planes", campos)
                self.assertEqual(r.estado, 422, r.texto)
                self.assertIn(motivo, html.unescape(r.texto))
                self.assertNotIn("<script>alert", r.texto)
                leido = dict(Lector(r.texto).campos)
                for campo in ("tema", "objetivo", "max_fuentes", "enlaces"):
                    self.assertEqual(leido[campo], campos[campo].strip())
        sin_canales = {k: v for k, v in self.formulario().items() if not k.startswith("usar-")}
        self.assertIn("al menos un canal", self.enviar("/planes", {**sin_canales, "tema": "x"}).texto)
        self.assertEqual(self.servidor.ver("/api/investigaciones").json, {"investigaciones": []})

    def test_rechaza_otra_web_y_lo_que_no_existe(self):
        campos = {**self.formulario(), "tema": "Sodio"}
        self.assertEqual(self.enviar("/planes", campos, Origin="https://malo.example").estado, 403)
        self.assertEqual(self.enviar("/planes/99", campos).estado, 404)
        self.assertEqual(self.servidor.ver("/planes/99").estado, 404)
        self.assertEqual(self.servidor.pedir("POST", "/planes", cuerpo=b"tema=%ZZ").estado, 400)
        self.assertEqual(self.servidor.ver("/api/investigaciones").json, {"investigaciones": []})

    def test_se_puede_descartar(self):
        _, numero = self.guardar("/planes", {**self.formulario(), "tema": "Sodio"})
        self.assertEqual(self.servidor.pedir("POST", f"/investigaciones/{numero}/cancelar", cuerpo=b"").estado, 303)
        self.assertIn("Cancelada", self.servidor.ver(f"/investigaciones/{numero}").texto)


if __name__ == "__main__":
    unittest.main()
