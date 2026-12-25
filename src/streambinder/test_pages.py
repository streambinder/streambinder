from __future__ import annotations

import json
import runpy
from pathlib import Path
from typing import Any, Self

import pytest
import yaml

from streambinder import pages

_INFO: dict[str, Any] = {
    "name": "Test Person",
    "role": "Engineer",
    "social": [{"url": "https://example.com/gh"}, {"url": "/resume"}],
}


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def _write_templates(tmp_path: Path, stem: str, html: str, markdown: str | None = None) -> None:
    """write a paired html and markdown template fixture."""
    _write(tmp_path / "site" / "pages" / f"{stem}.html.j2", html)
    _write(
        tmp_path / "site" / "pages" / f"{stem}.md.j2",
        html if markdown is None else markdown,
    )


def _load_jsonld(page: dict[str, Any], info: dict[str, Any]) -> dict[str, Any]:
    raw = pages._build_jsonld(page, info, "https://example.com/page")
    parsed: dict[str, Any] = json.loads(raw)
    return parsed


def test_build_jsonld_without_config() -> None:
    assert pages._build_jsonld({}, _INFO, "https://example.com/") == ""


def test_build_jsonld_unknown_type() -> None:
    page = {"jsonld": {"type": "WebPage"}}
    assert pages._build_jsonld(page, _INFO, "https://example.com/") == ""


def test_build_jsonld_profile_page() -> None:
    parsed = _load_jsonld({"jsonld": {"type": "ProfilePage"}}, _INFO)

    assert parsed["@context"] == "https://schema.org"
    assert parsed["@type"] == "ProfilePage"
    person = parsed["mainEntity"]
    assert person["name"] == "Test Person"
    assert person["jobTitle"] == "Engineer"
    assert person["url"] == "https://example.com/page"
    assert person["sameAs"] == ["https://example.com/gh"]


def test_build_jsonld_profile_page_without_social() -> None:
    info = {"name": "Test Person", "role": "Engineer"}
    parsed = _load_jsonld({"jsonld": {"type": "ProfilePage"}}, info)

    assert parsed["mainEntity"]["sameAs"] == []


def test_build_jsonld_person() -> None:
    parsed = _load_jsonld({"jsonld": {"type": "Person"}}, _INFO)

    assert parsed["@type"] == "Person"
    assert parsed["name"] == "Test Person"
    assert parsed["url"] == "https://example.com/page"


def test_build_jsonld_software_source_code() -> None:
    page = {
        "jsonld": {"type": "SoftwareSourceCode"},
        "name": "Proj",
        "description": "A project",
        "url": "https://example.com/repo",
    }
    parsed = _load_jsonld(page, _INFO)

    assert parsed["@type"] == "SoftwareSourceCode"
    assert parsed["name"] == "Proj"
    assert parsed["codeRepository"] == "https://example.com/repo"
    assert parsed["author"]["name"] == "Test Person"


def test_doc_entries_extracts_filenames_in_order(tmp_path: Path) -> None:
    index = tmp_path / "README.md"
    _write(
        index,
        "# Docs\n\n- [Intro](intro.md)\n- [Guide](guide.md)\nSee https://x.test\n",
    )

    assert pages._doc_entries(str(index)) == ["intro.md", "guide.md"]


def test_wiki_entries_keeps_link_lines_only(tmp_path: Path) -> None:
    index = tmp_path / "Home.md"
    _write(index, "# Home\n\n- [Intro](Intro)\nplain text (not-a-link)\n- [Guide](Guide)\n")

    assert pages._wiki_entries(str(index)) == ["- [Intro](Intro)", "- [Guide](Guide)"]


def test_aggregate_markdown_concatenates_pages(tmp_path: Path) -> None:
    content = tmp_path / "content"
    _write(content / "alpha.md", "# Alpha\n\nfirst\n")
    _write(content / "beta.md", "# Beta\n\nsecond\n")
    _write(content / "assets" / "asset.txt", "asset")
    dest = tmp_path / "build"
    dest.mkdir()

    html, sections = pages._aggregate_markdown(str(content), ["alpha.md", "beta.md"], str(dest))

    assert '<h2 id="alpha">Alpha</h2>' in html
    assert '<h2 id="beta">Beta</h2>' in html
    assert sections == [
        {"id": "alpha", "name": "Alpha"},
        {"id": "beta", "name": "Beta"},
    ]
    assert (dest / "assets" / "asset.txt").read_text(encoding="utf-8") == "asset"


