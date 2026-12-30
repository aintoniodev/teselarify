# Qué se puede leer de cada red sin cuenta

Pruebas hechas sin cuentas, sin cookies, sin APIs de pago y sin proxies. No se eluden captchas ni bloqueos: ante el primer rechazo se deja de insistir.

**Probado** es lo que se ejecutó. **Leído** es lo que dicen otras páginas o el código de una herramienta, sin comprobarlo. Son muy pocas peticiones de una sola sesión: no dicen cuánto aguanta cada vía. Todas las que funcionan son no oficiales, incumplen las condiciones de esas redes y pueden dejar de funcionar cualquier día.

## X

**Activo, con pocas publicaciones.** X no deja buscar ni leer sin cuenta: se busca en DuckDuckGo y se lee en FxTwitter. Son dos servicios de terceros: **el primero recibe lo que se busca, y el segundo, qué publicaciones se leen.** La vía no es oficial y puede dejar de funcionar.

Probado el 30 de diciembre de 2026 con curl y un agente de usuario genérico:

| Qué | Dirección | Resultado |
|---|---|---|
| Buscar por tema | `html.duckduckgo.com/html/?q=site:x.com TEMA` | A veces: 200 con unas 2 publicaciones, y el resto páginas de ayuda de X. O un reto, con un 202 |
| Leer una publicación | `api.fxtwitter.com/2/status/NÚMERO` | Sí, todas las que se pidieron, en unos 2,5 s: autor, fecha, texto entero, vistas, «me gusta», respuestas e idioma |
| Leer un artículo largo | La misma | Sí: el texto de la publicación es solo un enlace, y el artículo viene entero en `status.article.content.blocks` |
| Una publicación que no existe | La misma | Contesta con error y se reconoce como borrada |
| Buscar en FxTwitter | — | No: 503 |
| Las publicaciones de una cuenta | `/2/profile/CUENTA/statuses` | No: falló 9 de 10 veces |
| Nitter público | — | No |

- **El límite está en DuckDuckGo.** Una búsqueda suelta funcionó y la siguiente, 33 segundos después y con filtro de fecha, dio el reto («Select all squares containing a duck»). Seis minutos más tarde, en la prueba con Teselarify y el tema «meta ads», la primera búsqueda también lo dio: 1 búsqueda, 0 publicaciones. No se insistió, así que no se sabe cuánto dura el bloqueo ni cuántas búsquedas seguidas aguanta.
- Por eso se busca de una en una, con 10 segundos de espera antes de cada búsqueda y 10 como mucho por investigación, contando las cuentas. No está probado que ese ritmo evite el reto. Cuando sale, no se busca más y se lee lo ya encontrado.
- Se leen 30 publicaciones como mucho por investigación. FxTwitter [admite 1.000 peticiones por minuto](https://docs.fxembed.com/api/introduction/); aquí se deja una pausa de 2 segundos entre dos.
- El código bueno de FxTwitter es el `code` del cuerpo. Un 401 es una publicación privada, no un bloqueo.
- La fecha sale del número de la publicación: `(número >> 22) + 1288834974657` son milisegundos desde 1970. Así se descartan las antiguas sin leerlas.
- Una cuenta se busca con `site:x.com/CUENTA`. Eso no se ha probado de verdad, solo con páginas inventadas.
- Una publicación que solo lleva enlaces, imágenes o vídeo entra como fuente sin texto. Los vídeos no se transcriben y el texto de una publicación citada no se guarda.

Probado el 29 de diciembre de 2026, y descartado:

| Qué se pidió | Qué pasó |
|---|---|
| Una publicación por oEmbed (`publish.x.com/oembed`) | 200, con el texto cortado si es largo, sin hora ni métricas |
| La misma en `cdn.syndication.twimg.com/tweet-result` | 403, «Forbidden» |
| El perfil en `syndication.twitter.com/srv/timeline-profile` | 429, «Rate limit exceeded», en la primera petición |

## Reddit

**Canal desactivado.** Probado el 29 de diciembre de 2026 con curl 8.23.0 y un agente de usuario genérico.

| Qué se pidió | Qué pasó |
|---|---|
| El RSS de una comunidad (`www.reddit.com/r/…/.rss`) | 404, un feed vacío «Not Found» |
| La misma comunidad en `.json` | 403, «You've been blocked by network security» |
| Archivo de terceros Arctic Shift | 301 a la misma dirección, en bucle |
| Archivo de terceros PullPush | Sin respuesta en 25 segundos |

No se probó, por el bloqueo: oEmbed, `old.reddit.com`, las páginas HTML, `yt-dlp` ni leer una publicación suelta.

Leído, en blogs de terceros y no en anuncios oficiales: Reddit cerró el `.json` sin sesión en mayo de 2026 y el RSS en noviembre de 2026. La API oficial pide cuenta y registro.

Conclusión: no hay forma probada de leer Reddit sin cuenta. Usar una copia hecha por terceros, si alguna vuelve a funcionar, sería una decisión aparte.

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
