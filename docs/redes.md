# Qué se puede leer de cada red sin cuenta

Pruebas hechas sin cuentas, sin cookies, sin APIs de pago y sin proxies. No se eluden captchas ni bloqueos: ante el primer rechazo se deja de insistir.

**Probado** es lo que se ejecutó. **Leído** es lo que dicen otras páginas o el código de una herramienta, sin comprobarlo. Son muy pocas peticiones de una sola sesión: no dicen cuánto aguanta cada vía. Todas las que funcionan son no oficiales, incumplen las condiciones de esas redes y pueden dejar de funcionar cualquier día.

## X

**Activo, con pocas publicaciones.** X no deja buscar ni leer sin cuenta: las publicaciones se encuentran con You.com y se leen en FxTwitter. Son dos servicios de terceros: **el primero recibe lo que se busca, y el segundo, qué publicaciones se leen.** La vía no es oficial y puede dejar de funcionar.

Probado el 30 de diciembre de 2026 con curl y un agente de usuario genérico:

| Qué | Dirección | Resultado |
|---|---|---|
| Buscar por tema | `api.you.com/mcp/free`, herramienta `you-search`, con `site:x.com TEMA` | Sí, sin clave: entre 6 y 20 publicaciones o artículos por búsqueda, en 3 de 3. A veces, «Rate limited» dentro de una respuesta 200 |
| Buscar solo con `site:x.com/CUENTA` | La misma | No: «Query is empty after normalizing search operators». Por eso se añade el nombre de la cuenta; esa forma no se ha probado de verdad |
| Leer una publicación | `api.fxtwitter.com/2/status/NÚMERO` | Sí, todas las que se pidieron, en unos 2,5 s: autor, fecha, texto entero, vistas, «me gusta», respuestas e idioma |
| Leer un artículo largo | La misma, con el número de su publicación | Sí: el texto de la publicación es solo un enlace, y el artículo viene entero en `status.article.content.blocks` |
| Leer `x.com/CUENTA/article/NÚMERO` | La misma, con el número del artículo | No: 404. Ese número no es el de su publicación, así que estas direcciones no se admiten |
| Una publicación que no existe | La misma | Contesta con error y se reconoce como borrada |
| Buscar en DuckDuckGo | `html.duckduckgo.com/html/?q=site:x.com TEMA` | Descartado: unas 2 publicaciones la primera vez y un reto en las siguientes |
| Buscar en FxTwitter | — | No: 503 |
| Las publicaciones de una cuenta | `/2/profile/CUENTA/statuses` | No: falló 9 de 10 veces |
| Nitter público | — | No |

