#!/usr/bin/env python3

from __future__ import annotations

import re
from html import escape

import markdown

from streambinder.ext_html import idfy

_MERMAID_FENCE = re.compile(r"```mermaid[ \t]*\n(.*?)\n```", re.DOTALL)


def _render_chunk(chunk: str) -> str:
    """render one Markdown chunk that holds no Mermaid fence."""
    if not chunk.strip():
        return ""
    return markdown.markdown(
        chunk,
        tab_length=2,
        extensions=[
            "tables",
            "fenced_code",
            "codehilite",
        ],
    )


def _render_markdown(source: str) -> str:
    """render Markdown, emitting Mermaid fences as diagram markup.

    A Mermaid fence becomes ``<pre class="mermaid">`` holding the
    diagram source, escaped and contiguous: feeding it to
    ``codehilite`` would split the source into highlighting
    spans. Every other chunk renders exactly as before.
    An empty fence is left in place and renders as an
    ordinary fenced code block.
    """
    html_parts: list[str] = []
    pos = 0
    for match in _MERMAID_FENCE.finditer(source):
        html_parts.append(_render_chunk(source[pos : match.start()]))
        diagram = match.group(1)
        if diagram.strip():
            html_parts.append(f'<pre class="mermaid">{escape(diagram)}</pre>')
        else:
            html_parts.append(_render_chunk(source[match.start() : match.end()]))
        pos = match.end()
    html_parts.append(_render_chunk(source[pos:]))
    return "".join(html_parts)


def _shift_headings(html: str) -> str:
    """shift all headings down one level (h1→h2 etc.)."""

    def _replace_tag(match: re.Match[str]) -> str:
        return f"<{'/' if match.group(1) else ''}h{int(match.group(2)) + 1}{match.group(3)}"

    return re.sub(r"<(/?)h([1-5])([\s>])", _replace_tag, html)


def collapse_heading_gaps(html: str) -> str:
    """collapse heading level gaps in the final concatenated html so the
    structure never skips a level (e.g. {2,4,5} → {2,3,4})."""
    used = sorted({int(m.group(1)) for m in re.finditer(r"<h([2-6])[\s>]", html)})
    if not used:
        return html
    remap = {level: i + 2 for i, level in enumerate(used)}
    if all(level == target for level, target in remap.items()):
        return html

    def _remap_tag(match: re.Match[str]) -> str:
        return f"<{'/' if match.group(1) else ''}h{remap[int(match.group(2))]}{match.group(3)}"

    return re.sub(r"<(/?)h([2-6])([\s>])", _remap_tag, html)


def _assign_heading_ids(
    html: str, seen_ids: dict[str, int] | None = None
) -> tuple[str, list[dict[str, str]]]:
    """give every h2-h6 heading a unique id derived from its text.

    The first heading with a base id keeps it bare; later headings
    with the same base id take -1, -2, and so on, the suffix rule
    the hosting platform uses for duplicate anchors. `seen_ids`
    carries the counts across files of one page; without it, each
    call starts from an empty map.
    """
    seen = seen_ids if seen_ids is not None else {}
    sections: list[dict[str, str]] = []

    def _assign(match: re.Match[str]) -> str:
        level, attrs, inner = match.group(1), match.group(2), match.group(3)
        existing = re.search(r'id="([^"]*)"', attrs)
        if existing:
            seen.setdefault(existing.group(1), 1)
            return match.group(0)
        base = idfy(re.sub(r"<[^>]+>", "", inner))
        if not base:
            return match.group(0)
        count = seen.get(base, 0)
        seen[base] = count + 1
        heading_id = base if count == 0 else f"{base}-{count}"
        if level == "2":
            sections.append({"id": heading_id, "name": inner})
        return f'<h{level}{attrs} id="{heading_id}">{inner}</h{level}>'

    html = re.sub(r"<h([2-6])([^>]*)>(.*?)</h\1>", _assign, html, flags=re.DOTALL)
    return html, sections


def _parse_html(
    html: str, seen_ids: dict[str, int] | None = None
) -> tuple[str, list[dict[str, str]]]:
    html = _shift_headings(html)

    # rewrite relative .md links to same-page anchors (all md files render
    # as sections on a single page, so about.md → #about, design.md → #design).
    # A link with a fragment keeps the fragment: file.md#anchor → #anchor.
    def _rewrite_markdown_link(match: re.Match[str]) -> str:
        fragment = match.group(2)
        if fragment:
            return f'href="#{fragment}"'
        return f'href="#{idfy(match.group(1))}"'

    html = re.sub(
        r'href="([a-zA-Z0-9_\-]+)\.md(?:#([^"]*))?"',
        _rewrite_markdown_link,
        html,
    )

    # fill empty alt attributes on images — derive alt from the filename
    def _fill_alt(match: re.Match[str]) -> str:
        src = re.search(r'src="([^"]+)"', match.group(0))
        if not src:
            return match.group(0).replace('alt=""', 'alt="image"')
        name = src.group(1).rsplit("/", 1)[-1].rsplit(".", 1)[0]
        alt = name.replace("-", " ").replace("_", " ")
        return match.group(0).replace('alt=""', f'alt="{alt}"')

    html = re.sub(r"<img[^>]* alt=\"\"[^>]*>", _fill_alt, html)
    html, html_sections = _assign_heading_ids(html, seen_ids)

    return html, html_sections


def extract(path: str, seen_ids: dict[str, int] | None = None) -> tuple[str, list[dict[str, str]]]:
    with open(path, "r", encoding="utf-8") as markdown_fd:
        return _parse_html(_render_markdown(markdown_fd.read()), seen_ids)
