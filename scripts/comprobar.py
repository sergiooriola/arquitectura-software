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

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHAPTERS_DIR = ROOT / "capitulos"
BOOK_CONFIG = ROOT / "_quarto.yml"

DEFAULT_WORD_LIMITS = (3500, 6500)
# Capítulos con otra extensión; la razón está en CONTRIBUTING.md.
WORD_LIMITS: dict[str, tuple[int, int]] = {}

FIRST_SECTION = "El problema"
LAST_SECTIONS = [
    "Compromisos",
    "En resumen",
    "Para profundizar {.unnumbered}",
    "Fuentes {.unnumbered}",
]
DIAGRAM_OPTION_PREFIX = {"mermaid": "%%|", "dot": "//|"}

FENCE = re.compile(r"^(`{3,})")
DIAGRAM_START = re.compile(r"^`{3,}\{(mermaid|dot)\}")
CHAPTER_TITLE = re.compile(r"^# .+ \{#sec-[a-z0-9-]+\}\s*$")
WORD = re.compile(r"\w+(?:[-'’]\w+)*")


def split_code(lines: list[str]) -> tuple[list[str], list[tuple[int, list[str]]]]:
    """Separa la prosa de los bloques de código.

    Los bloques se devuelven aparte, cada uno con el número de su primera línea.
    """
    prose: list[str] = []
    blocks: list[tuple[int, list[str]]] = []
    fence = None
    for number, line in enumerate(lines, start=1):
        match = FENCE.match(line)
        if fence is None and match:
            fence = match.group(1)
            blocks.append((number, [line]))
        elif fence is not None:
            blocks[-1][1].append(line)
            if line.strip() == fence:
                fence = None
        else:
            prose.append(line)
    return prose, blocks


def count_words(prose: list[str]) -> int:
    text = "\n".join(prose)
    text = re.sub(r"<!--.*?-->", " ", text, flags=re.DOTALL)
    text = re.sub(r"\[[^\]]*@[^\]]*\]", " ", text)  # citas [@clave]
    text = re.sub(r"\{[^}]*\}", " ", text)  # atributos {#id .clase}
    text = re.sub(r"https?://\S+", " ", text)
    return len(WORD.findall(text))


def check_chapter(path: Path, book_config: str) -> list[str]:
    rel = path.relative_to(ROOT).as_posix()
    lines = path.read_text(encoding="utf-8").splitlines()
    prose, blocks = split_code(lines)
    errors: list[str] = []

    if rel not in book_config:
        errors.append("no está en _quarto.yml: añádelo a `chapters` en su bloque.")

    titles = [line for line in prose if line.startswith("# ")]
    if len(titles) != 1 or not CHAPTER_TITLE.match(titles[0]):
        errors.append(
            "debe tener un único título de nivel 1 con identificador: "
            "`# Título {#sec-identificador}`."
        )

    sections = [line[3:].strip() for line in prose if line.startswith("## ")]
    if not sections or sections[0] != FIRST_SECTION:
        errors.append(f"el primer apartado debe ser `## {FIRST_SECTION}`.")
    if sections[-len(LAST_SECTIONS) :] != LAST_SECTIONS:
        expected = ", ".join(f"`## {s}`" for s in LAST_SECTIONS)
        errors.append(f"debe terminar con estos apartados, en este orden: {expected}.")

    after_sources = "\n".join(prose).split("## Fuentes {.unnumbered}")[-1]
    if "## Fuentes {.unnumbered}" in prose and after_sources.strip():
        errors.append(
            "`## Fuentes {.unnumbered}` debe quedar vacío: Quarto pone debajo "
            "la lista de obras citadas (véase el ADR 0001)."
        )

    for number, block in blocks:
        match = DIAGRAM_START.match(block[0])
        if not match:
            continue
        prefix = DIAGRAM_OPTION_PREFIX[match.group(1)]
        options = [line for line in block if line.startswith(prefix)]
        if not any("label: fig-" in o for o in options) or not any(
            "fig-cap:" in o for o in options
        ):
            errors.append(
                f"el diagrama {match.group(1)} de la línea {number} necesita `{prefix} label: fig-…` "
                f'y `{prefix} fig-cap: "…"` al principio del bloque.'
            )

    words = count_words(prose)
    low, high = WORD_LIMITS.get(rel, DEFAULT_WORD_LIMITS)
    if not low <= words <= high:
        errors.append(
            f"tiene {words} palabras y debe tener entre {low} y {high}: "
            "ajusta el texto o, si está justificado, añade la excepción a "
            "WORD_LIMITS y a CONTRIBUTING.md."
        )
    else:
        print(f"  {rel}: {words} palabras")

    return [f"{rel}: {e}" for e in errors]


def render() -> list[str]:
    """Genera el libro mostrando la salida de Quarto y devuelve sus avisos."""
    print("Generando el libro con quarto render…", flush=True)
    process = subprocess.Popen(
        ["quarto", "render"],
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    warnings = []
    assert process.stdout is not None
    for line in process.stdout:
        print(line, end="")
        if re.search(r"\bWARN(ING)?\b", line):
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

    print("\nComprobando la estructura de los capítulos…")
    book_config = BOOK_CONFIG.read_text(encoding="utf-8")
    errors = [
        error
        for path in sorted(CHAPTERS_DIR.rglob("*.qmd"))
        for error in check_chapter(path, book_config)
    ]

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
