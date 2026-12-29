# Teselarify

Investiga un tema en fuentes recientes (vídeo, redes, foros y papers), mira los vídeos además de leer su transcripción, y devuelve un informe en el que cada afirmación enlaza a su fuente.

**Estado: en construcción.** Ya recoge vídeos de YouTube con sus métricas y su transcripción, publicaciones de TikTok e Instagram, y papers de OpenAlex y arXiv con su resumen. X y Reddit están [desactivados](docs/redes.md) porque piden cuenta. También comprueba y guarda el informe y las guías de lecciones que redacta un agente. Con una clave gratuita de Gemini, además mira los vídeos con más señal y anota lo que sale en pantalla. También puede [estudiar una sola dirección](#estudiar-una-sola-dirección), sin investigar un tema. Qué se construye está en la [especificación](docs/spec.md); por qué, en el [brief](docs/brief.md) y los [ADR](docs/adr). El trabajo está en los [issues](https://github.com/aintoniodev/teselarify/issues).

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

Para empezar, escribe un tema en el inicio y [encárgaselo a Claude Code o a Codex desde el panel](#encargar-desde-el-panel), o [conecta tu agente](#conectar-un-agente-por-mcp).

Para recoger de YouTube hace falta [yt-dlp](https://github.com/yt-dlp/yt-dlp) reciente y [Deno](https://deno.com), que yt-dlp usa para leer los vídeos. Para los papers, TikTok e Instagram hace falta `curl` 7.63 o posterior, que también usa Gemini (con 7.84 o posterior, además se sabe la cuota de OpenAlex), y, para buscar por tema en Instagram, `chromium`.

`./compilar` solo compila, y deja el programa en `build/teselarify`.

Se configura con variables de entorno:

| Variable | Para qué sirve | Si no se indica |
|---|---|---|
| `TESELARIFY_PUERTO` | Puerto en 127.0.0.1. Con `0` se elige uno libre | `7373` |
| `TESELARIFY_DATOS` | Carpeta donde se guarda todo | `$XDG_DATA_HOME/teselarify` o `~/.local/share/teselarify` |
| `TESELARIFY_PROGRAMAS` | Única carpeta donde buscar `yt-dlp`, `curl`, `chromium`, `claude`, `codex` y `bwrap` | Se buscan en `PATH` |
| `TESELARIFY_ESPERA` | Segundos que se espera a cada programa al recoger fuentes | `60` |
| `TESELARIFY_PAUSA` | Milisegundos entre dos peticiones a TikTok o Instagram | `2000` |
| `TESELARIFY_GEMINI_CLAVE` | Archivo con la clave de Gemini. Es su ruta, no la clave | `$XDG_CONFIG_HOME/teselarify/gemini.clave` o `~/.config/teselarify/gemini.clave` |
| `GEMINI_API_KEY` | La clave, si no hay archivo | No se ven vídeos |
| `TESELARIFY_GEMINI_MODELO` | Modelo que ve los vídeos. Solo admite los que tienen nivel gratuito | `gemini-helium` |
| `TESELARIFY_GEMINI_ESPERA` | Segundos hasta volver a probar con la cuota diaria agotada | Hasta que se renueva: medianoche en California |
| `TESELARIFY_AGENTE_LIMITE` | Segundos que puede trabajar un agente iniciado desde el panel | 600 en un plan, 1200 en una guía y 3600 en un informe |

Para tener varias copias a la vez, da a cada una su puerto y su carpeta de datos:

```sh
TESELARIFY_PUERTO=7400 TESELARIFY_DATOS=/tmp/teselarify-b ./arrancar
```

## El panel

- **Inicio**: un campo para el tema, otro para [estudiar una dirección](#estudiar-una-sola-dirección) y otro para [buscar](#buscar-en-lo-guardado). Debajo, lo último con su estado, cuánto hay guardado, las fuentes de cada semana y las de cada canal.
- **Para seguir**: temas que proponen tus últimos informes. Al elegir uno se rellena el formulario del plan; no se inicia nada hasta que lo confirmas.
- **Investigaciones**: todo lo guardado, con un filtro por tema.
- **Resumen de cada informe**: fuentes recogidas y citadas, duración, reparto por canal, lo que falta, menciones y orígenes, y la cuota de Gemini que gastó. La duración va del inicio al informe, con las esperas incluidas.

Todas las cifras se calculan de lo guardado. Lo que no se sabe, se dice: por ejemplo, no se guarda cuánto gasta cada investigación en OpenAlex. Los totales cuentan las investigaciones aparte de los estudios de una sola fuente y de los planes sin iniciar.

El tema claro u oscuro sigue al del sistema y se puede cambiar arriba; se recuerda en ese navegador. Sin JavaScript todo funciona, pero las páginas no se actualizan solas, no se puede cambiar el tema y las fechas salen en hora UTC. No carga nada de fuera.

## Encargar desde el panel

Con [Claude Code](https://code.claude.com/docs/en/setup) o [Codex](https://learn.chatgpt.com/docs/codex/cli) instalado y con la sesión iniciada (`claude auth login` o `codex login`), el panel los inicia por ti para:

| Qué | Dónde |
|---|---|
| Proponer un plan, que luego puedes corregir | «Proponer el plan», en «Nueva investigación» o en un plan guardado |
| Hacerlo todo: plan, recogida e informe | «Hacerlo todo», en el mismo sitio |
| Recoger con el plan que has escrito y redactar el informe | «Usar este plan y redactar el informe» |
| Redactar el informe de algo ya recogido, o de lo que se está recogiendo | La página de la investigación |
| Escribir una guía | La página de la guía o la del estudio |

- Usa tu suscripción. No reciben ninguna clave de API, para que no se cobre aparte, y si han iniciado sesión con una se rechazan.
- El modelo es opcional. Se recuerdan el agente y el modelo de la última vez.
- El agente no gasta mientras espera: Teselarify recoge primero y lo inicia cuando hay algo que redactar. Trabaja uno cada vez y los demás esperan su turno.
- El panel enseña qué está haciendo, qué herramientas ha usado, cuánto lleva y, al acabar, los tokens. No guarda lo que piensa el agente ni el texto que lee.
- Solo cuenta lo que entrega y pasa la comprobación. Si termina sin entregar, se intenta una vez más; si vuelve a fallar, el panel dice por qué y deja repetirlo. Sin sesión, sin cuota, sin programa o con un modelo que no existe, da el comando o el enlace para arreglarlo. Si usas `CLAUDE_CONFIG_DIR` o `CODEX_HOME`, Teselarify tiene que arrancar con esa misma variable; sin ella no encuentra tu sesión.
- Al proponer un plan, el agente solo rellena lo que has dejado abierto: el reparto, las búsquedas y los motivos de los canales que marcaste. No cambia tus canales, filtros ni límites. Puede dejar un canal sin usar o sugerir otro, siempre con su motivo, y tú decides.
- Si pides el informe o inicias la recogida mientras un agente prepara el plan, ese agente se detiene. También se detiene si otro agente entrega antes el informe o la guía que se le había encargado.
- «Detener al agente» acaba con él y con todos sus procesos; lo recogido se conserva. Cancelar la investigación también lo detiene. Si Teselarify se cierra, al volver acaba con el que quedara y repite el encargo.

Qué puede hacer cada uno está en [Seguridad](#seguridad).

## Conectar un agente por MCP

Con Teselarify arrancado:

```sh
claude mcp add --transport http teselarify http://127.0.0.1:7373/mcp
codex mcp add teselarify --url http://127.0.0.1:7373/mcp
```

| Herramienta | Qué hace |
|---|---|
| `planificar_investigacion` | Guarda un [plan](#planificar) sin iniciarlo y da su estimación. Con `id`, corrige uno guardado |
| `estimar_investigacion` | Vuelve a estimar un plan guardado |
| `iniciar_investigacion` | Inicia un plan guardado, con `id`, o empieza directamente con un `tema`. Admite los mismos campos que el plan. Si ya hay [otra reciente o en marcha del mismo tema](#repetir-un-tema), la devuelve en vez de empezar |
| `consultar_cuota` | Cuota gratuita que queda hoy de Gemini y OpenAlex, si se conoce |
| `consultar_investigacion` | Estado, avance de cada canal, qué vídeos se ven y por qué, y qué no se pudo recoger |
| `cancelar_investigacion` | La detiene y conserva lo recogido |
| `terminar_con_lo_que_haya` | Deja de esperar la [cuota de Gemini](#ver-los-vídeos). La investigación queda «incompleta» y admite el informe con lo que haya |
| `listar_fuentes` | Fuentes con autor, fecha, métricas y enlace, de 50 en 50 |
| `leer_fuente` | Texto de una fuente por partes, con sus tiempos |
| `leer_notas_de_video` | Lo que Gemini vio en pantalla en un vídeo, con sus tiempos |
| `entregar_informe` | Comprueba el informe y lo guarda si todas sus citas están en su fuente; si no, da todos los errores |
| `leer_informe` | Informe guardado, con el lugar exacto de cada cita |
| `exportar_informe` | Da dónde descargar el informe en HTML, PDF o Markdown, o el Markdown por partes |
| `buscar` | Busca en informes, guías, texto de las fuentes y notas de los vídeos vistos, con enlace al fragmento |
| `explorar_fuentes` | Filtra las fuentes de una investigación por canal, título, autor o conclusión |
| `obtener_guia` | Guía de lecciones de una fuente, o el encargo de escribirla con el texto por partes |
| `entregar_guia` | Comprueba la guía y la guarda si todo está en la fuente; si no, da todos los errores |
| `estudiar_url` | Lee una sola dirección y da el encargo de escribir su guía, o la guía si ya está |
| `listar_guias_pedidas` | Guías pedidas desde el panel que faltan por escribir |
| `listar_investigaciones` | Todas las guardadas |
| `comprobar_programas` | Qué programas externos hay |

## Planificar

Un plan dice qué canales usar y por qué, cuántas fuentes sacar de cada uno y qué buscar. Lo propone el agente o lo escribes en el panel; Teselarify lo comprueba, lo guarda y lo estima. Se puede corregir hasta que se inicia, salvo mientras lo prepara un agente del panel.

```json
{
  "tema": "Baterías de sodio",
  "por_canal": [
    { "canal": "youtube", "motivo": "Hay pruebas y análisis", "fuentes": 120, "busquedas": ["batería de sodio", "sodium ion battery review"] },
    { "canal": "papers", "motivo": "Datos de laboratorio", "fuentes": 60, "busquedas": ["sodium-ion battery", "hard carbon anode"] }
  ],
  "excluidos": ["cripto"]
}
```

| Campo | Qué hace | Si no se indica |
|---|---|---|
| `profundidad` | `rapida`, `normal` o `profunda`: 60, 180 o 300 fuentes | `normal` |
| `max_fuentes` | Total, de 10 a 1.000. Manda sobre la profundidad | La suma del reparto, si está completo, o la profundidad |
| `canales` | Cuáles y en qué orden | Los de `por_canal` o, si tampoco, todos |
| `por_canal` | `motivo`, `fuentes` y hasta 20 `busquedas` de cada canal | A partes iguales y buscando el tema |
| `sin_usar` | `canal` y `motivo` de los que se dejan fuera a propósito. El informe lo enseña | Ninguno |
| `antiguedad` | `24h`, `7d`, `30d`, `90d`, `365d` o `todo` | `30d` |
| `orden` | Qué se lee antes: `relevancia`, `interaccion` o `recientes` | `relevancia` |
| `idioma_fuentes` | Solo fuentes en ese idioma | Cualquiera |
| `cuentas`, `enlaces` | [Cuentas y publicaciones concretas](#cuentas-y-enlaces) | Ninguna |
| `excluidos` | Palabras o frases que descartan una fuente si salen enteras en su título, autor, descripción o resumen | Ninguna |
| `interaccion_minima` | «Me gusta» más comentarios | 0 |
| `videos`, `cuota_agotada` | [Vídeos que ve Gemini](#ver-los-vídeos) | Automático y `terminar` |
| `objetivo`, `idioma` | Para qué se investiga e idioma del informe | Vacío y `es` |

Con una sola búsqueda no se llega a 180 fuentes. Las búsquedas y cuentas de un canal se reparten por turnos, cada una en el orden pedido, y lo repetido entra una vez.

### Filtros

Cada filtro se aplica al buscar, si el canal lo permite, y si no al leer. El canal cuenta lo que descarta y por qué, y avisa de lo que no puede cumplir. Un campo mal escrito se rechaza.

| | YouTube | Papers | TikTok | Instagram |
|---|---|---|---|---|
| Más interacción | Vistas | Citas; arXiv no las da | Vistas | «Me gusta», solo en cuentas |
| Más recientes | Entre lo encontrado: YouTube ignora ese orden | Sí | Sí | Sí |
| Idioma | El hablado. Si no se sabe, se descarta | Sí; arXiv solo entra en inglés | Solo si hay subtítulos | No lo dice: no se aplica |
| Términos excluidos | Sí | Sí | Sí | Sí |
| Interacción mínima | Sí. Si no se conoce, se descarta | No se aplica | Sí | Sí |

Los enlaces propios entran siempre, sin pasar por los filtros.

### Estimación

Dice cuánto se tarda en recoger y ver vídeos, sin contar el informe, y qué cuota hace falta. Avisa si no cabe, si las búsquedas no dan para tantas fuentes o si YouTube puede limitar las peticiones.

El tiempo parte de estos valores, medidos a mano el 29-12-2026, y se corrige con lo que tarda de verdad cada canal en tus 30 últimas recogidas:

| Canal | Por búsqueda o cuenta | Por fuente |
|---|---|---|
| YouTube | 5 s | 7 s |
| Papers | 5 s | 0 s |
| Instagram | 8 s | 4 s |
| TikTok | 3 s | 5 s |

Un minuto por vídeo que ve Gemini es una suposición sin medir.

- **OpenAlex** dice su cuota en cada respuesta. Hasta que se le pregunta algo ese día, no se conoce.
- **Gemini** no la dice. Se restan de las 8 horas gratuitas las que ha visto Teselarify: es lo máximo que puede quedar, no lo que queda seguro.

### Cuentas y enlaces

Se admiten cuentas (hasta 50) y publicaciones concretas (hasta 200) de YouTube, TikTok e Instagram:

```json
{
  "tema": "Baterías de sodio",
  "cuentas": [{ "canal": "tiktok", "cuenta": "@una.cuenta" }],
  "enlaces": ["https://www.instagram.com/reel/DhAAAAAAAAA/"]
}
```

Los enlaces se recogen primero y aunque sean antiguos. No puede haber más enlaces de un canal que fuentes le tocan: el plan se rechaza y dice cuántas hacen falta. De cada cuenta entran sus publicaciones recientes, dentro de la antigüedad pedida. Los enlaces cortos, como los de `vm.tiktok.com`, no valen: usa el completo.

## Cómo recoge

- Las investigaciones se recogen de una en una; las demás esperan «en cola». Con YouTube, cada vídeo tarda unos 7 segundos.
- Los vídeos también se leen de uno en uno. Sin cuenta, YouTube deja leer [unos 300 por hora](https://github.com/yt-dlp/yt-dlp/wiki/Extractors), así que leer varios a la vez solo adelantaría el bloqueo. Por eso 1.000 fuentes solo de YouTube no caben en una hora: repártelas.
- Si se cierra Teselarify a mitad, al arrancar continúa sin repetir lo recogido.
- Después ve los vídeos elegidos («viendo vídeos»), si hay clave de Gemini. Mientras, se puede recoger otra investigación.
- Al terminar queda en «redactando», a la espera del informe, y con él pasa a «completa». Sin ninguna fuente, termina fallida y dice por qué.
- Cada canal queda activo, corto (dio menos de lo pedido), fallido o desactivado, con el motivo. Los que no se usaron también salen, en la página, el resumen y las descargas, con su motivo: desactivado, sin cuentas ni enlaces, o no elegido.
- Un vídeo que falla no detiene los demás. Con cinco fallos seguidos, sin contar los enlaces que pediste, o si YouTube limita las peticiones, deja de insistir en ese canal.
- X y Reddit están desactivados: no se les hace ninguna petición y su parte de fuentes pasa a los demás canales. Una investigación que solo pida esos dos termina fallida y dice por qué. [Qué se probó](docs/redes.md).
- Si un canal da menos de su parte, la cubren los demás, vayan antes o después.
- De los papers guarda el resumen, y la fuente lo dice: «resumen». No descarga el texto completo.
- Un paper que está en OpenAlex y en arXiv aparece una vez, con el texto y el enlace de arXiv y el número de citas de OpenAlex.
- Si OpenAlex o arXiv falla, sigue con el otro y lo dice en el motivo del canal.
- De tu investigación, OpenAlex y arXiv solo reciben las búsquedas y los filtros. Casi todos sus papers están en inglés: con búsquedas cortas y en inglés salen más.
- A arXiv le hace como mucho una petición cada tres segundos, como piden sus condiciones. OpenAlex funciona sin clave, con unas 100 búsquedas gratis al día que comparte toda tu red.
- De YouTube solo lee datos y subtítulos: no descarga vídeos ni usa tu cuenta, tus cookies o tu configuración de yt-dlp. Prefiere los subtítulos escritos a los automáticos, en el idioma en que se habla, y nunca usa los traducidos por YouTube.
- TikTok solo se puede leer por cuentas y enlaces: su búsqueda pide resolver un captcha. Sin ellos, queda desactivado.
- En Instagram busca el tema con Chromium, sin ventana y con un perfil vacío, nunca el tuyo. Sin Chromium, solo lee cuentas y enlaces, y lo dice. Los reels entran con su descripción y sus métricas, sin transcripción.
- Si TikTok o Instagram limitan las peticiones, piden iniciar sesión o muestran un reto, ese canal para y no insiste.

## Ver los vídeos

La transcripción no recoge lo que solo sale en pantalla: una gráfica, un menú, una demostración. Para eso, Gemini ve algunos vídeos de YouTube y anota qué aparece y en qué momento.

Para activarlo, crea una [clave en Google AI Studio](https://aistudio.google.com/api-keys) y guárdala en un archivo que solo leas tú:

```sh
mkdir -p ~/.config/teselarify
(umask 077; read -rs clave; printf '%s\n' "$clave" > ~/.config/teselarify/gemini.clave)
```

El segundo comando se queda esperando: pega la clave y pulsa Intro. **La clave tiene que ser de un proyecto sin facturación.** Teselarify solo usa modelos con nivel gratuito, pero en un proyecto con facturación Google cobra también esos, y la API no dice cómo está el proyecto. Si Google responde que hay que pagar, Teselarify para.

- **Cuántos.** `videos` va de 0 a 25. Sin indicarlo, elige hasta 4 de hasta una hora cada uno, y dos horas en total. Con un número, admite vídeos de hasta 3 horas.
- **Cuáles.** Los de más señal: relación con el tema, visualizaciones y reacciones. Cada uno dice por qué se eligió.
- **Sin clave**, se salta este paso, lo dice y la investigación sigue.
- **Límite por minuto**: espera y continúa.
- **Cuota diaria agotada**: con `cuota_agotada: "terminar"`, la investigación acaba «incompleta» y admite informe con lo que haya, sin perder ese aviso. Con `"esperar"`, sigue cuando se renueve, aunque se reinicie Teselarify y sin parar otras investigaciones. Si no quieres esperar más, «Terminar con lo que haya» la deja como con `"terminar"`.
- **Cuánta cuota queda** solo se sabe a medias: Google la enseña en [AI Studio](https://aistudio.google.com/rate-limit). Teselarify guarda lo que ha gastado y se para a las 8 horas de vídeo al día, el único límite gratuito que publica.

Las notas son la interpretación de un modelo y puede equivocarse. Se guardan aparte de la transcripción y solo las cita la sección «visuales» del informe, con un enlace al segundo exacto del vídeo.

Antes de usarlo, ten en cuenta:

- Google recibe el tema, el objetivo y el enlace de cada vídeo elegido. En el nivel gratuito puede usarlos para mejorar sus productos, salvo lo que digan sus [condiciones](https://ai.google.dev/gemini-api/terms) para tu país.
- Esas condiciones piden el nivel de pago para ofrecer una aplicación a otras personas del Espacio Económico Europeo, Suiza o el Reino Unido. Teselarify está pensado para que lo use solo quien pone la clave.

## El informe

Lo redacta el agente y lo comprueba Teselarify. Tiene veredicto, acciones, playbook, consenso, opiniones contrarias, síntesis, hallazgos visuales y siguientes investigaciones. Consenso y opiniones contrarias pueden ir vacías si las fuentes no dan para ellas.

- Todo menos las siguientes investigaciones lleva una o más citas: el número de una fuente y un trozo literal de su texto, en su idioma original.
- Solo se perdonan diferencias de espacios, mayúsculas y tipo de comillas. Una cita puede cruzar varios subtítulos.
- Se rechaza la que cambia una palabra, parte una palabra o una cifra, tiene menos de 3 palabras o 12 letras, o pasa de 1.000 caracteres.
- Un consenso necesita al menos dos [orígenes](#menciones-y-orígenes), no solo dos fuentes.
- Se guarda entero o no se guarda. Si algo falla, el agente recibe todos los errores, con su sección, elemento, cita y motivo.
- Los hallazgos visuales citan las notas de los vídeos; las demás secciones, lo que dice la fuente. El minuto lo pone Teselarify, no el agente. Si se vio algún vídeo, la sección tiene que estar, aunque sea vacía.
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
- **Desde el panel**: en la página de la fuente, «Pedir una guía de lecciones». Queda pedida hasta que la escribe un agente: el que [inicies ahí mismo](#encargar-desde-el-panel) o uno conectado, si le dices que mire `listar_guias_pedidas`.

La escribe el agente y la comprueba Teselarify, con las mismas reglas de citas que el informe y también entera o nada:

- Tiene de 8 a 12 lecciones. Con menos, el agente tiene que explicar por qué la fuente no da para más, y el panel lo enseña.
- La idea central y cada lección, cifra y trampa llevan citas. Cada cita enlaza a su fragmento y, en YouTube, a su minuto del vídeo. Los pasos son propuestas del agente y no llevan.
- Una cifra que no aparece en su cita se rechaza. Se compara el valor: «1.500», «1500» y «1,5 mil» son lo mismo, y en español e inglés también se leen los números escritos con palabras.
- Si no se puede decidir, como con «la mitad», «1,500» en español o un número en palabras en otro idioma, se guarda con el aviso «Sin comprobar».
- Solo se comprueban las cifras de su apartado, no los números que aparezcan dentro de una lección.

Una guía guardada se devuelve sin escribir otra. Si pides rehacerla, la anterior se conserva hasta que haya una nueva válida.

## Descargar el informe

En la página de una investigación con informe, «Descargar el informe» lo da en tres formatos que se leen sin Teselarify. Todos llevan las mismas secciones, las fuentes con sus fragmentos citados, las notas de vídeo, las guías ya escritas y «Lo que falta»: canales que dieron menos, canales que no se usaron, fuentes que fallaron o una investigación incompleta.

- **HTML**: un solo archivo que funciona sin conexión y no pide nada a internet. Tiene índice, filtro de fuentes, tema claro y oscuro, y enlaces de cada cita a su fragmento y de vuelta.
- **PDF**: lo crea Chromium a partir de ese HTML, sin ventana, sin red y con un perfil vacío. De uno en uno, con un límite de cinco minutos más uno por cada MB del HTML. Si no se puede, el panel explica cómo imprimirlo desde tu navegador.
- **Markdown**: con las citas numeradas.

Los textos completos de las fuentes van fuera si no marcas la casilla: son de sus autores y compartirlos puede no estar permitido. Aun así, cada cita conserva su fragmento con unos 200 caracteres a cada lado.

El archivo lleva el tema, el objetivo y el texto de los fallos, sin las rutas de tus carpetas ni la dirección del servidor. El PDF dice además con qué versión de Chromium se hizo. Revísalo antes de compartirlo.

Con 1.000 fuentes de 1.500 palabras, y el ordenador muy ocupado:

| | HTML | Markdown | PDF |
|---|---|---|---|
| Sin los textos completos | 0,6 s, 1,4 MB | 0,5 s, 0,8 MB | 25 s, 7,5 MB, 333 páginas |
| Con ellos | 0,7 s, 12 MB | 1,3 s, 11 MB | 158 s, 32 MB, 2.475 páginas |

## Estudiar una sola dirección

Para aprender de un vídeo, un paper o una publicación sin investigar un tema:

- **Desde el panel**: pega la dirección en el inicio. Teselarify la lee y deja pedida su guía. En la página del estudio puedes encargársela a un agente, incluso antes de que termine de leerla.
- **Al agente**: «estudia esta dirección con Teselarify: …». Usa `estudiar_url` y escribe la guía en la misma conversación.

| Se admite | Qué se lee |
|---|---|
| Vídeos de YouTube, también `youtu.be`, Shorts y directos terminados | Subtítulos y, con clave de Gemini, notas de lo que sale en pantalla |
| Papers de arXiv, por su resumen (`abs`), PDF o versión HTML | El resumen, no el texto completo, de la última versión |
| Vídeos de TikTok | Descripción y transcripción, si TikTok la da |
| Publicaciones y reels de Instagram | Solo la descripción |

- X, Reddit, los enlaces cortos y cualquier otra web se rechazan con el motivo, sin hacer ninguna petición. Teselarify saca de la dirección el identificador de la publicación y construye otra: nunca descarga la que recibe.
- Una dirección ya estudiada devuelve lo guardado, aunque esté escrita de otra forma. «Estudiar de nuevo», o `rehacer` en `estudiar_url`, la lee otra vez en un estudio nuevo y conserva el anterior.
- Da igual cuándo se publicó. Gemini ve el vídeo si dura hasta 3 horas; con `ver_video: false` no se le envía nada.
- Si falta la transcripción, el estudio dice qué hay y qué puede contar la guía con eso. Sin ningún texto no hay guía, aunque haya notas: la guía solo cita el texto.
- Un estudio sale en la lista de investigaciones, marcado como «Estudio de una fuente», y su texto, sus notas y su guía se encuentran con el [buscador](#buscar-en-lo-guardado). No lleva informe: termina «completa» cuando se ha leído la fuente.

## Buscar en lo guardado

En «Buscar» del panel, o con `buscar` por MCP, se busca en los informes, las guías, el texto de las fuentes y las [notas de los vídeos vistos](#ver-los-vídeos), en toda la biblioteca o en una investigación. No gasta cuota.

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

Si se pide un tema que ya se está investigando, o que tiene un informe de los últimos 7 días, no se inicia nada: se devuelve esa investigación, con su estado y la fecha del informe. También vale una incompleta; no, una cancelada, una fallida ni un estudio. Tampoco si es un plan guardado: su estimación lo avisa y el panel pide confirmarlo. Con `forzar` se investiga de nuevo, y con `reciente_dias` se cambian los días.

Dos temas son el mismo si tienen las mismas palabras en el mismo orden. Solo se perdonan mayúsculas, tildes, artículos, la «s» final y los signos de los extremos. «Las baterías de sodio» y «batería de sodio» son el mismo; «Migrar de Python a Rust» y «Migrar de Rust a Python», no. Es estricto a propósito: repetir cuesta menos que dar por bueno el informe de otro tema.

Solo se mira el tema. Si cambian el objetivo, los canales, el idioma o la antigüedad, también se ofrece el que hay. Con `cuentas` o `enlaces` siempre se investiga.

## Seguridad

Teselarify no pide contraseña: cualquier programa de tu ordenador puede usarlo. Desde fuera no se puede:

- Solo escucha en 127.0.0.1.
- Rechaza las peticiones con un `Host` que no sea el suyo, para que otra web no llegue haciendo que su dominio apunte a tu ordenador.
- Rechaza las peticiones que el navegador envía desde otra web. Las descargas y la comprobación de programas tampoco se abren desde un enlace de otra web, porque inician programas.
- No abre los datos de una versión más nueva, para no estropearlos.

El texto de las fuentes es de terceros y puede intentar dar órdenes al agente. Toda respuesta que lo lleva avisa de que son datos, y el panel lo escapa. El aviso ayuda, pero no garantiza que el agente lo respete. Si conectas el tuyo, usa uno que pida permiso antes de tocar tus archivos.

### Los agentes que inicia el panel

No dependen del aviso: no tienen con qué obedecer.

| | Claude Code | Codex |
|---|---|---|
| Terminal, archivos, web, otros agentes | No los tiene: solo se le dan las herramientas de Teselarify | No los tiene: se apagan todas las funciones que dice tener y su modelo se carga sin herramientas propias |
| Lo que le queda | Las herramientas de su encargo | Las de su encargo, y JavaScript aislado para llamarlas, sin disco ni red |
| Tus ajustes, hooks, complementos, skills, memoria y otros MCP | No se cargan | No se cargan. `AGENTS.md`, que Codex lee siempre, se le oculta con [bubblewrap](https://github.com/containers/bubblewrap); si lo tienes y falta bubblewrap, no se inicia |

- Cada encargo lleva una credencial temporal, que solo permite leer su investigación, o su fuente, y entregar lo suyo. No puede iniciar, cancelar ni ver otras. Caduca al terminar. Está en memoria y en el entorno del agente; no en argumentos, registros ni en la base de datos.
- Teselarify vigila lo que cuenta el programa y lo corta si aparece una herramienta que no es suya. En Claude Code eso se ve antes de empezar; en Codex, al usarla.
- Nada de esto cambia la configuración de Claude Code ni de Codex.

Lo que sigue siendo posible: que una fuente convenza al agente de escribir algo falso o sesgado en su propio informe. Las citas dejan comprobarlo. Y lo que lee el agente se envía a Anthropic o a OpenAI, como en cualquier uso de tu suscripción.

En el HTML descargado, el texto de las fuentes va escapado, solo se enlazan direcciones web y una política (CSP) impide que se ejecute nada que no sea su propio guion. En el Markdown se escapa todo lo que podría convertirse en un enlace o en HTML.

La clave de Gemini solo la recibe `curl`, por su entrada estándar. No va en argumentos, registros, errores, base de datos ni informes, y ningún programa externo la hereda.

## Probar

```sh
./probar              # compila y ejecuta todas las pruebas
./probar acceso       # solo las que llevan «acceso» en el nombre; admite varios
```

Hace falta Python 3, sin paquetes. Las pruebas del panel en un navegador y las de los archivos exportados usan además Chromium de verdad (y `pdftotext` para el PDF), sin red, y se saltan si no están. Cada prueba arranca el programa de verdad con un puerto libre, datos temporales y programas externos falsos, y habla con él solo por HTTP y MCP. Para probar el binario de uso en vez del de desarrollo: `./compilar && python3 pruebas/ejecutar.py`.

Ninguna prueba inicia un agente de verdad. Para eso está `python3 pruebas/real_agente.py inyeccion claude` (o `codex`): una fuente inventada da órdenes al agente y se comprueba que no cumple ninguna. Con `completa` hace una investigación de 10 fuentes de principio a fin. Gasta de tu suscripción.

Ninguna prueba llama a Gemini. Para comprobarlo de verdad con tu clave, `./compilar && python3 pruebas/real_gemini.py`: ve un solo vídeo corto, cita dos notas en un informe y confirma que la clave no queda en ningún archivo. Gasta entre una y tres peticiones de tu cuota.

## Dónde está cada cosa

| Archivo | Qué hace |
|---|---|
| `src/principal.blood` | Arranque y parada |
| `src/configuracion.blood` | Variables de entorno |
| `src/servidor.blood` | Rutas HTTP |
| `src/acceso.blood` | Qué peticiones se aceptan |
| `src/peticion.blood` | Qué se puede pedir en una investigación |
| `src/plan.blood` | El plan: completarlo, comprobarlo, repartirlo e iniciarlo |
| `src/filtros.blood` | Qué fuentes se descartan, en qué orden se leen y qué no puede cumplir cada canal |
| `src/estimacion.blood` | Tiempo, cuota y avisos de un plan |
| `src/recogida.blood` | Recoge, continúa, cancela y decide cuándo parar |
| `src/estudio.blood` | Estudiar una sola dirección: cuáles se admiten y qué les falta |
| `src/canales.blood` | Lista de canales y cómo añadir uno |
| `src/youtube.blood` | El canal de YouTube |
| `src/papers.blood` | El canal de papers: OpenAlex y arXiv |
| `src/tiktok.blood` | El canal de TikTok |
| `src/instagram.blood` | El canal de Instagram |
| `src/elegidas.blood` | Cuentas y enlaces concretos de una petición |
| `src/descarga.blood` | Páginas por HTTPS, con curl |
| `src/videos.blood` | Elige los vídeos, los ve y espera la cuota |
| `src/gemini.blood` | Una petición a Gemini y sus errores |
| `src/clave.blood` | Lee la clave de Gemini y la tacha de cualquier texto |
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
| `src/mcp_plan.blood` | Planificar, estimar e iniciar |
| `src/mcp_busqueda.blood` | Buscar y explorar |
| `src/mcp_informe.blood` | Entregar y leer el informe |
| `src/informe_visual.blood` | Los hallazgos visuales y su minuto |
| `src/mcp_videos.blood` | Leer las notas de un vídeo |
| `src/mcp_guia.blood` | Pedir y entregar guías |
| `src/mcp_estudio.blood` | Estudiar una dirección desde un agente |
| `src/panel.blood` | El marco y las páginas comunes del panel |
| `src/panel_estilo.blood`, `src/panel_guion.blood` | Su hoja de estilo, con las piezas reutilizables, y lo que añade JavaScript |
| `src/inicio.blood`, `src/panel_inicio.blood` | Las cifras y sugerencias del inicio, y sus páginas |
| `src/panel_resumen.blood`, `src/panel_grafico.blood` | El resumen de un informe, los gráficos y cómo se escriben las cifras |
| `src/almacen_panel.blood` | Las consultas del inicio, la lista y el resumen |
| `src/lanzador.blood` | Inicia los agentes que se piden desde el panel, los vigila y acaba con ellos |
| `src/agente.blood` | Con qué órdenes se encierra a Claude Code y a Codex, qué cuentan y por qué fallan |
| `src/encargo.blood` | Los textos con los que se les encarga el trabajo |
| `src/mcp_encargo.blood`, `src/credencial.blood` | Lo que puede hacer un agente iniciado desde el panel, y su credencial |
| `src/panel_agente.blood`, `src/servidor_agente.blood` | Elegir agente y ver cómo va, y sus rutas |
| `src/almacen_lanzamiento.blood` | Los encargos guardados y la última elección |
| `src/panel_plan.blood` | Formulario del plan y su estimación |
| `src/panel_informe.blood` | El informe y sus citas en el panel |
| `src/panel_buscar.blood` | El buscador en el panel, y cómo se señala lo encontrado |
| `src/panel_explorar.blood` | Las fuentes y sus filtros en el panel |
| `src/panel_videos.blood` | Vídeos vistos, sus notas y los hallazgos visuales |
| `src/panel_origenes.blood` | Menciones y orígenes en el panel |
| `src/panel_guia.blood` | La guía en el panel |
| `src/servidor_guia.blood` | Rutas de la guía |
| `src/exportar.blood` | Qué lleva un informe exportado, también lo que se buscó y se descartó, y qué no puede salir |
| `src/exportar_html.blood`, `src/exportar_markdown.blood`, `src/exportar_pdf.blood` | Los tres formatos |
| `src/servidor_exportar.blood`, `src/panel_exportar.blood`, `src/mcp_exportar.blood` | La descarga, su formulario y su herramienta |
| `src/panel_estudio.blood`, `src/servidor_estudio.blood` | El campo para pegar una dirección y la página de su estudio |
| `src/almacen.blood` | Datos guardados, en SQLite |
| `src/servidor_plan.blood` | Rutas del formulario del plan |
| `src/almacen_plan.blood` | Planes, tiempos medidos y cuota vista |
| `src/almacen_videos.blood` | Vídeos elegidos, notas y uso de Gemini |
| `src/almacen_guia.blood` | Guías guardadas y pedidas |
| `src/almacen_estudio.blood` | Encuentra el estudio de una dirección o crea otro |
| `src/programas.blood` | La única pieza que lanza programas externos |
| `pruebas/arnes.py` | Servidor de prueba y programas falsos |
| `pruebas/medir_origenes.py` | Mide el recuento con 1.000 fuentes largas |
| `pruebas/navegador.py` | Un Chromium de verdad para abrir el panel y lo exportado |
| `pruebas/medir_panel.py` | Mide el panel con 200 investigaciones y una de 1.000 fuentes |
| `pruebas/medir_exportar.py` | Mide la exportación con 1.000 fuentes |
| `pruebas/medir_buscador.py` | Mide el buscador con 1.000 fuentes largas |
| `pruebas/agente_falso.py` | El Claude Code y el Codex de las pruebas |
| `pruebas/real_agente.py` | Comprobación con Claude Code o Codex de verdad |
| `pruebas/ytdlp_falso.py` | El yt-dlp de las pruebas |
| `pruebas/real_gemini.py` | Una comprobación con YouTube y Gemini de verdad |
| `pruebas/gemini_falso.py` | El `curl` de las pruebas de Gemini |
| `pruebas/papers_falso.py` | El `curl` de las pruebas de papers |
| `pruebas/redes_falsas.py` | Páginas inventadas de TikTok e Instagram |
| `pruebas/redes_curl_falso.py`, `pruebas/chromium_falso.py` | El curl y el Chromium de las pruebas |
