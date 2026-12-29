# Teselarify

Investiga un tema en fuentes recientes (vídeo, redes, foros y papers), mira los vídeos además de leer su transcripción, y devuelve un informe en el que cada afirmación enlaza a su fuente.

**Estado: en construcción.** Ya recoge vídeos de YouTube con sus métricas y su transcripción, publicaciones de TikTok e Instagram, y papers de OpenAlex y arXiv con su resumen. X y Reddit están [desactivados](docs/redes.md) porque piden cuenta. También comprueba y guarda el informe y las guías de lecciones que redacta un agente. Falta ver los vídeos. Qué se construye está en la [especificación](docs/spec.md); por qué, en el [brief](docs/brief.md) y los [ADR](docs/adr). El trabajo está en los [issues](https://github.com/aintoniodev/teselarify/issues).

Es una herramienta local para una sola persona. Para TikTok e Instagram usa vías no oficiales, que incumplen las condiciones de esas redes. [Qué se puede leer de cada una](docs/redes.md).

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

Para recoger de YouTube hace falta [yt-dlp](https://github.com/yt-dlp/yt-dlp) reciente y [Deno](https://deno.com), que yt-dlp usa para leer los vídeos. Para los papers, TikTok e Instagram hace falta `curl` 7.63 o posterior y, para buscar por tema en Instagram, `chromium`.

`./compilar` solo compila, y deja el programa en `build/teselarify`.

Se configura con variables de entorno:

| Variable | Para qué sirve | Si no se indica |
|---|---|---|
| `TESELARIFY_PUERTO` | Puerto en 127.0.0.1. Con `0` se elige uno libre | `7373` |
| `TESELARIFY_DATOS` | Carpeta donde se guarda todo | `$XDG_DATA_HOME/teselarify` o `~/.local/share/teselarify` |
| `TESELARIFY_PROGRAMAS` | Única carpeta donde buscar `yt-dlp`, `curl`, `chromium`, `claude` y `codex` | Se buscan en `PATH` |
| `TESELARIFY_ESPERA` | Segundos que se espera a cada programa al recoger fuentes | `60` |
| `TESELARIFY_PAUSA` | Milisegundos entre dos peticiones a TikTok o Instagram | `2000` |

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
| `iniciar_investigacion` | Empieza a recoger fuentes de un `tema`. Admite `objetivo`, `max_fuentes` (180), `antiguedad` (`24h`, `7d`, `30d`, `90d`, `365d` o `todo`; `30d`), `canales` (todos), `idioma` del informe (`es`), `cuentas` y `enlaces`. Si hay un [informe reciente del mismo tema](#repetir-un-tema), lo devuelve en vez de empezar |
| `consultar_investigacion` | Estado, avance de cada canal y qué no se pudo recoger |
| `cancelar_investigacion` | La detiene y conserva lo recogido |
| `listar_fuentes` | Fuentes con autor, fecha, métricas y enlace, de 50 en 50 |
| `leer_fuente` | Texto de una fuente por partes, con sus tiempos |
| `entregar_informe` | Comprueba el informe y lo guarda si todas sus citas están en su fuente; si no, da todos los errores |
| `leer_informe` | Informe guardado, con el lugar exacto de cada cita |
| `buscar` | Busca en informes, guías y texto de las fuentes, con enlace al fragmento |
| `explorar_fuentes` | Filtra las fuentes de una investigación por canal, título, autor o conclusión |
| `obtener_guia` | Guía de lecciones de una fuente, o el encargo de escribirla con el texto por partes |
| `entregar_guia` | Comprueba la guía y la guarda si todo está en la fuente; si no, da todos los errores |
| `listar_guias_pedidas` | Guías pedidas desde el panel que faltan por escribir |
| `listar_investigaciones` | Todas las guardadas |
| `comprobar_programas` | Qué programas externos hay |

### Cuentas y enlaces

`iniciar_investigacion` admite cuentas (hasta 50) y publicaciones concretas (hasta 200) de TikTok e Instagram:

```json
{
  "tema": "Baterías de sodio",
  "cuentas": [{ "canal": "tiktok", "cuenta": "@una.cuenta" }],
  "enlaces": ["https://www.instagram.com/reel/DhAAAAAAAAA/"]
}
```

Los enlaces se recogen primero y aunque sean antiguos. De cada cuenta entran sus publicaciones recientes, dentro de la antigüedad pedida. Los enlaces cortos, como los de `vm.tiktok.com`, no valen: usa el completo.

## Cómo recoge

- Las investigaciones se recogen de una en una. Con YouTube, cada vídeo tarda unos 7 segundos.
- Si se cierra Teselarify a mitad, al arrancar continúa sin repetir lo recogido.
- Al terminar queda en «redactando», a la espera del informe, y con él pasa a «completa». Sin ninguna fuente, termina fallida y dice por qué.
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
- TikTok solo se puede leer por cuentas y enlaces: su búsqueda pide resolver un captcha. Sin ellos, queda desactivado.
- En Instagram busca el tema con Chromium, sin ventana y con un perfil vacío, nunca el tuyo. Sin Chromium, solo lee cuentas y enlaces, y lo dice. Los reels entran con su descripción y sus métricas, sin transcripción.
- Si TikTok o Instagram limitan las peticiones, piden iniciar sesión o muestran un reto, ese canal para y no insiste.

## El informe

Lo redacta el agente y lo comprueba Teselarify. Tiene veredicto, acciones, playbook, consenso, opiniones contrarias, síntesis y siguientes investigaciones. Consenso y opiniones contrarias pueden ir vacías si las fuentes no dan para ellas.

- Todo menos las siguientes investigaciones lleva una o más citas: el número de una fuente y un trozo literal de su texto, en su idioma original.
- Solo se perdonan diferencias de espacios, mayúsculas y tipo de comillas. Una cita puede cruzar varios subtítulos.
- Se rechaza la que cambia una palabra, parte una palabra o una cifra, tiene menos de 3 palabras o 12 letras, o pasa de 1.000 caracteres.
- Un consenso necesita al menos dos [orígenes](#menciones-y-orígenes), no solo dos fuentes.
- Se guarda entero o no se guarda. Si algo falla, el agente recibe todos los errores, con su sección, elemento, cita y motivo.
- En el panel, cada cita abre la página de su fuente con el trozo señalado.
- Va en español si no se pide otro idioma al iniciar la investigación (`idioma`).
- Caben 2.000 citas y 4 MiB.

Que una cita exista prueba de dónde sale la afirmación, no que la fuente tenga razón ni que el agente la haya entendido bien.

### Menciones y orígenes

Diez vídeos que repiten el mismo hilo son diez menciones y un solo origen. Cada elemento de consenso enseña las dos cifras. Las calcula Teselarify comparando entre sí las fuentes que cita ese elemento, y une las que:

- son la misma publicación, aunque su dirección esté escrita de otra forma;
- llevan en su descripción un enlace a la misma pieza concreta: un vídeo, un hilo, un paper o un artículo. No cuentan portadas, perfiles, listas, tiendas, repositorios ni enlaces acortados;
- tienen un texto casi idéntico: comparten al menos la mitad de sus grupos de tres palabras seguidas. Eso aguanta una palabra distinta de cada ocho. Dos textos propios sobre lo mismo comparten muchos menos;
- el agente propone juntar en `origenes_comunes`, con un motivo. El informe enseña que es una propuesta suya. No puede separar lo que ha unido Teselarify.

Si A comparte origen con B y B con C, los tres cuentan como uno. Una fuente que no se cita en ese elemento no hace de puente.

El número es un tope, «hasta 4 orígenes», porque no encontrar relación entre dos fuentes no demuestra que sean independientes. Además dice cuántos no ha podido confirmar. Son los que no se pueden comparar bien, porque:

- su texto es demasiado corto;
- están en un idioma distinto del más común, o desconocido, y una traducción no se detecta;
- su canal no dice qué enlaces llevan;
- no se conoce su autor, o es el mismo que el de otro origen.

Que no haya ninguno sin confirmar solo significa que se han comparado todos y no ha salido nada.

Si queda un solo origen, el informe se rechaza y el agente recibe el motivo: por definición, un consenso tiene varios. Puede añadir otra fuente o llevar la afirmación a la síntesis, diciendo de dónde sale.

No se detecta una copia parcial, una traducción ni un hilo contado con otras palabras y sin enlazarlo. Para eso están las propuestas del agente.

## Guías de lecciones

Una guía enseña lo que dice una sola fuente sin tener que verla entera: idea central, lecciones, cifras, trampas y lista de pasos. Sirve cualquier fuente con texto, de cualquier canal. Sin texto, se explica por qué no se puede.

Hay dos formas de pedirla:

- **Al agente**: «hazme la guía de la fuente 3 de la investigación 1».
- **Desde el panel**: en la página de la fuente, «Pedir una guía de lecciones». Queda pedida hasta que un agente conectado la escribe; dile que mire `listar_guias_pedidas`. El panel todavía no inicia agentes por sí solo.

La escribe el agente y la comprueba Teselarify, con las mismas reglas de citas que el informe y también entera o nada:

- Tiene de 8 a 12 lecciones. Con menos, el agente tiene que explicar por qué la fuente no da para más, y el panel lo enseña.
- La idea central y cada lección, cifra y trampa llevan citas. Cada cita enlaza a su fragmento y, en YouTube, a su minuto del vídeo. Los pasos son propuestas del agente y no llevan.
- Una cifra que no aparece en su cita se rechaza. Se compara el valor: «1.500», «1500» y «1,5 mil» son lo mismo, y en español e inglés también se leen los números escritos con palabras.
- Si no se puede decidir, como con «la mitad», «1,500» en español o un número en palabras en otro idioma, se guarda con el aviso «Sin comprobar».
- Solo se comprueban las cifras de su apartado, no los números que aparezcan dentro de una lección.

Una guía guardada se devuelve sin escribir otra. Si pides rehacerla, la anterior se conserva hasta que haya una nueva válida.

## Buscar en lo guardado

En «Buscar» del panel, o con `buscar` por MCP, se busca en los informes, las guías y el texto de las fuentes, en toda la biblioteca o en una investigación. No gasta cuota.

- Un resultado es un fragmento donde están todas las palabras, a menos de unas 80 unas de otras. Primero salen los que las tienen seguidas.
- Da igual poner tildes, mayúsculas o signos. Las comillas y los operadores no hacen nada especial.
- Se buscan palabras enteras: «batería» no encuentra «baterías». Caben 24.
- Cada resultado abre su página con el fragmento señalado, aunque cruce varios subtítulos.
- Se cuentan como mucho 500 resultados, los que mejor casan.
- Los títulos y autores de las fuentes no entran aquí: se filtran al explorar una investigación.

Al actualizar desde una versión sin buscador, lo guardado se indexa solo mientras se usa Teselarify. Hasta que acaba, la búsqueda dice cuántos textos faltan.

## Explorar las fuentes

La página de una investigación enseña sus fuentes de 50 en 50. Se filtran por canal y por texto del título, del autor o de la conclusión, que son las partes del informe donde se citan. Aquí sí valen trozos de palabra.

Cuando ya hay informe se ocultan las que parecen ruido, y se dice cuántas son y por qué. Una fuente parece ruido si cumple alguna de estas reglas, por este orden:

1. No tiene texto.
2. Su texto tiene menos de 10 palabras.
3. Tiene menos de 50 vistas. Si no se conocen, esta regla no cuenta.
4. Repite palabra por palabra el texto de otra que sí se enseña.

Una fuente citada en el informe no se oculta nunca. «Enseñar lo que parece ruido» las muestra todas, cada una con su motivo. La búsqueda en su texto no oculta nada.

## Repetir un tema

Si se pide un tema con un informe completo de los últimos 7 días, no se inicia nada: se devuelve esa investigación, con la fecha del informe. Con `forzar` se investiga de nuevo, y con `reciente_dias` se cambian los días.

Dos temas son el mismo si tienen las mismas palabras en el mismo orden. Solo se perdonan mayúsculas, tildes, artículos, la «s» final y los signos de los extremos. «Las baterías de sodio» y «batería de sodio» son el mismo; «Migrar de Python a Rust» y «Migrar de Rust a Python», no. Es estricto a propósito: repetir cuesta menos que dar por bueno el informe de otro tema.

Solo se mira el tema. Si cambian el objetivo, los canales, el idioma o la antigüedad, también se ofrece el que hay. Con `cuentas` o `enlaces` siempre se investiga.

## Seguridad

Teselarify no pide contraseña: cualquier programa de tu ordenador puede usarlo. Desde fuera no se puede:

- Solo escucha en 127.0.0.1.
- Rechaza las peticiones con un `Host` que no sea el suyo, para que otra web no llegue haciendo que su dominio apunte a tu ordenador.
- Rechaza las peticiones que el navegador envía desde otra web.

El texto de las fuentes es de terceros y puede intentar dar órdenes al agente. Toda respuesta que lo lleva avisa de que son datos, y el panel lo escapa. El aviso ayuda, pero no garantiza que el agente lo respete: usa uno que pida permiso antes de tocar tus archivos.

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
| `src/tiktok.blood` | El canal de TikTok |
| `src/instagram.blood` | El canal de Instagram |
| `src/elegidas.blood` | Cuentas y enlaces concretos de una petición |
| `src/descarga.blood` | Páginas por HTTPS, con curl |
| `src/desactivados.blood` | Canales desactivados y su motivo |
| `src/citas.blood` | Busca una cita en el texto de su fuente |
| `src/informe.blood` | Secciones del informe y cuándo se acepta |
| `src/origenes.blood` | Une las fuentes que comparten origen y las cuenta |
| `src/enlaces.blood` | Qué enlaces llevan a la misma pieza |
| `src/huella.blood` | Reconoce textos casi idénticos |
| `src/guia.blood` | Partes de una guía y cuándo se acepta |
| `src/cifras.blood` | Comprueba que una cifra está en su cita |
| `src/buscables.blood` | En qué tipos de contenido se busca, y cómo añadir uno |
| `src/buscador.blood` | El índice de palabras y cómo se consulta |
| `src/palabras.blood` | Parte un texto en palabras sin tildes, mayúsculas ni signos |
| `src/explorador.blood` | Filtra las fuentes y decide cuáles parecen ruido |
| `src/parecidas.blood` | Cuándo un tema ya está investigado |
| `src/mcp.blood` | Herramientas para agentes |
| `src/mcp_busqueda.blood` | Buscar y explorar |
| `src/mcp_informe.blood` | Entregar y leer el informe |
| `src/mcp_guia.blood` | Pedir y entregar guías |
| `src/panel.blood` | Páginas del panel |
| `src/panel_informe.blood` | El informe y sus citas en el panel |
| `src/panel_buscar.blood` | El buscador en el panel, y cómo se señala lo encontrado |
| `src/panel_explorar.blood` | Las fuentes y sus filtros en el panel |
| `src/panel_origenes.blood` | Menciones y orígenes en el panel |
| `src/panel_guia.blood` | La guía en el panel |
| `src/servidor_guia.blood` | Rutas de la guía, y dónde se iniciará un agente (#12) |
| `src/almacen.blood` | Datos guardados, en SQLite |
| `src/almacen_guia.blood` | Guías guardadas y pedidas |
| `src/programas.blood` | La única pieza que lanza programas externos |
| `pruebas/arnes.py` | Servidor de prueba y programas falsos |
| `pruebas/medir_origenes.py` | Mide el recuento con 1.000 fuentes largas |
| `pruebas/medir_buscador.py` | Mide el buscador con 1.000 fuentes largas |
| `pruebas/ytdlp_falso.py` | El yt-dlp de las pruebas |
| `pruebas/papers_falso.py` | El `curl` de las pruebas de papers |
| `pruebas/redes_falsas.py` | Páginas inventadas de TikTok e Instagram |
| `pruebas/redes_curl_falso.py`, `pruebas/chromium_falso.py` | El curl y el Chromium de las pruebas |
