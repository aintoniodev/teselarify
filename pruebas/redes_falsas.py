"""Páginas inventadas de TikTok, Instagram y X, con la forma que tenían el 29 y el 30 de diciembre de 2026."""

import json
import shlex
import sys
import time
import urllib.parse

from arnes import RAIZ

DIA = 86400


def poner_red(programas, paginas):
    """Pone un curl que solo conoce estas páginas: dirección -> {estado, cuerpo, hacia, error, colgado}."""
    guion = programas.carpeta / "redes.json"
    nuevo = programas.carpeta / ".redes.json.nuevo"
    nuevo.write_text(json.dumps(paginas))
    nuevo.replace(guion)
    falso = [sys.executable, "-I", str(RAIZ / "pruebas" / "redes_curl_falso.py"), str(guion), str(registro(programas))]
    programas.poner("curl", f'exec {shlex.join(falso)} "$@"\n')


def registro(programas):
    return programas.carpeta / "redes.jsonl"


def pedidas(programas):
    """Lo que se ha pedido a la red, en orden."""
    if not registro(programas).exists():
        return []
    return [p for p in map(json.loads, registro(programas).read_text().splitlines()) if "direccion" in p]


def formularios(programas):
    """Los formularios enviados, en orden, con sus cabeceras."""
    return [p for p in map(json.loads, registro(programas).read_text().splitlines()) if "formulario" in p]


def direcciones(programas):
    return [p["direccion"] for p in pedidas(programas)]


# --- TikTok ---


def tiktok_clave(hace_dias=2, n=0):
    """El número de un vídeo lleva dentro su fecha."""
    return str((int(time.time()) - int(hace_dias * DIA) << 32) + n)


def tiktok_enlace(cuenta, clave):
    return f"https://www.tiktok.com/@{cuenta}/video/{clave}"


def tiktok_busqueda(cuentas, dentro=""):
    """La página de buscar cuentas, ya montada. Lleva sus guiones, que nombran el captcha aunque no salga."""
    return (
        '<script>{"captchaDomain":{},"captcha-ie":["x.js"],"login":1}</script><a data-e2e="nav-profile" href="/@">Profile</a>'
        + "".join(f'<a href="/@{c}">x</a>' for c in cuentas)
        + dentro
    )


def tiktok_cuenta(cuenta, videos):
    """La página para incrustar una cuenta. `videos` son (clave, descripción)."""
    datos = {
        "service": {"isReady": True},
        "source": {
            "data": {
                f"/embed/@{cuenta}": {
                    "userInfo": {"uniqueId": cuenta, "followerCount": 10, "code": 200},
                    "videoList": [
                        {"id": clave, "desc": texto, "playCount": 7, "privateItem": texto == "privado"}
                        for clave, texto in videos
                    ],
                }
            }
        },
    }
    return {
        f"https://www.tiktok.com/embed/@{cuenta}": {
            "cuerpo": '<html><script id="__FRONTITY_CONNECT_STATE__" type="application/json">'
            + json.dumps(datos)
            + "</script></html>"
        }
    }


def tiktok_video(cuenta, clave, desc="Una idea", subtitulos=(), codigo=0, **cambios):
    """La página de un vídeo. `subtitulos` son (origen, idioma, dirección)."""
    video = {
        "id": clave,
        "desc": desc,
        "createTime": str(int(clave) >> 32),
        "author": {"uniqueId": cuenta, "nickname": "Cuenta inventada"},
        "stats": {"diggCount": 34, "commentCount": 5, "playCount": 1200, "collectCount": "6"},
        "video": {
            "duration": 61,
            "subtitleInfos": [
                {"LanguageCodeName": idioma, "Format": "webvtt", "Source": origen, "Url": direccion}
                for origen, idioma, direccion in subtitulos
            ],
        },
        **cambios,
    }
    detalle = {"statusCode": 0, "itemInfo": {"itemStruct": video}} if codigo == 0 else {"statusCode": codigo}
    return {
        tiktok_enlace(cuenta, clave): {
            "cuerpo": '<html><script id="__UNIVERSAL_DATA_FOR_REHYDRATION__" type="application/json">'
            + json.dumps({"__DEFAULT_SCOPE__": {"webapp.video-detail": detalle}})
            + "</script></html>"
        }
    }


