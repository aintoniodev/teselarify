"""El panel en un navegador de verdad: todas las páginas, los dos temas, un móvil y el avance en directo."""

import unittest

from arnes import esperar_a, video
from navegador import CHROMIUM, Navegador
from test_guia import guia, leccion
from test_informe import SODIO, Informes, informe
from test_lanzar import CAMPOS_DE_PLAN, ESPERAR, ConAgentes, usar
from test_rondas import PREGUNTAS, ConRondas

# Textos que no llegan a AA: 4,5 a 1, o 3 a 1 si son grandes.
CONTRASTE = r"""
const lienzo = document.createElement("canvas").getContext("2d", { willReadFrequently: true });
const rgb = (c) => { lienzo.clearRect(0, 0, 1, 1); lienzo.fillStyle = c; lienzo.fillRect(0, 0, 1, 1); return [...lienzo.getImageData(0, 0, 1, 1).data]; };
const luz = (c) => { const [r, g, b] = c.map((v) => (v /= 255) <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4); return .2126 * r + .7152 * g + .0722 * b; };
const malos = new Set(), pase = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
for (let n = pase.nextNode(); n; n = pase.nextNode()) {
  const e = n.parentElement;
  if (!n.data.trim() || !e.checkVisibility({ visibilityProperty: true }) || e.closest("option, .solo-lectores, .saltar")) continue;
  let fondo = e;
  while (fondo && rgb(getComputedStyle(fondo).backgroundColor)[3] === 0) fondo = fondo.parentElement;
  const estilo = getComputedStyle(e), tinta = rgb(estilo.color);
  if (tinta[3] === 0) continue;
  const [a, b] = [luz(tinta), luz(rgb(getComputedStyle(fondo ?? document.body).backgroundColor))].sort((x, y) => y - x);
  const grande = parseFloat(estilo.fontSize) >= 24 || (parseFloat(estilo.fontSize) >= 18.66 && estilo.fontWeight >= 700);
  if ((a + .05) / (b + .05) < (grande ? 3 : 4.5)) malos.add(`${e.tagName}.${e.className}: ${n.data.trim().slice(0, 40)}`);
}
return [...malos];
"""
SIN_NOMBRE = """return [...document.querySelectorAll("a, button, input:not([type=hidden]), select, textarea")]
  .filter((e) => !e.closest("[hidden]") && !(e.labels?.length || e.textContent.trim() || e.getAttribute("aria-label"))).map((e) => e.outerHTML)"""


@unittest.skipUnless(CHROMIUM, "falta Chromium")
class ConNavegador(Informes):
    def setUp(self):
        super().setUp()
        self.n = Navegador()
        self.addCleanup(self.n.__exit__)
        self.base = f"http://{self.servidor.anfitrion}"

    def ir(self, ruta):
        self.n.ir(self.base + ruta)


