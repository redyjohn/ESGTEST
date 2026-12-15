# -*- coding: utf-8 -*-
"""Convert 必考知識分類整理.md into js/review-data.js for the review site."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "永續發展基礎能力測驗_必考知識分類整理.md"
OUT = ROOT / "js" / "review-data.js"


def stars_from_title(title: str) -> int:
    if "★★★" in title:
        return 3
    if "★★" in title:
        return 2
    if "★" in title:
        return 1
    return 0


def clean_title(title: str) -> str:
    return re.sub(r"\s*★+\s*", " ", title).strip()


def split_sections(body: str) -> list[dict]:
    parts = re.split(r"(?m)^(## .+)$", body)
    sections = []
    # parts[0] may be intro text under the category heading
    preamble = parts[0].strip()
    if preamble and not re.fullmatch(r"[-—_\s>]*", preamble):
        sections.append(
            {
                "title": "概要",
                "stars": 0,
                "markdown": preamble,
            }
        )
    for i in range(1, len(parts), 2):
        title = parts[i][3:].strip()
        content = parts[i + 1].strip() if i + 1 < len(parts) else ""
        sections.append(
            {
                "title": clean_title(title),
                "stars": stars_from_title(title),
                "markdown": f"## {title}\n\n{content}".strip(),
            }
        )
    return sections


def main() -> None:
    text = SRC.read_text(encoding="utf-8")
    # Drop leading H1 title line content until first major section helper or category
    # Keep "如何使用" as guide, then categories.
    chunks = re.split(r"(?m)^(#[^#].+)$", text)

    guide_md = ""
    categories = []
    appendix = None

    # chunks: [preamble, h1, after_h1, h1, after, ...]
    # First h1 is document title
    i = 1
    while i < len(chunks):
        heading = chunks[i].strip()
        body = chunks[i + 1] if i + 1 < len(chunks) else ""
        i += 2

        if heading.startswith("# 永續發展基礎能力測驗"):
            # next content until next # is intro + 如何使用 under ##
            # Actually after title, body includes ## 如何使用...
            guide_md = body.strip()
            continue

        if heading.startswith("# 附錄"):
            appendix = {
                "id": "appendix",
                "title": clean_title(heading[2:].strip()),
                "short": "附錄",
                "sections": split_sections(body),
            }
            continue

        m = re.match(r"#\s*第([一二三四五六七八九十百零〇兩\d]+)類｜(.+)", heading)
        if m:
            title = heading[2:].strip()
            short_match = re.match(r"(第.+?類)", title)
            short = short_match.group(1) if short_match else title[:4]
            categories.append(
                {
                    "id": len(categories) + 1,
                    "title": clean_title(title),
                    "short": short,
                    "sections": split_sections(body),
                }
            )
            continue

        # other top-level headings
        categories.append(
            {
                "id": len(categories) + 1,
                "title": clean_title(heading[2:].strip()),
                "short": clean_title(heading[2:].strip())[:6],
                "sections": split_sections(body),
            }
        )

    if appendix:
        categories.append(appendix)

    # Extract priority table hint from guide
    data = {
        "title": "必考知識分類整理",
        "subtitle": "考前高優先複習筆記",
        "source": SRC.name,
        "guideMarkdown": guide_md,
        "categories": categories,
    }

    OUT.write_text(
        "window.ESG_REVIEW = "
        + json.dumps(data, ensure_ascii=False, indent=2)
        + ";\n",
        encoding="utf-8",
    )
    print(f"categories={len(categories)}")
    for c in categories:
        print(f"  {c['short']}: {len(c['sections'])} sections")
    print(f"wrote {OUT} ({OUT.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
