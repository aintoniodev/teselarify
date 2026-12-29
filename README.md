# Teselarify

Investiga un tema en fuentes recientes (vídeo, redes, foros y papers), mira los vídeos además de leer su transcripción, y devuelve un informe en el que cada afirmación enlaza a su fuente.

**Estado: en construcción.** Ya arrancan el panel y el MCP, con la lista de investigaciones todavía vacía. Qué se construye está en la [especificación](docs/spec.md); por qué, en el [brief](docs/brief.md) y los [ADR](docs/adr). El trabajo está en los [issues](https://github.com/aintoniodev/teselarify/issues).

Es una herramienta local para una sola persona. Para X, Reddit, TikTok e Instagram usará herramientas no oficiales, que incumplen las condiciones de esas redes.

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

`./compilar` solo compila, y deja el programa en `build/teselarify`.

Se configura con variables de entorno:

| Variable | Para qué sirve | Si no se indica |
|---|---|---|
| `TESELARIFY_PUERTO` | Puerto en 127.0.0.1. Con `0` se elige uno libre | `7373` |
| `TESELARIFY_DATOS` | Carpeta donde se guarda todo | `$XDG_DATA_HOME/teselarify` o `~/.local/share/teselarify` |
| `TESELARIFY_PROGRAMAS` | Única carpeta donde buscar `yt-dlp`, `curl`, `claude` y `codex` | Se buscan en `PATH` |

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

Herramientas disponibles: `listar_investigaciones` y `comprobar_programas`.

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
| `src/mcp.blood` | Herramientas para agentes |
| `src/panel.blood` | Páginas del panel |
| `src/almacen.blood` | Datos guardados, en SQLite |
| `src/programas.blood` | La única pieza que lanza programas externos |
| `pruebas/arnes.py` | Servidor de prueba y programas falsos |
