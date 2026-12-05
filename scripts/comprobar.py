#!/usr/bin/env python3
"""Comprueba lo que una herramienta puede comprobar de la definición de terminado.

1. Genera el libro con `quarto render` y falla si Quarto emite algún aviso,
   por ejemplo por una cita o una referencia cruzada que no se resuelve.
2. Comprueba cada capítulo de `capitulos/`: que es un capítulo del libro, su
   identificador, los apartados obligatorios y su orden, el pie y la etiqueta
   de cada diagrama, y su extensión.
3. Comprueba con lychee los enlaces del libro generado y de la documentación.

Se lanza con `mise run comprobar`. Las reglas están en CONTRIBUTING.md.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHAPTERS_DIR = ROOT / "capitulos"
BOOK_DIR = ROOT / "_book"

DEFAULT_WORD_LIMITS = (3500, 6500)
# Capítulos con otra extensión; la razón está en CONTRIBUTING.md.
WORD_LIMITS: dict[str, tuple[int, int]] = {"capitulos/esencial.qmd": (7000, 10000)}

FIRST_SECTION = "El problema"
SOURCES_SECTION = "Fuentes {.unnumbered}"
LAST_SECTIONS = [
    "Compromisos",
    "En resumen",
    "Para profundizar {.unnumbered}",
    SOURCES_SECTION,
]
DIAGRAM_OPTION_PREFIX = {"mermaid": "%%|", "dot": "//|"}

# Vallas de código de CommonMark: tres o más ` o ~, con sangría opcional.
FENCE_OPEN = re.compile(r"^[ \t]*(`{3,}|~{3,})(.*)$")
INLINE_CODE = re.compile(r"(`+).+?\1")
COMMENT_OPEN, COMMENT_CLOSE = "<!--", "-->"
DIAGRAM_INFO = re.compile(r"^\s*\{(mermaid|dot)\b[^}]*\}")
CHAPTER_TITLE = re.compile(r"^# .+ \{#sec-[a-z0-9-]+\}\s*$")
FIGURE_LABEL = re.compile(r"fig-[a-z0-9-]+")
SCRIPT_BODY = re.compile(r"(<script\b[^>]*>).*?(</script>)", re.DOTALL | re.IGNORECASE)
WORD = re.compile(r"\w+(?:[-'\u2019]\w+)*")  # \u2019: apóstrofo tipográfico
ANSI_ESCAPE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
WARNING = re.compile(r"\bWARN(ING)?\b")

Prose = list[tuple[int, str]]
Blocks = list[tuple[int, list[str]]]


def comment_start(text: str) -> int:
    """Posición del primer `<!--` que no está en código en línea, o -1."""
    masked = INLINE_CODE.sub(lambda m: " " * len(m.group()), text)
    return masked.find(COMMENT_OPEN)


def split_code(lines: list[str]) -> tuple[Prose, Blocks]:
    """Separa la prosa de los bloques de código y quita los comentarios HTML.

    Recorre las líneas en orden, como Pandoc: un `<!--` dentro de un bloque o de
    código en línea no abre un comentario, y lo que queda dentro de un
    comentario no cuenta, aunque sea un bloque. Cada comentario se sustituye por
    un espacio. Cada línea de prosa y cada bloque llevan su número de línea.
    """
    prose: Prose = []
    blocks: Blocks = []
    closing = None
    in_comment = False
    for number, line in enumerate(lines, start=1):
        if closing is not None:
            blocks[-1][1].append(line)
            if closing.match(line):
                closing = None
            continue
        match = None if in_comment else FENCE_OPEN.match(line)
        # En una valla de comillas invertidas, la información no lleva más comillas.
        if match and not (match.group(1)[0] == "`" and "`" in match.group(2)):
            fence = match.group(1)
            closing = re.compile(
                rf"^[ \t]*{re.escape(fence[0])}{{{len(fence)},}}[ \t]*$"
            )
            blocks.append((number, [line]))
            continue
        text, rest = "", line
        while rest:
            if in_comment:
                end = rest.find(COMMENT_CLOSE)
                if end == -1:
                    break
                text += " "
                rest = rest[end + len(COMMENT_CLOSE) :]
                in_comment = False
            else:
                start = comment_start(rest)
                if start == -1:
                    text += rest
                    break
                text += rest[:start]
                rest = rest[start + len(COMMENT_OPEN) :]
                in_comment = True
        prose.append((number, text))
    return prose, blocks


def section_title(line: str) -> str | None:
    """Devuelve el título si la línea es un encabezado de nivel 2."""
    return line[3:].strip() if line.startswith("## ") else None


def diagram_options(block: list[str], prefix: str) -> dict[str, str]:
    """Lee las opciones `clave: valor` con que empieza un bloque de diagrama."""
    options: dict[str, str] = {}
    for raw in block[1:]:
        line = raw.strip()
        if not line.startswith(prefix):
            break
        key, colon, value = line.removeprefix(prefix).partition(":")
        if colon:
            options[key.strip()] = value.strip().strip("\"'").strip()
    return options


def chapter_files(entries: list) -> set[str]:
    """Los archivos de una lista de capítulos de Quarto, con los de cada parte."""
    files: set[str] = set()
    for entry in entries:
        if isinstance(entry, str):
            files.add(entry)
        else:
            files |= chapter_files(entry.get("chapters", []))
    return files


def is_warning(line: str) -> bool:
    return WARNING.search(ANSI_ESCAPE.sub("", line)) is not None


def count_words(prose: list[str]) -> int:
    text = "\n".join(prose)
    text = re.sub(r"\[[^\]]*@[^\]]*\]", " ", text)  # citas [@clave]
    text = re.sub(r"\{[^}]*\}", " ", text)  # atributos {#id .clase}
    text = re.sub(r"https?://\S+", " ", text)
    return len(WORD.findall(text))


def check_chapter(rel: str, text: str, chapters: set[str]) -> tuple[list[str], int]:
    """Comprueba un capítulo y devuelve sus errores y su número de palabras.

    `chapters` son los archivos que el libro tiene como capítulos.
    """
    prose, blocks = split_code(text.splitlines())
    lines = [line for _, line in prose]
    errors: list[str] = []

    if rel not in chapters:
        errors.append(
            "no es un capítulo del libro: añádelo a `chapters` en _quarto.yml, "
            "dentro de su bloque."
        )

    titles = [line for line in lines if line.startswith("# ")]
    if len(titles) != 1 or not CHAPTER_TITLE.match(titles[0]):
        errors.append(
            "debe tener un único título de nivel 1 con identificador: "
            "`# Título {#sec-identificador}`."
        )

    sections = [s for s in map(section_title, lines) if s is not None]
    if not sections or sections[0] != FIRST_SECTION:
        errors.append(f"el primer apartado debe ser `## {FIRST_SECTION}`.")
    if sections[-len(LAST_SECTIONS) :] != LAST_SECTIONS:
        expected = ", ".join(f"`## {s}`" for s in LAST_SECTIONS)
        errors.append(f"debe terminar con estos apartados, en este orden: {expected}.")

    sources = [n for n, line in prose if section_title(line) == SOURCES_SECTION]
    if sources and (
        any(line.strip() for n, line in prose if n > sources[-1])
        or any(n > sources[-1] for n, _ in blocks)
    ):
        errors.append(
            f"`## {SOURCES_SECTION}` debe quedar vacío: Quarto pone debajo "
            "la lista de obras citadas (véase el ADR 0001)."
        )

    for number, block in blocks:
        match = DIAGRAM_INFO.match(FENCE_OPEN.match(block[0]).group(2))
        if not match:
            continue
        prefix = DIAGRAM_OPTION_PREFIX[match.group(1)]
        options = diagram_options(block, prefix)
        if not FIGURE_LABEL.fullmatch(options.get("label", "")) or not options.get(
            "fig-cap"
        ):
            errors.append(
                f"el diagrama {match.group(1)} de la línea {number} necesita "
                f'`{prefix} label: fig-…` y `{prefix} fig-cap: "…"`, no vacío, '
                "al principio del bloque."
            )

    words = count_words(lines)
    low, high = WORD_LIMITS.get(rel, DEFAULT_WORD_LIMITS)
    if not low <= words <= high:
        errors.append(
            f"tiene {words} palabras y debe tener entre {low} y {high}: "
            "ajusta el texto o, si está justificado, añade la excepción a "
            "WORD_LIMITS y a CONTRIBUTING.md."
        )

    return [f"{rel}: {e}" for e in errors], words


def check_chapters(chapters: set[str]) -> list[str]:
    print("\nComprobando la estructura de los capítulos…")
    errors: list[str] = []
    for path in sorted(CHAPTERS_DIR.rglob("*.qmd")):
        rel = path.relative_to(ROOT).as_posix()
        chapter_errors, words = check_chapter(
            rel, path.read_text(encoding="utf-8"), chapters
        )
        errors += chapter_errors
        print(f"  {rel}: {words} palabras")
    return errors


def render() -> list[str]:
    """Genera el libro mostrando la salida de Quarto y devuelve sus avisos."""
    print("Generando el libro con quarto render…", flush=True)
    # Sin restos de renders anteriores, como páginas de capítulos renombrados.
    shutil.rmtree(BOOK_DIR, ignore_errors=True)
    process = subprocess.Popen(
        ["quarto", "render"],
        cwd=ROOT,
        env={**os.environ, "NO_COLOR": "1"},
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    warnings = []
    assert process.stdout is not None
    for line in process.stdout:
        print(line, end="")
        if is_warning(line):
            warnings.append(line.strip())
    if process.wait() != 0:
        sys.exit("quarto render ha fallado: corrige el error que muestra arriba.")
    return warnings


def book_config() -> dict:
    """La configuración del libro tal como la entiende Quarto."""
    result = subprocess.run(
        ["quarto", "inspect"], cwd=ROOT, capture_output=True, text=True, check=True
    )
    return json.loads(result.stdout)["config"]["book"]


def check_links(site_url: str) -> bool:
    """Comprueba con lychee los enlaces de una copia del libro y de la documentación.

    En la copia, los scripts van vacíos: lychee 0.24.2 deja de leer enlaces tras
    un `<` dentro de un script, como el `i<links.length` de los de Quarto, y se
    saltaría los del pie de página. Los enlaces a la web del libro se comprueban
    contra la copia, que es lo que se va a publicar.
    """
    print("\nComprobando enlaces con lychee…", flush=True)
    with tempfile.TemporaryDirectory() as tmp:
        book = Path(tmp) / "_book"
        shutil.copytree(BOOK_DIR, book)
        for page in book.rglob("*.html"):
            html = page.read_text(encoding="utf-8")
            page.write_text(SCRIPT_BODY.sub(r"\1\2", html), encoding="utf-8")
        result = subprocess.run(
            [
                "lychee",
                "--config",
                "lychee.toml",
                "--remap",
                f"^{re.escape(site_url.rstrip('/'))}(?:/|$) {book.as_uri()}/",
                f"{book}/**/*.html",
                "*.md",
                "docs/**/*.md",
            ],
            cwd=ROOT,
            check=False,
        )
    return result.returncode == 0


def main() -> None:
    warnings = render()
    book = book_config()
    chapters = chapter_files(book.get("chapters", []) + book.get("appendices", []))

    errors = check_chapters(chapters)
    links_ok = check_links(book["site-url"])

    failed = False
    if warnings:
        failed = True
        print("\nQuarto ha emitido avisos. Corrige cada cita o referencia que señala:")
        print("\n".join(f"  {w}" for w in warnings))
    if errors:
        failed = True
        print("\nLos capítulos no cumplen la plantilla de CONTRIBUTING.md:")
        print("\n".join(f"  {e}" for e in errors))
    if not links_ok:
        failed = True
        print(
            "\nHay enlaces rotos (detalle arriba): corrige la dirección o, si el "
            "sitio rechaza a los robots, exclúyelo en lychee.toml explicando por qué."
        )
    if failed:
        sys.exit(1)
    print("\nTodo correcto.")


if __name__ == "__main__":
    main()