def test_aggregate_markdown_without_assets(tmp_path: Path) -> None:
    content = tmp_path / "content"
    _write(content / "alpha.md", "# Alpha\n")

    html, sections = pages._aggregate_markdown(str(content), ["alpha.md"], str(tmp_path))

    assert '<h2 id="alpha">Alpha</h2>' in html
    assert sections == [{"id": "alpha", "name": "Alpha"}]


def test_aggregate_markdown_deduplicates_headings_across_files(tmp_path: Path) -> None:
    content = tmp_path / "content"
    _write(content / "alpha.md", "# Alpha\n\n## Notes\n")
    _write(content / "beta.md", "# Beta\n\n## Notes\n")

    html, _ = pages._aggregate_markdown(str(content), ["alpha.md", "beta.md"], str(tmp_path))

    assert '<h3 id="notes">Notes</h3>' in html
    assert '<h3 id="notes-1">Notes</h3>' in html


def test_raw_markdown_plain_entries(tmp_path: Path) -> None:
    content = tmp_path / "content"
    _write(content / "alpha.md", "# Alpha\n")
    _write(content / "beta.md", "# Beta\n")

    raw = pages._raw_markdown(str(content), ["alpha.md", "beta.md"])

    assert raw == "# Alpha\n\n# Beta\n"


def test_raw_markdown_wiki_entries(tmp_path: Path) -> None:
    content = tmp_path / "content"
    _write(content / "Guide.md", "# Guide\n")

    raw = pages._raw_markdown(str(content), ["- [Guide](Guide)"])

    assert raw == "# Guide\n"


def test_markdown_template_derives_paired_name() -> None:
    assert pages._markdown_template("site/pages/about.html.j2") == "site/pages/about.md.j2"


def test_markdown_template_rejects_other_names() -> None:
    with pytest.raises(ValueError, match="does not end with"):
        pages._markdown_template("site/pages/about.j2")


def test_variant_groups_group_by_kind() -> None:
    page = {
        "variants": [
            {"name": "Personal english", "url": "https://example.com/en.pdf"},
            {"name": "Personal italian", "url": "https://example.com/it.pdf"},
            {"name": "EuroPass", "url": "https://example.com/eu.pdf"},
        ]
    }

    assert pages._variant_groups(page) == [
        {
            "kind": "Personal",
            "variants": [
                {"label": "english", "url": "https://example.com/en.pdf"},
                {"label": "italian", "url": "https://example.com/it.pdf"},
            ],
        },
        {
            "kind": "EuroPass",
            "variants": [{"label": "EuroPass", "url": "https://example.com/eu.pdf"}],
        },
    ]
    assert pages._variant_groups({}) == []


def test_ensure_trailing_newline(tmp_path: Path) -> None:
    missing = tmp_path / "missing.md"
    missing.write_text("body", encoding="utf-8")
    present = tmp_path / "present.md"
    present.write_text("body\n", encoding="utf-8")
    empty = tmp_path / "empty.md"
    empty.write_text("", encoding="utf-8")

    pages._ensure_trailing_newline(str(missing))
    pages._ensure_trailing_newline(str(present))
    pages._ensure_trailing_newline(str(empty))

    assert missing.read_text(encoding="utf-8") == "body\n"
    assert present.read_text(encoding="utf-8") == "body\n"
    assert empty.read_text(encoding="utf-8") == ""


def _prepare_site(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, pages_yaml: str) -> Path:
    monkeypatch.chdir(tmp_path)
    website = "info:\n  name: Test Person\n  role: Engineer\n"
    website += "  website: https://example.com\npages:\n" + pages_yaml
    _write(tmp_path / "site" / "website.yml", website)
    build_dir = tmp_path / "build"
    build_dir.mkdir()
    monkeypatch.setenv("BUILD_DIR", str(build_dir))
    monkeypatch.delenv("ERRO_RELEASE_TAG", raising=False)
    return build_dir


def _read_yaml(path: Path) -> dict[str, Any]:
    data: dict[str, Any] = yaml.safe_load(path.read_text(encoding="utf-8"))
    return data


