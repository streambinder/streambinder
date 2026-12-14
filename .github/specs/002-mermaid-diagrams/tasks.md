# Tasks: Mermaid Diagrams Render on the Published Site

**Input**: Design documents from `/.github/specs/002-mermaid-diagrams/`

**Prerequisites**: plan.md (required), spec.md (required for user stories)

**Tests**: Tests are required by the specification (FR-010). Tests
are written first and fail before implementation.

**Organization**: Tasks are grouped by user story. The pull request
holds one commit per plan phase, so the implementation tasks below
land in a single implementation commit: they touch the same files.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Phase 1: Mermaid Fence Extraction (User Stories 1 and 2, P1/P2)

**Goal**: A ` ```mermaid ` fence renders as
`<pre class="mermaid">` with contiguous, escaped source,
and every other fenced block behaves as today.

**Independent Test**: Render a page with a Mermaid fence and
confirm the output holds `<pre class="mermaid">` with the
contiguous source and no `codehilite` block for that fence.

### Tests for the fence extraction

- [ ] T001 [P] [US1] Test the Mermaid fence in
      `src/streambinder/test_ext_markdown.py`: a Mermaid fence
      becomes `<pre class="mermaid">` holding the contiguous
      source, including the pango `flowchart TB` diagram.
- [ ] T002 [P] [US1] Test escaping in
      `src/streambinder/test_ext_markdown.py`: a diagram source
      containing `<`, `>`, and `&` is escaped in the HTML.
- [ ] T003 [P] [US1] Test the empty fence in
      `src/streambinder/test_ext_markdown.py`: an empty Mermaid
      fence renders as an ordinary fenced code block.
- [ ] T004 [P] [US2] Test the unchanged cases in
      `src/streambinder/test_ext_markdown.py`: a fenced block
      in another language still renders through `codehilite`.

### Implementation for the fence extraction

- [ ] T005 [US1] Split the Markdown source on ` ```mermaid `
      fences in `extract` in `src/streambinder/ext_markdown.py`
      before rendering, and emit each non-empty fence as
      `<pre class="mermaid">` with `html.escape` (depends on
      T001, T002, T003, T004).

**Checkpoint**: Mermaid fences render as diagrams markup;
other code blocks behave as before.

## Phase 2: Conditional Script Load (User Stories 1 and 3, P1/P3)

**Goal**: A page with a diagram loads the pinned Mermaid
script once; a page without one loads no script.

**Independent Test**: Build a doc page with a diagram and
one without, and confirm the script tag appears only on
the first.

### Tests for the conditional script load

- [ ] T006 [P] [US1] Test the page flag in
      `src/streambinder/test_pages.py`: a doc page whose
      rendered HTML contains a Mermaid diagram dumps
      `html.mermaid: true` in its `_index.yaml`.
- [ ] T007 [P] [US3] Test the page flag in
      `src/streambinder/test_pages.py`: a doc page without a
      diagram dumps `html.mermaid: false`.
- [ ] T008 [P] [US1] [US3] Test the facade in
      `src/streambinder/test_facade.py`: the rendered page
      carries the pinned script tag and the initialize call
      only when the page YAML sets `html.mermaid`.

### Implementation for the conditional script load

- [ ] T009 [US1] Derive the flag from the rendered HTML in
      `pages.main` in `src/streambinder/pages.py` and store
      it under `html.mermaid` in the dumped YAML (depends on
      T006, T007).
- [ ] T010 [US1] Add the conditional script block to
      `site/facade.html.j2`, loading
      `mermaid@11.17.2` from jsDelivr and initializing it
      with the dark theme (depends on T008).

**Checkpoint**: User Stories 1 and 3 are independently
testable: diagrams load the script, other pages do not.

## Phase 3: Diagram Sizing (User Story 1, P1)

**Goal**: The rendered diagram fits the content column on
wide and narrow screens.

- [ ] T011 [US1] Add a `.mermaid` rule to
      `site/static/css/main.css` that clears the generic
      `pre` background and border and constrains the SVG to
      the content width.

**Checkpoint**: User Story 1 holds end-to-end on a narrow
viewport as well as a wide one.

## Phase 4: Verification

**Goal**: The implementation is proven against the real docs
and the pipeline is green.

- [ ] T012 Render the merged pango `docs/design.md` locally
      and confirm one `<pre class="mermaid">` element holds
      the contiguous `flowchart TB` source (SC-001).
- [ ] T013 Build the pango doc page locally and confirm it
      carries the pinned script tag and the initialize call,
      while a doc page without a diagram carries neither
      (SC-002).
- [ ] T014 Run `uv run pytest --cov` and confirm line
      coverage stays at or above 90% (SC-003).
- [ ] T015 Run `uv run mypy --strict` and confirm it passes
      (SC-003).
- [ ] T016 Confirm the pipeline is green on the pull request
      (SC-004).

## Dependencies & Execution Order

- Phase 1 blocks Phase 2: the page flag reads the rendered
  HTML that Phase 1 produces.
- Phase 2 blocks Phase 3: sizing applies to the diagram the
  script renders.
- Phase 3 blocks Phase 4: verification runs on the final code.
- Within a phase, test tasks run before their implementation
  task and fail first.

## Parallel Opportunities

- T001, T002, T003, and T004 can run in parallel (same file,
  different test functions).
- T006, T007, and T008 can run in parallel (different files
  for T008).
