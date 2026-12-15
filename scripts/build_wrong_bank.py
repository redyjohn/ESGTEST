# -*- coding: utf-8 -*-
"""Build 錯題再複習 bank from selected oldtest questions + alldata answers/explanations."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "js" / "wrong-data.js"

EXAM_SETS = [
    {
        "id": "exam3",
        "exam": "3",
        "marker": "【永續考古題-3】",
        "next": "【永續考古題-4】",
        "label": "115年第3次（永續考古題-3）",
        "selected": [1, 2, 7, 15, 16, 17, 19, 20, 24, 26, 27, 30, 37, 40, 44, 45, 57, 59, 64, 69, 72, 78],
    },
    {
        "id": "exam4",
        "exam": "4",
        "marker": "【永續考古題-4】",
        "next": "【永續考古題-5】",
        "label": "115年第4次（永續考古題-4）",
        "selected": [5, 9, 12, 17, 19, 23, 26, 28, 31, 36, 37, 40, 41, 45, 53, 54, 56, 58, 59, 67, 75, 76, 79],
    },
    {
        "id": "exam5",
        "exam": "5",
        "marker": "【永續考古題-5】",
        "next": "【永續考古題-6】",
        "label": "115年第5次（永續考古題-5）",
        "selected": [7, 9, 18, 24, 26, 27, 28, 31, 34, 40, 41, 47, 48, 53, 54, 55, 56, 58, 69, 72, 74, 78, 79, 80],
    },
    {
        "id": "exam6",
        "exam": "6",
        "marker": "【永續考古題-6】",
        "next": "【永續考古題-7】",
        "label": "115年第6次（永續考古題-6）",
        "selected": [7, 14, 22, 27, 28, 29, 31, 32, 33, 35, 36, 37, 38, 47, 48, 50, 52, 54, 57, 58, 62],
    },
]


def normalize(s: str) -> str:
    s = s.lower()
    s = s.replace(" ", "").replace("　", "").replace("\n", "")
    s = s.replace("／", "/").replace("－", "-")
    s = re.sub(r"[，。、；：:（）()【】\[\]\"'“”？?．.]", "", s)
    return s


def parse_exam_questions(marker: str, next_marker: str) -> dict[int, dict]:
    text = (ROOT / "oldtest題目.txt").read_text(encoding="utf-8")
    pattern = re.escape(marker) + r"(.+?)(?=" + re.escape(next_marker) + r"|\Z)"
    m = re.search(pattern, text, re.S)
    if not m:
        raise SystemExit(f"section not found: {marker}")
    sec = m.group(1)
    start = re.search(r"(?m)^1[\.．]\s*", sec)
    if not start:
        raise SystemExit(f"Q1 not found in {marker}")
    body = sec[start.start() :]

    parts = re.split(r"(?m)^(\d{1,2})[\.．]\s*", body)
    questions: dict[int, dict] = {}
    i = 1
    while i < len(parts):
        num = int(parts[i])
        blob = parts[i + 1].strip()

        # Support (1)(2)(3)(4) and (A)(B)(C)(D)
        digit_opts = list(re.finditer(r"\(([1-4])\)\s*", blob))
        letter_opts = list(re.finditer(r"\(([A-D])\)\s*", blob))
        options: dict[str, str] = {}
        stem = blob

        def take_seq(matches: list[re.Match], expected: list[str]) -> list[re.Match] | None:
            for j in range(len(matches) - 3):
                vals = [matches[j + k].group(1) for k in range(4)]
                if vals == expected:
                    return matches[j : j + 4]
            return None

        seq = take_seq(digit_opts, ["1", "2", "3", "4"])
        labels = ["1", "2", "3", "4"]
        if not seq:
            seq = take_seq(letter_opts, ["A", "B", "C", "D"])
            labels = ["A", "B", "C", "D"]

        if seq:
            stem = blob[: seq[0].start()].strip()
            for k in range(4):
                a = seq[k].end()
                b = seq[k + 1].start() if k < 3 else len(blob)
                options[str(k + 1)] = re.sub(r"\s+", " ", blob[a:b]).strip(" ．.")
        else:
            stem_parts = []
            cur = None
            for line in blob.splitlines():
                lm = re.match(r"^\(([1-4A-D])\)\s*(.*)$", line.strip())
                if lm:
                    key = lm.group(1)
                    idx = str("1234ABCD".index(key) % 4 + 1) if key in "1234ABCD" else key
                    if key in "ABCD":
                        idx = str("ABCD".index(key) + 1)
                    cur = idx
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
            "labels": labels,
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
                    "explanation": explanation,
                    "norm": normalize(stem),
                }
            )
    return items


def score(q_norm: str, bank: dict) -> int:
    bn = bank["norm"]
    if not q_norm or not bn:
        return 0
    if q_norm in bn or bn in q_norm:
        return 100 + min(len(q_norm), len(bn))
    chunks = [q_norm[i : i + 6] for i in range(0, max(1, len(q_norm) - 5), 3)]
    return sum(1 for c in chunks if c and c in bn)


def match_answer(exam_q: dict, bank: list[dict]) -> dict | None:
    ranked = sorted(((score(exam_q["norm"], b), b) for b in bank), key=lambda x: x[0], reverse=True)
    best_score, best = ranked[0]
    if best_score < 3:
        for _, b in ranked[:30]:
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


def build_set(cfg: dict, bank: list[dict]) -> tuple[list[dict], list]:
    exam_qs = parse_exam_questions(cfg["marker"], cfg["next"])
    print(f"parsed {cfg['id']}: {len(exam_qs)} questions")
    out = []
    misses = []
    for num in cfg["selected"]:
        eq = exam_qs.get(num)
        if not eq or not all(eq["options"]):
            misses.append((cfg["id"], num, "parse fail"))
            continue
        matched = match_answer(eq, bank)
        if not matched or len(matched.get("options") or {}) != 4:
            misses.append((cfg["id"], num, eq["stem"][:60]))
            out.append(
                {
                    "id": f"wrong-e{cfg['exam']}-{num:02d}",
                    "exam": cfg["exam"],
                    "examLabel": cfg["label"],
                    "number": num,
                    "stem": eq["stem"],
                    "options": eq["options"],
                    "answerIndex": None,
                    "answer": None,
                    "explanation": "（尚未對上題庫解析，請手動核對）",
                    "source": f"{cfg['label']} 第{num}題",
                }
            )
            continue

        ans_idx = int(matched["answer"]) - 1
        exam_answer_index = None
        correct_text = matched["options"][matched["answer"]]
        cn = normalize(correct_text)
        for i, opt in enumerate(eq["options"]):
            if normalize(opt) == cn:
                exam_answer_index = i
                break
        if exam_answer_index is None:
            best = (-1, None)
            for i, opt in enumerate(eq["options"]):
                on = normalize(opt)
                if on and cn and (on in cn or cn in on):
                    best = max(best, (len(on), i))
            exam_answer_index = best[1]
        if exam_answer_index is None:
            opts = [matched["options"]["1"], matched["options"]["2"], matched["options"]["3"], matched["options"]["4"]]
            stem = matched["stem"]
            exam_answer_index = ans_idx
            answer_text = opts[exam_answer_index]
        else:
            opts = eq["options"]
            stem = eq["stem"]
            answer_text = opts[exam_answer_index]

        out.append(
            {
                "id": f"wrong-e{cfg['exam']}-{num:02d}",
                "exam": cfg["exam"],
                "examLabel": cfg["label"],
                "number": num,
                "stem": stem,
                "options": opts,
                "answerIndex": exam_answer_index,
                "answer": answer_text,
                "explanation": matched["explanation"],
                "source": f"{cfg['label']} 第{num}題｜對應 alldata 第{matched['chapter']}章 第{matched['number']}題",
                "alldataChapter": matched["chapter"],
                "alldataNumber": matched["number"],
            }
        )
        print(f"{cfg['id']} Q{num:02d} -> c{matched['chapter']}-{matched['number']} ans={matched['answer']}")
    return out, misses


def main() -> None:
    bank = parse_alldata()
    print(f"parsed alldata: {len(bank)}")

    all_questions = []
    sets = []
    all_misses = []
    for cfg in EXAM_SETS:
        qs, misses = build_set(cfg, bank)
        all_misses.extend(misses)
        all_questions.extend(qs)
        sets.append(
            {
                "id": cfg["id"],
                "title": cfg["label"],
                "description": f"來源：{cfg['label']}。題號：{', '.join(map(str, cfg['selected']))}",
                "exam": cfg["exam"],
                "questions": qs,
            }
        )

    for miss in all_misses:
        print("MISS", miss)

    payload = {
        "title": "錯題再複習",
        "subtitle": "自選錯題練習，含解析",
        "sets": [
            {
                "id": "all",
                "title": "全部錯題",
                "description": f"第3～6次自選錯題，共 {len(all_questions)} 題",
                "exam": "all",
                "questions": all_questions,
            },
            *sets,
        ],
    }
    OUT.write_text(
        "window.ESG_WRONG = " + json.dumps(payload, ensure_ascii=False, indent=2) + ";\n",
        encoding="utf-8",
    )
    print(f"wrote {OUT} total={len(all_questions)} bytes={OUT.stat().st_size}")


if __name__ == "__main__":
    main()
