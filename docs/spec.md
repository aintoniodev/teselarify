## Problem Statement

Aprender un tema nuevo con fuentes recientes exige ver decenas de vídeos y leer cientos de hilos y papers. Quien no tiene ese tiempo elige dos o tres creadores y confía en ellos. Los agentes tienen el mismo problema: razonan bien, pero parten de contexto antiguo.

Eciton resuelve esto como servicio de pago. El usuario quiere lo mismo en su ordenador, sin APIs de pago y usando las suscripciones que ya tiene.

## Solution

Teselarify recoge fuentes recientes de seis canales, hace que Gemini vea los vídeos elegidos y entrega ese material a un agente, que redacta un informe. Cada afirmación cita texto que se puede localizar en su fuente. Se usa desde un panel web local en español o desde cualquier agente por MCP.

La base iguala las funciones que describe el artículo de Eciton. Los addons, como `deepify` y Singularity, vienen después y se comparan contra ella.

## User Stories

1. Como usuario, quiero lanzar una investigación con un tema y un objetivo, para no buscar fuentes a mano.
2. Como usuario, quiero un plan con canales y búsquedas recomendadas, para corregirlo antes de gastar cuota.
3. Como usuario, quiero una estimación de duración y cuota, para saber si cabe hoy.
4. Como usuario, quiero elegir entre 10 y 1.000 fuentes, para ajustar la profundidad.
5. Como usuario, quiero repartir las fuentes por canal, para dar peso a los que importan en cada tema.
6. Como usuario, quiero limitar la antigüedad de las fuentes, para no aprender lo que ya no funciona.
7. Como usuario, quiero filtrar por idioma, interacción mínima, cuentas y términos excluidos, para reducir ruido.
8. Como usuario, quiero añadir vídeos concretos, para incluir los que ya conozco.
9. Como usuario, quiero fuentes de YouTube con transcripción, para que el informe use lo que se dice.
10. Como usuario, quiero papers de OpenAlex y arXiv, para contrastar opiniones con estudios.
11. Como usuario, quiero publicaciones de X y los hilos de Reddit que yo pegue, para conocer lo que discuten los profesionales. Reddit no deja leer sin cuenta: ver [redes](redes.md#reddit).
12. Como usuario, quiero publicaciones de TikTok e Instagram, para ver qué formatos funcionan ahora.
13. Como usuario, quiero que un canal que exige iniciar sesión quede desactivado y avisado, para no arriesgar una cuenta sin decidirlo.
14. Como usuario, quiero que un canal que falla no detenga los demás, para obtener igualmente un informe.
15. Como usuario, quiero ver qué canales se quedaron cortos y por qué, para no confundir falta de datos con falta de debate.
16. Como usuario, quiero que Gemini vea los vídeos con más señal, para captar lo que aparece en pantalla y nadie dice.
17. Como usuario, quiero saltar al minuto exacto de cada hallazgo visual, para comprobarlo.
18. Como usuario, quiero un veredicto breve, para entender la conclusión en un minuto.
19. Como usuario, quiero acciones priorizadas y un playbook, para saber qué hacer.
20. Como usuario, quiero separar consenso de opiniones contrarias, para no tomar una opinión suelta como un hecho.
21. Como usuario, quiero ver orígenes independientes y menciones, para detectar lo que solo es viral.
22. Como usuario, quiero que cada afirmación enlace a sus fuentes, para comprobarla.
23. Como usuario, quiero que se rechacen las citas que no están en su fuente, para no fiarme de texto inventado.
24. Como usuario, quiero que las citas sigan en su idioma original, para poder localizarlas.
25. Como usuario, quiero el informe en español por defecto y en otro idioma si lo pido, para compartirlo.
26. Como usuario, quiero una página por fuente con sus métricas, notas y transcripción, para profundizar.
27. Como usuario, quiero una guía de 8 a 12 lecciones de una fuente, para aprenderla sin verla entera.
28. Como usuario, quiero estudiar una sola URL, para no lanzar una investigación completa.
29. Como usuario, quiero buscar en investigaciones anteriores, para reutilizar lo que ya sé.
30. Como usuario, quiero que se me ofrezca un informe reciente sobre el mismo tema, para no gastar cuota dos veces.
31. Como usuario, quiero lanzar desde el panel con Claude Code o Codex, para no abrir un agente aparte.
32. Como usuario, quiero ver el progreso en directo y cancelar, para no esperar a ciegas.
33. Como usuario, quiero que una investigación interrumpida continúe, para no perder lo recogido.
34. Como usuario, quiero un inicio con totales, gráficos e investigaciones recientes, para ver mi trabajo de un vistazo.
35. Como usuario, quiero sugerencias de siguientes investigaciones, para cubrir los huecos que quedaron.
36. Como usuario, quiero exportar un informe a HTML, Markdown y PDF, para compartirlo sin abrir mi ordenador.
37. Como usuario, quiero tema claro y oscuro, para leer cómodo.
38. Como usuario, quiero ver cuánta cuota gratuita queda, para saber cuándo esperar.
39. Como agente, quiero hacer por MCP lo mismo que el panel, para investigar sin salir de mi sesión.
40. Como agente, quiero leer las fuentes por partes, para no llenar mi contexto.
41. Como agente, quiero saber qué citas se rechazaron y por qué, para corregirlas.
42. Como usuario, quiero que el texto de una fuente no pueda dar órdenes a mi agente, para no exponer mis archivos.

## Implementation Decisions

- **Un solo recorrido**: el agente planifica y redacta siempre por MCP. Al lanzar desde el panel, Teselarify inicia Claude Code o Codex sin ventana y ese agente usa las mismas herramientas MCP.
- **Núcleo en Blood 0.0.26** (ADR 0001): servidor local, MCP, base de datos, comprobación de citas e informes. La interfaz es HTML con el mínimo JavaScript.
- **Programas externos**: `yt-dlp` y las herramientas de cada red, `curl` para HTTPS, y `claude` o `codex`. Todos se llaman a través de una sola pieza, que fija tiempo límite, cancelación y tamaño máximo de salida.
- **Todo en local** (ADR 0002): solo se aceptan conexiones del propio ordenador, y se comprueba el origen de cada petición para que otra web no pueda usar el panel.
- **Estados de una investigación**: planificada, en cola, recogiendo, viendo vídeos, redactando, completa, incompleta, fallida o cancelada. El estado se guarda en cada paso y permite continuar.
- **Petición**: tema, objetivo, profundidad, idioma del informe, canales, máximo de fuentes, reparto, antigüedad, orden, idioma de las fuentes, vídeos a ver, cuentas incluidas, términos excluidos, interacción mínima y vídeos propios.
- **Informe**: veredicto, acciones, playbook, consenso, opiniones contrarias, hallazgos visuales, síntesis, reparto por canal, siguientes investigaciones y fuentes numeradas.
- **Citas**: cada afirmación lleva una o más citas literales con su fuente. Teselarify las busca en el texto guardado y rechaza las que no aparecen. Un hallazgo visual cita las notas de Gemini y un minuto. Eso prueba de dónde sale, no que Gemini haya visto bien.
- **Consenso** (ADR 0003): el agente propone qué fuentes comparten origen. Teselarify une además las que son la misma URL, enlazan a la misma pieza o tienen texto casi idéntico.
- **Herramientas MCP**: planificar, estimar, iniciar, consultar estado e informe, leer fuentes por partes, entregar el informe, obtener lecciones de una fuente, estudiar una URL, buscar en lo guardado, listar investigaciones y consultar cuota.
- **Vídeos**: la API de Gemini en su nivel gratuito recibe la URL pública de YouTube. Al agotar la cuota, la investigación espera o termina como incompleta, según elija el usuario. Nunca pasa a un nivel de pago.
- **Clave de Gemini**: se lee del entorno local. No aparece en argumentos de programas, registros ni informes.
- **Redes sin cuenta**: se prueba primero lo que funcione sin iniciar sesión. No se eluden captchas ni bloqueos. Usar herramientas no oficiales incumple las condiciones de esas redes; es un riesgo aceptado para uso personal y se explica en el README.
- **Contenido no fiable**: el texto de las fuentes se entrega como datos. El agente iniciado desde el panel solo tiene las herramientas de Teselarify, sin terminal ni acceso a archivos.
- **Datos**: fuentes, transcripciones e informes se quedan en una carpeta local fuera de Git.

## Testing Decisions

- Una buena prueba usa Teselarify desde fuera y comprueba lo que recibe el usuario o el agente, no funciones internas.
- **Un único punto de prueba**: la frontera HTTP y MCP del servidor, con los programas externos sustituidos por otros falsos que devuelven respuestas grabadas.
- **La excepción**: lo que desde fuera no se puede provocar, como que pasen meses, datos de una versión anterior o un disco que falla, se prepara cambiando la base de datos. Solo se hace con `Servidor.guardado` y `Servidor.usar_datos_de`, en `pruebas/arnes.py`; lo que se comprueba sigue siendo la respuesta HTTP o MCP.
- Con esos programas se prueban también cuota agotada, canal caído, salida cortada, programa colgado, cita inventada, texto con órdenes para el agente y reinicio a mitad de una investigación.
- La exportación y el panel se comprueban en un navegador.
- Las pruebas con servicios reales se lanzan a mano: dependen de cuotas y de webs que cambian.

## Out of Scope

- Cuentas de usuario, cobros, saldo, alojamiento y enlaces públicos.
- `deepify`, Singularity y otros addons. Tendrán su propia spec cuando la base esté aceptada.
- APIs de pago.
- El código, la marca, los textos y el diseño exacto de Eciton.
- Windows y macOS.

## Further Notes

**Aceptación**: una investigación sobre escalado y pruebas de creatividades en Meta Ads en 2026 con 180 fuentes como mínimo y unas 297 como objetivo, 4 vídeos vistos, todas las secciones y todas las citas localizables. Si un canal exige cuenta, se indica como hueco.

**Riesgos abiertos**: X e Instagram se leen sin sesión por vías que pueden dejar de funcionar; los límites del nivel gratuito de Gemini cambian y no están confirmados para cada modelo; Blood puede tener fallos que obliguen a rodear alguna pieza.

Lo observado en Eciton está en `docs/eciton.md`, el vocabulario en `GLOSSARY.md` y las decisiones en `docs/brief.md` y `docs/adr/`.
