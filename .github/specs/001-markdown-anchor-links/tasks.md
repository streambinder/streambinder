# Tasks: Markdown Anchor Links Resolve on the Published Site

**Input**: Design documents from `/.github/specs/001-markdown-anchor-links/`

**Prerequisites**: plan.md (required), spec.md (required for user stories)

**Tests**: Tests are required by the specification (FR-007). Tests
are written first and fail before implementation.

**Organization**: Tasks are grouped by user story. The pull request
holds one commit per plan phase, so the implementation tasks below
land in a single implementation commit: they touch the same files.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Phase 1: Fragment Rewrite (User Story 1, P1)

**Goal**: A relative `.md` link with a fragment resolves to a
same-page anchor.

**Independent Test**: Render a page with a `file.md#anchor` link
and confirm the href becomes `#anchor`.

### Tests for the fragment rewrite

- [ ] T001 [P] [US1] Test the fragment rewrite in
      `src/streambinder/test_ext_markdown.py`: `file.md#anchor`
      becomes `#anchor`, including the five limen links.
- [ ] T002 [P] [US1] Test the unchanged cases in
      `src/streambinder/test_ext_markdown.py`: a bare `file.md` link
      still becomes the file section anchor, and an absolute URL
      ending in `.md` stays untouched.

### Implementation for the fragment rewrite

- [ ] T003 [US1] Extend the rewrite regular expression in
      `src/streambinder/ext_markdown.py` to accept an optional
      fragment (depends on T001, T002).

**Checkpoint**: Fragment links rewrite; bare links and absolute
URLs behave as before.

## Phase 2: Heading IDs (User Stories 1 and 3, P1/P3)

**Goal**: Headings `h2` through `h6` carry unique IDs, so every
anchor lands on exactly one element on the page.

**Independent Test**: Render docs with duplicate headings across
two files and confirm every heading has a unique ID.

### Tests for heading IDs

- [ ] T004 [P] [US1] Test heading IDs in
      `src/streambinder/test_ext_markdown.py`: `h3` through `h6`
      headings carry IDs derived through `idfy`.
- [ ] T005 [P] [US1] [US3] Test duplicate headings in
      `src/streambinder/test_ext_markdown.py`: the second heading
      with the same text takes the `-1` suffix.
- [ ] T006 [P] [US3] Test cross-file duplicates in
      `src/streambinder/test_pages.py`: two files aggregated by
      `_aggregate_markdown` with the same heading text produce
      unique IDs.

### Implementation for heading IDs

- [ ] T007 [US1] Replace the `h2`-only ID loop in
      `src/streambinder/ext_markdown.py` with one pass over `h2`
      through `h6`, with GitHub-style `-1`, `-2` deduplication
      (depends on T004, T005).
- [ ] T008 [US3] Thread a shared `seen_ids` map through
      `extract` in `src/streambinder/ext_markdown.py` and create
      one map per page in `_aggregate_markdown` in
      `src/streambinder/pages.py` (depends on T006).

**Checkpoint**: User Stories 1 and 3 are independently testable:
every `.md#` link resolves to an existing ID on its page.

## Phase 3: User Story 2 (P2)

**Goal**: A docs author keeps writing plain `.md` links; the
author changes nothing.

**Independent Test**: Render a source doc with a plain `.md#`
link and confirm the page resolves it without any edit to the
link.

- [ ] T009 [US2] Confirm by inspection that the implementation
      changes no source Markdown file and no file under `site/`
      (`git status` shows renderer and test files only).

**Checkpoint**: User Stories 1, 2, and 3 all hold.

## Phase 4: Verification

**Goal**: The implementation is proven against the real docs and
the pipeline is green.

- [ ] T010 Render the limen docs locally and confirm all five
      broken links resolve to existing element IDs (SC-001).
- [ ] T011 Render a second synced project locally and confirm
      every relative `.md` link with a fragment resolves
      (SC-002, US3).
- [ ] T012 Run `uv run pytest --cov` and confirm line coverage
      stays at or above 90% (SC-003).
- [ ] T013 Run `uv run mypy --strict` and confirm it passes.
- [ ] T014 Confirm the pipeline is green on the pull request
      (SC-003).

## Dependencies & Execution Order

- Phase 1 blocks Phase 2: the heading-ID pass reuses the
  rewritten link targets.
- Phase 2 blocks Phase 3: the source-file check needs the final
  file list.
- Phase 3 blocks Phase 4: verification runs on the final code.
- Within a phase, test tasks run before their implementation
  task and fail first.

## Parallel Opportunities

- T001 and T002 can run in parallel (same file, different
  test functions).
- T004, T005, and T006 can run in parallel (different files
  for T006).
