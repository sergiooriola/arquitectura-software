# Cómo se escribe esta guía

Este documento recoge las convenciones del libro y lo que hace falta para dar un capítulo por terminado. Las razones del formato están en [docs/adr/0001-quarto-como-formato-del-libro.md](docs/adr/0001-quarto-como-formato-del-libro.md).

## Estructura del repositorio

| Ruta | Contenido |
|------|-----------|
| `_quarto.yml` | Configuración del libro y orden de los bloques y capítulos. |
| `index.qmd` | Presentación de la guía. |
| `capitulos/esencial.qmd` | *Lo esencial*: el libro entero en un capítulo. |
| `capitulos/<bloque>/<capitulo>.qmd` | Un archivo por capítulo, agrupados en una carpeta por bloque. |
| `referencias.bib` | Bibliografía única del libro, en BibLaTeX. |
| `estilos/` | Capas de los temas claro y oscuro, como los colores de los diagramas. |
| `docs/adr/` | Registro de decisiones sobre cómo se hace el libro. |
| `mise.toml` | Versiones fijadas de Quarto, lychee y Python, y las tareas `pruebas` y `comprobar`. |
| `scripts/comprobar.py` | Las comprobaciones automáticas de la definición de terminado. |
| `tests/` | Las pruebas de esas comprobaciones. |
| `lychee.toml` | Configuración de la comprobación de enlaces. |
| `.github/workflows/libro.yml` | CI: comprueba cada PR y publica `main` en GitHub Pages. |

Los nombres de archivo no llevan número. El orden de los capítulos lo da `_quarto.yml`, así que cambiarlo no rompe ni los enlaces ni las direcciones de las páginas.

## Plantilla de capítulo

```markdown
# Título del capítulo {#sec-identificador}

## El problema

Por qué existe lo que explica el capítulo: qué dificultad resuelve.

## …

Las secciones del contenido, una idea cada vez.

## Compromisos

Cuándo conviene cada opción y qué cuesta.

## En resumen

## Para profundizar {.unnumbered}

## Fuentes {.unnumbered}
```

El apartado *Fuentes* se deja vacío: Quarto coloca debajo la lista de las obras que cita el capítulo (véase el ADR 0001).

## Reglas de redacción

- **Castellano de España y prosa.** Párrafos que se leen seguidos, no apuntes. Las listas, solo para enumeraciones de verdad.
- **Primero, el problema.** El capítulo explica qué dificultad resuelve antes de presentar la solución.
- **Definir antes de usar.** Ningún término aparece antes de su definición. Si se definió en un capítulo anterior, la primera vez que aparece en el capítulo nuevo se enlaza con `@sec-identificador`.
- **Una idea cada vez, con un ejemplo concreto.** Cada capítulo tiene al menos un ejemplo trabajado paso a paso. Los ejemplos son inventados y realistas, y no tratan de personas ni de empresas reales.
- **Términos.** En castellano y, la primera vez que salen en el libro, con el término inglés en cursiva entre paréntesis: «latencia (*latency*)». Si en castellano no hay un término asentado y se usa el inglés, va en cursiva, como cualquier extranjerismo sin adaptar. Los nombres propios de productos y protocolos (Kubernetes, HTTP) no llevan cursiva.
- **Compromisos explícitos.** Cada opción, con lo que gana, lo que cuesta y cuándo conviene.
- **Diagramas donde ayuden.** En Mermaid (bloque `{mermaid}`) o Graphviz (bloque `{dot}`), con pie de figura y etiqueta para poder citarlos desde el texto:

  ````markdown
  ```{mermaid}
  %%| label: fig-viaje-peticion
  %%| fig-cap: "El viaje de una petición HTTP."
  flowchart LR
    Cliente --> Servidor
  ```
  ````

- **Solo teoría.** Sin preguntas, ejercicios, cuestionarios ni pasos de instalación o configuración. El código aparece solo cuando aclara una idea, por ejemplo un mensaje HTTP.
- **Extensión.** Entre 3500 y 6500 palabras, lo que se lee de una sentada. La excepción es *Lo esencial*, que resume el libro entero para quien solo lea un capítulo: entre 7000 y 10 000 palabras.

## Fuentes y citas

Las fuentes válidas son, por este orden de preferencia:

