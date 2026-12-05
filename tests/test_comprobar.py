"""Pruebas de scripts/comprobar.py. Se lanzan con `mise run pruebas`."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import comprobar

REL = "capitulos/bloque/capitulo.qmd"
CONFIG = f"book:\n  chapters:\n    - index.qmd\n    - {REL}\n"
FILLER = "palabra " * 4000


def chapter(body: str = "", sources: str = "") -> str:
    """Un capítulo válido, con `body` dentro de su primer apartado."""
    return (
        "# Título {#sec-titulo}\n\n"
        f"## El problema\n\n{FILLER}\n\n{body}\n\n"
        "## Compromisos\n\nTexto.\n\n"
        "## En resumen\n\nTexto.\n\n"
        "## Para profundizar {.unnumbered}\n\nTexto.\n\n"
        f"## Fuentes {{.unnumbered}}\n{sources}"
    )


def errors(text: str, config: str = CONFIG) -> list[str]:
    return comprobar.check_chapter(REL, text, config)[0]


class CheckChapterTest(unittest.TestCase):
    def test_valid_chapter_passes(self):
        self.assertEqual(errors(chapter()), [])

    def test_chapter_missing_from_config(self):
        self.assertIn("no está en _quarto.yml", errors(chapter(), "book:\n")[0])

    def test_commented_chapter_does_not_count_as_listed(self):
        config = f"book:\n  chapters:\n    # - {REL}\n"
        self.assertIn("no está en _quarto.yml", errors(chapter(), config)[0])

    def test_title_needs_identifier(self):
        text = chapter().replace(" {#sec-titulo}", "")
        self.assertTrue(any("título de nivel 1" in e for e in errors(text)))

    def test_first_section_must_be_the_problem(self):
        text = chapter().replace("## El problema", "## Introducción")
        self.assertTrue(any("El problema" in e for e in errors(text)))

    def test_last_sections_in_order(self):
        text = chapter().replace("## En resumen", "## Resumen")
        self.assertTrue(any("debe terminar" in e for e in errors(text)))

    def test_sources_must_be_empty_even_with_trailing_spaces(self):
        text = chapter(sources="\n- Una referencia escrita a mano\n")
        text = text.replace("## Fuentes {.unnumbered}", "## Fuentes {.unnumbered}  ")
        self.assertTrue(any("debe quedar vacío" in e for e in errors(text)))

    def test_diagram_needs_label_and_caption(self):
        diagram = "```{mermaid}\nflowchart LR\n  A --> B\n```"
        self.assertTrue(any("diagrama mermaid" in e for e in errors(chapter(diagram))))

    def test_diagram_with_label_and_caption_passes(self):
        diagram = (
            '```{mermaid}\n%%| label: fig-a\n%%| fig-cap: "Pie."\n'
            "flowchart LR\n  A --> B\n```"
        )
        self.assertEqual(errors(chapter(diagram)), [])

    def test_diagram_options_only_count_at_the_top(self):
        diagram = (
            '```{dot}\ndigraph { a -> b }\n//| label: fig-a\n//| fig-cap: "Pie."\n```'
        )
        self.assertTrue(any("diagrama dot" in e for e in errors(chapter(diagram))))

    def test_indented_diagram_with_attributes_is_checked(self):
        diagram = "1. Paso:\n\n   ```{mermaid fig-width=6}\n   flowchart LR\n   ```"
        self.assertTrue(any("diagrama mermaid" in e for e in errors(chapter(diagram))))

    def test_word_limits(self):
        short = chapter().replace(FILLER, "pocas palabras")
        self.assertTrue(any("palabras y debe tener" in e for e in errors(short)))


class SplitCodeTest(unittest.TestCase):
    def test_tilde_fence_and_longer_closing_fence(self):
        lines = ["antes", "~~~", "## no es un apartado", "~~~~", "después"]
        prose, blocks = comprobar.split_code(lines)
        self.assertEqual(prose, ["antes", "después"])
        self.assertEqual(blocks, [(2, lines[1:4])])

    def test_shorter_fence_does_not_close_block(self):
        lines = ["````markdown", "```", "texto", "````", "después"]
        prose, _ = comprobar.split_code(lines)
        self.assertEqual(prose, ["después"])

    def test_inline_code_is_not_a_fence(self):
        lines = ["```texto``` en línea", "## Apartado"]
        prose, blocks = comprobar.split_code(lines)
        self.assertEqual(prose, lines)
        self.assertEqual(blocks, [])


class CountWordsTest(unittest.TestCase):
    def test_ignores_citations_attributes_urls_and_comments(self):
        prose = [
            "Dos palabras [@rfc9110, sec. 9.2.2].",
            "## Título {.unnumbered}",
            "<https://example.com/a> <!-- comentario largo -->",
        ]
        self.assertEqual(comprobar.count_words(prose), 3)


class WarningTest(unittest.TestCase):
    def test_detects_warnings_with_ansi_colours(self):
        self.assertTrue(
            comprobar.is_warning("\x1b[33mWARNING\x1b[0m: cita sin resolver")
        )
        self.assertTrue(
            comprobar.is_warning("[WARNING] Citeproc: citation x not found")
        )
        self.assertFalse(comprobar.is_warning("Output created: _book/index.html"))


if __name__ == "__main__":
    unittest.main()
