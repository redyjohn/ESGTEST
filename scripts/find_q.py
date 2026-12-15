# -*- coding: utf-8 -*-
from pathlib import Path
import re
import sys

needle = sys.argv[1]
root = Path("alldata")
for p in sorted(root.glob("*.txt")):
    t = p.read_text(encoding="utf-8")
    if needle not in t:
        continue
    for m in re.finditer(re.escape(needle), t):
        qs = t.rfind("\n(", 0, m.start())
        chunk = re.sub(r"\s+", " ", t[qs + 1 : m.start() + 80])
        print(p.name, ":", chunk[:220])
        print("---")
