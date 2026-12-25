# Feature Specification: Markdown Templates and `.md` Redirects

**Feature Branch**: `feat/markdown-templates-redirects`

**Created**: 2026-12-25

**Status**: Ratified on 2026-12-25

**Input**: The owner proposed a refactor of the Markdown surface
that cycle 003 shipped. Render each `index.md` from a Markdown
template, as the HTML page renders from an HTML template, instead
of converting the rendered HTML body. Make `/path/to/name.md`
redirect to `/path/to/name/index.md`. Make a request for
`/path/to/name` with `Accept: text/markdown` redirect to
`/path/to/name.md`, which then redirects to
`/path/to/name/index.md`. The `.md` form and the negotiated form
of a page must be equivalent: `/resume.md` and `/resume` with a
Markdown accept header reach the same Markdown variant.

## Hypothesis Challenge

The proposal rests on two hypotheses. First, the conversion step
is the weak point of the current design. Second, the `.md` form
of a page is a natural address that clients guess, and the site
does not answer it. The investigation of 2026-12-25 tested the
live site and both repositories that serve it.

Evidence from the live site:

- `/resume` and `/resume/` with `Accept: text/markdown` answer
  `200` as Markdown. The proxy rewrites the request internally
  to `/resume/index.md`. The client URL never changes.
- `/resume.md` and `/doc/pango.md` answer `404`, with and
  without a Markdown accept header. The guessable `.md` address
  does not exist.
- `/resume/index.md` answers `200` as Markdown without a
  Markdown accept header, and `403` with one. The proxy appends
  `/index.md` to a path that already ends with it, and the
  fallback covers only `404`. The same defect hits every asset:
  `/llms.txt` and `/css/main.css` with a Markdown accept header
  answer `403` instead of the asset.
- `Accept: text/markdown;q=0` still receives Markdown. The
  proxy matches the header as a substring and ignores the
  quality value.
- The converted variants read well. The home, resume, and key
  pages lose nothing. The projects page degrades: each card
  becomes a link whose text spans two paragraphs. The doc and
  wiki variants carry the raw sources only. They omit the page
  title, the caption, the archived disclaimer, and the section
  index that the HTML page shows.

Evidence from the generator:

- Three mechanisms write the sibling today: raw-source
  concatenation for doc and wiki pages, HTML conversion for
  generic pages, and a fetched plain-text source with a
  hand-built download header for the resume. The download
  grouping logic exists twice, in Python and in the HTML
  template.
- The page templates are small. The largest shared block is
  the public key on the key page. The home intro already lives
  as Markdown in the site configuration. The projects and
  resume pages render from configuration data. A Markdown
  template per page duplicates presentation, not content, if
  shared blocks move to one source.
- Cycle 003 ratified conversion over hand-written templates
  (Q-001) because conversion cannot drift. This cycle reverses
  that decision. The reversal buys template control and one
  uniform mechanism. It costs a second presentation of each
  page. The drift risk stays bounded only if content has one
  source and the build fails when a template pair is incomplete.

Alternatives examined:

- Keep conversion, add only the redirects in the proxy. The
  `.md` address works and the `403` defects close. The three
  sibling mechanisms and the projects-page degradation stay.
- Serve `/name.md` with an internal rewrite, `200`, no
  redirect. One hop less, and two public URLs serve the same
  bytes. The owner asked for redirects, so one canonical URL
  remains: `/name/index.md`.
- Author each page body once as a Markdown template and render
  the HTML body from it. One presentation, no drift. The HTML
  pages lose their structure hooks: card lists, caption and
  disclaimer classes, the screen-reader heading. The visual
  design changes. Out of scope unless the owner asks.

Outcome: specify both halves. The generator renders `index.md`
from a paired Markdown template and drops conversion. The proxy
gains the two redirects and stops rewriting assets and `.md`
paths. The generator change ships first; the proxy change is
safe before or after it, because `index.md` files already exist
at the same paths.

## User Stories

### US1 — The `.md` address works

As a Markdown client, I request `/resume.md` and I land on
`/resume/index.md` with the Markdown variant.

### US2 — Negotiation lands on the same variant

As a Markdown client, I request `/resume` with
`Accept: text/markdown` and I redirect through `/resume.md` to
the same `/resume/index.md`.

### US3 — HTML and assets see no change

