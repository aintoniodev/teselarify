# Qué se puede leer de cada red sin cuenta

Pruebas hechas sin cuentas, sin cookies, sin APIs de pago y sin proxies. No se eluden captchas ni bloqueos: ante el primer rechazo se deja de insistir.

**Probado** es lo que se ejecutó. **Leído** es lo que dicen otras páginas o el código de una herramienta, sin comprobarlo. Son muy pocas peticiones de una sola sesión: no dicen cuánto aguanta cada vía.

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