1. los estándares: RFC del IETF, recomendaciones del W3C, normas ISO;
2. la documentación oficial de cada tecnología;
3. los libros de referencia y los artículos clásicos.

Además:

- **Vigencia.** De cada RFC se comprueba en el [RFC Editor](https://www.rfc-editor.org/) que ningún otro lo ha dejado obsoleto (*Obsoleted by*). De cada libro se comprueba en la web de la editorial cuál es la edición vigente. Nada deprecado.
- **Cifras.** Ninguna cifra sin su cita.
- **Cómo se cita.** Con la clave de `referencias.bib`: `[@rfc9110]`, o con la parte concreta: `[@rfc9110, sec. 9.2.2]`.
- **Claves.** Los RFC, `rfc` y el número: `rfc9110`. El resto, primer apellido o la organización, año y primera palabra significativa del título, en minúsculas y sin tildes: `kleppmann2017designing`, `kubernetes2026pods`. En la documentación sin fecha, el año es el de la consulta.
- **Tipos de entrada.**
  - `@report` para los RFC, con `type = {RFC}`, `number`, `institution = {IETF}`, `doi` y `url`.
  - `@book` para los libros. El campo `edition` solo se pone a partir de la segunda edición.
  - `@online` para la documentación, con `urldate`, la fecha de consulta.
  - `@article` o `@inproceedings` para los artículos.
- **Para profundizar.** De tres a cinco recursos. De cada uno, una o dos frases sobre qué aporta, y la cita con `@clave` para que su referencia completa aparezca en *Fuentes*.

## Definición de terminado

Un capítulo está terminado cuando:

1. sigue la plantilla: empieza por el problema, tiene al menos un ejemplo trabajado paso a paso, hace explícitos los compromisos y termina con *Para profundizar* y *Fuentes*;
2. define cada concepto antes de usarlo y enlaza los capítulos anteriores en que se apoya;
3. cita una fuente vigente para cada cifra y cada afirmación que no sea evidente;
4. tiene la extensión que fijan las reglas de redacción;
5. pasa `mise run comprobar`;
6. se ha revisado renderizado, diagramas incluidos;
7. ha pasado una revisión independiente, que se describe más abajo: lo confirmado está corregido y lo descartado, explicado en la PR.

## Comprobaciones automáticas

`mise run comprobar` comprueba lo que puede comprobar una herramienta, y la CI lo lanza en cada PR. Antes prueba el propio script con `mise run pruebas`. Comprueba:

- que `quarto render` termina sin avisos, con lo que todas las citas y referencias cruzadas se resuelven;
- que cada capítulo está en la lista de capítulos de `_quarto.yml`, tiene un identificador `sec-…`, empieza por *El problema* y termina con *Compromisos*, *En resumen*, *Para profundizar* y *Fuentes*, este último vacío;
- que cada diagrama tiene etiqueta y pie;
- que la extensión está dentro de los límites;
- que ningún enlace del libro ni de la documentación está roto (si una web no contesta a tiempo, se avisa pero no falla); los que apuntan a la web del libro se comprueban contra el libro recién generado.

Lo demás de la definición de terminado lo juzga la revisión.

## Cómo se revisa un capítulo

La revisión la hace alguien que no ha escrito el capítulo y que parte del texto, no de las conclusiones de su autor. Comprueba:

- **la exactitud técnica:** que lo que se afirma es correcto y está vigente;
- **las fuentes:** que cada fuente dice lo que se le atribuye, que es la vigente (el RFC no está obsoleto, el libro está en su última edición) y que ninguna cifra queda sin cita;
- **el orden de los conceptos:** que ninguno se usa antes de definirse en ese capítulo o en uno anterior;
- **las reglas de redacción** de este documento.

## Flujo de trabajo

Cada capítulo va en su propia rama y su propia PR, que cierra la incidencia del capítulo. Se fusiona cuando la revisión está hecha y la CI está en verde sobre el mismo commit. Al fusionar en `main`, la CI publica el libro en GitHub Pages.

## Commits

Los mensajes siguen [Conventional Commits 1.0.0](https://www.conventionalcommits.org/es/v1.0.0/) y se escriben en castellano, como el libro. Los tipos son `docs` para el contenido, `build` para la configuración de Quarto y las herramientas, `ci` para la integración continua y `chore` para el mantenimiento. El ámbito es el identificador del capítulo: `docs(dns): escribe el capítulo sobre DNS`.