As a browser, I request any page or asset without a Markdown
accept header and I receive the same response as today. An
asset request with a Markdown accept header receives the asset.

### US4 — A new page gets both presentations or fails

As the site owner, I add a page with an HTML template and no
Markdown template, and the build fails. Coverage cannot
silently regress to a subset of pages.

## Functional Requirements

### Generator

- **FR-001**: The build MUST render `index.md` for every built
  page from a Markdown template paired with the HTML template.
  Link pages build no local page and stay excluded.
- **FR-002**: The build MUST fail when the paired Markdown
  template is missing.
- **FR-003**: The build MUST NOT convert rendered HTML to
  Markdown. The conversion dependency leaves the project.
- **FR-004**: Page content MUST keep one source. The home
  intro stays in the site configuration. The public key moves
  to a shared include that both templates read. Projects,
  resume variants, and doc sections render from the same
  configuration and source data in both presentations.
- **FR-005**: Doc and wiki variants MUST carry the page
  header the HTML page shows — title, caption, archived
  disclaimer, section index — above the raw Markdown sources.
- **FR-006**: The resume variant MUST render its download
  header from the same grouped variant data as the HTML page,
  above the fetched plain-text source.
- **FR-007**: The HTML output MUST NOT change. The refactor
  changes how `index.md` is produced, not what HTML serves.
- **FR-008**: Unit tests MUST cover the paired rendering for a
  generic page, a doc page, and the prefetch page, the missing
  template failure, and the coverage gate stays at 90%.

### Proxy

- **FR-009**: A `GET` or `HEAD` request for `/path/to/name.md`,
  where `name` is not `index`, MUST redirect to
  `/path/to/name/index.md`, query string preserved.
- **FR-010**: A `GET` or `HEAD` request for an extensionless
  page path with a Markdown accept header MUST redirect to the
  `.md` form of the path. A trailing slash drops first:
  `/resume/` redirects to `/resume.md`. The root path
  redirects to `/index.md` directly; `/.md` is not an address.
- **FR-011**: A path that already ends in `.md`, and any asset
  path with a file extension, MUST pass through untouched,
  whatever the accept header says. `/resume/index.md` with a
  Markdown accept header answers `200`.
- **FR-012**: Every response of the vhost MUST keep
  `Vary: Accept`, redirects included.
- **FR-013**: An unknown page path MUST end at `404` in both
  forms. The redirect chain for an unknown `.md` address ends
  at the same `404`.
- **FR-014**: The proxy change MUST stay generic behind the
  existing per-vhost flag. No route list enters the proxy
  configuration.

## Ratified Decisions

The owner ratified the specification on 2026-12-25, with
Q-001 to Q-005 as proposed.

- **Q-001**: Derive the Markdown template name from the HTML
  template name. `pages/index.html.j2` pairs with
  `pages/index.md.j2`, for the content template of a generic
  page and the parent template of doc, wiki, and prefetch pages
  alike. No new configuration field. An incomplete pair fails
  the build (FR-002).
- **Q-002**: The negotiation redirect answers `302`. It depends
  on a request header, stays reversible, and `Vary: Accept`
  declares the variance. The `.md` redirect answers `301`. It
  is a permanent canonicalization of an address.
- **Q-003**: Discovery keeps naming `/path/index.md`, the
  final canonical address, so a discovery fetch costs no
  redirect hop. The `.md` form stays the guessable alias.
- **Q-004**: The proxy redirects blindly and generically. An
  unknown address ends at `404` after the chain. No route list
  or existence subrequest enters the proxy configuration.
- **Q-005**: The doc and wiki variant gains the page header
  (FR-005). A client that lands on the variant learns which
  project it reads and whether the project is archived.

## Out of Scope

- Accept-header quality parsing beyond the current substring
  match. `text/markdown;q=0` keeps receiving Markdown.
- The HTML design, the facade, and the sitemap.
- Markdown variants for link pages, which build no local page.

## Verification

- Generator: unit tests green, coverage at or above 90%, and a
  local build whose HTML output matches the current build page
  for page, with every `index.md` rendered from its template.
- Proxy: a request matrix against the live vhost after deploy.
  Each row states path, accept header, expected status, and
  expected `Location` or content type: page, page with slash,
  root, `.md` form, `index.md` form, asset, unknown page,
  unknown `.md` form, each with and without a Markdown accept
  header.
