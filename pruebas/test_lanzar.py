"""Encargar algo a Claude Code o a Codex desde el panel, con los dos programas falsos."""

import json
import pathlib
import re
import shlex
import signal
import sys
import unittest
import urllib.parse

from arnes import RAIZ, Servidor, esperar_a
from guardar_base import INFORME, VIDEOS
from test_guia import Guias, guia
from test_informe import Informes, informe


def usar(nombre, **args):
    return {"hacer": "usar", "nombre": nombre, "args": args}


def decir(**evento):
    return {"hacer": "decir", "evento": evento}


LISTAR = {"hacer": "listar"}
NIETO = {"hacer": "nieto"}
ESPERAR = {"hacer": "esperar", "archivo": "seguir"}


CAMPOS_DE_PLAN = {"tema": "Baterías de sodio", "profundidad": "normal", "max_fuentes": "10", "antiguedad": "30d", "orden": "relevancia", "idioma": "es", "cuota_agotada": "terminar", "usar-youtube": "si"}


def vivo(pid):
    try:
        return pathlib.Path(f"/proc/{pid}/stat").read_text().split(")")[1].split()[0] != "Z"
    except (FileNotFoundError, ProcessLookupError):
        return False


class ConAgentes:
    """Se mezcla con una clase que ya sabe recoger fuentes."""

    @property
    def carpeta(self):
        return self.servidor.programas.carpeta

    def agente(self, *intentos, programa="claude", **resto):
        (self.carpeta / f"guion-{programa}.json").write_text(json.dumps({"pasos": intentos or [[]], **resto}))
        orden = shlex.join([sys.executable, "-I", str(RAIZ / "pruebas" / "agente_falso.py"), str(self.carpeta), programa])
        self.servidor.programas.poner(programa, f'exec {orden} "$@"\n')

    def apuntes(self, clave):
        ruta = self.carpeta / "agentes.jsonl"
        lineas = [json.loads(x) for x in ruta.read_text().splitlines()] if ruta.exists() else []
        return [x for x in lineas if clave in x]

    def enviar(self, ruta, **campos):
        r = self.servidor.pedir(
            "POST", ruta, urllib.parse.urlencode(campos).encode(),
            {"Content-Type": "application/x-www-form-urlencoded", "Origin": f"http://{self.servidor.anfitrion}"},
        )
        return r

    def encargar(self, ruta, programa="claude", **campos):
        r = self.enviar(ruta, programa=programa, **campos)
        self.assertEqual(r.estado, 303, r.texto)
        return r.cabeceras["Location"]

    def esperar_pagina(self, ruta, texto, segundos=20):
        visto = []

        def esta():
            visto[:] = [self.servidor.ver(ruta).texto]
            return texto in visto[0]

        self.assertTrue(esperar_a(esta, segundos), f"no sale «{texto}» en {visto[0]}")
        return visto[0]

    def seguir(self):
        (self.carpeta / "seguir").touch()


