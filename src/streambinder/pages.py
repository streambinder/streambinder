#!/usr/bin/env python3

from __future__ import annotations

import json
import os
import re
import shutil
import sys
from typing import Any
from urllib.parse import urlparse
from urllib.request import urlopen

from streambinder.config import Config as config
from streambinder.config import load_site
from streambinder.ext_html import title
from streambinder.ext_markdown import collapse_heading_gaps
from streambinder.ext_markdown import extract as markdown
from streambinder.jinja_parser import get as parse


def _build_jsonld(page: dict[str, Any], info: dict[str, Any], url: str) -> str:
    """build a JSON-LD object from the page's jsonld config and site info."""
    jsonld_cfg = page.get("jsonld")
    if not jsonld_cfg:
        return ""

    person = {"@type": "Person", "name": info["name"], "jobTitle": info["role"]}
    schema_type = jsonld_cfg["type"]

    if schema_type == "ProfilePage":
        # sameAs only includes absolute urls (skip relative paths like /resume)
        person["url"] = url
        person["sameAs"] = [s["url"] for s in info.get("social", []) if s["url"].startswith("http")]
        obj: dict[str, Any] = {"@type": "ProfilePage", "mainEntity": person}
    elif schema_type == "Person":
        person["url"] = url
        obj = person
    elif schema_type == "SoftwareSourceCode":
        obj = {
            "@type": "SoftwareSourceCode",
            "name": page["name"],
            "description": page["description"],
            "url": url,
            "codeRepository": page["url"],
            "author": person,
        }
    else:
        return ""

    return json.dumps({"@context": "https://schema.org", **obj}, indent=4)


def _doc_entries(index_file: str) -> list[str]:
    """list the markdown files a doc index links to, in order of appearance."""
    with open(index_file, encoding="utf-8") as fd:
        return re.findall(r"[a-z_\-]+\.md", fd.read())


def _wiki_entries(index_file: str) -> list[str]:
    """list the link lines of a wiki index, in order of appearance."""
    with open(index_file, encoding="utf-8") as fd:
        return [line for line in fd.read().splitlines() if re.search(r"\([a-zA-Z]+\)$", line)]


def _entry_pages(entries: list[str]) -> list[str]:
    """map index entries to markdown filenames: doc entries are plain
    filenames, wiki ones look like "- [Page](Name)"."""
    return [entry.split("(")[1][:-1] + ".md" if "(" in entry else entry for entry in entries]


def _aggregate_markdown(
    path_content: str, entries: list[str], dest: str
) -> tuple[str, list[dict[str, str]]]:
    """render the markdown pages of an index into concatenated html."""
    page_assets = os.path.join(path_content, "assets")
    if os.path.isdir(page_assets):
        shutil.copytree(page_assets, os.path.join(dest, "assets"), dirs_exist_ok=True)

    html_content = ""
    html_sections: list[dict[str, str]] = []
    seen_ids: dict[str, int] = {}
    for doc_page in _entry_pages(entries):
        sub_content, sub_sections = markdown(
            os.path.join(path_content, doc_page), seen_ids=seen_ids
        )
        html_content += sub_content
        html_sections += sub_sections
    return collapse_heading_gaps(html_content), html_sections


def _raw_markdown(path_content: str, entries: list[str]) -> str:
    """concatenate the raw markdown sources of a page for its markdown template."""
    md_concat = ""
    for md_page in _entry_pages(entries):
        with open(os.path.join(path_content, md_page), encoding="utf-8") as md_fd:
            md_concat += md_fd.read().rstrip() + "\n\n"
    return md_concat.rstrip() + "\n"


def _markdown_template(html_template: str) -> str:
    """derive the markdown template paired with an html template."""
    suffix = ".html.j2"
    if not html_template.endswith(suffix):
        raise ValueError(f"html template does not end with {suffix}: {html_template}")
    return html_template[: -len(suffix)] + ".md.j2"


def _variant_groups(page: dict[str, Any]) -> list[dict[str, Any]]:
    """group download variants by kind for the html and markdown templates."""
    groups: dict[str, list[dict[str, Any]]] = {}
    for variant in page.get("variants") or []:
        kind, _, label = variant["name"].partition(" ")
        groups.setdefault(kind, []).append({"label": label or kind, "url": variant["url"]})
    return [{"kind": kind, "variants": variants} for kind, variants in groups.items()]


