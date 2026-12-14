# Implementation Plan: Mermaid Diagrams Render on the Published Site

**Branch**: `feat/mermaid-diagrams` | **Date**: 2026-12-14 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/.github/specs/002-mermaid-diagrams/spec.md`

## Summary

A ` ```mermaid ` fence renders as source code today,
because the renderer feeds it to `codehilite` and the page
loads no Mermaid script. The fix extracts Mermaid fences
from the Markdown source before rendering, emits each one
as `<pre class="mermaid">` with the source escaped and
contiguous, and loads the pinned Mermaid script only on
pages whose rendered HTML contains such an element. The
change touches the renderer, the page builder, the facade,
and the style sheet. No source Markdown file changes.

## Technical Context

**Language/Version**: Python >= 3.13, managed with uv

**Primary Dependencies**: `markdown` (rendering), `pytest` with
coverage, `mypy --strict`

**Storage**: N/A (static site generator, files only)

**Testing**: pytest with coverage, gate at 90% line coverage

**Target Platform**: Linux container, linux/arm64

**Project Type**: Single project (static site generator)

**Performance Goals**: N/A (build-time rendering; the script
loads only on pages with diagrams)

**Constraints**: Generator-only change (FR-009). Each file the
pull request changes appears in exactly one commit. One commit
per plan phase. The implementation phase is small, so it holds
one implementation commit.

**Scale/Scope**: One renderer module, one page builder, one
facade template, one style sheet, three test modules

## Constitution Check

_GATE: Must pass before Phase 0 research. Re-checked after design._

- Generator-only change: no file under `site/docs/` or
  `site/wikis/` changes, no source Markdown file changes
  (constitution: Synced Documentation, Site Content; spec
  FR-009).
- Tests live next to the code as `test_*.py` in
  `src/streambinder/` (constitution IV).
- Line coverage stays at or above 90% (constitution IV).
- The script URL pins the exact Mermaid version `11.17.2`
  (constitution V).
- One commit per plan phase; each file appears in exactly
  one commit (constitution VI).
- Commits are signed Conventional Commits; the owner merges
  (constitution VI).

No gate fails. No complexity tracking entry is needed.

## Project Structure

### Documentation (this feature)

```text
.github/specs/002-mermaid-diagrams/
├── spec.md              # Ratified specification
├── plan.md              # This file
└── tasks.md             # Task list
```

### Source Code (repository root)

```text
src/streambinder/
├── ext_markdown.py      # Mermaid fence extraction
├── pages.py             # Per-page Mermaid flag
├── test_ext_markdown.py # Renderer tests
├── test_pages.py        # Page flag tests
└── test_facade.py       # Facade script tests (via yaml flag)
site/
├── facade.html.j2       # Conditional Mermaid script
└── static/css/main.css  # Diagram sizing
```

**Structure Decision**: The fence extraction lives in
`ext_markdown.py`, where rendering already lives. The
per-page flag is derived in `pages.py` from the rendered
HTML, so no renderer signature changes: `extract` keeps
returning `(html, sections)`. The facade reads the flag
from the page YAML, the same channel that already carries
`html.head`. No new module is needed.

## Design

### Mermaid fence extraction (FR-001, FR-002, FR-008)

`extract` splits the Markdown source on ` ```mermaid `
fences before calling `markdown.markdown`. Each non-empty
fence becomes `<pre class="mermaid">` with the source
escaped through `html.escape`, so the text stays contiguous
and `<`, `>`, and `&` survive the round trip. The remaining
chunks render through the existing `markdown.markdown`
call with `tables`, `fenced_code`, and `codehilite`, so
every other fenced block behaves exactly as today. An
empty fence is left in place and renders as an ordinary
fenced code block. The stitched HTML then passes through
`_parse_html` unchanged: none of its rewrites touch a
`<pre>` element.

### Per-page flag (FR-003, FR-004)

`pages.main` derives the flag from the rendered HTML of
doc and wiki pages: the page has Mermaid diagrams when
`class="mermaid"` appears in its HTML. The flag is stored
in the page YAML under `html.mermaid`, next to
`html.head`. Generic and prefetch pages get no flag, which
the facade treats as false. The check is a substring test
on the final HTML, so it stays true even if the renderer
gains another Mermaid source later.

### Conditional script (FR-003, FR-004, FR-005, FR-006)

The facade adds, before `</body>` and after
`{{ html.body }}`, a conditional block:

```jinja
{! if html.mermaid !}
<script src="https://cdn.jsdelivr.net/npm/mermaid@11.17.2/dist/mermaid.min.js"></script>
<script>mermaid.initialize({ startOnLoad: true, theme: "dark" });</script>
{! endif !}
```

The script loads from jsDelivr with the exact version
`11.17.2` pinned. The dark theme fits the dark site. The
default strict security level stays in place, so diagram
text cannot inject scripts. The script sits at the end of
the body, after the diagrams exist in the DOM.

### Diagram sizing (FR-007)

The style sheet gains a `.mermaid` rule that clears the
generic `pre` background and border, so the rendered
diagram does not sit inside a code box, and constrains
the SVG to the content width with horizontal scrolling
when the diagram is wider than the column.

### Missing targets

The flag derives from the rendered HTML, so a page with
no diagrams never loads the script, and a page with
several fences loads it once (spec edge cases).

## Commit Plan

One commit per plan phase. The phases are spec, plan,
tasks, implement, verify. Verify produces no commit; its
evidence is the local render check and the green pipeline.

- Commit 1: `spec.md` (done).
- Commit 2: `plan.md` (this file).
- Commit 3: `tasks.md`.
- Commit 4: implementation and tests (`ext_markdown.py`,
  `pages.py`, `facade.html.j2`, `main.css`,
  `test_ext_markdown.py`, `test_pages.py`,
  `test_facade.py`).

Each file appears in exactly one commit.
