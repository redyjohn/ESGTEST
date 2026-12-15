# -*- coding: utf-8 -*-
"""Parse prediction mock exam markdown files into js/mock-data.js."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "js" / "mock-data.js"

FILES = {
    "A": ROOT / "永續發展基礎能力測驗_預測模擬考卷A.md",
    "B": ROOT / "永續發展基礎能力測驗_預測模擬考卷B.md",
}


def parse_exam(path: Path, exam_id: str) -> dict:
    text = path.read_text(encoding="utf-8")
    title_m = re.search(r"^#\s+(.+)$", text, re.M)
    title = title_m.group(1).strip() if title_m else f"模擬考卷 {exam_id}"

    note_m = re.search(r"^>\s*(.+)$", text, re.M)
    note = note_m.group(1).strip() if note_m else ""

    # Split questions section and answers
    q_part = text
    a_part = ""
    if "# 答案與解析" in text:
        q_part, a_part = text.split("# 答案與解析", 1)

    # Extract questions from ## 試題
    if "## 試題" in q_part:
        q_part = q_part.split("## 試題", 1)[1]

    q_blocks = re.split(r"(?m)^\*\*(\d+)\.\s*(.+?)\*\*\s*$", q_part)
    # q_blocks: [preamble, num, stem, body, num, stem, body, ...]
    questions = {}
    for i in range(1, len(q_blocks), 3):
        num = int(q_blocks[i])
        stem = q_blocks[i + 1].strip()
        body = q_blocks[i + 2]
        opts = {}
        for m in re.finditer(r"^-\s*\(([A-D])\)\s*(.+)$", body, re.M):
            opts[m.group(1)] = m.group(2).strip()
        if len(opts) != 4:
            raise ValueError(f"{path.name} Q{num}: expected 4 options, got {list(opts)}")
        questions[num] = {
            "number": num,
            "stem": stem,
            "options": [opts["A"], opts["B"], opts["C"], opts["D"]],
            "labels": ["A", "B", "C", "D"],
        }

    # Answer key from 答案速查 table
    answers = {}
    for m in re.finditer(r"\|\s*(\d+)\s*\|\s*([A-D])\s*\|", a_part):
        answers[int(m.group(1))] = m.group(2)

    # Detailed explanations
    explanations = {}
    for m in re.finditer(
        r"(?m)^###\s*(\d+)\.\s*答案：([A-D])\s*\n(.*?)(?=^###\s*\d+\.|^---|\Z)",
        a_part,
        re.S,
    ):
        num = int(m.group(1))
        ans = m.group(2)
        block = m.group(3).strip()
        # remove **考點：** line prefix optionally keep explanation text
        block = re.sub(r"^\*\*考點：\*\*.+\n?", "", block).strip()
        explanations[num] = block
        answers[num] = ans  # prefer detailed section if present

    if len(questions) != 80:
        raise ValueError(f"{path.name}: expected 80 questions, got {len(questions)}")
    if len(answers) < 80:
        missing = [n for n in range(1, 81) if n not in answers]
        raise ValueError(f"{path.name}: missing answers {missing[:10]}")

    items = []
    for n in range(1, 81):
        q = questions[n]
        ans_letter = answers[n]
        answer_index = "ABCD".index(ans_letter)
        items.append(
            {
                "id": f"mock-{exam_id}-{n:02d}",
                "number": n,
                "stem": q["stem"],
                "options": q["options"],
                "answerIndex": answer_index,
                "answerLetter": ans_letter,
                "answer": q["options"][answer_index],
                "explanation": explanations.get(n, ""),
            }
        )

    return {
        "id": exam_id,
        "title": title,
        "note": note,
        "questionCount": 80,
        "pointsPerQuestion": 1.25,
        "suggestedMinutes": 60,
        "questions": items,
    }


def main() -> None:
    exams = {}
    for exam_id, path in FILES.items():
        exam = parse_exam(path, exam_id)
        exams[exam_id] = exam
        print(f"exam {exam_id}: {len(exam['questions'])} questions from {path.name}")

    payload = {
        "title": "預測模擬考",
        "exams": exams,
    }
    OUT.write_text(
        "window.ESG_MOCK = " + json.dumps(payload, ensure_ascii=False, indent=2) + ";\n",
        encoding="utf-8",
    )
    print(f"wrote {OUT} ({OUT.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
