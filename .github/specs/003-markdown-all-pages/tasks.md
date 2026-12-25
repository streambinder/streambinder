# Tasks: Markdown Variant for Every Page

**Input**: Design documents from `/.github/specs/003-markdown-all-pages/`

**Prerequisites**: plan.md (required), spec.md (required for user stories)

**Tests**: Tests are required by the specification (FR-007).

## Phase 1: Variant for Every Page (US1, US2, US3)

- [x] T001 [US1] Add the `markdownify` dependency in
      `pyproject.toml` and `uv.lock`.
- [x] T002 [US1] Write the `index.md` sibling for generic and
      prefetch pages in `src/streambinder/pages.py`, by
      converting the rendered body.
- [x] T003 [US1] Support a Markdown source URL in the page
      configuration, fetch it for the variant, and name it
      for the resume page in `site/website.yml`.
- [x] T004 [US3] Test the generic and prefetch variants in
      `src/streambinder/test_pages.py`.

## Phase 2: Discovery (US1)

- [x] T005 [US1] Declare the variant in `site/facade.html.j2`
      with a `rel="alternate"` link of type `text/markdown`.
- [x] T006 [US1] Emit `llms.txt` from the build in
      `src/streambinder/llms.py`, wired in
      `src/streambinder/build.py`, tested in
      `src/streambinder/test_llms.py`.

## Phase 3: Verification

- [x] T007 Run ruff, mypy, and pytest with coverage locally.
- [x] T008 Build the site and check every route carries an
      `index.md` and the `llms.txt` index lists it.
- [x] T009 Push the branch, wait for green CI on the exact
      head, then open the pull request.
