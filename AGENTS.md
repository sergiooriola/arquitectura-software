# Instrucciones para agentes

Este repositorio es un libro en Quarto, público y publicado en <https://sergiooriola.github.io/arquitectura-software/>. Antes de escribir o revisar un capítulo, lee [CONTRIBUTING.md](CONTRIBUTING.md): contiene la plantilla, las reglas de redacción, las convenciones de las fuentes, la definición de terminado, cómo se revisa y el flujo de trabajo. Este archivo solo añade lo que necesita un agente.

Lo pendiente son las incidencias de GitHub: una por capítulo, agrupadas en un hito por bloque.

## Comandos

- `mise install`: instala las versiones de Quarto, lychee y Python fijadas en `mise.toml`.
- `mise run comprobar`: prueba las comprobaciones (`mise run pruebas`), genera el libro y lanza las comprobaciones automáticas. Tiene que pasar antes de abrir la PR.
- `quarto preview`: sirve el libro en local y lo actualiza al guardar.

## Cómo se escribe un capítulo

1. **Fuentes primero.** Antes de escribir, reúne las fuentes vigentes del tema y compruébalas: el estado de cada RFC en el RFC Editor, la documentación oficial actual y la edición vigente de cada libro en la web de su editorial. No escribas cifras ni detalles de memoria.
2. **Escribe** en una rama propia siguiendo CONTRIBUTING.md, y añade las obras a `referencias.bib`.
3. **Comprueba:** `mise run comprobar`, y revisa el capítulo en un navegador, diagramas incluidos.
4. **Revisión independiente**, antes de fusionar, con los criterios de «Cómo se revisa un capítulo» de CONTRIBUTING.md. La hacen los agentes que no han escrito el capítulo, desde la rama:
   - `codex --search exec -s read-only --ephemeral "Revisa los cambios de esta rama respecto a main (git diff main...HEAD) según «Cómo se revisa un capítulo» de CONTRIBUTING.md. Comprueba en la web cada fuente citada. Informa solo de problemas reales, cada uno con archivo:línea, qué falla y cómo corregirlo."`. (`codex review` no admite instrucciones propias junto con `--base`.)
   - `gemini-review --base main`, que no tiene acceso a la red, así que solo revisa la exactitud técnica y el orden de los conceptos.

   En las PR que no son de capítulos (herramientas, CI), basta `pr-review --author <claude|codex|gemini>`, con la herramienta que escribió el cambio.

   Corrige lo confirmado y explica en la PR lo que descartes.
5. **PR** con la plantilla del repositorio. Fusiónala tú cuando la revisión esté hecha y la CI en verde sobre el mismo commit: el propietario autorizó el 5 de diciembre de 2026 que los agentes fusionen sin pedirle aprobación en este repositorio, aunque sea público y aunque la PR toque la CI, las comprobaciones o estas instrucciones. Cuéntale en tu resumen qué has fusionado.
