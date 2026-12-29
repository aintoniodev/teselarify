# Lo observado en Eciton

Observado el 29 de diciembre de 2026 en sus páginas públicas, su OpenAPI, el JavaScript que `app.eciton.app` envía a cualquier navegador y el panel con una cuenta gratuita propia, sin pagar. REA 7.2.0 analizó los 16 archivos de JavaScript y su resultado se contrastó con estas tablas. Sin saldo no se puede lanzar una investigación, así que la forma del informe sale del código, no de una respuesta real.

## Petición de investigación

`POST /api/v1/research` recibe `topic`, `goal`, `depth`, `outputLanguage` y `customization`:

| Campo | Qué es | Valor inicial en el panel |
|---|---|---|
| `platforms` | Canales | X, YouTube, Reddit, TikTok y papers (Instagram no) |
| `maxSources` | Total de fuentes, de 10 a 1.000 | 180 |
| `platformAllocation` | Reparto manual por canal | desactivado |
| `timeWindow` | Antigüedad | 30 días |
| `sortBy` | Orden | relevancia |
| `language` | Idioma de las fuentes | cualquiera |
| `maxVideosToWatch` | Vídeos que se ven | automático |
| `includeHandles`, `excludeTerms`, `minEngagement` | Filtros | vacíos |
| `customVideoUrls` | Vídeos elegidos a mano | vacío |

Los filtros vacíos y los ajustes automáticos no se envían. Valores admitidos:

- `depth`: `fast`, `standard` o `deep`, que ponen 60, 180 o 300 fuentes.
- `timeWindow`: `24h`, `7d`, `30d`, `90d`, `year` o `all`.
- `sortBy`: `relevance`, `top` o `latest`.
- `maxVideosToWatch`: de 0 a 25.
- `platformAllocation`: de 0 a 1.000 por canal, con una suma de 10 a 1.000.

## Plan

`POST /api/v1/plan` recibe tema, objetivo, profundidad y máximo de fuentes. Responde también con el saldo a cero. Devuelve `plan`:

| Campo | Qué es |
|---|---|
| `domainProfile` | Tipo de tema detectado |
| `recommendedPlatforms`, `recommendedAllocation` | Canales y fuentes para cada uno |
| `platformRationale[]` | Canal, peso en porcentaje y motivo |
| `recommendedDepth`, `recommendedVideosToWatch` | Profundidad y vídeos |
| `videoSearchQueries[]` | Búsquedas de vídeo propuestas |
| `agentGuidance` | Consejos para el agente |
| `estimate` | Duración, coste y llamadas previstas por canal |

Un botón aplica la recomendación al formulario. Para el tema de Meta Ads propuso 180 fuentes, 20 vídeos y este reparto: YouTube 35 %, TikTok 20 %, Reddit 20 %, X 15 % e Instagram 10 %.

## Informe

| Campo | Sección en pantalla |
|---|---|
| `executiveVerdict` | Overview |
| `recommendations` | Prioritized Moves |
| `tacticalPlaybook` | Tactical Playbook |
| `consensusSignals`, `contrarianInsights` | Consensus & Edge |
| `visualFindings` | Visual Proof |
| `sections` | Deep Synthesis |
| `sources` | Sources |
| `sources[].deepLessons` | Lesson Guides |
| `sources[].transcript`, `videoNotes`, `text` | Raw Transcripts |
| `platformBreakdown`, `recommendedFollowUps`, `markdown` | Reparto por canal, siguientes investigaciones y texto completo |

Forma de los elementos, según el código. Todos llevan además `sourceRefs`, los números de sus fuentes:

| Lista | Campos |
|---|---|
| `recommendations[]` | `title`, `recommendation`, `expectedImpact`, `priority` |
| `tacticalPlaybook[]` | `step`, `action`, `rationale` |
| `consensusSignals[]` | `claim`, `explanation` |
| `contrarianInsights[]` | `insight`, `whyItMatters` |
| `visualFindings[]` | `observation`, `whyVisualMatters` (sin minuto en pantalla) |
| `sections[]` | `heading`, `summary`, `bullets[]` |

Una guía tiene `coreThesis`, `keyMetricsAndNumbers[]` y `detailedLessons[]`, con cita y aplicación. En el código no aparecen trampas ni lista de pasos.

Cada fuente lleva además número, canal, título, autor, enlace, métricas, `takeaway` y `visualHighlights`. `mediaMode: "native_video"` marca los vídeos vistos. El informe se descarga como un único HTML con los datos dentro. Las guías por fuente se generan cuando se piden.

## Panel y MCP

- Páginas: inicio, informes, MCP y API, saldo y cuenta. En la cuenta se eligen la profundidad, el idioma y los canales iniciales.
- Estados: `queued`, `harvesting`, `watching`, `synthesizing`, `completed` y `failed`. No se ve ningún botón para cancelar.
- Las fuentes de un informe se filtran por canal y texto, y las que parecen ruido se ocultan. También se puede buscar en las transcripciones.
- 9 herramientas MCP: planificar, iniciar, leer el informe, pedir lecciones, estudiar una URL, buscar en lo guardado, listar informes, estimar y consultar el saldo.
- No se debe copiar su visor de informes: el `iframe` combina `allow-scripts` y `allow-same-origin`, y no filtra el tipo de dirección de las fuentes.

## No visible desde el navegador

Prompts, proveedores de datos, selección de vídeos y cálculo del consenso. Ocurren en su servidor. Tampoco se ha visto un informe real ni los mensajes de progreso, porque exigen pagar.