- **You.com limitó todas las búsquedas por tema que hizo Teselarify.** Fueron 6 consultas, después de otras 10 hechas a mano el mismo día: 4 dieron «Rate limited», también al repetir 20 segundos después, y 2 se rechazaron por llevar solo `site:`. Ninguna dio publicaciones: el recorrido completo con «meta ads» solo está comprobado con respuestas inventadas. No se insistió, así que no se sabe cuánto dura el límite.
- **Las condiciones de You.com dejan dudas.** Su [política de uso](https://you.com/aup) prohíbe copiar o guardar para reutilizar «partes significativas» de su contenido y usar bots sin permiso escrito, y [sus condiciones](https://you.com/terms) limitan la automatización a su API o a lo que permitan expresamente. El servidor MCP gratuito es suyo, no pide clave y está [documentado para agentes](https://you.com/docs/build-with-agents/mcp-server.md), con 100 consultas al día. Teselarify lo usa solo para encontrar publicaciones y **de la respuesta guarda solo la dirección de cada una**: ni títulos, ni descripciones, ni fragmentos. Que eso cumpla es una interpretación nuestra, no algo que You.com haya confirmado.
- Se permite 20 consultas en 24 horas, contando los reintentos, y la cuenta se guarda. En cada investigación hace 5 búsquedas como mucho, contando las cuentas, de una en una y con 10 segundos de espera antes de cada una.
- Si You.com limita, espera 20 segundos y repite una sola vez. Si sigue, no busca más y lee lo ya encontrado.
- Se leen 30 publicaciones como mucho por investigación. FxTwitter [admite 1.000 peticiones por minuto](https://docs.fxembed.com/api/introduction/); aquí se deja una pausa de 2 segundos entre dos.
- El código bueno de FxTwitter es el `code` del cuerpo. Un 401 es una publicación privada, no un bloqueo.
- La fecha sale del número de la publicación: `(número >> 22) + 1288834974657` son milisegundos desde 1970. Así se descartan las antiguas sin leerlas.
- Una publicación que solo lleva enlaces, imágenes o vídeo entra como fuente sin texto. Los vídeos no se transcriben y el texto de una publicación citada no se guarda.

Probado el 29 de diciembre de 2026, y descartado:

| Qué se pidió | Qué pasó |
|---|---|
| Una publicación por oEmbed (`publish.x.com/oembed`) | 200, con el texto cortado si es largo, sin hora ni métricas |
| La misma en `cdn.syndication.twimg.com/tweet-result` | 403, «Forbidden» |
| El perfil en `syndication.twitter.com/srv/timeline-profile` | 429, «Rate limit exceeded», en la primera petición |

## Reddit

**Búsqueda desactivada. Solo entran los hilos que pega el usuario.** Teselarify no hace ninguna petición a Reddit.

El 30 de diciembre de 2026, Reddit pidió un captcha también en un navegador normal sin sesión. Los captchas no se eluden, así que no hay forma de buscar ni leer solos.

**Pegar un hilo.** El usuario lo abre en su navegador, copia el texto y lo pega con su dirección. Es una fuente más, pero nadie ha comprobado que el texto sea el de esa dirección: lleva siempre la marca «texto pegado por el usuario, sin comprobar», también en cada cita. Lo que no diga el usuario, como el autor, la fecha o los votos, queda como desconocido.

Probado antes, el 29 de diciembre de 2026, con curl 8.23.0 y un agente de usuario genérico.

| Qué se pidió | Qué pasó |
|---|---|
| El RSS de una comunidad (`www.reddit.com/r/…/.rss`) | 404, un feed vacío «Not Found» |
| La misma comunidad en `.json` | 403, «You've been blocked by network security» |
| Archivo de terceros Arctic Shift | 301 a la misma dirección, en bucle |
| Archivo de terceros PullPush | Sin respuesta en 25 segundos |

Leído, en blogs de terceros y no en anuncios oficiales: Reddit cerró el `.json` sin sesión en mayo de 2026 y el RSS en noviembre de 2026. La API oficial pide cuenta y registro.

Tampoco se usa You.com para Reddit: habría que guardar el texto que devuelve, y su política lo prohíbe. Usar una copia hecha por terceros, si alguna vuelve a funcionar, sería una decisión aparte.

## YouTube

Probado el 2026-12-29 con yt-dlp 2026.08.19 y sin cuenta. **Activo.**

| Qué | Resultado |
|---|---|
| Buscar por tema | Sí. Los términos excluidos van en la búsqueda, como `-"palabra"` |
| Ordenar por vistas | Sí |
| Ordenar por fecha | No: devuelve lo mismo que por relevancia. Se ordena aquí, con la fecha aproximada que da la búsqueda |
| Listar una cuenta (`/@CUENTA/videos`) | Sí, de más nuevo a más antiguo, con vistas y sin fecha. Una que no existe da un 404 |

Leído, en la [wiki de yt-dlp](https://github.com/yt-dlp/yt-dlp/wiki/Extractors): sin cuenta se pueden leer unos 300 vídeos por hora y conviene dejar de 5 a 10 segundos entre dos descargas.

## TikTok

Probado el 2026-12-29 con curl y con Chromium sin ventana. **Activo.** Por tema encuentra cuentas, no todos los vídeos, y necesita Chromium.

| Qué | Dirección | Resultado |
|---|---|---|
| Buscar cuentas por tema | `/search/user?q=TEMA` | Sí, con Chromium: unas 10 cuentas, sin captcha |
| Listar una cuenta | `/embed/@CUENTA` | Sí: unos 13 vídeos con número, descripción y vistas. Los fijados van delante |
| Leer un vídeo | `/@CUENTA/video/NÚMERO` | Sí: autor, descripción, vistas, «me gusta», comentarios y duración |
| Transcripción | La dirección que trae la página del vídeo | Sí, cuando TikTok la ha sacado del audio. Hay vídeos que no la tienen |
| Buscar vídeos por tema | `/search`, `/tag`, `/discover` | No: respuesta vacía o captcha |

- Las cuentas salen por parecido del nombre, y siempre sale alguna: una búsqueda de letras al azar dio otras 10. Por eso solo entran los vídeos cuya descripción lleva todas las palabras de la búsqueda, y una página sin cuentas se trata como un bloqueo.
- Con «recetas» y sin límite de antigüedad, se miraron 6 cuentas y salieron al menos 5 vídeos que hablan de ello. No se midió cuántos quedan con los 30 días normales; serán menos.
- Una cuenta que no existe da un 400. Un vídeo borrado da una página normal con un código distinto de 0.
- La fecha sale del número del vídeo: `número >> 32` son segundos desde 1970.
- No se usa yt-dlp: resuelve por su cuenta un reto de la web, y aquí los retos no se eluden.
- Los subtítulos traducidos por TikTok no se usan.
- La página montada nombra el captcha en sus guiones aunque no salga. Se reconoce por los nombres de su recuadro, sin comprobar: en las pruebas no salió ninguno. Si fallan, una página sin cuentas se trata igual: no se busca más.

## Instagram

Probado el 2026-12-29 con curl y con Chromium sin ventana. **Activo.** Chromium solo hace falta de reserva.

| Qué | Dirección | Resultado |
|---|---|---|
| Buscar por tema | `POST /api/graphql` | Sí, con curl: 12 reels por página, de cualquier fecha, con autor, descripción y vistas |
| Buscar por tema, de reserva | `/popular/TEMA-CON-GUIONES/` | Sí, con Chromium: 12 reels. Con curl la página llega sin ellos |
| Listar una cuenta | `/CUENTA/embed/` | Sí: 6 publicaciones |
| Leer una publicación | `/p/CÓDIGO/embed/captioned/` | Sí: autor, descripción, «me gusta», comentarios y, en los vídeos, vistas y duración |
| Transcripción | — | No hay subtítulos. Los reels entran solo con su descripción |

- La búsqueda es la que hace la propia página pública. Primero se abre `/popular/TEMA/`, que da dos fichas (`LSD` y `csrf_token`) y unas cookies de visitante. Con ellas se envía un formulario con el tema, el cursor de la página y el número de la consulta, `doc_id`. Sin las cabeceras `Sec-Fetch-*` contesta con una página web. Las fichas y las cookies se tiran al acabar.
- Funciona con el nombre de programa normal de Teselarify, sin hacerse pasar por un navegador.
- Cada búsqueda pide hasta 4 páginas. «Recetas de pan» dio 48 reels, 34 de 2026; «meta ads andromeda», 44, 18 de 2026; «testeo de creatividades», ninguno.
- Con un `doc_id` que no existe, Instagram contesta «document … was not found». Ahí se pasa a Chromium. Para ponerlo al día, mira qué número envía la página de un tema en las herramientas del navegador y cambia `INSTAGRAM_CONSULTA_NUMERO`. Un bloqueo no es un cambio: se deja de buscar sin probar Chromium.
- Una cuenta o una publicación que no existe da una página normal con `contextJSON` a `null`. Si `contextJSON` no está, Instagram está enseñando otra cosa y el canal para.
- La fecha sale del código, que es un número en base 64: `(número >> 23) + 1314220021721` son milisegundos desde 1970. En dos publicaciones se desvió 0 y 36 segundos de la que da Instagram.
- Chromium abre una página por búsqueda, una tras otra, con un perfil vacío que se borra después y sin ver la carpeta personal del usuario.
- Con la antigüedad normal de 30 días quedan pocos reels: los temas populares mezclan fechas.

## Descartado para TikTok e Instagram

- **tikwm.com**: tiene delante un control de Cloudflare.
- **tiktok-private-api**: usa una clave ajena y firma como dispositivos inventados.
- **Evil0ctal/Douyin_TikTok_Download_API**: solo busca vídeos con una sesión.
- **RSS de Bing**: no devuelve vídeos.
- **Apify**: es de pago.
