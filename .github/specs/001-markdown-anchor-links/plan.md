# Implementation Plan: Markdown Anchor Links Resolve on the Published Site

**Branch**: `feat/markdown-anchor-links` | **Date**: 2026-12-03 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/.github/specs/001-markdown-anchor-links/spec.md`

## Summary

The docs renderer drops relative `.md` links that carry a fragment,
and sub-headings carry no ID. The fix rewrites `file.md#anchor` to
the same-page anchor `#anchor` and gives headings `h2` through `h6`
unique IDs through the existing `idfy` helper. The change touches
the renderer only. No source Markdown file changes.

## Technical Context

**Language/Version**: Python >= 3.13, managed with uv

**Primary Dependencies**: `markdown` (rendering), `pytest` with
coverage, `mypy --strict`

**Storage**: N/A (static site generator, files only)

**Testing**: pytest with coverage, gate at 90% line coverage

**Target Platform**: Linux container, linux/arm64

**Project Type**: Single project (static site generator)

**Performance Goals**: N/A (build-time rendering)

**Constraints**: Renderer-only change (FR-006). Each file the pull
request changes appears in exactly one commit. One commit per plan
phase. The implementation pull request is small, so it holds one
implementation commit.

**Scale/Scope**: One renderer module, one caller, two test modules

## Constitution Check

_GATE: Must pass before Phase 0 research. Re-checked after design._

- Renderer-only change: no file under `site/` changes, no source
  Markdown file changes (constitution: Synced Documentation, Site
  Content; spec FR-006).
- Tests live next to the code as `test_*.py` in
  `src/streambinder/` (constitution IV).
- Line coverage stays at or above 90% (constitution IV).
- One commit per plan phase; each file appears in exactly one
  commit (constitution VI).
- Commits are signed Conventional Commits; the owner merges
  (constitution VI).

No gate fails. No complexity tracking entry is needed.

## Project Structure

### Documentation (this feature)

```text
.github/specs/001-markdown-anchor-links/
├── spec.md              # Ratified specification
├── plan.md              # This file
└── tasks.md             # Task list
```

### Source Code (repository root)

```text
src/streambinder/
├── ext_markdown.py      # Fragment rewrite, heading IDs
├── ext_html.py          # idfy helper (unchanged)
├── pages.py             # Shared heading-ID state per page
├── test_ext_markdown.py # Renderer tests
└── test_pages.py        # Aggregation tests
```

**Structure Decision**: The fix lives in `ext_markdown.py`, where
the rewrite already lives. Cross-file heading-ID uniqueness needs
state shared across the per-file `extract` calls, so `pages.py`
creates one state object per page and passes it through. No new
module is needed.

## Design

### Fragment rewrite (FR-001, FR-004, FR-005)

Extend the existing rewrite in `_parse_html` to accept an optional
fragment: `href="([a-zA-Z0-9_\-]+)\.md(?:#([^"]*))?"`. A
non-empty fragment rewrites to `#fragment` verbatim. No fragment,
or an empty fragment, rewrites to the file section anchor
`#idfy(file)`, as today. The pattern stays anchored at the opening
quote, so absolute URLs ending in `.md` never match and stay
untouched.

### Heading IDs (FR-002, FR-003)

Replace the `h2`-only ID loop with one pass over headings `h2`
through `h6`, after `_shift_headings`. The pass strips inner tags
from the heading text, derives the ID through `idfy`, preserves
existing attributes, and keeps an existing `id` attribute when one
is present. The first heading with a base ID keeps it bare. Later
headings with the same base ID take `-1`, `-2`, and so on, the
same suffix rule the hosting platform uses for duplicate anchors.
`h2` entries feed the sections list with their final IDs.

### Cross-file uniqueness

`extract` takes an optional shared `seen_ids` map. `_parse_html`
uses it for deduplication. `_aggregate_markdown` creates one map
per page and passes it to every `extract` call, so two files with
the same heading text still produce unique IDs on the final page.
A standalone `extract` call without the map keeps working with a
fresh map per call.

### Missing targets

The rewrite applies whether or not the target heading exists. The
build does not fail on a missing target (spec edge case).

## Commit Plan

One commit per plan phase. The phases are plan, tasks, implement,
verify. Verify produces no commit; its evidence is the local render
check and the green pipeline.

- Commit 1: `plan.md` (this file).
- Commit 2: `tasks.md`.
- Commit 3: implementation and tests (`ext_markdown.py`,
  `pages.py`, `test_ext_markdown.py`, `test_pages.py`).

Each file appears in exactly one commit.
