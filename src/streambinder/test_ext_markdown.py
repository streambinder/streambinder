from __future__ import annotations

from pathlib import Path

from streambinder.ext_markdown import _parse_html, _shift_headings, collapse_heading_gaps, extract


def test_shift_headings_moves_each_level_down() -> None:
    assert _shift_headings("<h1>Title</h1>") == "<h2>Title</h2>"
    assert _shift_headings("<h5>Deep</h5>") == "<h6>Deep</h6>"


def test_shift_headings_keeps_attributes_and_h6() -> None:
    assert _shift_headings('<h2 class="x">A</h2>') == '<h3 class="x">A</h3>'
    assert _shift_headings("<h6>Floor</h6>") == "<h6>Floor</h6>"


def test_collapse_heading_gaps_without_headings() -> None:
    assert collapse_heading_gaps("<p>plain</p>") == "<p>plain</p>"


def test_collapse_heading_gaps_already_compact() -> None:
    html = "<h2>A</h2><h3>B</h3>"
    assert collapse_heading_gaps(html) == html


def test_collapse_heading_gaps_remaps_levels() -> None:
    html = "<h2>A</h2><h4>B</h4><h5>C</h5>"
    assert collapse_heading_gaps(html) == "<h2>A</h2><h3>B</h3><h4>C</h4>"
    assert collapse_heading_gaps("<h4>Only</h4>") == "<h2>Only</h2>"


def test_parse_html_adds_section_ids() -> None:
    html, sections = _parse_html("<h1>About Me</h1>\n<p>body</p>\n<h1>Second Part</h1>\n")

    assert '<h2 id="about-me">About Me</h2>' in html
    assert '<h2 id="second-part">Second Part</h2>' in html
    assert sections == [
        {"id": "about-me", "name": "About Me"},
        {"id": "second-part", "name": "Second Part"},
    ]


def test_parse_html_rewrites_markdown_links_to_anchors() -> None:
    html, sections = _parse_html('<p><a href="design-notes.md">notes</a></p>')

    assert html == '<p><a href="#design-notes">notes</a></p>'
    assert sections == []


def test_parse_html_rewrites_fragment_links_to_anchors() -> None:
    html, _ = _parse_html(
        '<p><a href="capabilities.md#session-aliases">Session aliases</a></p>'
        '<p><a href="capabilities.md#model-addressing">Model addressing</a></p>'
        '<p><a href="limitations.md#limitations">Limitations</a></p>'
        '<p><a href="overview.md#routing-between-the-two-clients">Routing</a></p>'
    )

    assert '<a href="#session-aliases">Session aliases</a>' in html
    assert '<a href="#model-addressing">Model addressing</a>' in html
    assert '<a href="#limitations">Limitations</a>' in html
    assert '<a href="#routing-between-the-two-clients">Routing</a>' in html


def test_parse_html_leaves_absolute_markdown_urls_untouched() -> None:
    html, _ = _parse_html(
        '<p><a href="https://example.test/docs/guide.md">guide</a></p>'
        '<p><a href="other.md#">empty</a></p>'
    )

    assert '<a href="https://example.test/docs/guide.md">guide</a>' in html
    assert '<a href="#other">empty</a>' in html


def test_parse_html_adds_ids_to_subheadings() -> None:
    html, sections = _parse_html(
        "<h1>Title</h1><h2>Part</h2><h3>Detail</h3><h4>Fine</h4><h5>Deep</h5><h6>Floor</h6>"
    )

    assert '<h2 id="title">Title</h2>' in html
    assert '<h3 id="part">Part</h3>' in html
    assert '<h4 id="detail">Detail</h4>' in html
    assert '<h5 id="fine">Fine</h5>' in html
    assert '<h6 id="deep">Deep</h6>' in html
    assert '<h6 id="floor">Floor</h6>' in html
    assert sections == [{"id": "title", "name": "Title"}]


def test_parse_html_derives_id_from_heading_text_without_tags() -> None:
    html, _ = _parse_html("<h2><code>some value</code> here</h2>")

    assert '<h3 id="some-value-here"><code>some value</code> here</h3>' in html


