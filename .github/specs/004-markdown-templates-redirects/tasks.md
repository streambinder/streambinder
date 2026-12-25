# Tasks: Markdown Templates and `.md` Redirects

**Input**: Design documents from `/.github/specs/004-markdown-templates-redirects/`

**Prerequisites**: plan.md (required), spec.md (required for user stories)

**Tests**: Tests are required by the specification (FR-008).

## Phase 1: Paired Markdown Templates (US4)

- [x] T001 [US4] Render `index.md` from the Markdown template
      paired by name with the HTML template in
      `src/streambinder/pages.py`. Fail the build when the pair
      is incomplete.
- [x] T002 [US4] Remove the HTML conversion, the three sibling
      mechanisms, and the `markdownify` dependency from
      `pyproject.toml` and `uv.lock`.
- [x] T003 [US4] Pass the raw doc and wiki sources, the fetched
      resume source, and the grouped download variants to both
      templates from one computation.
- [x] T004 [US4] Extract the public key to a shared include
      that both key-page templates read.

## Phase 2: Page Templates (US1, US2, US3)

- [x] T005 [US1] Add the Markdown templates for the home,
      projects, key, and error pages in `site/pages/`.
- [x] T006 [US1] Add the project Markdown template with the
      page header above the raw sources.
- [x] T007 [US2] Add the resume Markdown template with the
      download header above the fetched source, and render the
      HTML download list from the same grouped variants.
- [x] T008 [US3] Test the paired rendering for a generic page,
      a doc page, a wiki page, and the prefetch page, and the
      missing-template failure, in
      `src/streambinder/test_pages.py`.

## Phase 3: Verification

- [x] T009 Run ruff, mypy, and pytest with coverage locally.
- [x] T010 Build the site and check the HTML output matches
      the previous build page for page, with every route
      carrying a templated `index.md`.
- [x] T011 Push the branch, wait for green CI on the exact
      head, then open the pull request. The proxy redirects
      follow in the companion infrastructure change.