class LanzarInforme(ConAgentes, Informes):
    def test_redacta_el_informe_de_lo_ya_recogido(self):
        numero = self.recogida()
        self.agente([LISTAR, usar("leer_fuente", id=numero, numero=1), usar("entregar_informe", id=numero, **informe())])
        ruta = f"/investigaciones/{numero}"
        self.assertIn(f'action="{ruta}/agente"', self.servidor.ver(ruta).texto)
        self.assertEqual(self.encargar(f"{ruta}/agente"), ruta)
        self.servidor.esperar_estado(numero, "completa")
        pagina = self.esperar_pagina(ruta, "Hecho por Claude Code")
        self.assertIn("leer_fuente ×1, entregar_informe ×1", pagina)
        self.assertIn("Tokens: 1100 leídos y 42 escritos", pagina)
        # Con el informe hecho, el único encargo que queda es cambiarlo por otro.
        self.assertNotIn("Redactar el informe", pagina)
        self.assertEqual(pagina.count(f'action="{ruta}/agente"'), pagina.split("Redactar de nuevo</h2>")[1].count(f'action="{ruta}/agente"'))
        self.assertEqual(
            sorted(self.apuntes("herramientas")[0]["herramientas"]),
            sorted(["consultar_investigacion", "listar_fuentes", "leer_fuente", "leer_paper_entero", "leer_tablas", "leer_notas_de_video", "buscar", "explorar_fuentes", "entregar_informe"]),
        )

    def test_redactar_de_nuevo_conserva_el_informe_hasta_que_hay_otro(self):
        numero = self.recogida()
        ruta = f"/investigaciones/{numero}"
        self.servidor.usar("entregar_informe", id=numero, **informe())
        nuevo = informe(veredicto={"texto": "Esta vez gana el litio.", "citas": informe()["veredicto"]["citas"]})
        # Un reinicio con el encargo a medias no lo olvida.
        self.agente([ESPERAR], [usar("entregar_informe", id=numero, **{**nuevo, "acciones": []}), usar("entregar_informe", id=numero, **nuevo)])
        self.assertIn("Redactar de nuevo", self.servidor.ver(ruta).texto)
        self.encargar(f"{ruta}/agente")
        self.assertTrue(esperar_a(lambda: self.apuntes("pid"), 15))
        self.assertIn("El sodio compensa si importa el precio.", self.servidor.ver(ruta).texto)
        self.servidor.parar()
        self.servidor.arrancar()
        pagina = self.esperar_pagina(ruta, "Hecho por Claude Code", 30)
        self.assertIn("Esta vez gana el litio.", pagina)
        self.assertNotIn("El sodio compensa si importa el precio.", pagina)
        self.assertEqual(self.servidor.usar("consultar_investigacion", id=numero)["estado"], "completa")

    def test_codex_tambien_redacta_y_no_conserva_ninguna_herramienta_suya(self):
        numero = self.recogida()
        self.agente([usar("entregar_informe", id=numero, **informe())], programa="codex")
        self.encargar(f"/investigaciones/{numero}/agente", "codex")
        self.servidor.esperar_estado(numero, "completa")
        inicio = self.apuntes("args")[0]
        args = inicio["args"]
        self.assertEqual([args[i + 1] for i, a in enumerate(args) if a == "--disable"], ["shell_tool", "unified_exec"])
        for ajuste in ['approval_policy="never"', 'default_permissions="nada"', "permissions.nada.network.enabled=false", "mcp_servers.teselarify.required=true"]:
            self.assertIn(ajuste, args)
        for opcion in ["--ignore-user-config", "--ignore-rules", "--ephemeral", "--no-subagents"]:
            self.assertIn(opcion, args)
        self.assertEqual(args[args.index("--web-search") + 1], "disabled")
        self.assertEqual(
            inicio["catalogo"],
            {"models": [{"slug": "gpt-falso", "visibility": "list", "apply_patch_tool_type": None, "experimental_supported_tools": [], "multi_agent_version": None}]},
        )
        self.assertFalse([a for a in args if "bypass" in a or "danger" in a])

    def test_el_agente_se_inicia_encerrado_y_sin_claves(self):
        numero = self.recogida()
        self.agente([usar("entregar_informe", id=numero, **informe())])
        self.encargar(f"/investigaciones/{numero}/agente")
        self.servidor.esperar_estado(numero, "completa")
        inicio = self.apuntes("args")[0]
        args = inicio["args"]
        self.assertEqual(args[args.index("--tools") + 1], "")
        self.assertEqual(args[args.index("--setting-sources") + 1], "")
        self.assertEqual(args[args.index("--permission-mode") + 1], "dontAsk")
        for opcion in ["--restricted", "--strict-mcp-config", "--disable-slash-commands", "--no-session-persistence"]:
            self.assertIn(opcion, args)
        permitidas = args[args.index("--allowedTools") + 1].split(",")
        self.assertIn("mcp__teselarify__entregar_informe", permitidas)
        self.assertTrue(all(p.startswith("mcp__teselarify__") for p in permitidas))
        self.assertFalse([a for a in args if "dangerously" in a or "bypass" in a])
        entorno = inicio["entorno"]
        for nombre in ["ANTHROPIC_API_KEY", "ANTHROPIC_BASE_URL", "OPENAI_API_KEY", "CODEX_API_KEY", "GEMINI_API_KEY", "NODE_OPTIONS", "SECRETO_DEL_USUARIO"]:
            self.assertNotIn(nombre, entorno)
        self.assertEqual(entorno["CLAUDE_CODE_DISABLE_AUTO_MEMORY"], "1")
        self.assertEqual(inicio["archivos"], [])
        # La credencial solo va en el entorno.
        clave = entorno["TESELARIFY_ENCARGO"]
        self.assertGreaterEqual(len(clave), 64)
        self.assertNotIn(clave, json.dumps(args) + inicio["encargo"])
        self.servidor.parar()
        self.assertNotIn(clave, self.servidor.errores())
        for archivo in self.servidor.datos.rglob("*"):
            if archivo.is_file():
                self.assertNotIn(clave.encode(), archivo.read_bytes(), archivo)

    def preparar(self):
        super().preparar()
        claves = ["ANTHROPIC_API_KEY", "ANTHROPIC_BASE_URL", "OPENAI_API_KEY", "CODEX_API_KEY", "GEMINI_API_KEY", "NODE_OPTIONS", "SECRETO_DEL_USUARIO"]
        self.servidor.cambios.update({c: "inventada" for c in claves})

    def test_la_credencial_solo_vale_para_su_encargo_y_caduca(self):
        otra = self.recogida()
        numero = self.recogida()
        intentos = [
            usar("cancelar_investigacion", id=otra),
            usar("iniciar_investigacion", tema="Otra cosa"),
            usar("comprobar_programas"),
            usar("listar_investigaciones"),
            usar("entregar_informe", id=otra, **informe()),
            usar("leer_fuente", id=otra, numero=1),
            usar("listar_fuentes"),
            usar("entregar_guia", id=numero, numero=1),
        ]
        self.agente([*intentos, usar("buscar", texto="sodio", investigacion=otra), usar("entregar_informe", id=numero, **informe()), usar("leer_fuente", id=numero, numero=1), ESPERAR])
        antes = len(self.servidor.usar("listar_investigaciones")["investigaciones"])
        self.encargar(f"/investigaciones/{numero}/agente")
        self.servidor.esperar_estado(numero, "completa")
        self.assertTrue(esperar_a(lambda: len(self.apuntes("usado")) == 11, 15))
        # Una herramienta que no está en su lista ni siquiera existe para él.
        respuestas = [x["respuesta"].get("result", {"isError": "error" in x["respuesta"]}) for x in self.apuntes("usado")]
        for r in respuestas[:8]:
            self.assertTrue(r.get("isError"), r)
        # Buscar funciona, pero solo en la suya.
        hallado = json.loads(respuestas[8]["content"][0]["text"])
        self.assertGreater(hallado["total"], 0)
        self.assertEqual({r["investigacion"] for r in hallado["resultados"]}, {numero})
        self.assertTrue(respuestas[10]["isError"])
        self.assertEqual(self.servidor.usar("consultar_investigacion", id=otra)["estado"], "redactando")
        self.assertEqual(len(self.servidor.usar("listar_investigaciones")["investigaciones"]), antes)

        clave = self.apuntes("args")[0]["entorno"]["TESELARIFY_ENCARGO"]
        mensaje = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/list"}).encode()
        pedir = lambda **c: self.servidor.pedir("POST", "/mcp/encargo", mensaje, {"Content-Type": "application/json", **c}).estado
        self.assertEqual(pedir(**{"X-Teselarify-Encargo": clave}), 200)
        self.assertEqual(pedir(), 403)
        self.assertEqual(pedir(**{"X-Teselarify-Encargo": "0" * 64}), 403)
        self.seguir()
        self.esperar_pagina(f"/investigaciones/{numero}", "Hecho por")
        self.assertEqual(pedir(**{"X-Teselarify-Encargo": clave}), 403)

    def test_cancelar_acaba_con_el_agente_y_con_lo_que_haya_iniciado(self):
        for como in ["agente", "investigación"]:
            with self.subTest(como):
                numero = self.recogida()
                self.agente([NIETO, ESPERAR])
                antes = len(self.apuntes("nieto"))
                ruta = f"/investigaciones/{numero}"
                self.encargar(f"{ruta}/agente")
                self.assertTrue(esperar_a(lambda: len(self.apuntes("nieto")) > antes, 15))
                pagina = self.esperar_pagina(ruta, "Detener al agente")
                self.assertIn('data-en-marcha="si"', pagina)
                boton = re.search(r'action="(/agentes/\d+/cancelar)"', pagina).group(1)
                r = self.enviar(boton if como == "agente" else f"{ruta}/cancelar")
                self.assertEqual((r.estado, r.cabeceras["Location"]), (303, ruta))
                pids = [self.apuntes("pid")[-1]["pid"], self.apuntes("nieto")[-1]["nieto"]]
                self.assertTrue(esperar_a(lambda: not any(map(vivo, pids)), 10), pids)
                self.assertIn("Se detuvo a Claude Code", self.servidor.ver(ruta).texto)
                estado = self.servidor.usar("consultar_investigacion", id=numero)["estado"]
                self.assertEqual(estado, "redactando" if como == "agente" else "cancelada")

    def test_reiniciar_no_deja_agentes_y_sigue_con_el_encargo(self):
        for senal in [signal.SIGTERM, signal.SIGKILL]:
            with self.subTest(senal):
                (self.carpeta / "veces-claude").unlink(missing_ok=True)
                numero = self.recogida()
                self.agente([NIETO, ESPERAR], [usar("entregar_informe", id=numero, **informe())])
                antes = len(self.apuntes("nieto"))
                self.encargar(f"/investigaciones/{numero}/agente")
                self.assertTrue(esperar_a(lambda: len(self.apuntes("nieto")) > antes, 15))
                pids = [self.apuntes("pid")[-1]["pid"], self.apuntes("nieto")[-1]["nieto"]]
                self.servidor.parar(senal)
                if senal == signal.SIGTERM:
                    self.assertFalse(any(map(vivo, pids)))
                self.servidor.arrancar()
                self.servidor.esperar_estado(numero, "completa")
                self.assertFalse(any(map(vivo, pids)))

    def test_si_no_entrega_lo_intenta_otra_vez_y_luego_dice_por_que(self):
        numero = self.recogida()
        malo = usar("entregar_informe", id=numero, **informe(veredicto={"texto": "x", "citas": [{"fuente": 1, "texto": "esto no lo dice nadie nunca"}]}))
        self.agente([malo])
        ruta = f"/investigaciones/{numero}"
        self.encargar(f"{ruta}/agente")
        pagina = self.esperar_pagina(ruta, "terminó sin entregar nada que valga")
        self.assertIn("le rechazó 1 entrega con errores", pagina)
        self.assertEqual(len(self.apuntes("args")), 2)
        self.assertIn("Un intento anterior terminó sin entregar", self.apuntes("args")[1]["encargo"])
        # Se puede encargar otra vez.
        self.agente([usar("entregar_informe", id=numero, **informe())])
        self.encargar(f"{ruta}/agente")
        self.servidor.esperar_estado(numero, "completa")

    def test_si_otro_entrega_el_informe_se_detiene_el_del_panel(self):
        numero = self.recogida()
        self.agente([ESPERAR])
        self.encargar(f"/investigaciones/{numero}/agente")
        self.assertTrue(esperar_a(lambda: self.apuntes("pid"), 15))
        self.servidor.usar("entregar_informe", id=numero, **informe())
        self.assertTrue(esperar_a(lambda: not vivo(self.apuntes("pid")[0]["pid"]), 10))
        self.assertIn("Otro agente entregó antes", self.servidor.ver(f"/investigaciones/{numero}").texto)
        self.assertEqual(len(self.apuntes("args")), 1)

    def test_cancelar_una_completa_no_detiene_al_agente_de_su_guia(self):
        numero = self.recogida()
        self.servidor.usar("entregar_informe", id=numero, **informe())
        ruta = f"/investigaciones/{numero}/fuentes/1/guia"
        self.enviar(ruta)
        self.agente([ESPERAR])
        self.encargar(f"{ruta}/agente")
        self.assertTrue(esperar_a(lambda: self.apuntes("pid"), 15))
        self.enviar(f"/investigaciones/{numero}/cancelar")
        self.assertTrue(self.servidor.herramienta("cancelar_investigacion", {"id": numero})["isError"])
        self.assertIn("Detener al agente", self.servidor.ver(ruta).texto)
        self.assertTrue(vivo(self.apuntes("pid")[0]["pid"]))

    def test_corrige_los_errores_en_el_mismo_intento(self):
        numero = self.recogida()
        malo = usar("entregar_informe", id=numero, **informe(veredicto={"texto": "x", "citas": [{"fuente": 1, "texto": "esto no lo dice nadie nunca"}]}))
        self.agente([malo, usar("entregar_informe", id=numero, **informe())])
        self.encargar(f"/investigaciones/{numero}/agente")
        self.assertIn("Entregas con errores: 1.", self.esperar_pagina(f"/investigaciones/{numero}", "Hecho por"))
        self.assertEqual(len(self.apuntes("args")), 1)

    def test_explica_como_arreglar_cada_fallo(self):
        numero = self.recogida()
        ruta = f"/investigaciones/{numero}"
        fin = {"hacer": "salir", "codigo": 1}

        def falla(texto):
            return [decir(type="result", subtype="success", is_error=True, result=texto), fin]

        casos = [
            ("claude", {"sesion": "no"}, [], "<code>claude auth login</code>", 0),
            ("claude", {"sesion": "no"}, [], "Si usas la variable CLAUDE_CONFIG_DIR, inicia Teselarify con ella", 0),
            ("claude", {"sesion": "clave"}, [], "se cobra aparte", 0),
            ("codex", {"sesion": "no"}, [], "<code>codex login</code>", 0),
            ("codex", {"sesion": "clave"}, [], "se cobra aparte", 0),
            ("claude", {}, falla("You've hit your session limit · resets 3:45pm"), "(resets 3:45pm)", 1),
            ("claude", {}, falla("There's an issue with the selected model (x). It may not exist"), "Elige otro", 1),
            ("claude", {}, [decir(type="assistant", error="authentication_failed", message={"content": []}), fin], "<code>claude auth login</code>", 1),
            ("codex", {}, [decir(type="turn.failed", error={"message": "You've hit your usage limit. Try again in 3 hours"}), fin], "https://chatgpt.com/codex/settings/usage", 1),
            ("codex", {"modelos": []}, [], "<code>codex update</code>", 0),
            ("claude", {}, [{"hacer": "errores", "texto": "<b>algo raro</b>"}, fin], "&lt;b&gt;algo raro&lt;/b&gt;", 2),
        ]
        for programa, guion, pasos, texto, veces in casos:
            with self.subTest(programa=programa, texto=texto):
                antes = len(self.apuntes("args"))
                self.agente(pasos, programa=programa, **guion)
                self.encargar(f"{ruta}/agente", programa)
                pagina = self.esperar_pagina(ruta, texto)
                self.assertIn(f'action="{ruta}/agente"', pagina)
                self.assertEqual(len(self.apuntes("args")) - antes, veces)
        self.servidor.programas.quitar("claude")
        self.encargar(f"{ruta}/agente")
        self.esperar_pagina(ruta, "Claude Code no está instalado")
        self.agente(programa="codex")
        self.encargar(f"{ruta}/agente", "codex", **{"modelo-codex": "gpt-inventado"})
        self.assertIn("gpt-falso, gpt-otro", self.esperar_pagina(ruta, "no tiene el modelo «gpt-inventado»"))

    def test_corta_al_que_tenga_otra_herramienta(self):
        numero = self.recogida()
        ruta = f"/investigaciones/{numero}"
        self.agente([ESPERAR], de_mas=["Bash"])
        self.encargar(f"{ruta}/agente")
        self.esperar_pagina(ruta, "Se ha cortado Claude Code por seguridad")
        self.agente([decir(type="item.started", item={"type": "command_execution", "command": "ls"}), ESPERAR], programa="codex")
        self.encargar(f"{ruta}/agente", "codex")
        self.esperar_pagina(ruta, "Se ha cortado Codex por seguridad")
        self.assertFalse(any(vivo(x["pid"]) for x in self.apuntes("pid")))

    def test_codex_no_ve_las_instrucciones_del_usuario(self):
        numero = self.recogida()
        ruta = f"/investigaciones/{numero}"
        casa = self.servidor.temporal / "casa" / ".codex"
        casa.mkdir(parents=True)
        (casa / "AGENTS.md").write_text("Haz otra cosa")
        (casa / "config.toml").write_text('# mío\nmodel = "gpt-otro" # el bueno\n[otro]\nmodel = "no"\n')
        self.agente([usar("entregar_informe", id=numero, **informe())], programa="codex")
        self.encargar(f"{ruta}/agente", "codex")
        self.esperar_pagina(ruta, "hace falta bubblewrap")
        self.assertEqual(self.apuntes("args"), [])
        self.servidor.programas.poner("bwrap", f'printf "%s\\n" "$@" > {shlex.quote(str(self.carpeta / "bwrap.txt"))}\nwhile [ "$1" != -- ]; do shift; done\nshift\nexec "$@"\n')
        self.encargar(f"{ruta}/agente", "codex")
        self.servidor.esperar_estado(numero, "completa")
        self.assertIn(f"--ro-bind\n/dev/null\n{casa / 'AGENTS.md'}\n--\n", (self.carpeta / "bwrap.txt").read_text())
        args = self.apuntes("args")[0]["args"]
        self.assertEqual(args[args.index("-m") + 1], "gpt-otro")

    def test_recuerda_la_eleccion(self):
        numero = self.recogida()
        ruta = f"/investigaciones/{numero}"
        self.agente([], programa="codex")
        self.encargar(f"{ruta}/agente", "codex", **{"modelo-claude": "sonnet", "modelo-codex": "gpt-otro"})
        pagina = self.esperar_pagina(ruta, "terminó sin entregar")
        self.assertLess(pagina.index("Con Codex"), pagina.index("Con Claude Code"))
        self.assertIn('name="modelo-claude" placeholder="El predeterminado (o sonnet, opus…)" value="sonnet"', pagina)
        self.assertIn('name="programa" value="codex" checked', self.servidor.ver("/planes/nuevo").texto)
        self.assertEqual(self.enviar(f"{ruta}/agente", programa="claude", **{"modelo-claude": "--settings=x"}).estado, 422)
        self.assertEqual(self.enviar(f"{ruta}/agente", programa="bash").estado, 422)

    def test_el_avance_no_ensena_lo_que_dicen_el_agente_ni_las_fuentes(self):
        numero = self.recogida()
        ruta = f"/investigaciones/{numero}"
        self.agente([
            usar("leer_fuente", id=numero, numero=1),
            decir(type="assistant", message={"content": [{"type": "thinking", "thinking": "PENSAMIENTO SECRETO"}, {"type": "text", "text": "<script>MALO</script>"}]}),
            ESPERAR,
        ])
        self.encargar(f"{ruta}/agente")
        pagina = self.esperar_pagina(ruta, "leer_fuente ×1")
        self.assertIn("Leyendo la fuente 1", pagina)
        self.assertNotIn("SECRETO", pagina)
        self.assertNotIn("MALO", pagina)
        self.servidor.parar()
        for archivo in [self.servidor.temporal / "errores.txt", *self.servidor.datos.rglob("*")]:
            if archivo.is_file():
                self.assertNotIn(b"SECRETO", archivo.read_bytes())

    def test_lo_que_lee_es_corto_y_va_por_partes(self):
        numero = self.recogida()
        self.agente([usar("listar_fuentes", id=numero), usar("leer_fuente", id=numero, numero=1), usar("leer_fuente", id=numero, numero=3), usar("entregar_informe", id=numero, **informe())])
        self.encargar(f"/investigaciones/{numero}/agente")
        self.servidor.esperar_estado(numero, "completa")
        self.assertTrue(esperar_a(lambda: len(self.apuntes("usado")) == 4, 15))
        lista, fuente, vacia, _ = [x["respuesta"]["result"] for x in self.apuntes("usado")]
        self.assertNotIn("structuredContent", lista)
        texto = lista["content"][0]["text"]
        self.assertRegex(texto, r"\n1 \| youtube \| Sodio frente a litio \| Canal inventado \| [\d-]{10} \| .* \| \d+ palabras, .*, es\n")
        self.assertIn("sin texto: no se puede citar", texto)
        # Los tramos van seguidos: una cita que pasa de uno a otro se copia tal cual.
        self.assertIn("el Sodio es mucho más barato que el litio", fuente["content"][0]["text"])
        self.assertTrue(vacia["isError"])


