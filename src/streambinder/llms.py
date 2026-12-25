#!/usr/bin/env python3

from __future__ import annotations

import os
import re
from typing import Any

from streambinder.config import load_site

# pages that should never appear in the index
EXCLUDED_PATHS = {"/404", "/500"}


def _variant_url(base_url: str, page: dict[str, Any]) -> str:
    """url of the markdown variant of a page; link pages point outside."""
    if page.get("type") == "link":
        return str(page["url"])
    path = page["path"]
    return base_url + ("/index.md" if path == "/" else f"{path}/index.md")


def _entry(base_url: str, page: dict[str, Any]) -> str:
    caption = page.get("caption") or page.get("description") or ""
    line = f"- [{page['name']}]" + f"({_variant_url(base_url, page)})"
    return f"{line}: {caption}" if caption else line


def main() -> None:
    site = load_site("site/website.yml")
    base_url = site.info.website
    pages = [page.model_dump() for page in site.pages if page.path not in EXCLUDED_PATHS]

    intro = re.sub(r"\s+", " ", site.info.intro).strip()
    lines = [f"# {site.info.name}", ""]
    if intro:
        lines += [f"> {intro}", ""]
    sections = (
        (
            "Pages",
            [p for p in pages if p.get("type", "generic") in ("generic", "prefetch")],
        ),
        ("Projects", [p for p in pages if p.get("type") in ("doc", "wiki", "link")]),
    )
    for title, entries in sections:
        if not entries:
            continue
        lines.append(f"## {title}")
        lines.append("")
        lines += [_entry(base_url, page) for page in entries]
        lines.append("")

    dest = os.path.join(os.environ["BUILD_DIR"], "llms.txt")
    with open(dest, "w", encoding="utf-8") as fd:
        fd.write("\n".join(lines).rstrip() + "\n")


if __name__ == "__main__":
    main()
