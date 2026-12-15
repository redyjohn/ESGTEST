# -*- coding: utf-8 -*-
import json
from pathlib import Path

t = Path("js/wrong-data.js").read_text(encoding="utf-8")
d = json.loads(t[t.index("{") : t.rindex("}") + 1])
qs = d["sets"][0]["questions"]
for q in qs:
    print(f"Q{q['number']:02d} ({q['answerIndex']+1}) {q['stem'][:50]}")
    print(f"     => {q['answer'][:50]}")
print("total", len(qs))
