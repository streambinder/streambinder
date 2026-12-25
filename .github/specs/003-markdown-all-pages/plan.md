# Implementation Plan: Markdown Variant for Every Page

**Branch**: `feat/markdown-all-pages` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/.github/specs/003-markdown-all-pages/spec.md`

## Summary

The negotiation already exists in the reverse proxy and maps
a Markdown accept header to the per-route `index.md`. The
generator writes that sibling only for doc and wiki pages.
The change writes it for every built page: generic and
prefetch pages convert the rendered body with markdownify, a
page that names a Markdown source URL in its configuration
fetches that source instead, the facade declares the variant
with a `rel="alternate"` link, and the build emits an
`llms.txt` index of the variants.

## Technical Context

**Language/Version**: Python >= 3.13, managed with uv

**Primary Dependencies**: `markdownify` (HTML to Markdown
conversion, new), `markdown` (rendering), `pytest` with
coverage, `mypy --strict`

**Storage**: N/A (static site generator, files only)

**Testing**: pytest with coverage, gate at 90% line coverage

**Target Platform**: Linux container, linux/arm64

**Project Type**: Single project (static site generator)

**Constraints**: One pull request, one signed commit,
specification and implementation together. The HTML output
does not change except for the alternate link in the facade.