# --- Instagram ---

LETRAS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_"


def instagram_codigo(hace_dias=2, n=0):
    """El código de una publicación lleva dentro su fecha."""
    numero = ((int((time.time() - hace_dias * DIA) * 1000) - 1314220021721) << 23) + n
    codigo = ""
    while numero:
        numero, resto = divmod(numero, 64)
        codigo = LETRAS[resto] + codigo
    return codigo


def instagram_enlace(codigo):
    return f"https://www.instagram.com/p/{codigo}/"


def _instagram_pagina(contexto):
    datos = json.dumps(None if contexto is None else json.dumps(contexto))
    return {"cuerpo": '<script>s.handle({"require":[["PolarisEmbedSimple","init",[],[{"isRichEmbed":true,"contextJSON":' + datos + "}]]]})</script>"}


def instagram_cuenta(cuenta, publicaciones):
    """La página para incrustar una cuenta. `publicaciones` son (código, texto); con None, no existe."""
    contexto = None
    if publicaciones is not None:
        medios = [
            {"shortcode_media": {"shortcode": c, "edge_media_to_caption": {"edges": [{"node": {"text": t}}]}}}
            for c, t in publicaciones
        ]
        contexto = {"context": {"username": cuenta, "graphql_media": medios}}
    return {f"https://www.instagram.com/{cuenta}/embed/": _instagram_pagina(contexto)}


def instagram_publicacion(codigo, texto="Una idea", existe=True, **cambios):
    medio = {
        "shortcode": codigo,
        "is_video": True,
        "video_duration": 61.4,
        "video_view_count": 1200,
        "edge_media_to_caption": {"edges": [{"node": {"text": texto}}] if texto else []},
        "edge_media_to_comment": {"count": 5},
        "edge_liked_by": {"count": 34},
        "owner": {"username": "sodio.lab"},
        **cambios,
    }
    contexto = {"context": {"shortcode": codigo}, "gql_data": {"shortcode_media": medio}} if existe else None
    return {instagram_enlace(codigo) + "embed/captioned/": _instagram_pagina(contexto)}


INSTAGRAM_DATOS = "https://www.instagram.com/api/graphql"
FICHA = "Inventada-ficha_123"


def instagram_tema(direccion, token=FICHA):
    """La página pública de un tema, que con curl llega sin reels pero con lo que hace falta para pedirlos."""
    return {
        f"https://www.instagram.com/popular/{direccion}/": {
            "cuerpo": f'<link rel="canonical" href="https://www.instagram.com/popular/{direccion}/" />'
            + (f'<script>["LSD",[],{{"token":"{token}"}},323],{{"csrf_token":"csrfInventado9"}}</script>' if token else "")
        }
    }


def instagram_reel(codigo, texto="Una idea", vistas=1200, autor="sodio.lab"):
    """Un reel en la lista de un tema. Con texto None, sin descripción."""
    return {
        "node": {
            "__typename": "XIGPolarisVideoMedia",
            "code": codigo,
            "user": {"username": autor},
            "caption": None if texto is None else {"text": texto},
            "play_count": vistas,
            "video_versions": [{"url": "https://malo.example/x.mp4"}],
        }
    }


def instagram_lista(busqueda, reels, cursor="", sigue=""):
    """Una página de los reels de un tema. `sigue` es el cursor de la siguiente."""
    lista = {"edges": list(reels), "page_info": {"start_cursor": "x", "end_cursor": sigue or None, "has_next_page": bool(sigue)}}
    return {
        f"{INSTAGRAM_DATOS}#{busqueda}#{cursor}": {
            "cuerpo": json.dumps({"data": {"xig_logged_out_popular_search_media_info": lista}})
        }
    }


def instagram_cambiado():
    """Lo que contesta Instagram cuando ya no conoce la consulta: hay que usar Chromium."""
    return {
        INSTAGRAM_DATOS: {
            "cuerpo": '{"errors":[{"message":"The GraphQL document with ID 1 was not found.","severity":"CRITICAL"}]}'
        }
    }


