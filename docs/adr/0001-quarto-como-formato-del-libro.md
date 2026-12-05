# 1. Quarto como formato del libro

- Estado: aceptada
- Fecha: 2026-12-05

## Contexto

La guía es un libro teórico largo, en castellano, que se lee de principio a fin. Necesita:

- navegación de libro: capítulos agrupados en bloques, índice lateral, capítulo anterior y siguiente, y búsqueda en todo el texto;
- diagramas escritos como texto, para que vivan en git junto a la prosa y se revisen en el mismo diff;
- citas bibliográficas: cada capítulo cita sus fuentes, y la misma obra se cita desde muchos capítulos;
- referencias cruzadas entre capítulos, porque cada uno enlaza los anteriores en que se apoya;
- la interfaz en castellano.

## Decisión

Escribimos el libro con [Quarto](https://quarto.org/) como proyecto de tipo libro (`project: type: book`), con la versión fijada en `mise.toml` (1.11.9, la vigente al crear el repositorio). Cubre todos los requisitos sin extensiones:

- **Libro:** partes, capítulos numerados, índice lateral, búsqueda y navegación entre capítulos ([Books](https://quarto.org/docs/books/), [Book Structure](https://quarto.org/docs/books/book-structure.html)).
- **Diagramas:** Mermaid y Graphviz integrados como bloques de código; en HTML no requieren instalar nada más ([Diagrams](https://quarto.org/docs/authoring/diagrams.html)).
- **Citas:** el procesador de citas de Pandoc (citeproc) con una bibliografía BibLaTeX única, `referencias.bib`, de modo que cada obra se describe una sola vez.
- **Castellano:** `lang: es` traduce la interfaz y los rótulos («Capítulo», «Figura») ([Document Language](https://quarto.org/docs/authoring/language.html)).
- **Otros formatos:** el mismo texto puede generar PDF y EPUB si más adelante hacen falta.

### Una lista de fuentes por capítulo, sin extensiones

En un libro HTML, Quarto pone las referencias al final de cada capítulo, con solo las obras que ese capítulo cita, salvo que exista un bloque `::: {#refs}` en algún archivo del libro. Si existe, todas las referencias van a ese bloque y las de los capítulos quedan ocultas. Lo comprobamos con Quarto 1.11.9 en un libro de prueba, y coincide con lo que explican los mantenedores en [quarto-dev/quarto-cli#9337](https://github.com/quarto-dev/quarto-cli/discussions/9337). Por eso el libro no tiene página de bibliografía global: cada capítulo termina con un apartado `## Fuentes {.unnumbered}` vacío y Quarto coloca debajo la lista.

El estilo de las citas es el predeterminado de Pandoc, Chicago autor-fecha, en castellano por `lang: es`. Probamos también el estilo CSL basado en la norma española UNE-ISO 690 (`iso690-author-date-es.csl`): no se actualiza desde 2014 y produce referencias menos legibles. Chicago tiene un defecto menor en castellano: pone coma antes de la «y» final en las listas de autores.

## Alternativas consideradas

- **Markdown en GitHub, sin generador.** Es lo más simple y GitHub dibuja Mermaid, pero no da navegación de libro ni búsqueda en todo el libro, y obliga a repetir a mano los datos de cada obra en cada capítulo que la cita.
- **MkDocs con Material for MkDocs.** Material está en mantenimiento y llega al fin de su vida el 5 de mayo de 2027 ([changelog](https://squidfunk.github.io/mkdocs-material/changelog/)), y la última versión de MkDocs es la 1.6.1, de agosto de 2024. Su sucesor, Zensical, iba por la 0.1.5 en diciembre de 2026: demasiado joven para un proyecto largo.
- **mdBook.** Es ligero y está pensado para libros, pero la documentación de su Markdown no incluye ni diagramas ni citas ([Markdown](https://rust-lang.github.io/mdBook/format/markdown.html)). Habría que añadir preprocesadores de terceros para ambas cosas.
- **La extensión `pandoc-ext/section-bibliographies`.** Es la vía que recomiendan los mantenedores de Quarto para tener bibliografías por capítulo. No hace falta, porque el comportamiento predeterminado ya las da, y así nos ahorramos código de terceros.

## Consecuencias

- Para leer el libro hay que renderizarlo (`quarto preview` o `quarto render`) o publicarlo. GitHub muestra los `.qmd` como texto, sin las citas, los diagramas ni las referencias cruzadas.
- Quarto se instala aparte (la descarga ocupa unos 140 MB) y se actualiza a mano, cambiando la versión en `mise.toml`.
- Si una versión futura de Quarto cambia la forma de colocar las referencias en los libros, la lista de fuentes de cada capítulo podría desaparecer. Las citas en el texto seguirían funcionando, y la alternativa sería la extensión `section-bibliographies`.
