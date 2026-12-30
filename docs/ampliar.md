# Ampliar Teselarify

Lo que conviene saber antes de tocar el código. El principio de cada archivo de `src/` explica qué hace; aquí va lo que afecta a varios.

## Compilar y probar

- `./probar` comprueba los tipos, compila en modo de desarrollo y prueba. `./probar texto otro` ejecuta solo las pruebas que lleven uno de esos textos en su nombre. `./compilar` hace el programa de uso.
- No lances dos `blood build` en la misma carpeta. `BLOOD_JOBS=2` limita lo que ocupa cada una.
- `./compilar` usa `--opt 1` a propósito: Clang 23 compila mal algunos bucles con más.
- Firmas exactas: `share/skill/{std,pkg}.sig`, dentro de la instalación de Blood 0.0.26. Fuente y documentación de un símbolo: `blood show http.WorkerPool`, dentro del repo.
- Las pruebas hablan con el programa por HTTP y MCP, con programas externos falsos. `Servidor.programas.poner("yt-dlp", guion)` cambia uno en marcha, y `retener("CLAVE")` lo deja sin contestar.
- Espera a que algo ocurra con `esperar_estado` o `esperar_a`, nunca con una pausa fija ni midiendo segundos: el equipo puede estar ocupado. Para probar que algo **no** ocurre, haz pasar otra investigación por la misma cola y mira después.
- `servidor.investigar()` pone `forzar`, porque un tema repetido devuelve el que ya hay.

## Reglas del código

- Los nombres son comunes a todo el paquete, también los privados. Empieza cada uno por el del archivo: `papers_buscar`.
- Una ruta que toque disco o programas lleva `.Worker {}`. Hay cuatro hilos de trabajo: lo que dura más que una respuesta va en una tarea de fondo, y la petición solo lo deja encargado.
- Un índice fuera de sitio o un desbordamiento cierra el proceso entero. Con datos de fuera usa `get_view`, `checked_*` y `??`.
- Lo que decide una tarea de fondo se guarda antes de seguir. Tras un reinicio basta con volver a empezar.
- Dos cambios que dependen uno de otro van en la misma transacción, también si uno es de un encargo. Si después alguien tiene que enterarse, suma uno a `avisos_dados`.
- Un programa externo se lanza solo con `Programas`. Un secreto va en `Orden.entrada`, nunca en los argumentos. Una clave nueva se quita del entorno en `programas.blood` y se tacha con `clave_tachar`.
- Una respuesta a un agente con texto de fuentes lleva `AVISO_DE_TERCEROS`.
- Los estados de una investigación se comparan con las funciones de `estados.blood`.

## Datos guardados

- `MIGRACIONES`, en `almacen.blood`, solo crece por el final. Al añadir una hay que subir el tamaño del array. Un campo nuevo de `Peticion`, `Informe` o `Guia` con valor inicial no la necesita: se guardan como JSON.
- Lo que se recoge lleva su `ronda`: `canales`, `candidatas` y `fuentes`. Una consulta sobre lo que está en marcha se limita a `almacen_ronda`, y una sobre toda la investigación las suma. Una tarea de fondo usa `Almacen.avance`, que solo da la ronda en marcha.
- Una ronda que acaba mal se cierra con `almacen_cerrar_ronda`, que devuelve la investigación a como estaba. Si una columna nueva de la investigación cambia durante una ronda, guárdala en `rondas` al abrirla y devuélvela ahí.
- `bsqlite` no admite `WITH RECURSIVE`, `RIGHT JOIN`, `json_group_array` ni subconsultas que usen la tabla de fuera, y solo falla al ejecutar. Dentro de una transacción no se abre otra.
- Antes de cambiar la versión de los datos, guarda una base con la actual: `pruebas/guardar_base.py`. `DatosAnteriores`, en `pruebas/test_lanzar.py`, comprueba que se abren y continúan.
- Si cambian los `tramos` de una fuente, pon `huella = NULL` y vuelve a llamar a `buscador_indexar`. Las citas guardan su posición, así que también dejan de apuntar bien. Añadir tramos al final, como hace `paper_entero.blood`, no las mueve.

## Añadir un canal

1. Crea `src/<canal>.blood` con `<canal>_buscar` y `<canal>_leer`. Modelo: `youtube.blood`.
2. En `canales.blood`, añádelo a `CANALES`, `canal_rasgos`, `canal_buscar_sin_ordenar` y `canal_leer`, y a `canal_pieza` si admite enlaces. El plan, el formulario, los filtros, la estimación y los campos de MCP salen de ahí.
3. Cuéntaselo a los agentes en las descripciones de `mcp_plan.blood`, y a las personas en el README y en [redes.md](redes.md).
4. Para estudiar una sola dirección suya, una rama en `estudio_leer_enlace`.

Cómo tiene que contestar:

- Usa `e.busquedas`, no `e.tema`, y junta varias listas con `elegidas_por_turnos`. Da más candidatas de las pedidas: así puede cubrir lo que no dé otro canal. Si quedan resultados sin pedir y pedirlos no gasta cuota, devuelve `hay_mas` y suma `e.conocidas` a lo que pides.
- Si busca temas en una red sin cuenta, reúne cada uno en un `TemaBuscado` y júntalos con `elegidas_con_temas`, que ya trata los que fallan. Si la red bloquea la búsqueda, usa `elegidas_tras_bloqueo`: no se busca más, pero se lee lo que eligió el usuario. Una página que necesite un navegador se abre con `navegador_abrir`.
- Límite de peticiones o inicio de sesión: `.Parar`. Un fallo suelto: `.Fallo`; a los cinco seguidos se deja el canal. Si al buscar falla solo una parte, añade `elegidas_aviso(...)` como candidata y llama a `elegidas_comprobar` al leer.
- Si la búsqueda ya lo trae todo, guárdalo en `Candidata.datos`: no se pide dos veces.
- `Candidata.enlace` acaba siendo un enlace del panel. Constrúyelo tú: no uses el recibido.
- Pon en `enlaces` los de su descripción, con `enlaces_de`. Vacío (`.None`) es «no se sabe», y sus fuentes salen como origen sin confirmar.
- Una ficha o una cookie de una visita no se guarda: va en `DescargaExtra`, que la da a curl por su entrada, y su archivo se borra con `navegador_borrar`.
- Los archivos de paso van en `e.carpeta`, y el límite de cada programa es `e.espera_ms`.
- Si no conviene pedirle mucho, pon `busquedas_maximas` y `publicaciones_maximas` en sus `Rasgos`, y respétalos al buscar: con ellos se estima y se rechazan enlaces de más. Modelo: `x.blood`.
- Si pide cuenta, añádelo a `canal_desactivado` con el motivo.

## Añadir otras cosas

- **Otro sitio con papers enteros**: `paper_entero.blood` lleva la cola, el turno y las descargas, y `paper_texto.blood` saca el texto del HTML o del PDF. Toda petición a arXiv pasa por `arxiv_reservar`. Lo que después permite encontrar el paper va en la `clave` de su candidata (`papers_clave`): lo demás se borra al recogerla.
- **Un campo del plan**: `Peticion`, `CambiosDePlan` y `plan_aplicar`; `MCP_PLAN` y `MCP_PLAN_CLAVES`; `formulario_leer`, `formulario_de` y el formulario. Si solo admite unos valores, su lista va en `opciones.blood`.
- **Una sección del informe**: un campo con valor inicial en `informe.blood`, `SECCIONES`, `informe_recorrer` si lleva citas e `informe_partes`. Sin esto último no se encuentra al buscar y se puede ocultar una fuente citada. Después, `MCP_ENTREGAR`, `panel_informe.blood` y `exportar_secciones`.
- **Algo que buscar**: los pasos están al principio de `buscables.blood`.
- **Una página**: `panel_pagina_de(seccion, titulo, contenido)`. Las piezas de estilo están al principio de `panel_estilo.blood`, y los colores son siempre variables, por los dos temas: azul para datos y lo que está en marcha, naranja solo para avisos y fallos. Con una frase al lado del título, `panel_pagina_con`. Las letras van dentro del programa (`letra.blood`, con sus licencias en `licencias/`); un gráfico nuevo va en `panel_grafico.blood`, siempre con sus cifras escritas al lado. Pon `data-clave` en las filas de una lista que crece y añade la página a `pruebas/test_panel_navegador.py`.
- **Un tipo de encargo**: su constante en `almacen_lanzamiento.blood`, sus herramientas y su entrega en `mcp_encargo.blood`, su texto en `encargo.blood`, y cuándo empieza y su límite en `lanzador.blood`.
- **Un motivo de fallo que se exporte** pasa por `exportar_sin_rutas`: los programas externos escriben rutas de tus carpetas.

## Iniciar agentes

- Claude Code queda solo con las herramientas de Teselarify con `--tools ""`, `--strict-mcp-config`, `--setting-sources ""` y `--restricted`. Codex necesita apagar cada función con `--disable` y un modelo sin herramientas propias.
- No cambies `HOME` al iniciarlos: pierden la sesión. Tampoco uses `forced_login_method` en Codex, que puede cerrar la del usuario.
- `abort()` mata al grupo de procesos, pero no a quien se haya separado con `setsid`. Para eso está la marca que busca `lanzador_barrer`.

## Blood 0.0.26: lo que más sorprende

- `"""` exige un salto de línea justo después. `html"..."` de una línea pide comillas simples en los atributos, o escaparlas.
- Una plantilla `html` borra sin avisar lo que se inserte dentro de `<select>`, `<svg>`, `<math>` o `<template>`. Usa `panel_desplegable`, o `html.Html.raw_trusted` solo con datos propios.
- `catch` va en la misma línea que la llamada. Con dos tipos de fallo, `try` necesita que anotes el tipo: `let n: Option<i64> = try ...`.
- `view_escapes`: copia antes el trozo, `let t = s[a..b].clone()`.
- Un `const` de texto no sirve de patrón en `match`, y `$$` escribe un `$`.
- Cancelar una tarea cancela todo su `scope`. Para cortar solo una, dale el suyo.
- `bsqlite.Database` cabe en un `Mutex` dentro de un `layer`, y un `layer` puede usar otro anterior de la misma lista de `provide`.
- `std.json.decode` ignora los campos que no conoce. Los que pueden venir a `null` tienen que ser `Option`.
