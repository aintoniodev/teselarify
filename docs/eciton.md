# Lo observado en Eciton

Observado el 29 de diciembre de 2026 en sus páginas públicas, su OpenAPI y el JavaScript que `app.eciton.app` envía a cualquier navegador, sin iniciar sesión. Los formatos se leyeron a mano. REA 7.2.0 analizó los 16 archivos de JavaScript completos, pero todavía no se ha contrastado su resultado con estas tablas. Falta el panel con la sesión iniciada.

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

`POST /api/v1/plan` recibe tema, objetivo, profundidad y máximo de fuentes, y devuelve los canales recomendados.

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

Cada fuente lleva además número, canal, título, autor, enlace, métricas, `takeaway` y `visualHighlights`. `mediaMode: "native_video"` marca los vídeos vistos. El informe se descarga como un único HTML con los datos dentro. Las guías por fuente se generan cuando se piden.

## No visible desde el navegador

Prompts, proveedores de datos, selección de vídeos y cálculo del consenso. Ocurren en su servidor.