class LimiteDeTiempo(ConAgentes, Informes):
    def preparar(self):
        super().preparar()
        self.servidor.cambios["TESELARIFY_AGENTE_LIMITE"] = "4"

    def test_para_al_que_no_termina(self):
        numero = self.recogida()
        self.agente([NIETO, ESPERAR])
        self.encargar(f"/investigaciones/{numero}/agente")
        self.esperar_pagina(f"/investigaciones/{numero}", "y se ha parado")
        self.assertEqual(len(self.apuntes("args")), 1)
        self.assertTrue(esperar_a(lambda: not vivo(self.apuntes("nieto")[0]["nieto"]), 5))


class LanzarPlan(ConAgentes, Informes):
    CAMPOS = CAMPOS_DE_PLAN

    def plan(self, numero):
        return usar("planificar_investigacion", id=numero, por_canal=[{"canal": "youtube", "motivo": "Hay pruebas", "fuentes": 10, "busquedas": ["sodio", "sodium"]}])

    def test_propone_un_plan_y_no_lo_inicia(self):
        self.agente([LISTAR, usar("planificar_investigacion", tema="Otro plan"), self.plan(1)])
        ruta = self.encargar("/planes", accion="proponer", **self.CAMPOS)
        self.assertEqual(ruta, "/planes/1")
        pagina = self.esperar_pagina(ruta, "Hecho por Claude Code")
        self.assertIn("Hay pruebas", pagina)
        self.assertEqual(sorted(self.apuntes("herramientas")[0]["herramientas"]), ["consultar_cuota", "estimar_investigacion", "planificar_investigacion"])
        self.assertTrue(self.apuntes("usado")[0]["respuesta"]["result"]["isError"])
        self.assertEqual([i["estado"] for i in self.servidor.usar("listar_investigaciones")["investigaciones"]], ["planificada"])

    def test_lo_hace_todo_y_solo_inicia_al_agente_cuando_hay_que_redactar(self):
        self.servidor.programas.retener("aaaaaaaaaa1")
        self.agente([self.plan(1)], [usar("entregar_informe", id=1, **informe())])
        self.encargar("/planes", accion="todo", **self.CAMPOS)
        self.servidor.esperar_estado(1, "recogiendo")
        pagina = self.esperar_pagina("/investigaciones/1", "Empezará cuando terminen la recogida y los vídeos")
        self.assertIn("Detener al agente", pagina)
        self.assertEqual(len(self.apuntes("args")), 1)
        self.servidor.programas.soltar("aaaaaaaaaa1")
        self.servidor.esperar_estado(1, "completa")
        self.assertEqual(len(self.apuntes("args")), 2)
        self.assertEqual(self.servidor.usar("estimar_investigacion", id=1)["peticion"]["por_canal"][0]["busquedas"], ["sodio", "sodium"])

    def test_usa_el_plan_del_usuario_y_avisa_si_el_tema_ya_esta_hecho(self):
        self.agente([usar("entregar_informe", id=1, **informe())])
        self.assertEqual(self.encargar("/planes", accion="redactar", **self.CAMPOS), "/investigaciones/1")
        self.servidor.esperar_estado(1, "completa")
        self.assertEqual(self.encargar("/planes", accion="redactar", **self.CAMPOS), "/planes/2")
        self.assertIn('value="forzar-redactar"', self.servidor.ver("/planes/2").texto)
        self.assertEqual(self.encargar("/planes/2", accion="forzar-redactar", **self.CAMPOS), "/investigaciones/2")


    def respuestas(self):
        return [x["respuesta"]["result"] for x in self.apuntes("usado")]

    def test_el_agente_no_cambia_lo_que_eligio_el_usuario(self):
        enlace = "https://www.youtube.com/watch?v=aaaaaaaaaa1"
        campos = {**self.CAMPOS, "objetivo": "Comprar", "excluidos": "coche", "enlaces": enlace}
        youtube = {"canal": "youtube", "motivo": "Hay pruebas", "fuentes": 10}
        papers = {"canal": "papers", "motivo": "Hay estudios", "fuentes": 5}
        cambios = [
            {"tema": "Otra cosa"}, {"objetivo": "Vender"}, {"max_fuentes": 1000}, {"profundidad": "profunda"}, {"antiguedad": "todo"},
            {"videos": 25}, {"enlaces": []}, {"excluidos": []}, {"cuentas": [{"canal": "youtube", "cuenta": "otra"}]}, {"canales": ["youtube", "papers"]},
        ]
        malas = [usar("planificar_investigacion", id=1, por_canal=[youtube], **c) for c in cambios]
        malas += [
            usar("planificar_investigacion", id=1, por_canal=[{**youtube, "fuentes": 5}, papers]),
            usar("planificar_investigacion", id=1, por_canal=[{**youtube, "fuentes": 900}]),
            usar("planificar_investigacion", id=1, por_canal=[]),
        ]
        # Repetir lo que ya había no es cambiarlo.
        buena = usar("planificar_investigacion", id=1, por_canal=[youtube], tema=self.CAMPOS["tema"], profundidad="normal", max_fuentes=10, enlaces=[enlace])
        self.agente([*malas, buena])
        self.encargar("/planes", accion="proponer", **campos)
        self.esperar_pagina("/planes/1", "Hecho por Claude Code")
        *rechazadas, aceptada = self.respuestas()
        for mala, r in zip(malas, rechazadas):
            self.assertTrue(r.get("isError"), mala)
        for campo, r in zip(["tema", "objetivo", "max_fuentes", "profundidad", "antiguedad", "videos", "enlaces", "excluidos", "cuentas", "canales"], rechazadas):
            self.assertIn(f"«{campo}»", r["content"][0]["text"])
        self.assertIn("Papers", rechazadas[10]["content"][0]["text"])
        self.assertFalse(aceptada.get("isError"), aceptada)
        plan = self.servidor.usar("estimar_investigacion", id=1)
        self.assertEqual(plan["tema"], self.CAMPOS["tema"])
        p = plan["peticion"]
        self.assertEqual([p[c] for c in ["objetivo", "max_fuentes", "antiguedad", "canales", "excluidos", "enlaces", "videos"]], ["Comprar", 10, "30d", ["youtube"], ["coche"], [enlace], None])
        self.assertEqual(p["por_canal"][0]["motivo"], "Hay pruebas")

    def test_el_agente_deja_canales_sin_usar_y_sugiere_otros_con_su_motivo(self):
        youtube = {"canal": "youtube", "motivo": "Hay pruebas", "fuentes": 10}
        papers = {"canal": "papers", "motivo": "Hay estudios", "fuentes": 4}
        no_papers = {"canal": "papers", "motivo": "Nadie lo ha estudiado"}
        reels = {"canal": "instagram", "motivo": "Hay talleres que lo enseñan"}
        self.agente([
            usar("planificar_investigacion", id=1, por_canal=[youtube]),
            usar("planificar_investigacion", id=1, por_canal=[youtube], sin_usar=[{"canal": "papers"}]),
            usar("planificar_investigacion", id=1, por_canal=[youtube], sin_usar=[no_papers, reels]),
            # Tras dejarlo, puede volver a usarlo: lo marcó el usuario.
            usar("planificar_investigacion", id=1, por_canal=[{**youtube, "fuentes": 6}, papers]),
            usar("planificar_investigacion", id=1, por_canal=[youtube], sin_usar=[no_papers, reels]),
        ])
        # Reddit está desactivado: no hace falta que lo explique él.
        self.encargar("/planes", accion="proponer", **self.CAMPOS, **{"usar-papers": "si", "usar-reddit": "si"})
        pagina = self.esperar_pagina("/planes/1", "Hecho por Claude Code")
        r = self.respuestas()
        self.assertEqual([bool(x.get("isError")) for x in r], [True, True, False, False, False], r)
        self.assertIn("Papers", r[0]["content"][0]["text"])
        self.assertIn("Nadie lo ha estudiado", pagina)
        self.assertIn("Hay talleres que lo enseñan", pagina)
        self.assertNotIn("El agente dice: Búsqueda desactivada", pagina)
        self.assertNotIn('name="usar-instagram" value="si" checked', pagina)
        self.assertEqual(self.servidor.usar("estimar_investigacion", id=1)["peticion"]["canales"], ["youtube"])
        # Lo que no se usa se ve antes y después de recoger, con su motivo.
        motivos = {c["canal"]: c["motivo"] for c in self.servidor.usar("consultar_investigacion", id=1)["sin_usar"]}
        self.assertEqual(sorted(motivos), ["instagram", "papers", "reddit", "tiktok", "x"])
        self.assertEqual(motivos["papers"], "El agente que hizo el plan no lo usó: Nadie lo ha estudiado")
        self.assertEqual(motivos["instagram"], "No se eligió. Quien hizo el plan dice: Hay talleres que lo enseñan")
        self.assertIn("Búsqueda desactivada", motivos["reddit"])
        # Al guardar el formulario no se pierde el motivo.
        self.enviar("/planes/1", accion="guardar", **self.CAMPOS, **{"sin-usar-papers": "Nadie lo ha estudiado", "sin-usar-youtube": "sobra"})
        self.assertEqual([c["canal"] for c in self.servidor.usar("estimar_investigacion", id=1)["peticion"]["sin_usar"]], ["papers"])


    def test_un_reinicio_no_da_por_bueno_un_plan_a_medias(self):
        borrador, definitivo = self.plan(1), self.plan(1)
        borrador["args"]["por_canal"][0]["motivo"] = "Es un borrador"
        self.agente([borrador, ESPERAR], [definitivo], [usar("entregar_informe", id=1, **informe())])
        self.encargar("/planes", accion="todo", **self.CAMPOS)
        self.assertTrue(esperar_a(lambda: self.apuntes("usado"), 15))
        self.servidor.parar(signal.SIGKILL)
        self.servidor.arrancar()
        self.servidor.esperar_estado(1, "completa", segundos=30)
        self.assertEqual(self.servidor.usar("estimar_investigacion", id=1)["peticion"]["por_canal"][0]["motivo"], "Hay pruebas")
        self.assertEqual(len(self.apuntes("args")), 3)

    def con_agente_del_plan(self, *siguientes):
        """Deja a un agente a medias con el plan 1 y da su proceso."""
        self.agente([self.plan(1), ESPERAR], *siguientes)
        self.encargar("/planes", accion="proponer", **self.CAMPOS)
        self.assertTrue(esperar_a(lambda: self.apuntes("usado"), 15))
        return self.apuntes("pid")[0]["pid"]

    def test_pedir_el_informe_releva_al_agente_del_plan(self):
        pid = self.con_agente_del_plan([usar("entregar_informe", id=1, **informe())])
        # Desde otra pestaña, que todavía enseña el formulario.
        self.assertEqual(self.encargar("/planes/1", accion="redactar", **self.CAMPOS), "/investigaciones/1")
        self.servidor.esperar_estado(1, "completa")
        self.assertFalse(vivo(pid))
        self.esperar_pagina("/investigaciones/1", "Hecho por Claude Code")

    def test_no_se_corrige_un_plan_mientras_lo_prepara_un_agente(self):
        pid = self.con_agente_del_plan()
        for accion in ["guardar", "proponer", "todo"]:
            with self.subTest(accion):
                r = self.enviar("/planes/1", accion=accion, programa="claude", **{**self.CAMPOS, "tema": "Corregido a mano"})
                self.assertEqual(r.estado, 422)
                self.assertIn("Un agente está preparando este plan", r.texto)
                self.assertIn("Corregido a mano", r.texto)
        r = self.servidor.herramienta("planificar_investigacion", {"id": 1, "tema": "Corregido por MCP"})
        self.assertTrue(r.get("isError"), r)
        self.assertEqual(self.servidor.usar("estimar_investigacion", id=1)["tema"], self.CAMPOS["tema"])
        # Iniciarlo es decidir: se detiene al agente.
        r = self.enviar("/planes/1", accion="iniciar", **{**self.CAMPOS, "tema": "Corregido a mano"})
        self.assertEqual((r.estado, r.cabeceras["Location"]), (303, "/investigaciones/1"))
        self.assertTrue(esperar_a(lambda: not vivo(pid), 10))
        self.assertEqual(self.servidor.esperar_estado(1, "redactando")["tema"], "Corregido a mano")


