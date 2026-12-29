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
