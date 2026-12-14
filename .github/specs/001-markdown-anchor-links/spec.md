# Feature Specification: Markdown Anchor Links Resolve on the Published Site

**Feature Branch**: `feat/markdown-anchor-links`

**Created**: 2026-12-03

**Status**: Ratified on 2026-12-03

**Input**: User description: "The rendered limen docs' cross references are broken. When the text says 'JSON object mapping a session name to a session UUID; see Session aliases', the element is `<a href="capabilities.md#session-aliases">Session aliases</a>`, which breaks when reading through the published version at <https://davidepucci.it/doc/limen/>. What can we do?"

## Hypothesis Challenge

The change rests on two hypotheses: the docs renderer drops fragment
links because its `.md` rewrite matches only bare `.md` hrefs, and
sub-headings carry no ID, so even a rewritten anchor would land
nowhere. The investigation of 2026-12-03 tested both hypotheses on
the live published page and on the renderer source.

Evidence for the dropped fragment:

- The rewrite in `src/streambinder/ext_markdown.py:42-43` matches
  `href="([a-zA-Z0-9_\-]+)\.md"` and rewrites it to a same-page
  anchor. The pattern ends at the closing quote, so a link that
  carries a fragment never matches.
- The live page at `https://davidepucci.it/doc/limen/` serves five
  broken links: `capabilities.md#session-aliases` twice,
  `capabilities.md#model-addressing`,
  `limitations.md#limitations`, and
  `overview.md#routing-between-the-two-clients`. Each resolves to a
  `.md` file that the site does not serve.
- Bare `.md` links rewrite correctly today: the same page serves
  `href="#capabilities"` for the readme index link. The defect is
  the fragment case only.

Evidence for the missing heading IDs:

- The renderer assigns IDs only to `<h2>` section headings
  (`ext_markdown.py:59-63`). Sub-headings render with no ID: the
  live page shows `<h3>Session aliases</h3>` with no `id`
  attribute, and no element on the page carries
  `id="session-aliases"`.
- A rewrite to `#session-aliases` alone would therefore be a dead
  anchor. The fix must give headings their IDs as well.

Alternatives examined and rejected:

- Fix the links in the limen source docs. A bare `#session-aliases`
  link would fix the published page but break the same docs on the
  hosting platform, where `configuration.md` holds no such heading.
  The source files must keep plain `.md` links.
- Point the links at absolute published URLs. That hardcodes the
  host, breaks the docs on the hosting platform, and still needs
  heading IDs. It fixes the symptom in one place only.
- Adopt a docs generator. The doc set is five files and the renderer
  already owns the single-page layout. A generator changes the whole
  publishing pipeline for one rewrite rule.

Outcome: specify the renderer fix. The investigation found the
problem in the renderer, not in the docs, so the specification
changes the renderer only and leaves every source file untouched.

## User Scenarios & Testing _(mandatory)_

### User Story 1 - A reader follows a cross-reference and lands on the target section (Priority: P1)

A reader opens the published limen docs and reads the environment
variable table. The reader follows the "Session aliases" link. The
browser jumps to the Session aliases section on the same page.

**Why this priority**: The links are the navigation of the docs. A
broken link sends the reader to a missing file instead of the section
the text promises. No other story matters if the links do not land.

**Independent Test**: Render the limen docs locally and open the
published page. Follow each `.md` link with a fragment and confirm
the browser lands on the target section.

**Acceptance Scenarios**:

1. **Given** the published page, **When** the reader follows the
   "Session aliases" link in the environment table, **Then** the
   browser shows the Session aliases section.
2. **Given** the published page, **When** the reader follows the
   "Model addressing" link, **Then** the browser shows the Model
   addressing section.
3. **Given** the published page, **When** the reader follows a
   cross-file link to another doc file, **Then** the browser shows
   the target section of that file on the same page.

---

### User Story 2 - A docs author keeps writing plain `.md` links (Priority: P2)

A docs author writes a cross-reference as a plain relative link,
`[Session aliases](capabilities.md#session-aliases)`, in the source
file. The author changes nothing about the link. The published page
resolves it, and the same file still renders on the hosting
platform.

**Why this priority**: The fix must not move the burden to the
authors. If every link needs a special form, the docs drift from the
form the hosting platform renders.

**Independent Test**: Write a new `.md` link with a fragment in a
source doc, render locally, and confirm the published page resolves
it without any edit to the link.

**Acceptance Scenarios**:

1. **Given** a source doc with a plain `.md#` link, **When** the
   site renders the page, **Then** the link points at a same-page
   anchor.
2. **Given** the same source file, **When** the hosting platform
   renders it, **Then** the link still points at the target file
   and section.

---

### User Story 3 - Every project's published docs benefit (Priority: P3)

The same renderer serves the docs of every synced project. The fix
lands once in the renderer, and the published pages of every project
resolve their fragment links.

**Why this priority**: The renderer is shared. A fix in one
project's docs would leave the same defect in the others.

**Independent Test**: Render the docs of a second synced project
locally and confirm its `.md` links with fragments resolve.

**Acceptance Scenarios**:

1. **Given** the fixed renderer, **When** any synced project's docs
   render, **Then** every relative `.md` link with a fragment
   resolves to an existing element ID on the page.

### Edge Cases

- Two headings in different files share the same text. Each rendered
  heading must still carry a unique ID, so an anchor lands on one
  element only.
- A link points at a section that does not exist in the target file.
  The rewrite still applies; the anchor has no target element. The
  build does not fail on a missing target.
- A link is an absolute URL that ends in `.md`, for example a link
  to a file on the hosting platform. The renderer leaves it
  untouched.
- A link is a bare `.md` link with no fragment. The existing
  rewrite to the file's section anchor keeps working.

## Requirements _(mandatory)_

### Functional Requirements

- **FR-001**: The renderer MUST rewrite a relative link of the form
  `file.md#anchor` to the same-page anchor `#anchor`.
- **FR-002**: Headings `h2` through `h6` in rendered docs MUST carry
  an `id` derived from the heading text through the existing `idfy`
  helper.
- **FR-003**: When two headings produce the same ID, the renderer
  MUST make each ID unique, so every anchor lands on exactly one
  element.
- **FR-004**: A relative link of the form `file.md` with no fragment
  MUST keep rewriting to the file's section anchor. The existing
  behavior does not regress.
- **FR-005**: An absolute URL that ends in `.md` MUST NOT be
  rewritten.
- **FR-006**: The change MUST touch the renderer only. No source
  Markdown file changes, and no file under `site/docs/` changes.
- **FR-007**: Tests MUST cover the fragment rewrite, the heading IDs,
  and the duplicate-heading case.

## Success Criteria _(mandatory)_

### Measurable Outcomes

- **SC-001**: On the published limen page, all five broken links
  resolve to an existing element ID.
- **SC-002**: Every relative `.md` link with a fragment in every
  synced doc set resolves to an existing ID on its page.
- **SC-003**: The implementation pull request is green in CI, and
  line coverage stays at or above 90%.
- **SC-004**: The source docs render identically on the hosting
  platform: the change touches no source file.

## Assumptions

- The single-page rendering of each project's docs stays: all files
  render as sections on one page.
- `idfy` stays the slug rule for heading IDs.
- Docs keep relative `.md` links as their cross-reference
  convention.

## Out of Scope

- Validating link targets at build time.
- Changing the doc-sync flow.
- Migrating to a docs generator.
