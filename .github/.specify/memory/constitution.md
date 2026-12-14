# Streambinder Constitution

**Status**: Ratified by the repository owner on 2026-12-03.

The canonical standard for this repository is the unciae golden standard
(`streambinder/unciae`, file `AGENTS.md`). This constitution restates the
rules of that standard that bind this repository, in the form that the
Spec Kit workflow checks. When a rule here and the canonical standard
disagree, the canonical standard wins and this document gets amended.

## Core Principles

### I. One Repository, One Deployable Unit

The repository builds one static site generator and one container image.
The root stays minimal: a new root entry needs a justification.
Configuration files live in their conventional locations, never ad hoc.
(unciae §1, §2)

### II. CI Is the Source of Truth

A change is done when the continuous integration pipeline is green.
Local checks mirror the pipeline; local checks never replace the
pipeline. Do not push on red. The pipeline runs super-linter, mypy in
strict mode, and pytest with a coverage gate; the container build runs
for linux/arm64 on the default branch only, and the deploy restarts
the service and checks that the live site answers.
(unciae §1, §17, §18)

### III. One Linting System

super-linter is the linter. Its configuration files live only under
`.github/linters/`. No linter configuration sits at the repository
root, not even as a symlink. Format code with the canonical formatter
of the language before every push: for Python, `ruff format` and
`ruff check`. Prettier formats Markdown, JSON, YAML, CSS, and HTML.
(unciae §3)

### IV. Tests and the Coverage Gate

Unit tests live next to the code that the tests cover, as `test_*.py`
modules in `src/streambinder/`. CI runs the tests on every push. A
failing test blocks the merge. CI measures coverage on every push.
The minimum line coverage is 90%. Coverage below 90% blocks the
merge. Type checking runs in strict mode. Non-test code never changes
to satisfy a test; the test changes instead. (unciae §15)

### V. Minimal Owned Surface

The repository owns its product logic and nothing else. For every other
functionality, first simplify the problem away, then delegate to a
specialized library with an established reputation. Pin exact
dependency versions where possible. The lockfile is committed, and CI
checks that the lockfile matches the manifest. (unciae §16, §16.1)

### VI. Commits and Pull Requests

Commits follow Conventional Commits: one logical change per commit,
signed, with no artificial-intelligence attribution trailers. Commit
messages and pull request descriptions never name a verification
subject; describe the class of the subject and the outcome instead.
The owner merges. (unciae §7, §19, §24)

### VII. Containers and Releases

Build for linux/arm64 only. Pin every action and base image. Publish
never runs on a pull request. A release deploys from the default
branch only, and the deploy verifies that the live site answers.
(unciae §5, §10, §11)

### VIII. Writing and Consistency

Technical writing follows ASD-STE100: short sentences, one term for
one concept, active voice. A change follows the conventions of the
file that the change touches. Do not reformat parts that the change
does not touch. (unciae §22, §23)

## Project Constraints

These constraints are decisions of the repository owner for this
project. Each constraint stands until the owner replaces it with a
recorded decision.

### Synced Documentation

The directories `site/docs/<project>` and `site/wikis/<project>` are
Git submodules owned by their source repositories. The doc-sync and
erro-sync workflows own their content. Never edit synced documentation
by hand in this repository. Fix documentation in the source
repository and let the sync carry the change over.

### Single-Page Docs Rendering

Each project's documentation renders as sections on one page under
`/doc/<project>/`. A relative `.md` link rewrites to a same-page
anchor. The renderer owns the rewrite; the source files keep plain
`.md` links so the same files render on the hosting platform.

### Site Content

Pages, documentation, wikis, and static assets live under `site/`.
Content is data; the generator owns rendering. A content change never
touches generator code, and a generator change never edits content to
fit the code.

### Specification Cycle

Every bounded change follows the Spec Kit cycle: specification,
clarification, plan, tasks, analysis, implementation, convergence.
The specification describes the next change, never the whole system
retroactively. Completed feature directories stay as immutable
historical records. A significant decision goes to the decision
register under `.github/.specify/memory/decisions/`, in MADR format, one file
per decision. An accepted decision is reused; a replaced decision
stays in the register and names its successor.

## Working Agreements

This section restates the operative form of the principles, so the
repository stays self-contained for the points that the golden
standard states in full. A new session applies these agreements
without further sources.

### Branches and commits

- A feature branch carries the name `feat/<short-name>`.
- A commit follows Conventional Commits. The subject holds at most
  72 characters, uses the imperative, carries no terminal period,
  and contains none of the characters `()[]"'`/,:;`.
- A commit body holds one sentence of at most 100 characters and
  ends with a period. The body states why, not what.
- One logical change makes one commit.
- A pull request holds one commit or more. One commit stays
  the preference.
- Each file a pull request changes appears in exactly one
  commit of the pull request.
- A specification pull request holds one commit.
- An implementation pull request holds one commit per plan
  phase. A small change holds one commit.
- A fix for a red feature branch amends the failing commit. The
  push uses force with an explicit lease that names the remote
  commit. Nobody amends or force-pushes the default branch.

### Text and formatting

- Prettier formats every authored Markdown file. The author runs
  prettier, in the major version the lint image bundles, on each
  authored file before the push.
- Import order follows CI (isort). The local ruff sorter disagrees
  with CI on same-directory test imports and reports I001 there;
  that report is not a defect to fix.

### Test fixtures

- A test that needs generated output builds it in a temporary
  directory (`tmp_path`). A test never writes into `site/` or into
  the repository.

## Governance

The owner ratifies this constitution and every amendment. The agent
drafts amendments and records the ratified text. Every pull request
review checks compliance with this constitution. A rule that proves
wrong is amended through a recorded decision; the rule is never
silently ignored.

**Version**: 1.0.0 | **Ratified**: 2026-12-03 | **Last Amended**: 2026-12-03
