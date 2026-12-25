# Implementation Plan: Markdown Templates and `.md` Redirects

**Branch**: `feat/markdown-templates-redirects` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/.github/specs/004-markdown-templates-redirects/spec.md`

## Summary

The generator renders every `index.md` from a Markdown template
paired with the HTML template, derived by name, and drops the
HTML conversion and its dependency. Shared content keeps one
source: configuration data, raw doc sources, the fetched resume
source, grouped download variants computed once, and a shared
include for the public key. The proxy redirects land in the
companion change in the infrastructure repository. The
generator change ships first; `index.md` paths do not move, so
the proxy change is safe before or after it.

## Technical Context

**Language/Version**: Python >= 3.13, managed with uv

**Primary Dependencies**: `markdown` (rendering), Jinja2
(templates), `pytest` with coverage, `mypy --strict`. The
`markdownify` dependency leaves the project.

**Storage**: N/A (static site generator, files only)

**Testing**: pytest with coverage, gate at 90% line coverage

**Target Platform**: Linux container, linux/arm64

**Project Type**: Single project (static site generator)

**Constraints**: One pull request, one signed commit,
specification and implementation together. The HTML output
does not change. Discovery keeps naming `/path/index.md`.
