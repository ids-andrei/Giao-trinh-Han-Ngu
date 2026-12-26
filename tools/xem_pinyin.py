"""In câu kèm pinyin để rà soát: python tools/xem_pinyin.py q1 [mẫu regex]"""
import sys, re
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import parse as P, build as B
Ls = P.load_all()
for L in Ls:
    B.prep(L)
    if not L["id"].startswith(sys.argv[1]): continue
    pat = re.compile(sys.argv[2]) if len(sys.argv) > 2 else None
    if not pat or sys.argv[2] == ".": print("##", L["id"], L["zhpy"], "|", " ".join(v["w"] + "=" + v["py"] for v in L["vocab"]))
    for s in L["S"]:
        if not pat or pat.search(s["zh"]): print(s["zh"], "|", s["py"])
    if "essay" in L and (not pat or pat.search(L["essay"][1])): print("E", L["essay"][1], "|", L["essay"][2])