class Paginas(ConAgentes, ConNavegador):
    def llenar(self):
        """Una investigación con informe y guía, un plan y un estudio."""
        numero = self.recogida(objetivo="Decidir si compensa\npara una casa")
        self.servidor.usar("entregar_informe", id=numero, **informe())
        corta = guia(idea_central={"texto": "Compensa.", "citas": [SODIO]}, lecciones=[leccion(1, citas=[SODIO])], por_que_menos="Es corta.", cifras=[], trampas=[])
        self.servidor.usar("entregar_guia", id=numero, numero=1, **corta)
        plan = self.servidor.usar("planificar_investigacion", tema="Un plan", canales=["youtube", "x", "papers"])["id"]
        estudio = self.servidor.usar("estudiar_url", url="https://www.youtube.com/watch?v=aaaaaaaaaa1")["id"]
        self.servidor.esperar_estado(estudio, "completa", segundos=40)
        suya = f"/investigaciones/{numero}"
        return [
            "/", "/investigaciones", "/investigaciones?texto=nada", "/planes/nuevo", f"/planes/{plan}", suya, f"{suya}/fuentes", f"{suya}/fuentes/1?cita=1",
            f"{suya}/fuentes/1/guia", f"{suya}/fuentes/2/guia", f"/investigaciones/{estudio}", "/buscar?q=sodio", "/buscar?q=%3F", "/programas", "/investigaciones/99", "/no-hay-nada",
        ]

    def test_cada_pagina_se_lee_en_movil_y_en_los_dos_temas(self):
        self.revisar(["/", *self.llenar()])

    def revisar(self, rutas):
        for tema in ("light", "dark"):
            for ancho in (380, 1440):
                self.n.pestana(ancho, tema=tema)
                for ruta in rutas:
                    with self.subTest(ruta=ruta, tema=tema, ancho=ancho):
                        self.ir(ruta)
                        self.assertLessEqual(self.n.js("return document.documentElement.scrollWidth"), ancho)
                        self.assertEqual(self.n.js(CONTRASTE), [])
                        self.assertEqual(self.n.js(SIN_NOMBRE), [])
                        self.assertEqual(self.n.js("return document.querySelectorAll('h1').length"), 1)
                        self.assertIn("Archivo Ancha", self.n.js("await document.fonts.ready; return [...document.fonts].filter((f) => f.status === 'loaded').map((f) => f.family)"))
                        self.assertEqual([q for q in self.n.quejas() if "404" not in q], [])
                        self.assertEqual([p for p in self.n.peticiones() if not p.startswith(self.base + "/")], [])

    def test_los_encargos_a_un_agente_se_leen_igual(self):
        numero = self.recogida()
        suya = f"/investigaciones/{numero}"
        guia = f"{suya}/fuentes/1/guia"
        self.enviar(guia)
        # Sin sesión: el fallo, cómo arreglarlo y los botones para repetirlo.
        self.agente(sesion="no")
        self.encargar(f"{suya}/agente")
        self.esperar_pagina(suya, "claude auth login")
        self.encargar("/planes", accion="proponer", **CAMPOS_DE_PLAN)
        self.esperar_pagina("/planes/2", "claude auth login")
        self.revisar([suya, guia, "/planes/2"])
        # Uno trabajando y los demás esperando su turno.
        self.agente([usar("leer_fuente", id=numero, numero=1), ESPERAR])
        self.encargar(f"{suya}/agente")
        self.encargar(f"{guia}/agente")
        self.encargar("/planes/2", accion="todo", **CAMPOS_DE_PLAN)
        self.esperar_pagina(suya, "leer_fuente ×1")
        self.revisar([suya, guia, "/planes/2"])

    def test_las_rondas_y_las_preguntas_se_leen_igual(self):
        ConRondas.con_busquedas(self)
        numero = self.recogida()
        suya = f"/investigaciones/{numero}"
        self.servidor.usar("entregar_informe", id=numero, **informe(preguntas=PREGUNTAS))
        canal = {"canal": "youtube", "fuentes": 2, "busquedas": ["nada"]}
        self.servidor.usar("ampliar_investigacion", id=numero, motivo="¿Cuánto dura?", por_canal=[canal])
        self.servidor.esperar_estado(numero, "completa")
        self.revisar([suya, f"{suya}/rondas/nueva?motivo=Una+duda&busqueda=sodio"])
        self.servidor.usar("ampliar_investigacion", id=numero, motivo="¿Cuánto dura?", por_canal=[{**canal, "busquedas": ["ciclos sodio"]}])
        self.servidor.esperar_estado(numero, "redactando")
        self.revisar([suya])
        self.servidor.usar("entregar_informe", id=numero, **informe(preguntas=PREGUNTAS))
        self.revisar([suya, f"{suya}/informes/1", f"{suya}/fuentes/1?cita=1&version=1"])

    def test_la_comprobacion_de_contraste_ve_un_texto_flojo(self):
        self.n.pestana(1440, tema="light")
        self.ir("/")
        self.n.js("const h = document.querySelector('h1'); h.style.color = '#b0b0b0'; h.textContent = 'flojo';")
        self.assertEqual(self.n.js(CONTRASTE), ["H1.: flojo"])

    def test_el_tema_elegido_se_recuerda_y_manda_sobre_el_del_sistema(self):
        fondo = "return getComputedStyle(document.body).backgroundColor"
        elegir = "const t = document.getElementById('apariencia'); t.value = '%s'; t.dispatchEvent(new Event('change'));"
        self.n.pestana(1440, tema="light")
        self.ir("/")
        claro = self.n.js(fondo)
        self.n.js(elegir % "oscuro")
        oscuro = self.n.js(fondo)
        self.assertNotEqual(claro, oscuro)
        self.ir("/buscar")
        self.assertEqual((self.n.js(fondo), self.n.js("return document.getElementById('apariencia').value")), (oscuro, "oscuro"))
        self.n.js(elegir % "sistema")
        self.ir("/")
        self.assertEqual(self.n.js(fondo), claro)

    def test_una_sugerencia_se_abre_con_el_teclado_y_solo_rellena_el_plan(self):
        self.llenar()
        self.n.pestana(390)
        self.ir("/")
        self.n.js("document.querySelector('a[href^=\"/planes/nuevo?\"]').focus()")
        self.assertNotEqual(self.n.js("return getComputedStyle(document.activeElement).outlineStyle"), "none")
        self.n.sucesos.clear()
        self.n.pedir("Input.dispatchKeyEvent", type="keyDown", key="Enter", code="Enter", windowsVirtualKeyCode=13, text="\r")
        self.n.cargar()
        self.assertEqual(self.n.js("return [...document.querySelectorAll('.plan [name=tema], .plan [name=objetivo]')].map((e) => e.value)"), ["Reciclaje del sodio", "Ninguna fuente lo trata"])
        self.assertEqual(len(self.servidor.ver("/api/investigaciones").json["investigaciones"]), 3)

    def test_llegar_a_una_cita_plegada_la_despliega(self):
        self.llenar()
        self.n.pestana(1440)
        self.ir("/investigaciones/1#cita-9")
        self.assertTrue(self.n.js("return document.getElementById('cita-9').checkVisibility()"))
        self.assertTrue(self.n.js("document.getElementById('abrir-citas').click(); return [...document.querySelectorAll('details.plegadas')].every((d) => d.open)"))


