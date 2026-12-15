# -*- coding: utf-8 -*-
import json
from pathlib import Path

qs = json.loads(Path("js/must_questions.json").read_text(encoding="utf-8"))
for q in qs:
    stem = q["stem"][:56].replace("\n", " ")
    ans = q["answer"][:40].replace("\n", " ")
    print(f"{q['id']} t={q['times']} | {stem} => ({q['answerIndex']+1}) {ans}")
