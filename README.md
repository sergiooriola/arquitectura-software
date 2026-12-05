# Arquitectura de software y de sistemas

Una guía teórica, en castellano, que recorre desde los fundamentos la arquitectura de software y de sistemas: atributos de calidad, computación y redes, estilos arquitectónicos, APIs, datos, sistemas distribuidos, infraestructura, seguridad, observabilidad, entrega, diseño de sistemas y sistemas con modelos de lenguaje en producción.

Busca la amplitud antes que la profundidad: una base que abarque todo el campo, con recursos de referencia al final de cada capítulo para profundizar. Cada afirmación está comprobada en fuentes vigentes (estándares, documentación oficial y libros de referencia) y citada.

## Cómo leerla

El libro está escrito con [Quarto](https://quarto.org/). Para leerlo en local hacen falta [mise](https://mise.jdx.dev/), que instala la versión de Quarto fijada en `mise.toml`, y un navegador:

```sh
mise install
quarto preview
```

`quarto preview` abre el libro en el navegador y lo actualiza al guardar cualquier cambio. `quarto render` lo genera completo en `_book/`.

## Cómo está hecho

- [CONTRIBUTING.md](CONTRIBUTING.md): estructura del repositorio, plantilla de capítulo, reglas de redacción, convenciones de las fuentes y definición de terminado.
- [docs/adr/](docs/adr/): las decisiones sobre cómo se hace el libro, empezando por [la elección de Quarto](docs/adr/0001-quarto-como-formato-del-libro.md).