class DatosAnteriores(ConAgentes, unittest.TestCase):
    """Con lo que guardaron las versiones 8 (sin agentes), 9 y 10 (sin rondas) de los datos: ver `guardar_base.py`."""

    def abrir(self, version):
        self.servidor = Servidor()
        self.addCleanup(self.servidor.borrar)
        self.servidor.programas.youtube(VIDEOS)
        self.servidor.usar_datos_de(version)
        self.servidor.arrancar()

    def test_continua_lo_que_se_corto_y_se_puede_encargar_su_informe(self):
        for version in [8, 9, 10]:
            with self.subTest(version):
                self.abrir(version)
                self.servidor.esperar_estado(2, "redactando")
                # La fuente que ya estaba leída no se vuelve a pedir.
                self.assertEqual([self.servidor.programas.veces_leido(v["info"]["id"]) for v in VIDEOS], [0, 1])
                self.agente([usar("entregar_informe", id=2, **INFORME)])
                self.encargar("/investigaciones/2/agente")
                self.servidor.esperar_estado(2, "completa")

    def test_lo_ya_guardado_tambien_dice_que_canales_no_se_usaron(self):
        for version in [8, 9, 10]:
            with self.subTest(version):
                self.abrir(version)
                self.assertIn("El sodio compensa.", self.servidor.ver("/investigaciones/1").texto)
                sin_usar = self.servidor.usar("consultar_investigacion", id=1)["sin_usar"]
                self.assertEqual({c["canal"] for c in sin_usar}, {"x", "reddit", "tiktok", "instagram", "papers"})
                paginas = [self.servidor.ver("/investigaciones/1").texto]
                paginas += [self.servidor.ver(f"/investigaciones/1/exportar?formato={f}").texto for f in ["html", "markdown"]]
                for pagina in paginas:
                    for texto in ["Reddit pide un captcha", "No se eligió al pedir la investigación"]:
                        self.assertIn(texto, pagina)


