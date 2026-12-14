# Feature Specification: Mermaid Diagrams Render on the Published Site

**Feature Branch**: `feat/mermaid-diagrams`

**Created**: 2026-12-14

**Status**: Ratified on 2026-12-14

**Input**: User description: "Add support for these diagrams to
davidepucci.it" — the Mermaid flowchart in the pango design docs
(`docs/design.md`, merged as pango#293) must render as a diagram
on the published site, not as source code.

## Hypothesis Challenge

The change rests on two hypotheses: the docs renderer turns a
` ```mermaid ` fence into a highlighted code block, and the
published page loads no Mermaid script, so even a correctly
marked diagram could never render. The investigation of
2026-12-14 tested both hypotheses against the real renderer and
the real merged docs.

Evidence for the code-block rendering:

- The renderer in `src/streambinder/ext_markdown.py` calls
  `markdown.markdown` with the `fenced_code` and `codehilite`
  extensions and contains no handling for a `mermaid` fence.
- Rendering the merged pango `docs/design.md` through
  `extract` produces a `<div class="codehilite">` block. The
  diagram source is split into Pygments spans, for example
  `<span class="n">flowchart</span>`, so the text a diagram
  needs is no longer contiguous in the HTML.
- The output contains no `class="mermaid"` element.

Evidence for the missing script:

- The facade template `site/facade.html.j2` loads no script
  except the JSON-LD block. No file under `src/` or `site/`
  references Mermaid.
- The site therefore cannot render a diagram even if the
  markup were present.

Outcome: specify the renderer change and the conditional
script load. The investigation found the problem in the
renderer and in the facade, not in the docs, so the
specification changes the generator only and leaves every
source file untouched. The docs stay plain Markdown with a
` ```mermaid ` fence, so the same files render on the
hosting platform, where Mermaid is native.

Alternatives examined and rejected:

- Vendor `mermaid.min.js` under `site/static/`. Self-hosted,
  but a large binary blob in the repository to update by hand.
  The owner chose the pinned CDN instead on 2026-12-14.
- Pre-render diagrams to SVG at build time. No runtime
  script, but it adds a Node toolchain to a Python build for
  one diagram type. The owner chose the pinned CDN instead
  on 2026-12-14.
- Load the Mermaid script on every page. One line in the
  facade, but every page pays for a script only doc pages
  with diagrams use. The site currently loads no script at
  all, so the load stays conditional on the page containing
  a diagram.

## User Stories

### US1 — A Mermaid fence renders as a diagram

As a reader of the published docs, I see the pango design
flowchart as a diagram, so I can follow the queue pipeline
without reading its source.

### US2 — A docs author keeps writing plain fences

As a docs author, I keep writing ` ```mermaid ` fences
in plain Markdown, so the same file renders on the hosting
platform and on the published site with no change.

### US3 — Pages without diagrams stay script-free

As a reader of any other page, the page loads no Mermaid
script, so pages without diagrams keep the current
zero-script behaviour.

## Functional Requirements

- FR-001: A ` ```mermaid ` fence in a doc or wiki page
  renders as `<pre class="mermaid">` holding the diagram
  source, with HTML special characters escaped.
- FR-002: The diagram source inside `<pre class="mermaid">`
  stays contiguous: no syntax highlighting spans split it.
- FR-003: A page whose rendered HTML contains a Mermaid
  diagram loads the Mermaid script from the pinned CDN and
  initializes it, so the diagram renders in the browser.
- FR-004: A page without a Mermaid diagram loads no Mermaid
  script.
- FR-005: The script URL pins the exact Mermaid version
  `11.17.2` on jsDelivr, the version the owner chose on
  2026-12-14.
- FR-006: Mermaid initializes with the dark theme, so the
  diagram fits the dark site, and with the default strict
  security level.
- FR-007: The diagram fits the page width: its SVG never
  overflows the content column, including on narrow screens.
- FR-008: Other fenced code blocks render exactly as today,
  through `codehilite`.
- FR-009: The change touches the generator only. No source
  Markdown file and no file under `site/docs/` or
  `site/wikis/` changes.
- FR-010: Tests cover the renderer change, the conditional
  script load, and the unchanged cases. Line coverage stays
  at or above 90%.

## Non-Functional Requirements

- NFR-001: No new runtime dependency for the generator. The
  browser loads Mermaid from the CDN only on pages that
  need it.
- NFR-002: The build stays a Python-only build. No Node
  step is added to the pipeline.

## Success Criteria

- SC-001: Rendering the merged pango `docs/design.md`
  locally produces one `<pre class="mermaid">` element
  holding the contiguous `flowchart TB` source, and no
  `codehilite` block for that fence.
- SC-002: The built pango doc page carries the pinned
  Mermaid script tag and the initialize call; a doc page
  without a diagram carries neither.
- SC-003: `uv run pytest --cov` passes with line coverage
  at or above 90%, and `uv run mypy --strict` passes.
- SC-004: The pipeline is green on the pull request.

## Edge Cases

- A ` ```mermaid ` fence with an empty body renders
  as an ordinary fenced code block, as today.
- A Mermaid fence inside a doc page and a wiki page behave
  the same way.
- A diagram source containing `<`, `>`, or `&` is escaped
  in the HTML and renders correctly in the browser.
- A page with several Mermaid fences loads the script once.
