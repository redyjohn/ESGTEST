# -*- coding: utf-8 -*-
"""Pull verified 必背 questions as full alldata originals into the review site."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ALLDATA = ROOT / "alldata"
OUT_JSON = ROOT / "js" / "must_questions.json"
DATA_JS = ROOT / "js" / "data.js"

# (chapter, number, times) — verified against 必背題庫 + alldata originals
MUST_IDS = [
    # Chapter 1
    (1, 138, 3),
    (1, 94, 2),
    (1, 57, 2),
    (1, 163, 2),
    (1, 171, 2),
    (1, 170, 2),
    (4, 279, 3),  # 防漂綠簡單易懂（題庫在第四章）
    (1, 320, 2),
    (1, 327, 2),
    (1, 332, 2),
    (1, 326, 2),
    (1, 350, 2),
    (1, 216, 2),
    (1, 288, 2),
    (1, 287, 2),
    (1, 182, 2),
    (1, 355, 2),
    (1, 362, 2),
    (1, 258, 2),
    (1, 304, 2),
    (1, 372, 2),
    (1, 359, 2),
    (1, 286, 2),
    (1, 130, 2),
    (1, 209, 2),
    (1, 69, 2),
    (1, 68, 2),
    # Chapter 2
    (2, 126, 2),
    (2, 137, 2),
    (2, 73, 2),
    (2, 51, 2),
    (2, 308, 2),
    (2, 154, 2),
    (2, 186, 2),
    (2, 326, 2),
    (2, 306, 2),
    (2, 170, 2),
    (2, 169, 2),
    (2, 330, 2),
    (2, 165, 1),
    (2, 25, 2),
    (2, 26, 2),
    (2, 11, 2),
    (2, 12, 2),
    (2, 19, 2),
    (2, 20, 2),
    (2, 238, 2),
    (2, 163, 2),
    # Chapter 3
    (3, 63, 2),
    (3, 62, 2),
    (3, 74, 2),
    (3, 73, 2),
    (3, 150, 2),
    (3, 9, 2),
    (3, 23, 2),
    (3, 86, 2),
    (3, 12, 2),
    (3, 156, 2),
    (3, 131, 2),
    # Chapter 4
    (4, 139, 2),
    (4, 296, 2),
    (4, 315, 2),
    (4, 323, 2),
    (4, 87, 2),
    (4, 90, 2),
    (4, 59, 2),
    (4, 7, 2),
    (4, 116, 2),
    (4, 40, 2),
    (4, 77, 2),
    (4, 248, 2),
    (4, 153, 2),
]


def parse_chapter(path: Path, chapter: int) -> dict[int, dict]:
    text = path.read_text(encoding="utf-8")
    pattern = re.compile(
        r"\(([1-4])\)\s*(\d+)\.\s*(.*?)(?=\n\([1-4]\)\s*\d+\.|\Z)",
        re.S,
    )
    items: dict[int, dict] = {}
    for m in pattern.finditer(text):
        ans, num, body = m.group(1), int(m.group(2)), m.group(3).strip()
        if "【解析】" in body:
            qpart, explanation = body.split("【解析】", 1)
            explanation = re.sub(r"\s+", " ", explanation).strip()
        else:
            qpart, explanation = body, ""
        qpart = re.sub(r"\s+", " ", qpart).strip()

        opt_match = list(re.finditer(r"\(([1-4])\)", qpart))
        options: dict[str, str] = {}
        stem = qpart
        if len(opt_match) >= 4:
            seq = None
            for i in range(len(opt_match) - 3):
                nums = [opt_match[i + j].group(1) for j in range(4)]
                if nums == ["1", "2", "3", "4"]:
                    seq = opt_match[i : i + 4]
            if seq:
                stem = qpart[: seq[0].start()].strip()
                for j in range(4):
                    start = seq[j].end()
                    end = seq[j + 1].start() if j < 3 else len(qpart)
                    options[str(j + 1)] = qpart[start:end].strip(" ：:、．. ")

        items[num] = {
            "id": f"c{chapter}-{num:03d}",
            "chapter": chapter,
            "number": num,
            "answer": ans,
            "stem": stem,
            "options": options,
            "explanation": explanation,
        }
    return items


def main() -> None:
    files = {
        1: "第一章題目.txt",
        2: "第二章題目.txt",
        3: "第三章題目.txt",
        4: "第四章題目.txt",
    }
    banks = {ch: parse_chapter(ALLDATA / name, ch) for ch, name in files.items()}
    for ch, bank in banks.items():
        print(f"ch{ch}: {len(bank)} questions")

    out = []
    missing = []
    for chapter, number, times in MUST_IDS:
        q = banks[chapter].get(number)
        if not q or len(q["options"]) != 4:
            missing.append((chapter, number))
            continue
        opts = q["options"]
        out.append(
            {
                "id": q["id"],
                "chapter": chapter,
                "number": number,
                "times": times,
                "stem": q["stem"],
                "options": [opts["1"], opts["2"], opts["3"], opts["4"]],
                "answerIndex": int(q["answer"]) - 1,
                "answer": opts[q["answer"]],
                "explanation": q["explanation"],
                "source": f"alldata 第{chapter}章 第{number}題",
            }
        )

    if missing:
        raise SystemExit(f"missing questions: {missing}")

    OUT_JSON.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"wrote {OUT_JSON} ({len(out)} questions)")

    data_js = DATA_JS.read_text(encoding="utf-8")
    start = data_js.index("  questions:")
    prefix = data_js[:start]
    new = prefix + "  questions: " + json.dumps(out, ensure_ascii=False, indent=2) + ",\n};\n"
    DATA_JS.write_text(new, encoding="utf-8")
    print(f"patched {DATA_JS}")


if __name__ == "__main__":
    main()