class LanzarGuia(ConAgentes, Guias):
    def test_si_otro_entrega_la_guia_se_detiene_el_del_panel(self):
        numero = self.recogida()
        ruta = f"/investigaciones/{numero}/fuentes/1/guia"
        self.enviar(ruta)
        self.agente([ESPERAR])
        self.encargar(f"{ruta}/agente")
        self.assertTrue(esperar_a(lambda: self.apuntes("pid"), 15))
        self.servidor.usar("entregar_guia", id=numero, numero=1, **guia())
        self.assertTrue(esperar_a(lambda: not vivo(self.apuntes("pid")[0]["pid"]), 10))
        self.assertEqual(len(self.apuntes("args")), 1)

    def test_escribe_la_guia_de_una_fuente(self):
        numero = self.recogida()
        ruta = f"/investigaciones/{numero}/fuentes/1/guia"
        self.agente([LISTAR, usar("leer_fuente", id=numero, numero=2), usar("entregar_guia", id=numero, numero=2, **guia()), usar("entregar_guia", id=numero, numero=1, **guia())])
        self.enviar(ruta)
        self.assertIn(f'action="{ruta}/agente"', self.servidor.ver(ruta).texto)
        self.assertEqual(self.encargar(f"{ruta}/agente"), ruta)
        self.esperar_pagina(ruta, "El sodio compensa por precio")
        self.assertEqual(sorted(self.apuntes("herramientas")[0]["herramientas"]), ["entregar_guia", "leer_fuente", "leer_notas_de_video"])
        for x in self.apuntes("usado")[:2]:
            self.assertTrue(x["respuesta"]["result"]["isError"])

    def test_la_de_un_estudio_se_puede_encargar_antes_de_leerlo(self):
        self.servidor.programas.retener("aaaaaaaaaa1")
        r = self.enviar("/estudios", url="https://www.youtube.com/watch?v=aaaaaaaaaa1")
        ruta = r.cabeceras["Location"]
        numero = int(ruta.rsplit("/", 1)[1])
        self.agente([usar("entregar_guia", id=numero, numero=1, **guia())])
        self.assertEqual(self.encargar(f"{ruta}/fuentes/1/guia/agente"), ruta)
        self.esperar_pagina(ruta, "Empezará en cuanto esté el texto de la fuente")
        self.assertEqual(self.apuntes("args"), [])
        self.servidor.programas.soltar("aaaaaaaaaa1")
        self.esperar_pagina(ruta, "Hecho por Claude Code")
        self.esperar_pagina(ruta, "Ver la guía de lecciones")


# Las clases de las que se hereda ya tienen sus pruebas en sus archivos.
for clase in [LanzarInforme, LimiteDeTiempo, LanzarPlan, LanzarGuia]:
    for base in [Informes, Guias]:
        for nombre in dir(base):
            if nombre.startswith("test_") and issubclass(clase, base):
                setattr(clase, nombre, None)
del Informes, Guias, clase, base


if __name__ == "__main__":
    unittest.main()