def test_parse_html_deduplicates_heading_ids() -> None:
    html, sections = _parse_html("<h1>Same</h1><h1>Same</h1><h1>Same</h1>")

    assert '<h2 id="same">Same</h2>' in html
    assert '<h2 id="same-1">Same</h2>' in html
    assert '<h2 id="same-2">Same</h2>' in html
    assert sections == [
        {"id": "same", "name": "Same"},
        {"id": "same-1", "name": "Same"},
        {"id": "same-2", "name": "Same"},
    ]


def test_parse_html_keeps_existing_heading_id() -> None:
    html, _ = _parse_html('<h2 id="custom">Title</h2><h2>Custom</h2>')

    assert '<h3 id="custom">Title</h3>' in html
    assert '<h3 id="custom-1">Custom</h3>' in html


def test_parse_html_skips_heading_without_text() -> None:
    html, _ = _parse_html("<h2>...</h2>")

    assert html == "<h3>...</h3>"


def test_parse_html_fills_alt_from_image_filename() -> None:
    html, _ = _parse_html('<img src="pics/my-cat_photo.jpg" alt="">')

    assert html == '<img src="pics/my-cat_photo.jpg" alt="my cat photo">'


def test_parse_html_fills_alt_without_source() -> None:
    html, _ = _parse_html('<img alt="">')

    assert html == '<img alt="image">'


def test_extract_renders_markdown_file(tmp_path: Path) -> None:
    path = tmp_path / "page.md"
    path.write_text("# Hello World\n\nSome **bold** text.\n", encoding="utf-8")

    html, sections = extract(str(path))

    assert '<h2 id="hello-world">Hello World</h2>' in html
    assert "<strong>bold</strong>" in html
    assert sections == [{"id": "hello-world", "name": "Hello World"}]


def test_extract_renders_mermaid_fence_as_diagram(tmp_path: Path) -> None:
    path = tmp_path / "page.md"
    path.write_text(
        "# Design\n\n```mermaid\nflowchart TB\n    classDef stage fill:#0b5394\n"
        "    A[Fetcher] --> B[Decider]\n```\n\nAfter.\n",
        encoding="utf-8",
    )

    html, sections = extract(str(path))

    assert '<pre class="mermaid">flowchart TB' in html
    assert "classDef stage fill:#0b5394" in html
    assert "codehilite" not in html
    assert sections == [{"id": "design", "name": "Design"}]


def test_extract_renders_multiple_mermaid_fences(tmp_path: Path) -> None:
    path = tmp_path / "page.md"
    path.write_text(
        "```mermaid\nflowchart TB\n    A --> B\n```\n\n```mermaid\ngraph LR\n    C --> D\n```\n",
        encoding="utf-8",
    )

    html, _ = extract(str(path))

    assert html.count('class="mermaid"') == 2
    assert "flowchart TB" in html
    assert "graph LR" in html


def test_extract_escapes_mermaid_source(tmp_path: Path) -> None:
    path = tmp_path / "page.md"
    path.write_text('```mermaid\nflowchart TB\n    A["a < b & c > d"]\n```\n', encoding="utf-8")

    html, _ = extract(str(path))

    assert "&lt;" in html and "&gt;" in html and "&amp;" in html
    assert 'A["a < b' not in html


def test_extract_empty_mermaid_fence_renders_as_code(tmp_path: Path) -> None:
    path = tmp_path / "page.md"
    path.write_text("```mermaid\n```\n", encoding="utf-8")

    html, _ = extract(str(path))

    assert 'class="mermaid"' not in html


def test_extract_whitespace_mermaid_fence_renders_as_code(tmp_path: Path) -> None:
    path = tmp_path / "page.md"
    path.write_text("```mermaid\n   \n```\n", encoding="utf-8")

    html, _ = extract(str(path))

    assert 'class="mermaid"' not in html


def test_extract_keeps_other_fenced_code_highlighted(tmp_path: Path) -> None:
    path = tmp_path / "page.md"
    path.write_text('```python\nprint("hello")\n```\n', encoding="utf-8")

    html, _ = extract(str(path))

    assert "codehilite" in html
    assert 'class="mermaid"' not in html
