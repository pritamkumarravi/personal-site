"""Content loading: frontmatter parsing, Markdown rendering, models."""

from __future__ import annotations

import html as html_lib
import re
from dataclasses import dataclass
from datetime import date, datetime

import markdown as md_lib
import yaml

FM_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n?", re.DOTALL)


def parse_frontmatter(text: str) -> tuple[dict, str]:
    """Split a `---`-delimited YAML frontmatter block from the body."""
    m = FM_RE.match(text)
    if not m:
        return {}, text
    meta = yaml.safe_load(m.group(1)) or {}
    if not isinstance(meta, dict):
        raise ValueError("frontmatter must be a YAML mapping")
    return meta, text[m.end():]


def reading_time(text: str) -> int:
    words = len(re.sub(r"\s+", " ", text).split())
    return max(1, round(words / 220))


# -- math ------------------------------------------------------------------------
# Markdown would mangle TeX (underscores become emphasis), so math is lifted out
# before conversion and put back afterwards for KaTeX to render in the browser.

FENCE_RE = re.compile(r"(^(```|~~~).*?^\2[ \t]*$)", re.DOTALL | re.MULTILINE)
DISPLAY_MATH_RE = re.compile(r"\$\$(.+?)\$\$", re.DOTALL)
INLINE_MATH_RE = re.compile(r"(?<![\\$\w])\$(?![\s$])([^$\n]+?)(?<![\s\\])\$(?![\w$])")
INLINE_CODE_RE = re.compile(r"(`+)(.+?)\1", re.DOTALL)


def _protect_math(text: str) -> tuple[str, list[str]]:
    stash: list[str] = []

    def keep(markup: str) -> str:
        stash.append(markup)
        return f"zzmath{len(stash) - 1}zz"

    def display(m: re.Match) -> str:
        tex = html_lib.escape(m.group(1).strip())
        return "\n\n" + keep(f'<div class="math math-display">\\[{tex}\\]</div>') + "\n\n"

    def inline(m: re.Match) -> str:
        return keep(f'<span class="math math-inline">\\({html_lib.escape(m.group(1))}\\)</span>')

    def prose(chunk: str) -> str:
        chunk = DISPLAY_MATH_RE.sub(display, chunk)
        # leave inline code spans alone
        parts = INLINE_CODE_RE.split(chunk)
        out = []
        i = 0
        while i < len(parts):
            out.append(INLINE_MATH_RE.sub(inline, parts[i]))
            if i + 2 < len(parts):
                out.append(parts[i + 1] + parts[i + 2] + parts[i + 1])
            i += 3
        return "".join(out)

    pieces = FENCE_RE.split(text)
    out = []
    i = 0
    while i < len(pieces):
        out.append(prose(pieces[i]))
        if i + 1 < len(pieces):
            out.append(pieces[i + 1])  # the fenced block, untouched
        i += 3
    return "".join(out), stash


def _restore_math(html: str, stash: list[str]) -> str:
    html = re.sub(r"<p>zzmath(\d+)zz</p>", lambda m: stash[int(m.group(1))], html)
    return re.sub(r"zzmath(\d+)zz", lambda m: stash[int(m.group(1))], html)


# -- post-processing ---------------------------------------------------------------

FOOTNOTES_RE = re.compile(r'<div class="footnote">\s*<hr\s*/?>\s*<ol>(.*?)</ol>\s*</div>', re.DOTALL)
FOOTNOTE_ITEM_RE = re.compile(r'<li id="fn:([^"]+)">(.*?)</li>', re.DOTALL)
FOOTNOTE_REF_RE = re.compile(
    r'<sup id="fnref(\d*):([^"]+)"><a class="footnote-ref" href="#fn:[^"]+">(\d+)</a></sup>'
)
BACKREF_RE = re.compile(r'\s*(&#160;)?<a class="footnote-backref"[^>]*>.*?</a>', re.DOTALL)
FIGURE_RE = re.compile(r"<p>(<img\b[^>]*>)</p>")