class EnDirecto(ConNavegador):
    def preparar(self):
        self.servidor.programas.youtube([video(f"aaaaaaaaaa{n}", f"Vídeo {n}") for n in range(1, 10)] + [video("aaaaaaaaa10")])

    def esperar(self, codigo, segundos=20):
        self.assertTrue(esperar_a(lambda: self.n.js(f"return {codigo}"), segundos), codigo)

    def test_el_avance_no_quita_el_foco_ni_lo_escrito_ni_la_posicion(self):
        self.servidor.programas.retener("aaaaaaaaaa3")
        self.servidor.programas.retener("aaaaaaaaaa6")
        numero = self.servidor.investigar(max_fuentes=10)
        self.servidor.esperar_estado(numero, "recogiendo")
        self.n.pestana(390, alto=500)
        self.ir("/")
        self.esperar("document.querySelector('.lista').textContent.includes('2 de 10 fuentes')")
        self.n.js("window.misma = document.querySelector('main'); const t = document.getElementById('tema'); t.focus({preventScroll: true}); t.value = 'A medio escribir'; t.setSelectionRange(2, 4); scrollTo(0, 300);")
        self.servidor.programas.soltar("aaaaaaaaaa3")
        self.esperar("document.querySelector('.lista').textContent.includes('5 de 10 fuentes')")
        estado = "const t = document.activeElement; return [t.id, t.value, t.selectionStart, t.selectionEnd, scrollY, window.misma === document.querySelector('main')]"
        self.assertEqual(self.n.js(estado), ["tema", "A medio escribir", 2, 4, 300, True])

        # En su página, lo desplegado y lo que tiene el foco.
        self.ir(f"/investigaciones/{numero}")
        self.n.js("""const d = document.createElement('details'); d.id = 'x'; d.innerHTML = '<summary>x</summary>'; document.querySelector('main').append(d);
            document.querySelector('form button').focus({preventScroll: true}); scrollTo(0, 200); window.boton = document.activeElement""")
        self.servidor.programas.soltar("aaaaaaaaaa6")
        self.esperar("!document.querySelector('[data-en-marcha=\"si\"]')")
        self.assertIn("10 de 10 fuentes", self.n.js("return document.querySelector('main').textContent"))
        # Sigue pudiéndose cancelar: el botón es el mismo.
        self.assertEqual(self.n.js("return [document.activeElement === window.boton, window.boton.isConnected, scrollY]"), [True, True, 200])

    def test_lo_desplegado_sigue_desplegado(self):
        self.servidor.programas.youtube([video("aaaaaaaaaa1")])
        numero = self.servidor.investigar(max_fuentes=10)
        self.servidor.esperar_estado(numero, "redactando")
        self.n.pestana(1440)
        self.ir(f"/investigaciones/{numero}")
        # Las dos versiones de una página, la que se ve y la que llega, pasan por la misma función.
        r = self.n.js("""const de = (t) => new DOMParser().parseFromString('<main>' + t + '</main>', 'text/html').querySelector('main');
            const main = document.querySelector('main');
            main.replaceChildren(...de('<p>uno</p><details><summary>s</summary>dentro</details><ul><li data-clave="1"><a href="/1">a</a></li></ul><form action="/f"><textarea></textarea></form>').childNodes);
            const [d, a, t] = ['details', 'li a', 'textarea'].map((s) => main.querySelector(s));
            d.open = true; a.focus(); t.value = 'escrito';
            igualar(main, de('<p>dos</p><p class="aviso">nuevo</p><details><summary>s</summary>otra cosa</details><ul><li data-clave="2"><a href="/2">b</a></li><li data-clave="1"><a href="/1">a</a></li></ul><form action="/f"><textarea></textarea></form>'));
            return [d.open, d.isConnected, document.activeElement === a, a.getAttribute('href'), t.isConnected && t.value, main.textContent.replace(/\\s+/g, ' ')];""")
        self.assertEqual(r, [True, True, True, "/1", "escrito", "dosnuevosotra cosaba"])

    def test_avisa_si_el_servidor_deja_de_contestar_y_se_repone_solo(self):
        self.servidor.programas.retener("aaaaaaaaaa1")
        self.servidor.investigar(max_fuentes=10)
        self.n.pestana(390)
        self.ir("/")
        self.n.js("window.suyo = window.fetch; window.fetch = () => Promise.reject(new Error('sin red'))")
        self.esperar("document.getElementById('avisos').textContent.includes('No se puede leer el avance')")
        self.n.js("window.fetch = window.suyo")
        self.esperar("document.getElementById('avisos').textContent === ''")
        self.servidor.programas.soltar("aaaaaaaaaa1")


if __name__ == "__main__":
    unittest.main()
