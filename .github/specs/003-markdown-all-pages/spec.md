# Feature Specification: Markdown Variant for Every Page

**Feature Branch**: `feat/markdown-all-pages`

**Created**: 2026-12-25

**Status**: Ratified on 2026-12-25

**Input**: The owner asked to serve Markdown on every page:
every page the site serves must answer a
`Accept: text/markdown` request with a Markdown variant, not
only the project documentation pages that already do.

## Hypothesis Challenge

The request rests on the hypothesis that Markdown negotiation
is missing. The investigation of 2026-12-25 tested the live
site and both repositories that serve it. The hypothesis is
half true: the negotiation exists and is generic, and the
Markdown variant is missing for the pages built from templates.

Evidence from the live site, `Accept: text/markdown` requests:

- Every `/doc/<project>/` page answers `200` with
  `Content-Type: text/markdown; charset=utf-8` and the raw
  Markdown sources of the project as the body. This holds for
  the doc pages and for the wiki pages.
- `/`, `/doc/`, `/resume/`, and `/sig/` answer `200` with
  `Content-Type: text/html`. The body is the HTML page.
- `/index.md` and `/resume/index.md` answer `404`, while
  `/doc/pango/index.md` answers `200` as Markdown. The variant
  is a per-route `index.md` file, and the template pages have
  none.
- Every response carries `Vary: Accept`. The negotiation is
  already declared to caches.

Evidence from the serving chain:

- The reverse proxy maps a `text/markdown` accept header to
  the per-route `index.md` path and falls back to the HTML
  page when that file does not exist. The mapping is generic:
  it covers every route and needs no change for new variants.
- The generator writes the `index.md` sibling only for doc
  and wiki pages, in `_dump_markdown_sibling`. Generic pages
  and the prefetch page get no sibling.
- The container already serves `.md` files as
  `text/markdown; charset=utf-8` and compresses them. The
  build cleanup already keeps `index.md` files.

Outcome: specify the generator change only. The proxy, the
container, and the doc and wiki variants stay untouched. The
missing piece is one `index.md` per template page: `/`,
`/doc/`, `/resume/`, `/sig/`, `/404/`, and `/500/`.

A conversion prototype on the live pages of 2026-12-25 shows
that converting the rendered page body to Markdown gives a
clean variant for `/`, `/doc/`, and `/sig/`, PGP block
included. The resume body converts to a readable variant, and
its table layout degrades into a wide Markdown table. The
resume source also publishes a plain-text variant whose
headings and lists are already Markdown-shaped.

Alternatives examined:

- Hand-written Markdown templates next to each HTML template.
  Full control of the text, and a second copy of every page
  to keep in sync by hand. The conversion derives the variant
  from the same body the HTML page serves, so the two cannot
  drift.
- A Markdown variant of the whole HTML document, facade
  included. The variant would carry the navigation and the
  footer on every page. The doc variants carry the page
  content only, so the template variants do the same.
- An `llms.txt` index instead of per-page variants. A
  different surface: it helps discovery and does not answer
  the negotiation the proxy already performs. Out of scope
  unless the owner asks for it (Q-004).

## User Stories

### US1 — A Markdown client gets Markdown on every page

As a Markdown client, I request any page of the site with
`Accept: text/markdown` and I receive the page content as
Markdown with `Content-Type: text/markdown; charset=utf-8`.

### US2 — An HTML client sees no change

As a browser, I request any page without a Markdown accept
header and I receive the same HTML page as today.

### US3 — A new page gets its variant for free

As the site owner, I add a page to the site configuration
and the build emits its Markdown variant with no extra step,
so coverage cannot silently regress to a subset of pages.

## Functional Requirements

- **FR-001**: The build MUST write an `index.md` sibling for
  every page it builds, generic and prefetch pages included.
  Link pages build no local page and stay excluded.
- **FR-002**: Doc and wiki pages MUST keep the current
  sibling: the raw Markdown sources, unchanged.
- **FR-003**: The variant of a generic or prefetch page MUST
  carry the page content only, without the facade navigation
  and footer, matching the doc variants.
- **FR-004**: The variant MUST preserve headings, links,
  lists, and preformatted blocks of the page body. The PGP
  key block on `/sig/` MUST survive verbatim.
- **FR-005**: The HTML output MUST NOT change. The variant is
  an additional build artifact.
- **FR-006**: The conversion MUST delegate to a specialized
  library with an established reputation (constitution V).
  No hand-written HTML parser.
- **FR-007**: Unit tests MUST cover the variant generation
  for a generic page and for the prefetch page, and the
  coverage gate stays at 90%.

## Ratified Decisions

The owner ratified the specification on 2026-12-25, with the
condition that a Markdown request on any page, `/doc/`
included, serves that page as Markdown.

- **Q-001**: Convert the rendered page body with a library.
  One mechanism, no drift, future pages covered.
- **Q-002**: The resume variant fetches the plain-text
  variant the resume source publishes, served under the
  download links. The page configuration names the Markdown
  source URL, so the mechanism stays generic.
- **Q-003**: Error pages get variants too. Every page means
  every page.
- **Q-004**: Discovery joins the cycle. The facade declares
  the variant with a `rel="alternate"` link of type
  `text/markdown`, and the build emits an `llms.txt` index
  of the Markdown variants. Both live in this repository;
  the proxy needs no change.