def poner_navegador(programas, codigos=(), cuerpo=None, modo=""):
    """Pone un Chromium que enseña la página de un tema con estos reels."""
    if cuerpo is None:
        cuerpo = '<link rel="canonical" href="https://www.instagram.com/popular/x/"><script>captcha login</script>' + "".join(
            f'<a href="/reel/{c}/?utm_source=popular_topic_grid">x</a><a href="/reel/{c}/">x</a>' for c in codigos
        )
    guion = programas.carpeta / "navegador.json"
    guion.write_text(json.dumps({"cuerpo": cuerpo, "modo": modo}))
    falso = [
        sys.executable,
        "-I",
        str(RAIZ / "pruebas" / "chromium_falso.py"),
        str(guion),
        str(programas.carpeta / "navegador.jsonl"),
    ]
    programas.poner("chromium", f'exec {shlex.join(falso)} "$@"\n')


def navegaciones(programas):
    ruta = programas.carpeta / "navegador.jsonl"
    return [json.loads(linea) for linea in ruta.read_text().splitlines()] if ruta.exists() else []


# --- X ---

X_LECTURA = "https://api.fxtwitter.com/2/status/"
YOU = "https://api.you.com/mcp/free"


def you_respuesta(texto, con_eventos=True, **resto):
    """Lo que contesta el MCP de You.com: a veces como eventos y a veces en JSON."""
    mensaje = json.dumps({"jsonrpc": "2.0", "id": 1, "result": {"content": [{"type": "text", "text": texto}], **resto}})
    return {"cuerpo": f"event: message\ndata: {mensaje}\n\n" if con_eventos else mensaje}


# Tal como llegó el 2026-12-30: con un 200.
YOU_LIMITE = you_respuesta("Error: Rate limited by You.com API. Please try again later.", con_eventos=False)


def x_clave(hace_dias=2, n=0):
    """El número de una publicación lleva dentro su fecha."""
    return str((int((time.time() - hace_dias * DIA) * 1000) - 1288834974657 << 22) + n)


def x_enlace(cuenta, clave):
    return f"https://x.com/{cuenta}/status/{clave}"


def x_consulta(consulta):
    return f"{YOU}#{consulta}"


# Lo que You.com cuenta de cada página. Nada de esto se puede guardar.
YOU_CONTENIDO = "Contenido de You.com que no se guarda"


def x_busqueda(consulta, enlaces):
    """Lo que encuentra You.com."""
    web = [
        {"url": enlace, "title": f"{YOU_CONTENIDO} (título)", "description": YOU_CONTENIDO, "snippets": [YOU_CONTENIDO], "page_age": "2026-12-20T00:00:00"}
        for enlace in enlaces
    ]
    return {x_consulta(consulta): you_respuesta(json.dumps({"results": {"web": web}, "metadata": {"query": consulta}}))}


def x_publicacion(clave, texto="Una idea", cuenta="Sodio_Lab", **cambios):
    """Lo que contesta FxTwitter de una publicación."""
    estado = {
        "type": "status",
        "url": x_enlace(cuenta, clave),
        "id": clave,
        "text": texto,
        "raw_text": {"text": texto, "facets": []},
        "author": {"screen_name": cuenta, "name": "Cuenta inventada", "followers": 10, "website": None},
        "replies": 5,
        "reposts": 6,
        "likes": 34,
        "bookmarks": 7,
        "quotes": 1,
        "views": 1200,
        "created_at": "Sun Dec 27 15:29:02 +0000 2026",
        "created_timestamp": ((int(clave) >> 22) + 1288834974657) // 1000,
        "lang": "es",
        "replying_to": None,
        "media": {},
        **cambios,
    }
    return {X_LECTURA + clave: {"cuerpo": json.dumps({"code": 200, "status": estado})}}


def x_falta(clave, codigo, estado=None, **resto):
    """Una que no se puede ver. `estado` es el código HTTP, si no es el mismo que el del cuerpo."""
    return {X_LECTURA + clave: {"estado": estado or codigo, "cuerpo": json.dumps({"code": codigo, "message": "x", **resto})}}
