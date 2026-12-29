"""Páginas inventadas de TikTok e Instagram, con la forma que tenían el 2026-12-29."""

import json
import shlex
import sys
import time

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
    return [json.loads(linea) for linea in registro(programas).read_text().splitlines()]


def direcciones(programas):
    return [p["direccion"] for p in pedidas(programas)]


# --- TikTok ---


def tiktok_clave(hace_dias=2, n=0):
    """El número de un vídeo lleva dentro su fecha."""
    return str((int(time.time()) - int(hace_dias * DIA) << 32) + n)


def tiktok_enlace(cuenta, clave):
    return f"https://www.tiktok.com/@{cuenta}/video/{clave}"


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
