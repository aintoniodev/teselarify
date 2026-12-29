# Qué se puede leer de cada red sin cuenta

Pruebas hechas sin cuentas, sin cookies, sin APIs de pago y sin proxies. No se eluden captchas ni bloqueos: ante el primer rechazo se deja de insistir.

**Probado** es lo que se ejecutó. **Leído** es lo que dicen otras páginas o el código de una herramienta, sin comprobarlo. Son muy pocas peticiones de una sola sesión: no dicen cuánto aguanta cada vía. Todas las que funcionan son no oficiales, incumplen las condiciones de esas redes y pueden dejar de funcionar cualquier día.

## X

**Canal desactivado.** Probado el 29 de diciembre de 2026 con curl 8.23.0 y su agente de usuario por defecto.

| Qué se pidió | Qué pasó |
|---|---|
| Una publicación por oEmbed (`publish.x.com/oembed`) | 200. Da autor, el día (sin hora) y el texto, cortado si es largo. Sin métricas ni vídeo |
| La misma publicación en `cdn.syndication.twimg.com/tweet-result` | 403, «Forbidden» |
| El perfil en `syndication.twitter.com/srv/timeline-profile` | 429, «Rate limit exceeded», en la primera petición. El cupo se reponía unos 5 minutos después; no se volvió a pedir |

No se sabe si el 403 se debe a curl, a la IP o a esa dirección.

No se probó, por el bloqueo: la búsqueda, `yt-dlp` ni herramientas de terceros.

Leído: la búsqueda pide cuenta. `yt-dlp` puede leer publicaciones sueltas como invitado, con métricas, pero no busca ni lista cuentas.

Conclusión: no hay forma probada de obtener publicaciones con autor, fecha, métricas y texto completo. Leer con oEmbed las direcciones que se pongan a mano, marcadas como texto parcial y sin métricas, queda sin decidir.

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
