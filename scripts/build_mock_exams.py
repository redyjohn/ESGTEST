# -*- coding: utf-8 -*-
"""Parse 1216 mock exam markdown files into js/mock-data.js."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "js"

FILES = {
    "A": ROOT / "1216永續發展基礎能力測驗_考古邏輯抽題模擬考卷A.md",
    "B": ROOT / "1216永續發展基礎能力測驗_考古邏輯抽題模擬考卷B.md",
}

LABELS = ["1", "2", "3", "4"]


def squash(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def tidy_block(text: str) -> str:
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.strip().splitlines()]
    out: list[str] = []
    blank = False
    for line in lines:
        if not line:
            if not blank and out:
                out.append("")
            blank = True
            continue
        blank = False
        out.append(line)
    return "\n".join(out).strip()


def split_stem_options(body: str, label: str) -> tuple[str, list[str]]:
    marks = list(re.finditer(r"\(([1-4])\)", body))
    seq = None
    for i in range(len(marks) - 3):
        labels = [marks[i + k].group(1) for k in range(4)]
        if labels == LABELS:
            seq = marks[i : i + 4]
    if seq is None:
        raise ValueError(f"{label}: expected options (1)(2)(3)(4), found {len(marks)} markers")

    stem = squash(body[: seq[0].start()])
    options = []
    for i, mark in enumerate(seq):
        start = mark.end()
        end = seq[i + 1].start() if i < 3 else len(body)
        option = squash(body[start:end])
        if not option:
            raise ValueError(f"{label}: empty option ({i + 1})")
        options.append(option)
    if not stem:
        raise ValueError(f"{label}: empty stem")
    return stem, options


def parse_exam(path: Path, exam_id: str) -> dict:
    text = path.read_text(encoding="utf-8")
    title_m = re.search(r"^#\s+(.+)$", text, re.M)
    title = title_m.group(1).strip() if title_m else f"模擬考卷 {exam_id}"

    note_m = re.search(r"^>\s*(.+)$", text, re.M)
    note = note_m.group(1).strip() if note_m else ""

    if "# 答案與原題解析" not in text:
        raise ValueError(f"{path.name}: missing 答案與原題解析")
    q_part, a_part = text.split("# 答案與原題解析", 1)

    q_blocks = re.split(r"(?m)^###\s+(\d+)\.\s+", q_part)
    questions: dict[int, dict] = {}
    for i in range(1, len(q_blocks), 2):
        num = int(q_blocks[i])
        body = q_blocks[i + 1].split("\n---", 1)[0]
        stem, options = split_stem_options(body, f"{path.name} Q{num}")
        questions[num] = {
            "number": num,
            "stem": stem,
            "options": options,
        }

    answers: dict[int, str] = {}
    explanations: dict[int, str] = {}
    for m in re.finditer(
        r"(?m)^####\s*第(\d+)題｜答案：\(([1-4])\)\s*\n(.*?)(?=^####\s*第\d+題｜|^---|\Z)",
        a_part,
        re.S,
    ):
        num = int(m.group(1))
        ans = m.group(2)
        block = m.group(3)
        src_m = re.search(r"\*\*題庫來源：\*\*\s*(.+)", block)
        exp_m = re.search(r"\*\*原題解析：\*\*\s*(.*)", block, re.S)
        source = src_m.group(1).strip() if src_m else ""
        detail = tidy_block(exp_m.group(1)) if exp_m else ""
        parts = []
        if source:
            parts.append(f"題庫來源：{source}")
        if detail:
            parts.append(detail)
        answers[num] = ans
        explanations[num] = "\n".join(parts)

    if len(questions) != 80:
        raise ValueError(f"{path.name}: expected 80 questions, got {len(questions)}")
    missing_q = [n for n in range(1, 81) if n not in questions]
    if missing_q:
        raise ValueError(f"{path.name}: missing questions {missing_q}")
    missing_a = [n for n in range(1, 81) if n not in answers]
    if missing_a:
        raise ValueError(f"{path.name}: missing answers {missing_a}")

    items = []
    for n in range(1, 81):
        q = questions[n]
        ans = answers[n]
        answer_index = int(ans) - 1
        items.append(
            {
                "id": f"mock-{exam_id}-{n:02d}",
                "number": n,
                "stem": q["stem"],
                "options": q["options"],
                "answerIndex": answer_index,
                "answerLetter": ans,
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

    for exam_id, exam in exams.items():
        path = OUT_DIR / f"mock-exam-{exam_id.lower()}.js"
        path.write_text(
            f"window.ESG_MOCK_{exam_id} = "
            + json.dumps(exam, ensure_ascii=False, indent=2)
            + ";\n",
            encoding="utf-8",
        )
        print(f"wrote {path.name} ({path.stat().st_size} bytes)")

    loader = OUT_DIR / "mock-data.js"
    loader.write_text(
        "window.ESG_MOCK = {\n"
        '  "title": "考古邏輯抽題模擬考",\n'
        '  "exams": {\n'
        "    A: window.ESG_MOCK_A,\n"
        "    B: window.ESG_MOCK_B\n"
        "  }\n"
        "};\n",
        encoding="utf-8",
    )
    print(f"wrote {loader.name} ({loader.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
