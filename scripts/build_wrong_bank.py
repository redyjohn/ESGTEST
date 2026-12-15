# -*- coding: utf-8 -*-
"""Build 錯題再複習 bank from selected oldtest questions + alldata answers/explanations."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "js" / "wrong-data.js"

# 115年第3次考古指定題號
SELECTED = [1, 2, 7, 15, 16, 17, 19, 20, 24, 26, 27, 30, 37, 40, 44, 45, 57, 59, 64, 69, 72, 78]
SOURCE_EXAM = "115年第3次（永續考古題-3）"


def normalize(s: str) -> str:
    s = s.lower()
    s = s.replace(" ", "").replace("　", "").replace("\n", "")
    s = s.replace("／", "/").replace("－", "-")
    s = re.sub(r"[，。、；：:（）()【】\[\]\"'“”？?．.]", "", s)
    return s


def parse_exam3_questions() -> dict[int, dict]:
    text = (ROOT / "oldtest題目.txt").read_text(encoding="utf-8")
    m = re.search(r"【永續考古題-3】(.+?)(?=【永續考古題-4】|\Z)", text, re.S)
    if not m:
        raise SystemExit("exam 3 section not found")
    sec = m.group(1)
    # strip header until Q1
    start = re.search(r"(?m)^1\.", sec)
    if not start:
        raise SystemExit("Q1 not found")
    body = sec[start.start() :]

    parts = re.split(r"(?m)^(\d{1,2})\.", body)
    # parts: [preamble?, num, text, num, text, ...]
    questions = {}
    i = 1
    while i < len(parts):
        num = int(parts[i])
        blob = parts[i + 1].strip()
        # next number starts at next odd index; blob may include trailing whitespace
        # Extract options (1)(2)(3)(4)
        opt_matches = list(re.finditer(r"\(([1-4])\)\s*", blob))
        options = {}
        stem = blob
        seq = None
        for j in range(len(opt_matches) - 3):
            nums = [opt_matches[j + k].group(1) for k in range(4)]
            if nums == ["1", "2", "3", "4"]:
                seq = opt_matches[j : j + 4]
                break
        if seq:
            stem = blob[: seq[0].start()].strip()
            for k in range(4):
                a = seq[k].end()
                b = seq[k + 1].start() if k < 3 else len(blob)
                options[str(k + 1)] = re.sub(r"\s+", " ", blob[a:b]).strip(" ．.")
        else:
            # fallback: lines starting with (n)
            stem_parts = []
            cur = None
            for line in blob.splitlines():
                lm = re.match(r"^\(([1-4])\)\s*(.*)$", line.strip())
                if lm:
                    cur = lm.group(1)
                    options[cur] = lm.group(2).strip()
                elif cur:
                    options[cur] = (options.get(cur, "") + " " + line.strip()).strip()
                else:
                    stem_parts.append(line.strip())
            stem = re.sub(r"\s+", " ", " ".join(stem_parts)).strip()

        stem = re.sub(r"\s+", " ", stem).strip()
        questions[num] = {
            "number": num,
            "stem": stem,
            "options": [options.get("1", ""), options.get("2", ""), options.get("3", ""), options.get("4", "")],
            "norm": normalize(stem),
        }
        i += 2
    return questions


def parse_alldata() -> list[dict]:
    items = []
    files = [
        (1, "第一章題目.txt"),
        (2, "第二章題目.txt"),
        (3, "第三章題目.txt"),
        (4, "第四章題目.txt"),
    ]
    for ch, name in files:
        text = (ROOT / "alldata" / name).read_text(encoding="utf-8")
        pattern = re.compile(
            r"\(([1-4])\)\s*(\d+)\.\s*(.*?)(?=\n\([1-4]\)\s*\d+\.|\Z)",
            re.S,
        )
        for m in pattern.finditer(text):
            ans, num, body = m.group(1), int(m.group(2)), m.group(3).strip()
            if "【解析】" in body:
                qpart, explanation = body.split("【解析】", 1)
                explanation = re.sub(r"\s+", " ", explanation).strip()
            else:
                qpart, explanation = body, ""
            qpart = re.sub(r"\s+", " ", qpart).strip()
            opt_match = list(re.finditer(r"\(([1-4])\)", qpart))
            options = {}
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
            items.append(
                {
                    "chapter": ch,
                    "number": num,
                    "answer": ans,
                    "stem": stem,
                    "options": options,
                    "raw": qpart,
                    "explanation": explanation,
                    "norm": normalize(stem),
                    "norm_raw": normalize(qpart),
                }
            )
    return items


def score(q_norm: str, bank: dict) -> int:
    s = 0
    # overlapping char bigrams-ish: count shared length of longest common substring coarsely
    bn = bank["norm"]
    if not q_norm or not bn:
        return 0
    if q_norm in bn or bn in q_norm:
        return 100 + min(len(q_norm), len(bn))
    # token overlap by chunks of 4+ chars
    chunks = [q_norm[i : i + 6] for i in range(0, max(1, len(q_norm) - 5), 3)]
    for c in chunks:
        if c and c in bn:
            s += 1
    return s


def match_answer(exam_q: dict, bank: list[dict]) -> dict | None:
    ranked = sorted(((score(exam_q["norm"], b), b) for b in bank), key=lambda x: x[0], reverse=True)
    best_score, best = ranked[0]
    if best_score < 3:
        # try matching by option text overlap
        for sc, b in ranked[:20]:
            opts = b.get("options") or {}
            if len(opts) != 4:
                continue
            overlap = 0
            for eo in exam_q["options"]:
                en = normalize(eo)
                for bo in opts.values():
                    bn = normalize(bo)
                    if en and bn and (en in bn or bn in en or en[:10] == bn[:10]):
                        overlap += 1
                        break
            if overlap >= 3:
                return b
        return None
    return best


def main() -> None:
    exam_qs = parse_exam3_questions()
    print(f"parsed exam3: {len(exam_qs)} questions")
    bank = parse_alldata()
    print(f"parsed alldata: {len(bank)}")

    out_questions = []
    misses = []
    for num in SELECTED:
        eq = exam_qs.get(num)
        if not eq or not all(eq["options"]):
            misses.append((num, "parse fail", eq))
            continue
        matched = match_answer(eq, bank)
        if not matched or len(matched.get("options") or {}) != 4:
            # keep exam options, mark unknown answer
            misses.append((num, "no match", eq["stem"][:60]))
            out_questions.append(
                {
                    "id": f"wrong-e3-{num:02d}",
                    "exam": "3",
                    "examLabel": SOURCE_EXAM,
                    "number": num,
                    "stem": eq["stem"],
                    "options": eq["options"],
                    "answerIndex": None,
                    "answer": None,
                    "explanation": "（尚未對上題庫解析，請手動核對）",
                    "source": f"{SOURCE_EXAM} 第{num}題",
                }
            )
            continue

        ans_idx = int(matched["answer"]) - 1
        # Prefer exam original stem/options; map answer by exact option text first.
        exam_answer_index = None
        correct_text = matched["options"][matched["answer"]]
        cn = normalize(correct_text)
        for i, opt in enumerate(eq["options"]):
            if normalize(opt) == cn:
                exam_answer_index = i
                break
        if exam_answer_index is None:
            # looser containment, but prefer longest exam option match
            best = (-1, None)
            for i, opt in enumerate(eq["options"]):
                on = normalize(opt)
                if on and cn and (on in cn or cn in on):
                    best = max(best, (len(on), i))
            exam_answer_index = best[1]
        if exam_answer_index is None:
            # use alldata options instead if mapping failed
            opts = [matched["options"]["1"], matched["options"]["2"], matched["options"]["3"], matched["options"]["4"]]
            stem = matched["stem"]
            exam_answer_index = ans_idx
            answer_text = opts[exam_answer_index]
        else:
            opts = eq["options"]
            stem = eq["stem"]
            answer_text = opts[exam_answer_index]

        out_questions.append(
            {
                "id": f"wrong-e3-{num:02d}",
                "exam": "3",
                "examLabel": SOURCE_EXAM,
                "number": num,
                "stem": stem,
                "options": opts,
                "answerIndex": exam_answer_index,
                "answer": answer_text,
                "explanation": matched["explanation"],
                "source": f"{SOURCE_EXAM} 第{num}題｜對應 alldata 第{matched['chapter']}章 第{matched['number']}題",
                "alldataChapter": matched["chapter"],
                "alldataNumber": matched["number"],
            }
        )
        print(f"Q{num:02d} -> alldata c{matched['chapter']}-{matched['number']} ans={matched['answer']} score_ok")

    for miss in misses:
        print("MISS", miss)

    payload = {
        "title": "錯題再複習",
        "subtitle": "自選錯題練習，含解析",
        "sets": [
            {
                "id": "exam3-selected",
                "title": "第3次考古自選錯題",
                "description": f"來源：{SOURCE_EXAM}。題號：{', '.join(map(str, SELECTED))}",
                "questions": out_questions,
            }
        ],
    }
    OUT.write_text(
        "window.ESG_WRONG = " + json.dumps(payload, ensure_ascii=False, indent=2) + ";\n",
        encoding="utf-8",
    )
    print(f"wrote {OUT} ({len(out_questions)} questions, {OUT.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