def _sidenotes(html: str) -> str:
    """Repeat each footnote as a margin note next to its reference.

    Wide screens show the margin notes and hide the list at the end; narrow
    screens do the opposite, so each reader meets every note exactly once.
    """
    block = FOOTNOTES_RE.search(html)
    if not block:
        return html
    notes = {}
    for key, body in FOOTNOTE_ITEM_RE.findall(block.group(1)):
        body = BACKREF_RE.sub("", body).strip()
        body = re.sub(r"<p>", '<span class="sidenote-p">', body).replace("</p>", "</span>")
        notes[key] = body

    def place(m: re.Match) -> str:
        repeat, key, number = m.groups()
        if repeat or key not in notes:  # a second reference to the same note
            return m.group(0)
        return (
            f'{m.group(0)}<span class="sidenote" role="note">'
            f'<span class="sidenote-num">{number}</span> {notes[key]}</span>'
        )

    html = FOOTNOTE_REF_RE.sub(place, html)
    return html.replace(
        block.group(0),
        f'<section class="footnotes" aria-label="Notes"><h2 class="footnotes-title">Notes</h2>'
        f"<ol>{block.group(1)}</ol></section>",
    )


def _figures(html: str) -> str:
    """A paragraph holding only an image becomes a figure; its title is the caption."""

    def figure(m: re.Match) -> str:
        img = m.group(1)
        cls = re.search(r'\sclass="([^"]*)"', img)
        title = re.search(r'\stitle="([^"]*)"', img)
        img = re.sub(r'\s(class|title)="[^"]*"', "", img)
        if 'loading=' not in img:
            img = img.replace("<img", '<img loading="lazy" decoding="async"', 1)
        classes = " ".join(["figure", *(cls.group(1).split() if cls else [])])
        caption = f"<figcaption>{title.group(1)}</figcaption>" if title else ""
        return f'<figure class="{classes}">{img}{caption}</figure>'

    return FIGURE_RE.sub(figure, html)


def _tables(html: str) -> str:
    return re.sub(r"(<table>.*?</table>)", r'<div class="table-wrap">\1</div>', html, flags=re.DOTALL)


FENCE_LANG_RE = re.compile(r"^(```|~~~)[ \t]*([\w+-]*)[^\n]*\n.*?^\1[ \t]*$", re.DOTALL | re.MULTILINE)


def _code_labels(html: str, text: str) -> str:
    """Name each fenced block's language, which codehilite drops."""
    langs = [m.group(2) for m in FENCE_LANG_RE.finditer(text)]
    if len(langs) != html.count('<div class="codehilite">'):
        return html  # indented blocks are mixed in, so the order is unknown
    names = iter(langs)

    def label(_: re.Match) -> str:
        lang = next(names)
        return f'<div class="codehilite" data-lang="{lang}">' if lang else '<div class="codehilite">'

    return re.sub(r'<div class="codehilite">', label, html)


def render_markdown(text: str, math: bool = False) -> tuple[str, str]:
    """Return (html, toc_html) for a Markdown body."""
    from markdown.extensions.codehilite import CodeHiliteExtension
    from markdown.extensions.toc import TocExtension

    stash: list[str] = []
    if math:
        text, stash = _protect_math(text)

    md = md_lib.Markdown(
        extensions=[
            "extra",
            "sane_lists",
            "smarty",
            TocExtension(slugify=_slugify, permalink=False, toc_class="toc-links", toc_depth="2-3"),
            CodeHiliteExtension(guess_lang=False, css_class="codehilite"),
        ],
        extension_configs={"footnotes": {"BACKLINK_TEXT": "↩"}},
        output_format="html5",
    )
    html = md.convert(text)
    if stash:
        html = _restore_math(html, stash)
    html = _tables(_figures(_sidenotes(_code_labels(html, text))))
    return html, md.toc if md.toc_tokens else ""


def _slugify(value, separator="-"):
    value = re.sub(r"[^\w\s-]", "", value).strip().lower()
    return re.sub(r"[{}\s]+".format(re.escape(separator)), separator, value).replace(" ", separator)


@dataclass
class Entry:
    """A dated content entry (writing post or project page)."""

    slug: str
    meta: dict
    html: str = ""
    toc: str = ""
    date: date | None = None
    read_minutes: int = 1
    summary: str = ""

    def __getattr__(self, key):  # convenience: entry.title -> entry.meta["title"]
        try:
            return self.meta[key]
        except KeyError:
            raise AttributeError(key)

    @property
    def url(self) -> str:
        raise NotImplementedError


def parse_date(value) -> date | None:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        return date.fromisoformat(value.strip())
    return None


def fmt_date(d: date | None) -> str:
    """Reading-style stamp: Oct 21, 2026"""
    return f"{d:%b} {d.day}, {d.year}" if d else ""