def _release_url(url: str) -> str:
    """pin a release download url to the dispatched tag, when one is set.

    The tag propagates through the dispatch payload; without it the
    /latest/ form can serve stale content for ~5min after a release.
    """
    tag = os.environ.get("ERRO_RELEASE_TAG", "").strip()
    if tag:
        return url.replace("/releases/latest/download/", f"/releases/download/{tag}/")
    return url


def _fetch(url: str) -> str:
    with urlopen(_release_url(url), timeout=30) as response:
        content: str = response.read().decode("utf-8")
    return content


def _ensure_trailing_newline(path: str) -> None:
    """end a rendered markdown file with exactly the newline it may lack."""
    with open(path, encoding="utf-8") as fd:
        content = fd.read()
    if content and not content.endswith("\n"):
        with open(path, "a", encoding="utf-8") as fd:
            fd.write("\n")


def main() -> None:
    config_website = config.new("site/website.yml")
    if config_website is None:
        sys.exit("Unable to parse configuration file")
    site = load_site("site/website.yml")

    for page in config_website.get("pages"):
        if "type" not in page:
            page["type"] = "generic"

        # link pages point at an external site: no local page to build
        if page["type"] == "link":
            continue

        # config
        page_config: dict[str, Any] = {**config_website.raw(), "page": page}

        # paths
        path = os.path.join(os.environ["BUILD_DIR"], *page["path"].split("/"))
        path_html = os.path.join(path, "_index.html")
        path_yaml = os.path.join(path, "_index.yaml")
        path_content = os.path.join("site", page["content"])
        os.makedirs(path, exist_ok=True)

        # the page loads the Mermaid script only when its rendered
        # html holds a diagram; generic and prefetch pages never do
        mermaid = False

        if os.path.isdir(path_content) and page["type"] in ("doc", "wiki"):
            if page["type"] == "doc":
                entries = _doc_entries(os.path.join(path_content, "README.md"))
            else:
                entries = _wiki_entries(os.path.join(path_content, "Home.md"))
            html_content, html_sections = _aggregate_markdown(path_content, entries, path)
            mermaid = 'class="mermaid"' in html_content
            page_config = {
                **page_config,
                "page": {
                    **page_config["page"],
                    "content": html_content,
                    "markdown_content": _raw_markdown(path_content, entries),
                    "sections": html_sections,
                },
            }
            path_content = os.path.join("site", page["parent"])
        # prebuilt page
        elif page["type"] == "prefetch":
            # strip h1 from prefetched content — the page template provides its own
            prefetch_html = _fetch(page["content"])
            prefetch_html = re.sub(r"<h1[^>]*>.*?</h1>", "", prefetch_html, flags=re.DOTALL)
            markdown_source = _fetch(page["markdown"]).strip() if page.get("markdown") else ""
            page_config = {
                **page_config,
                "prefetch": prefetch_html,
                "markdown_source": markdown_source,
                "variant_groups": _variant_groups(page),
            }
            path_content = os.path.join("site", page["parent"])

        # every built page renders both presentations from paired templates
        path_markdown_template = _markdown_template(path_content)
        if not os.path.isfile(path_markdown_template):
            raise FileNotFoundError(f"missing markdown template: {path_markdown_template}")
        path_markdown = os.path.join(path, "index.md")
        parse(template=path_content, output=path_html, config=page_config)
        parse(template=path_markdown_template, output=path_markdown, config=page_config)
        _ensure_trailing_newline(path_markdown)
        page_url = site.info.website + page["path"]
        config.dump_yaml(
            path_yaml,
            {
                "html": {
                    "head": {
                        "title": title(page["name"], site.info.name),
                        "metadata": {
                            "title": title(page["name"], site.info.name),
                            "description": page["description"],
                            "url": page_url,
                            "domain": urlparse(site.info.website).netloc,
                        },
                        "jsonld": _build_jsonld(page, site.info.model_dump(), page_url),
                    },
                    "mermaid": mermaid,
                },
                "page": page,
            },
        )


if __name__ == "__main__":
    main()
