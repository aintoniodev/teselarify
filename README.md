# Teselarify

Investiga un tema en fuentes recientes (vídeo, redes, foros y papers), mira los vídeos además de leer su transcripción, y devuelve un informe en el que cada afirmación enlaza a su fuente.

**Estado: en construcción.** Ya recoge vídeos de YouTube con sus métricas y su transcripción, y papers de OpenAlex y arXiv con su resumen. X y Reddit están [desactivados](docs/redes.md) porque piden cuenta. Faltan los demás canales, ver los vídeos y el informe. Qué se construye está en la [especificación](docs/spec.md); por qué, en el [brief](docs/brief.md) y los [ADR](docs/adr). El trabajo está en los [issues](https://github.com/aintoniodev/teselarify/issues).

Es una herramienta local para una sola persona. Para TikTok e Instagram usará herramientas no oficiales, que incumplen las condiciones de esas redes.

El nombre junta Teseo, *singularity* y *deepify*. También lleva dentro «tesela»: cada fuente es una pieza y el informe es el mosaico.

## Arrancar

Hace falta Linux, [Blood](https://blood-lang.org) y Clang 16 o posterior. El proyecto fija Blood 0.0.26: si tienes otra versión por defecto, `blood` usa la fijada solo aquí. Instálala antes, sin cambiar la tuya:

```sh
blood toolchain install 0.0.26
```

Este comando compila y arranca:

```sh
./arrancar
```

La primera vez tarda uno o dos minutos. Después abre <http://127.0.0.1:7373/>. Para pararlo, pulsa Ctrl+C.

Para recoger papers hace falta `curl` 7.63 o posterior. Para recoger de YouTube hace falta [yt-dlp](https://github.com/yt-dlp/yt-dlp) reciente y [Deno](https://deno.com), que yt-dlp usa para leer los vídeos.

`./compilar` solo compila, y deja el programa en `build/teselarify`.

Se configura con variables de entorno:

| Variable | Para qué sirve | Si no se indica |
|---|---|---|
| `TESELARIFY_PUERTO` | Puerto en 127.0.0.1. Con `0` se elige uno libre | `7373` |
| `TESELARIFY_DATOS` | Carpeta donde se guarda todo | `$XDG_DATA_HOME/teselarify` o `~/.local/share/teselarify` |
| `TESELARIFY_PROGRAMAS` | Única carpeta donde buscar `yt-dlp`, `curl`, `claude` y `codex` | Se buscan en `PATH` |
| `TESELARIFY_ESPERA` | Segundos que se espera a cada programa al recoger fuentes | `60` |

Para tener varias copias a la vez, da a cada una su puerto y su carpeta de datos:

```sh
TESELARIFY_PUERTO=7400 TESELARIFY_DATOS=/tmp/teselarify-b ./arrancar
```

## Conectar un agente por MCP

Con Teselarify arrancado:

```sh
claude mcp add --transport http teselarify http://127.0.0.1:7373/mcp
codex mcp add teselarify --url http://127.0.0.1:7373/mcp
```

| Herramienta | Qué hace |
|---|---|
| `iniciar_investigacion` | Empieza a recoger fuentes de un `tema`. Admite `objetivo`, `max_fuentes` (180), `antiguedad` (`24h`, `7d`, `30d`, `90d`, `365d` o `todo`; `30d`) y `canales` (todos) |
| `consultar_investigacion` | Estado, avance de cada canal y qué no se pudo recoger |
| `cancelar_investigacion` | La detiene y conserva lo recogido |
| `listar_fuentes` | Fuentes con autor, fecha, métricas y enlace, de 50 en 50 |
| `leer_fuente` | Texto de una fuente por partes, con sus tiempos |
| `listar_investigaciones` | Todas las guardadas |
| `comprobar_programas` | Qué programas externos hay |

## Cómo recoge

- Las investigaciones se recogen de una en una. Con YouTube, cada vídeo tarda unos 7 segundos.
- Si se cierra Teselarify a mitad, al arrancar continúa sin repetir lo recogido.
- Al terminar queda en «redactando», a la espera del informe. Sin ninguna fuente, termina fallida y dice por qué.
- Cada canal queda activo, corto (dio menos de lo pedido), fallido o desactivado, con el motivo.
- Un vídeo que falla no detiene los demás. Con cinco fallos seguidos, o si YouTube limita las peticiones, deja de insistir en ese canal.
- X y Reddit están desactivados: no se les hace ninguna petición y su parte de fuentes pasa a los demás canales. Una investigación que solo pida esos dos termina fallida y dice por qué. [Qué se probó](docs/redes.md).
- Si un canal da menos de su parte, la cubren los demás, vayan antes o después.
- De los papers guarda el resumen, y la fuente lo dice: «resumen». No descarga el texto completo.
- Un paper que está en OpenAlex y en arXiv aparece una vez, con el texto y el enlace de arXiv y el número de citas de OpenAlex.
- Si OpenAlex o arXiv falla, sigue con el otro y lo dice en el motivo del canal.
- De tu investigación, OpenAlex y arXiv solo reciben las palabras del tema y la fecha desde la que buscar. Casi todos sus papers están en inglés: con un tema corto y en inglés salen más.
- A arXiv le hace como mucho una petición cada tres segundos, como piden sus condiciones. OpenAlex funciona sin clave, con unas 100 búsquedas gratis al día que comparte toda tu red.
- De YouTube solo lee datos y subtítulos: no descarga vídeos ni usa tu cuenta, tus cookies o tu configuración de yt-dlp. Prefiere los subtítulos escritos a los automáticos, en el idioma en que se habla, y nunca usa los traducidos por YouTube.

## Seguridad

Teselarify no pide contraseña: cualquier programa de tu ordenador puede usarlo. Desde fuera no se puede:

- Solo escucha en 127.0.0.1.
- Rechaza las peticiones con un `Host` que no sea el suyo, para que otra web no llegue haciendo que su dominio apunte a tu ordenador.
- Rechaza las peticiones que el navegador envía desde otra web.

## Probar

```sh
./probar              # compila y ejecuta todas las pruebas
./probar acceso       # solo las que llevan «acceso» en el nombre
```

Hace falta Python 3, sin paquetes. Cada prueba arranca el programa de verdad con un puerto libre, datos temporales y programas externos falsos, y habla con él solo por HTTP y MCP. Para probar el binario de uso en vez del de desarrollo: `./compilar && python3 pruebas/ejecutar.py`.

## Dónde está cada cosa

| Archivo | Qué hace |
|---|---|
| `src/principal.blood` | Arranque y parada |
| `src/configuracion.blood` | Variables de entorno |
| `src/servidor.blood` | Rutas HTTP |
| `src/acceso.blood` | Qué peticiones se aceptan |
| `src/peticion.blood` | Qué se puede pedir en una investigación |
| `src/recogida.blood` | Recoge, continúa, cancela y decide cuándo parar |
| `src/canales.blood` | Lista de canales y cómo añadir uno |
| `src/youtube.blood` | El canal de YouTube |
| `src/papers.blood` | El canal de papers: OpenAlex y arXiv |
| `src/descarga.blood` | Peticiones HTTPS con `curl` |
| `src/desactivados.blood` | Canales desactivados y su motivo |
| `src/mcp.blood` | Herramientas para agentes |
| `src/panel.blood` | Páginas del panel |
| `src/almacen.blood` | Datos guardados, en SQLite |
| `src/programas.blood` | La única pieza que lanza programas externos |
| `pruebas/arnes.py` | Servidor de prueba y programas falsos |
| `pruebas/ytdlp_falso.py` | El yt-dlp de las pruebas |
| `pruebas/papers_falso.py` | El `curl` de las pruebas de papers |
