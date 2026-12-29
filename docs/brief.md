# Brief

## Objetivo

Construir nuestra propia versión de un sistema de investigación como [Eciton](https://eciton.app), a partir de lo que su autor cuenta en público y de su documentación pública. No se usa su código, su marca ni sus textos.

## El método que describe su autor

1. **Barrido reciente**: de 50 a 1.000 fuentes de los últimos meses en X, YouTube, Reddit, TikTok, Instagram y bases académicas (OpenAlex, arXiv).
2. **Ver los vídeos**: un modelo multimodal analiza imagen y audio, no solo la transcripción.
3. **Consenso**: cruzar fuentes independientes y separar lo que repiten muchas de lo que sostienen pocas.

## Lo que se ve desde fuera

- Informe: resumen, acciones priorizadas, playbook, consenso y opiniones contrarias, pruebas visuales, síntesis, fuentes, guías por fuente y transcripciones.
- Flujo de su [API pública](https://eciton.app/api/v1/openapi.json): planificar, estimar coste, lanzar en segundo plano, consultar el informe.
- Extras: estudiar una sola URL, buscar en investigaciones anteriores, compartir en solo lectura.
- Entradas: web, REST y MCP. Por MCP, el agente del usuario hace parte del trabajo y baja el coste.

## Lo que no se sabe

- Qué proveedores usa para X, Reddit, TikTok e Instagram.
- Cómo elige qué vídeos ver y cómo calcula el consenso.
- Sus prompts.

## Decisiones

- **Usuario**: una persona y sus agentes. Código abierto, sin cuentas, cobros ni alojamiento para terceros.
- **Primero la réplica, luego los addons**: la base imita lo que hace Eciton. `deepify` y Singularity (`op-spells`) se prueban después contra ella, uno a uno.
- **Quién piensa**: el agente del usuario planifica y redacta. Teselarify recoge fuentes, ve vídeos, guarda y comprueba citas.
- **Canales**: X, YouTube, Reddit, TikTok, Instagram y papers desde la primera versión.
- **Consenso**: se cuentan orígenes independientes, no menciones. El informe muestra ambos. No sabemos si Eciton lo hace así.
- **Coste**: sin APIs de pago. Se usan suscripciones que ya existen y niveles gratuitos.
- **Interfaz**: MCP, informe web y panel web, sin saldo ni cobros.
- **Ingeniería inversa**: con [REA](https://github.com/morluto/rea). No se paga una investigación en Eciton.
- **Tema de prueba**: escalado y pruebas de creatividades en Meta Ads, 2026.

- **Redes**: herramientas no oficiales para X, Reddit, TikTok e Instagram. Incumplen las condiciones de esas redes y pueden costar la cuenta; es un riesgo aceptado para uso personal.
- **Vídeos**: nivel gratuito de Gemini.
- **REA**: la web pública y una cuenta gratuita propia, sin pagar.

- **Dónde se ejecuta**: todo en local, en el ordenador del usuario: panel, informes, MCP y recogida. Se descartó la nube porque las suscripciones usan sesiones locales y YouTube bloquea transcripciones desde servidores.
- **Acceso**: solo desde el propio ordenador. Sin inicio de sesión ni enlaces públicos.
- **Cuentas**: se prueba primero lo que funcione sin iniciar sesión. Un canal que lo exija queda desactivado hasta que el usuario decida con qué cuenta entrar.

- **Desde el panel**: el usuario elige Claude Code o Codex, que se ejecuta en segundo plano. Por MCP, trabaja el agente que ya está usando.
- **Idioma**: panel en español; informe en español por defecto. Las citas no se traducen.
- **Tecnología**: núcleo en Blood 0.0.26 con programas externos ([ADR 0001](adr/0001-nucleo-en-blood.md)).
- **Terminado**: paridad con el artículo, medida con Meta Ads: 180 fuentes como mínimo, unas 297 como objetivo y todas las citas localizables.

La especificación está en [spec.md](spec.md) y lo observado en Eciton, en [eciton.md](eciton.md).