def test_main_generic_page(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    build_dir = _prepare_site(
        tmp_path,
        monkeypatch,
        "  - path: /about\n"
        "    content: pages/about.html.j2\n"
        "    name: About\n"
        "    description: about page\n",
    )
    _write_templates(
        tmp_path,
        "about",
        "About {{ page.name }} of {{ info.name }}",
        "# {{ page.name }}\n\nAbout {{ page.name }} of {{ info.name }}",
    )

    pages.main()

    rendered = (build_dir / "about" / "_index.html").read_text(encoding="utf-8")
    assert rendered == "About About of Test Person"
    dumped = _read_yaml(build_dir / "about" / "_index.yaml")
    assert dumped["html"]["head"]["title"] == "About — Test Person"
    metadata = dumped["html"]["head"]["metadata"]
    assert metadata["description"] == "about page"
    assert metadata["url"] == "https://example.com/about"
    assert metadata["domain"] == "example.com"
    assert dumped["html"]["head"]["jsonld"] == ""
    assert dumped["page"]["type"] == "generic"
    sibling = (build_dir / "about" / "index.md").read_text(encoding="utf-8")
    assert sibling == "# About\n\nAbout About of Test Person\n"


def test_main_link_page_is_skipped(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    build_dir = _prepare_site(
        tmp_path,
        monkeypatch,
        "  - path: /about\n"
        "    content: pages/about.html.j2\n"
        "    name: About\n"
        "    description: about page\n"
        "  - path: /doc/ext\n"
        "    name: Ext\n"
        "    type: link\n"
        "    url: https://example.com/ext\n"
        "    description: external project\n",
    )
    _write_templates(
        tmp_path,
        "about",
        "About {{ page.name }} of {{ info.name }}",
        "# {{ page.name }}\n\nAbout {{ page.name }} of {{ info.name }}",
    )

    pages.main()

    assert (build_dir / "about" / "_index.html").exists()
    assert not (build_dir / "doc" / "ext").exists()


def test_main_doc_page(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    build_dir = _prepare_site(
        tmp_path,
        monkeypatch,
        "  - path: /doc/proj\n"
        "    name: Proj\n"
        "    type: doc\n"
        "    content: docs/proj/docs\n"
        "    parent: pages/project.html.j2\n"
        "    description: proj page\n"
        "    url: https://example.com/repo\n"
        "    jsonld:\n"
        "      type: SoftwareSourceCode\n",
    )
    docs = tmp_path / "site" / "docs" / "proj" / "docs"
    _write(docs / "README.md", "- [Intro](intro.md)\n- [Guide](guide.md)\n")
    _write(docs / "intro.md", "# Intro\n\nintro body\n")
    _write(docs / "guide.md", "# Guide\n\nguide body\n")
    _write(docs / "assets" / "asset.txt", "asset")
    _write_templates(
        tmp_path,
        "project",
        "Doc {{ page.name }}: {{ page.content }}",
        "# {{ page.name }}\n\n{{ page.markdown_content }}",
    )

    pages.main()

    rendered = (build_dir / "doc" / "proj" / "_index.html").read_text(encoding="utf-8")
    assert "Doc Proj:" in rendered
    assert '<h2 id="intro">Intro</h2>' in rendered
    assert '<h2 id="guide">Guide</h2>' in rendered
    sibling = (build_dir / "doc" / "proj" / "index.md").read_text(encoding="utf-8")
    assert sibling == "# Proj\n\n# Intro\n\nintro body\n\n# Guide\n\nguide body\n"
    assert (build_dir / "doc" / "proj" / "assets" / "asset.txt").exists()
    dumped = _read_yaml(build_dir / "doc" / "proj" / "_index.yaml")
    jsonld = json.loads(dumped["html"]["head"]["jsonld"])
    assert jsonld["@type"] == "SoftwareSourceCode"


def test_main_doc_page_without_mermaid_flags_no_script(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    build_dir = _prepare_site(
        tmp_path,
        monkeypatch,
        "  - path: /doc/proj\n"
        "    name: Proj\n"
        "    type: doc\n"
        "    content: docs/proj/docs\n"
        "    parent: pages/project.html.j2\n"
        "    description: proj page\n",
    )
    docs = tmp_path / "site" / "docs" / "proj" / "docs"
    _write(docs / "README.md", "- [Intro](intro.md)\n")
    _write(docs / "intro.md", "# Intro\n\nintro body\n")
    _write_templates(tmp_path, "project", "Doc {{ page.name }}: {{ page.content }}")

    pages.main()

    dumped = _read_yaml(build_dir / "doc" / "proj" / "_index.yaml")
    assert dumped["html"]["mermaid"] is False


def test_main_doc_page_with_mermaid_flags_script(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    build_dir = _prepare_site(
        tmp_path,
        monkeypatch,
        "  - path: /doc/proj\n"
        "    name: Proj\n"
        "    type: doc\n"
        "    content: docs/proj/docs\n"
        "    parent: pages/project.html.j2\n"
        "    description: proj page\n",
    )
    docs = tmp_path / "site" / "docs" / "proj" / "docs"
    _write(docs / "README.md", "- [Intro](intro.md)\n")
    _write(docs / "intro.md", "# Intro\n\n```mermaid\nflowchart TB\n    A --> B\n```\n")
    _write_templates(tmp_path, "project", "Doc {{ page.name }}: {{ page.content }}")

    pages.main()

    rendered = (build_dir / "doc" / "proj" / "_index.html").read_text(encoding="utf-8")
    assert '<pre class="mermaid">flowchart TB' in rendered
    dumped = _read_yaml(build_dir / "doc" / "proj" / "_index.yaml")
    assert dumped["html"]["mermaid"] is True


def test_main_wiki_page(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    build_dir = _prepare_site(
        tmp_path,
        monkeypatch,
        "  - path: /doc/wiki\n"
        "    name: Wiki\n"
        "    type: wiki\n"
        "    content: wikis/wiki\n"
        "    parent: pages/project.html.j2\n"
        "    description: wiki page\n",
    )
    wiki = tmp_path / "site" / "wikis" / "wiki"
    _write(wiki / "Home.md", "- [Intro](Intro)\n- [Guide](Guide)\n")
    _write(wiki / "Intro.md", "# Wiki Intro\n\nintro body\n")
    _write(wiki / "Guide.md", "# Wiki Guide\n\nguide body\n")
    _write(wiki / "assets" / "asset.txt", "asset")
    _write_templates(
        tmp_path,
        "project",
        "Wiki {{ page.name }}: {{ page.content }}",
        "# {{ page.name }}\n\n{{ page.markdown_content }}",
    )

    pages.main()

    rendered = (build_dir / "doc" / "wiki" / "_index.html").read_text(encoding="utf-8")
    assert "Wiki Wiki:" in rendered
    assert '<h2 id="wiki-intro">Wiki Intro</h2>' in rendered
    assert '<h2 id="wiki-guide">Wiki Guide</h2>' in rendered
    sibling = (build_dir / "doc" / "wiki" / "index.md").read_text(encoding="utf-8")
    assert sibling == "# Wiki\n\n# Wiki Intro\n\nintro body\n\n# Wiki Guide\n\nguide body\n"
    assert (build_dir / "doc" / "wiki" / "assets" / "asset.txt").exists()


class _FakeResponse:
    def __init__(self, content: bytes) -> None:
        self._content = content

    def read(self) -> bytes:
        return self._content

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *args: object) -> None:
        return None


def test_main_prefetch_page(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    build_dir = _prepare_site(
        tmp_path,
        monkeypatch,
        "  - path: /resume\n"
        "    name: Resume\n"
        "    type: prefetch\n"
        "    content: https://example.com/resume.html\n"
        "    parent: pages/resume.html.j2\n"
        "    description: resume page\n",
    )
    _write_templates(
        tmp_path,
        "resume",
        "Resume: {{ prefetch }}",
        "# {{ page.name }}\n\n{{ markdown_source }}",
    )

    def fake_urlopen(url: str, timeout: int = 0) -> _FakeResponse:
        return _FakeResponse(b"<h1>Hidden Title</h1><p>kept body</p>")

    monkeypatch.setattr(pages, "urlopen", fake_urlopen)

    pages.main()

    rendered = (build_dir / "resume" / "_index.html").read_text(encoding="utf-8")
    assert rendered == "Resume: <p>kept body</p>"
    sibling = (build_dir / "resume" / "index.md").read_text(encoding="utf-8")
    assert sibling == "# Resume\n\n"


def test_main_prefetch_page_with_release_tag(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    build_dir = _prepare_site(
        tmp_path,
        monkeypatch,
        "  - path: /resume\n"
        "    name: Resume\n"
        "    type: prefetch\n"
        "    content: https://example.com/releases/latest/download/web_en.html\n"
        "    parent: pages/resume.html.j2\n"
        "    description: resume page\n",
    )
    _write_templates(tmp_path, "resume", "Resume: {{ prefetch }}")
    monkeypatch.setenv("ERRO_RELEASE_TAG", "v1.2.3")
    requested: list[str] = []

    def fake_urlopen(url: str, timeout: int = 0) -> _FakeResponse:
        requested.append(url)
        return _FakeResponse(b"<p>body</p>")

    monkeypatch.setattr(pages, "urlopen", fake_urlopen)

    pages.main()

    assert requested == ["https://example.com/releases/download/v1.2.3/web_en.html"]
    rendered = (build_dir / "resume" / "_index.html").read_text(encoding="utf-8")
    assert rendered == "Resume: <p>body</p>"


def test_module_runs_as_main(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    build_dir = _prepare_site(
        tmp_path,
        monkeypatch,
        "  - path: /about\n"
        "    content: pages/about.html.j2\n"
        "    name: About\n"
        "    description: about page\n",
    )
    _write_templates(tmp_path, "about", "About {{ page.name }}")

    runpy.run_module("streambinder.pages", run_name="__main__")

    assert (build_dir / "about" / "_index.html").exists()


def test_main_generic_page_renders_paired_markdown_template(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    build_dir = _prepare_site(
        tmp_path,
        monkeypatch,
        "  - path: /doc\n"
        "    content: pages/projects.html.j2\n"
        "    name: Projects\n"
        "    description: projects page\n",
    )
    _write_templates(
        tmp_path,
        "projects",
        '<main><h1>Projects</h1><ul><li><a href="/doc/proj">Proj</a></li></ul>'
        "<pre>key line</pre></main>",
        "# Projects\n\n- [Proj](/doc/proj)\n\n```\nkey line\n```",
    )

    pages.main()

    sibling = (build_dir / "doc" / "index.md").read_text(encoding="utf-8")
    assert sibling == "# Projects\n\n- [Proj](/doc/proj)\n\n```\nkey line\n```\n"


def test_main_prefetch_page_with_markdown_source(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    build_dir = _prepare_site(
        tmp_path,
        monkeypatch,
        "  - path: /resume\n"
        "    name: Resume\n"
        "    type: prefetch\n"
        "    content: https://example.com/releases/latest/download/web_en.html\n"
        "    markdown: https://example.com/releases/latest/download/plain_en.txt\n"
        "    parent: pages/resume.html.j2\n"
        "    description: resume page\n"
        "    variants:\n"
        "      - name: Personal english\n"
        "        url: https://example.com/personal_en.pdf\n"
        "      - name: Personal italian\n"
        "        url: https://example.com/personal_it.pdf\n"
        "      - name: EuroPass english\n"
        "        url: https://example.com/europass_en.pdf\n",
    )
    _write_templates(
        tmp_path,
        "resume",
        "Resume: {{ prefetch }} "
        "{! for group in variant_groups !}{{ group.kind }}:"
        "{! for resume in group.variants !}{{ resume.label }};{! endfor !}{! endfor !}",
        "# {{ page.name }}\n\n"
        "## Download\n\n"
        "{! for group in variant_groups !}"
        "- {{ group.kind }}: "
        "{! for resume in group.variants !}[{{ resume.label }}]({{ resume.url }})"
        "{! if not loop.last !} \u00b7 {! endif !}{! endfor !}\n\n"
        "{! endfor !}\n\n"
        "{{ markdown_source }}",
    )
    monkeypatch.setenv("ERRO_RELEASE_TAG", "v1.2.3")
    requested: list[str] = []

    def fake_urlopen(url: str, timeout: int = 0) -> _FakeResponse:
        requested.append(url)
        if url.endswith(".txt"):
            return _FakeResponse(b"Test Person\n===========\n\nbody\n")
        return _FakeResponse(b"<p>body</p>")

    monkeypatch.setattr(pages, "urlopen", fake_urlopen)

    pages.main()

    assert requested == [
        "https://example.com/releases/download/v1.2.3/web_en.html",
        "https://example.com/releases/download/v1.2.3/plain_en.txt",
    ]
    rendered = (build_dir / "resume" / "_index.html").read_text(encoding="utf-8")
    assert rendered == "Resume: <p>body</p> Personal:english;italian;EuroPass:english;"
    sibling = (build_dir / "resume" / "index.md").read_text(encoding="utf-8")
    assert sibling == (
        "# Resume\n\n"
        "## Download\n\n"
        "- Personal: [english](https://example.com/personal_en.pdf)"
        " \u00b7 [italian](https://example.com/personal_it.pdf)\n"
        "- EuroPass: [english](https://example.com/europass_en.pdf)\n\n"
        "Test Person\n===========\n\nbody\n"
    )


def test_main_missing_markdown_template_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _prepare_site(
        tmp_path,
        monkeypatch,
        "  - path: /about\n"
        "    content: pages/about.html.j2\n"
        "    name: About\n"
        "    description: about page\n",
    )
    _write(tmp_path / "site" / "pages" / "about.html.j2", "About {{ page.name }}")

    with pytest.raises(FileNotFoundError, match="missing markdown template"):
        pages.main()
