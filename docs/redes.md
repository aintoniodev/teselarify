# Qué se puede leer de cada red sin cuenta

Sin iniciar sesión, sin cookies, sin APIs de pago y sin eludir captchas, retos ni límites. Son vías no oficiales, incumplen las condiciones de esas redes y pueden dejar de funcionar cualquier día. Cada prueba fue de muy pocas peticiones: no se ha medido cuánto aguantan con cientos de fuentes.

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
- Chromium abre una página por investigación, con un perfil vacío que se borra después y sin ver la carpeta personal del usuario.
- Con la antigüedad normal de 30 días quedan pocos de los 12 reels: los temas populares mezclan fechas.
