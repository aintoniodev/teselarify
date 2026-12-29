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

Probado el 2026-12-29 con curl y con Chromium sin ventana. **Activo solo por cuentas y enlaces concretos.**

| Qué | Dirección | Resultado |
|---|---|---|
| Listar una cuenta | `/embed/@CUENTA` | Sí: unos 13 vídeos con número, descripción y vistas. Los fijados van delante |
| Leer un vídeo | `/@CUENTA/video/NÚMERO` | Sí: autor, descripción, vistas, «me gusta», comentarios y duración |
| Transcripción | La dirección que trae la página del vídeo | Sí, cuando TikTok la ha sacado del audio. Hay vídeos que no la tienen |
| Buscar por tema | `/search`, `/tag`, `/discover` | No: respuesta vacía o captcha |

- Una cuenta que no existe da un 400. Un vídeo borrado da una página normal con un código distinto de 0.
- La fecha sale del número del vídeo: `número >> 32` son segundos desde 1970.
- No se usa yt-dlp: resuelve por su cuenta un reto de la web, y aquí los retos no se eluden.
- Los subtítulos traducidos por TikTok no se usan.

## Instagram

Probado el 2026-12-29 con curl y con Chromium sin ventana. **Activo.** Para buscar por tema necesita Chromium.

| Qué | Dirección | Resultado |
|---|---|---|
| Buscar por tema | `/popular/TEMA-CON-GUIONES/` | Sí, con Chromium: 12 reels de cualquier fecha. Con curl la página llega sin ellos |
| Listar una cuenta | `/CUENTA/embed/` | Sí: 6 publicaciones |
| Leer una publicación | `/p/CÓDIGO/embed/captioned/` | Sí: autor, descripción, «me gusta», comentarios y, en los vídeos, vistas y duración |
| Transcripción | — | No hay subtítulos. Los reels entran solo con su descripción |

- Una cuenta o una publicación que no existe da una página normal con `contextJSON` a `null`. Si `contextJSON` no está, Instagram está enseñando otra cosa y el canal para.
- La fecha sale del código, que es un número en base 64: `(número >> 23) + 1314220021721` son milisegundos desde 1970. En dos publicaciones se desvió 0 y 36 segundos de la que da Instagram.
- Chromium abre una página por búsqueda, una tras otra, con un perfil vacío que se borra después y sin ver la carpeta personal del usuario.
- Con la antigüedad normal de 30 días quedan pocos de los 12 reels: los temas populares mezclan fechas.
