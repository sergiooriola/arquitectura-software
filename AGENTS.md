# Instrucciones para agentes

Este repositorio es un libro en Quarto. Antes de escribir o revisar un capítulo, lee [CONTRIBUTING.md](CONTRIBUTING.md): contiene la plantilla, las reglas de redacción, las convenciones de las fuentes y la definición de terminado. Este archivo solo añade lo que necesita un agente.

## Comandos

- `mise install`: instala la versión de Quarto fijada en `mise.toml`.
- `quarto render`: genera el libro en `_book/`. Tiene que terminar sin ninguna línea `WARNING`.
- `quarto preview`: sirve el libro en local y lo actualiza al guardar.

## Cómo se escribe un capítulo

1. **Fuentes primero.** Antes de escribir, reúne las fuentes vigentes del tema y compruébalas: el estado de cada RFC en el RFC Editor, la documentación oficial actual y la edición vigente de cada libro en la web de su editorial. No escribas cifras ni detalles de memoria.
2. **Escribe** siguiendo CONTRIBUTING.md y añade las obras a `referencias.bib`.
3. **Comprueba el resultado:** `quarto render` sin avisos, y el capítulo revisado en un navegador, diagramas incluidos.
4. **Revisión independiente antes del commit.** La hace un agente que no ha escrito el capítulo y que recibe el capítulo y CONTRIBUTING.md, no tus conclusiones. Revisa la exactitud técnica, que cada fuente diga lo que se le atribuye y sea la vigente, y que cada concepto se defina antes de usarse. Corrige lo confirmado y explica en el commit lo que descartes.
5. **Commit** con el formato de CONTRIBUTING.md.
