"""Pruebas de scripts/comprobar.py. Se lanzan con `mise run pruebas`."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import comprobar

REL = "capitulos/bloque/capitulo.qmd"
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


def errors(text: str, chapters: frozenset[str] = frozenset({REL})) -> list[str]:
    return comprobar.check_chapter(REL, text, set(chapters))[0]


class CheckChapterTest(unittest.TestCase):
    def test_valid_chapter_passes(self):
        self.assertEqual(errors(chapter()), [])

    def test_chapter_missing_from_book(self):
        self.assertIn("no es un capítulo del libro", errors(chapter(), frozenset())[0])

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

    def test_sources_must_not_contain_code(self):
        text = chapter(sources="\n```text\nreferencia\n```\n")
        self.assertTrue(any("debe quedar vacío" in e for e in errors(text)))

    def test_commented_section_does_not_count(self):
        text = chapter().replace("## El problema", "<!--\n## El problema\n-->")
        self.assertTrue(any("El problema" in e for e in errors(text)))

    def test_heading_after_inline_comment_is_not_a_section(self):
        text = chapter().replace("## El problema", "<!-- nota -->## El problema")
        self.assertTrue(any("El problema" in e for e in errors(text)))

    def test_commented_diagram_is_not_checked(self):
        diagram = "<!--\n```{mermaid}\nflowchart LR\n```\n-->"
        self.assertEqual(errors(chapter(diagram)), [])

    def test_diagram_needs_label_and_caption(self):
        diagram = "```{mermaid}\nflowchart LR\n  A --> B\n```"
        self.assertTrue(any("diagrama mermaid" in e for e in errors(chapter(diagram))))

    def test_diagram_with_label_and_caption_passes(self):
        diagram = (
            '```{mermaid}\n%%| label: fig-a\n%%| fig-cap: "Pie."\n'
            "flowchart LR\n  A --> B\n```"
        )
        self.assertEqual(errors(chapter(diagram)), [])

    def test_diagram_caption_must_not_be_empty(self):
        diagram = '```{mermaid}\n%%| label: fig-a\n%%| fig-cap: ""\nflowchart LR\n```'
        self.assertTrue(any("diagrama mermaid" in e for e in errors(chapter(diagram))))

    def test_diagram_caption_must_not_be_blank(self):
        diagram = '```{mermaid}\n%%| label: fig-a\n%%| fig-cap: "  "\nflowchart LR\n```'
        self.assertTrue(any("diagrama mermaid" in e for e in errors(chapter(diagram))))

    def test_diagram_label_needs_an_identifier(self):
        diagram = (
            '```{mermaid}\n%%| label: fig-\n%%| fig-cap: "Pie."\nflowchart LR\n```'
        )
        self.assertTrue(any("diagrama mermaid" in e for e in errors(chapter(diagram))))

    def test_diagram_after_comment_opening_in_inline_code_is_checked(self):
        diagram = (
            "Un comentario empieza por `<!--`.\n\n"
            '```{mermaid}\n%%| label: fig-a\n%%| fig-cap: "Pie."\n'
            "flowchart LR\n  A --> B\n```"
        )
        self.assertEqual(errors(chapter(diagram)), [])

    def test_diagram_label_is_read_by_key(self):
        diagram = (
            '```{mermaid}\n%%| fig-alt: "label: fig-a"\n%%| fig-cap: "Pie."\n'
            "flowchart LR\n```"
        )
        self.assertTrue(any("diagrama mermaid" in e for e in errors(chapter(diagram))))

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


class ChapterFilesTest(unittest.TestCase):
    def test_includes_chapters_inside_parts(self):
        entries = [
            "index.qmd",
            {"part": "capitulos/bloque/index.qmd", "chapters": [REL]},
            {"part": "Otro bloque", "chapters": ["capitulos/otro/a.qmd"]},
        ]
        self.assertEqual(
            comprobar.chapter_files(entries),
            {"index.qmd", REL, "capitulos/otro/a.qmd"},
        )


class SplitCodeTest(unittest.TestCase):
    def test_tilde_fence_and_longer_closing_fence(self):
        lines = ["antes", "~~~", "## no es un apartado", "~~~~", "después"]
        prose, blocks = comprobar.split_code(lines)
        self.assertEqual(prose, [(1, "antes"), (5, "después")])
        self.assertEqual(blocks, [(2, lines[1:4])])

    def test_shorter_fence_does_not_close_block(self):
        lines = ["````markdown", "```", "texto", "````", "después"]
        prose, _ = comprobar.split_code(lines)
        self.assertEqual(prose, [(5, "después")])

    def test_inline_code_is_not_a_fence(self):
        lines = ["```texto``` en línea", "## Apartado"]
        prose, blocks = comprobar.split_code(lines)
        self.assertEqual([line for _, line in prose], lines)
        self.assertEqual(blocks, [])

    def test_comment_is_replaced_by_a_space(self):
        prose, _ = comprobar.split_code(["dos<!-- nota -->palabras"])
        self.assertEqual(prose, [(1, "dos palabras")])

    def test_block_inside_comment_is_ignored(self):
        # Sin flechas `-->`: la primera cerraría el comentario, también en Pandoc.
        lines = ["<!--", "```{mermaid}", "A --- B", "```", "-->", "después"]
        prose, blocks = comprobar.split_code(lines)
        self.assertEqual(blocks, [])
        self.assertEqual(prose[-1], (6, "después"))

    def test_comment_opening_in_code_does_not_count(self):
        lines = ["Empieza por `<!--`.", "```html", "<!--", "```", "A --> B"]
        prose, blocks = comprobar.split_code(lines)
        self.assertEqual(len(blocks), 1)
        self.assertEqual(prose[-1], (5, "A --> B"))


class CountWordsTest(unittest.TestCase):
    def test_ignores_citations_attributes_and_urls(self):
        prose = [
            "Dos palabras [@rfc9110, sec. 9.2.2].",
            "## Título {.unnumbered}",
            "<https://example.com/a>",
        ]
        self.assertEqual(comprobar.count_words(prose), 3)


class ScriptBodyTest(unittest.TestCase):
    def test_empties_scripts_and_keeps_links(self):
        html = '<script id="a">for (i=0; i<n; i++) {}</script><a href="x">x</a>'
        self.assertEqual(
            comprobar.SCRIPT_BODY.sub(r"\1\2", html),
            '<script id="a"></script><a href="x">x</a>',
        )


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
