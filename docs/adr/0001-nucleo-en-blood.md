# Núcleo en Blood, con programas externos para lo demás

El servidor local, el MCP, la base de datos, la comprobación de citas y los informes se escriben en Blood 0.0.26, fijado para este proyecto. Lo eligió el usuario por preferencia propia, sabiendo que Blood está en fase muy temprana y cambia sin compatibilidad. La lectura de YouTube y redes, las peticiones HTTPS y los agentes se ejecutan como programas externos (`yt-dlp`, `curl`, `claude`, `codex` y otros).

## Considered Options

- **Python con interfaz en TypeScript**: encaja mejor con las herramientas de recogida, que son de Python. El usuario prefirió Blood.
- **Todo en Blood**: obligaría a mantener lectores propios de cada red y a usar un TLS que sus autores piden no usar en producción.

## Consequences

Cada programa externo se puede sustituir por uno falso en las pruebas. Subir de versión de Blood es una tarea aparte, nunca un efecto secundario.
