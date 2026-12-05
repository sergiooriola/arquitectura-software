#!/usr/bin/env python3
"""Comprueba lo que una herramienta puede comprobar de la definición de terminado.

1. Genera el libro con `quarto render` y falla si Quarto emite algún aviso,
   por ejemplo por una cita o una referencia cruzada que no se resuelve.
2. Comprueba cada capítulo de `capitulos/`: que está en `_quarto.yml`, su
   identificador, los apartados obligatorios y su orden, el pie y la etiqueta
   de cada diagrama, y su extensión.
3. Comprueba con lychee los enlaces del libro generado y de la documentación.

Se lanza con `mise run comprobar`. Las reglas están en CONTRIBUTING.md.
"""

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHAPTERS_DIR = ROOT / "capitulos"
BOOK_CONFIG = ROOT / "_quarto.yml"
BOOK_DIR = ROOT / "_book"

DEFAULT_WORD_LIMITS = (3500, 6500)
# Capítulos con otra extensión; la razón está en CONTRIBUTING.md.
WORD_LIMITS: dict[str, tuple[int, int]] = {}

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
DIAGRAM_INFO = re.compile(r"^\s*\{(mermaid|dot)\b[^}]*\}")
CHAPTER_TITLE = re.compile(r"^# .+ \{#sec-[a-z0-9-]+\}\s*$")
WORD = re.compile(r"\w+(?:[-'’]\w+)*")
ANSI_ESCAPE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
WARNING = re.compile(r"\bWARN(ING)?\b")


def split_code(lines: list[str]) -> tuple[list[str], list[tuple[int, list[str]]]]:
    """Separa la prosa de los bloques de código.

    Los bloques se devuelven aparte, cada uno con el número de su primera línea.
    """
    prose: list[str] = []
    blocks: list[tuple[int, list[str]]] = []
    closing = None
    for number, line in enumerate(lines, start=1):
        if closing is not None:
            blocks[-1][1].append(line)
            if closing.match(line):
                closing = None
            continue
        match = FENCE_OPEN.match(line)
        # En una valla de comillas invertidas, la información no lleva más comillas.
        if match and not (match.group(1)[0] == "`" and "`" in match.group(2)):
            fence = match.group(1)
            closing = re.compile(
                rf"^[ \t]*{re.escape(fence[0])}{{{len(fence)},}}[ \t]*$"
            )
            blocks.append((number, [line]))
        else:
            prose.append(line)
    return prose, blocks


def section_title(line: str) -> str | None:
    """Devuelve el título si la línea es un encabezado de nivel 2."""
    return line[3:].strip() if line.startswith("## ") else None


def is_listed(rel: str, book_config: str) -> bool:
    """Indica si el capítulo es una entrada activa (no comentada) de _quarto.yml."""
    entry = rf"^[ \t]*-[ \t]+['\"]?{re.escape(rel)}['\"]?[ \t]*(?:#.*)?$"
    return re.search(entry, book_config, re.MULTILINE) is not None


def is_warning(line: str) -> bool:
    return WARNING.search(ANSI_ESCAPE.sub("", line)) is not None


def count_words(prose: list[str]) -> int:
    text = "\n".join(prose)
    text = re.sub(r"<!--.*?-->", " ", text, flags=re.DOTALL)
    text = re.sub(r"\[[^\]]*@[^\]]*\]", " ", text)  # citas [@clave]
    text = re.sub(r"\{[^}]*\}", " ", text)  # atributos {#id .clase}
    text = re.sub(r"https?://\S+", " ", text)
    return len(WORD.findall(text))


def check_chapter(rel: str, text: str, book_config: str) -> tuple[list[str], int]:
    """Comprueba un capítulo y devuelve sus errores y su número de palabras."""
    prose, blocks = split_code(text.splitlines())
    errors: list[str] = []

    if not is_listed(rel, book_config):
        errors.append("no está en _quarto.yml: añádelo a `chapters` en su bloque.")

    titles = [line for line in prose if line.startswith("# ")]
    if len(titles) != 1 or not CHAPTER_TITLE.match(titles[0]):
        errors.append(
            "debe tener un único título de nivel 1 con identificador: "
            "`# Título {#sec-identificador}`."
        )

    sections = [s for s in map(section_title, prose) if s is not None]
    if not sections or sections[0] != FIRST_SECTION:
        errors.append(f"el primer apartado debe ser `## {FIRST_SECTION}`.")
    if sections[-len(LAST_SECTIONS) :] != LAST_SECTIONS:
        expected = ", ".join(f"`## {s}`" for s in LAST_SECTIONS)
        errors.append(f"debe terminar con estos apartados, en este orden: {expected}.")

    sources = [
        i for i, line in enumerate(prose) if section_title(line) == SOURCES_SECTION
    ]
    if sources and any(line.strip() for line in prose[sources[-1] + 1 :]):
        errors.append(
            f"`## {SOURCES_SECTION}` debe quedar vacío: Quarto pone debajo "
            "la lista de obras citadas (véase el ADR 0001)."
        )

    for number, block in blocks:
        match = DIAGRAM_INFO.match(FENCE_OPEN.match(block[0]).group(2))
        if not match:
            continue
        prefix = DIAGRAM_OPTION_PREFIX[match.group(1)]
        options = []
        for line in block[1:]:
            if not line.lstrip().startswith(prefix):
                break
            options.append(line)
        if not any("label: fig-" in o for o in options) or not any(
            "fig-cap:" in o for o in options
        ):
            errors.append(
                f"el diagrama {match.group(1)} de la línea {number} necesita "
                f'`{prefix} label: fig-…` y `{prefix} fig-cap: "…"` al principio '
                "del bloque."
            )

    words = count_words(prose)
    low, high = WORD_LIMITS.get(rel, DEFAULT_WORD_LIMITS)
    if not low <= words <= high:
        errors.append(
            f"tiene {words} palabras y debe tener entre {low} y {high}: "
            "ajusta el texto o, si está justificado, añade la excepción a "
            "WORD_LIMITS y a CONTRIBUTING.md."
        )

    return [f"{rel}: {e}" for e in errors], words


def check_chapters() -> list[str]:
    print("\nComprobando la estructura de los capítulos…")
    book_config = BOOK_CONFIG.read_text(encoding="utf-8")
    errors: list[str] = []
    for path in sorted(CHAPTERS_DIR.rglob("*.qmd")):
        rel = path.relative_to(ROOT).as_posix()
        chapter_errors, words = check_chapter(
            rel, path.read_text(encoding="utf-8"), book_config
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


def check_links() -> bool:
    print("\nComprobando enlaces con lychee…", flush=True)
    result = subprocess.run(
        [
            "lychee",
            "--config",
            "lychee.toml",
            "_book/**/*.html",
            "*.md",
            "docs/**/*.md",
        ],
        cwd=ROOT,
        check=False,
    )
    return result.returncode == 0


def main() -> None:
    warnings = render()

    errors = check_chapters()
    links_ok = check_links()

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
