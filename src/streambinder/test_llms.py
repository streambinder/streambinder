from __future__ import annotations

import runpy
from pathlib import Path

import pytest

from streambinder import llms

_WEBSITE_YML = """\
info:
  name: Test Person
  role: Engineer
  website: https://example.com
  intro: >
    engineer at [meta](https://meta.com).
    side projects.
pages:
  - path: /
    name: Test Person
    description: Engineer
  - path: /404
    name: "404"
    description: not found
  - path: /resume
    name: Resume
    type: prefetch
    description: resume page
  - path: /doc/proj
    name: Proj
    type: doc
    caption: a project
    description: proj page
  - path: /doc/ext
    name: Ext
    type: link
    url: https://example.com/ext
    caption: external project
    description: ext page
"""

_EXPECTED = (
    "# Test Person\n"
    "\n"
    "> engineer at [meta](https://meta.com). side projects.\n"
    "\n"
    "## Pages\n"
    "\n"
    "- [Test Person](https://example.com/index.md): Engineer\n"
    "- [Resume](https://example.com/resume/index.md): resume page\n"
    "\n"
    "## Projects\n"
    "\n"
    "- [Proj](https://example.com/doc/proj/index.md): a project\n"
    "- [Ext](https://example.com/ext): external project\n"
)


def _prepare(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.chdir(tmp_path)
    website = tmp_path / "site" / "website.yml"
    website.parent.mkdir(parents=True)
    website.write_text(_WEBSITE_YML, encoding="utf-8")
    build_dir = tmp_path / "build"
    build_dir.mkdir()
    monkeypatch.setenv("BUILD_DIR", str(build_dir))
    return build_dir / "llms.txt"


def test_main_indexes_markdown_variants(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    dest = _prepare(tmp_path, monkeypatch)

    llms.main()

    assert dest.read_text(encoding="utf-8") == _EXPECTED
    assert llms.EXCLUDED_PATHS == {"/404", "/500"}


def test_module_runs_as_main(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    dest = _prepare(tmp_path, monkeypatch)

    runpy.run_module("streambinder.llms", run_name="__main__")

    assert dest.read_text(encoding="utf-8") == _EXPECTED
