from __future__ import annotations

import runpy
from pathlib import Path

import pytest

from streambinder import facade

_WEBSITE_YML = """\
info:
  name: Test Person
  role: Engineer
  website: https://example.com
  social:
    - name: GitHub
      url: https://example.com/github
pages: []
"""

_TEMPLATE = "Title: {{ html.head.title }} | Body: {{ html.body }} | Info: {{ info.name }}"


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def _prepare(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.chdir(tmp_path)
    _write(tmp_path / "site" / "website.yml", _WEBSITE_YML)
    _write(tmp_path / "site" / "facade.html.j2", _TEMPLATE)

    build_dir = tmp_path / "build"
    _write(build_dir / "page" / "_index.html", "PAGE BODY")
    _write(build_dir / "page" / "_index.yaml", "html:\n  head:\n    title: Page Title\n")
    _write(build_dir / "page" / "nested" / "_index.html", "NESTED BODY")
    _write(build_dir / "page" / "nested" / "_index.yaml", "html:\n  head:\n    title: Nested\n")
    _write(build_dir / "page" / "index.html", "NOT A FRAGMENT")
    _write(build_dir / "notes.txt", "ignored")
    monkeypatch.setenv("BUILD_DIR", str(build_dir))
    return build_dir


def test_main_wraps_each_fragment(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    build_dir = _prepare(tmp_path, monkeypatch)

    facade.main()

    page = (build_dir / "page" / "index.html").read_text(encoding="utf-8")
    assert "Title: Page Title" in page
    assert "Body: PAGE BODY" in page
    assert "Info: Test Person" in page
    nested = (build_dir / "page" / "nested" / "index.html").read_text(encoding="utf-8")
    assert "Body: NESTED BODY" in nested


def test_main_loads_mermaid_script_only_when_flagged(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    _write(tmp_path / "site" / "website.yml", _WEBSITE_YML)
    _write(
        tmp_path / "site" / "facade.html.j2",
        "Body: {{ html.body }}{! if html.mermaid !}MERMAID-SCRIPT{! endif !}",
    )
    build_dir = tmp_path / "build"
    _write(build_dir / "with" / "_index.html", "WITH DIAGRAM")
    _write(
        build_dir / "with" / "_index.yaml",
        "html:\n  head:\n    title: With\n  mermaid: true\n",
    )
    _write(build_dir / "without" / "_index.html", "WITHOUT DIAGRAM")
    _write(
        build_dir / "without" / "_index.yaml",
        "html:\n  head:\n    title: Without\n  mermaid: false\n",
    )
    monkeypatch.setenv("BUILD_DIR", str(build_dir))

    facade.main()

    assert "MERMAID-SCRIPT" in (build_dir / "with" / "index.html").read_text(encoding="utf-8")
    assert "MERMAID-SCRIPT" not in (build_dir / "without" / "index.html").read_text(
        encoding="utf-8"
    )


def test_module_runs_as_main(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    build_dir = _prepare(tmp_path, monkeypatch)

    runpy.run_module("streambinder.facade", run_name="__main__")

    assert (build_dir / "page" / "index.html").exists()


def test_facade_template_loads_mermaid_as_module() -> None:
    # mermaid.min.js is an ESM bundle: loaded with a classic
    # <script src> it defines no window.mermaid global, so the
    # inline initialize call fails and the diagram stays source.
    # The template must load the init script as a module instead.
    template = (Path(__file__).resolve().parents[2] / "site" / "facade.html.j2").read_text(
        encoding="utf-8"
    )

    assert 'type="module"' in template
    assert 'src="/js/mermaid.js"' in template
    assert "mermaid.esm.min.mjs" not in template
    assert 'src="https://cdn.jsdelivr.net/npm/mermaid@' not in template


def test_mermaid_init_script_imports_esm_build() -> None:
    # The init script is an external module so the Content Security
    # Policy can allow it without 'unsafe-inline'.
    script = (
        Path(__file__).resolve().parents[2] / "site" / "static" / "js" / "mermaid.js"
    ).read_text(encoding="utf-8")

    assert "mermaid.esm.min.mjs" in script
    assert 'mermaid.initialize({ startOnLoad: true, theme: "dark" })' in script


def test_csp_allows_mermaid_scripts_and_styles() -> None:
    # The site Content Security Policy used to be default-src 'none'
    # with no script-src, so no script could run at all and the
    # diagram stayed source text even with the correct module load.
    # Mermaid also injects a <style> element into the rendered SVG,
    # so style-src needs 'unsafe-inline' or every node renders
    # black and the arrows lose their shape.
    config = (Path(__file__).resolve().parents[2] / "docker" / "lighttpd.conf").read_text(
        encoding="utf-8"
    )

    assert "script-src 'self' https://cdn.jsdelivr.net" in config
    assert "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com" in config


def test_facade_template_advertises_markdown_to_agents() -> None:
    # Agents that read the raw HTML may never parse the alternate
    # link in the head, so the template also opens the head with a
    # comment naming the markdown twin and the llms.txt index, and
    # declares the index with rel="describedby". The comment must
    # stay the only HTML comment in the template: minification
    # keeps comments, so any other one would ship too.
    template = (Path(__file__).resolve().parents[2] / "site" / "facade.html.j2").read_text(
        encoding="utf-8"
    )

    assert template.count("<!--") == 1
    assert "<!-- AI agents: this page is available as Markdown at {{ md_href }}." in template
    assert 'send "Accept: text/markdown". The site index is at /llms.txt. -->' in template
    assert '<link rel="alternate" type="text/markdown" href="{{ md_href }}" />' in template
    assert '<link rel="describedby" href="/llms.txt" />' in template
