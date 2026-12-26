#!/usr/bin/env python3
"""Sinh website từ noidung/.  Chạy: python tools/build.py
Cần: pip install pypinyin rjieba ; dữ liệu nét chữ: gói npm hanzi-writer-data (biến HANZI_DATA)."""
import html, json, os, random, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import parse as P

ROOT = P.ROOT
STROKES = Path(os.environ.get("HANZI_DATA", "/tmp/npm/x-hanzi-writer-data-2.0.1.tgz/package"))
e = lambda s: html.escape(str(s), quote=True)

VOLS = {
    1: ("Quyển 1", "Tập 1 – Quyển thượng", "第一册 上", "Phát âm và câu cơ bản: chào hỏi, ăn uống, mua bán, địa chỉ, gia đình."),
    2: ("Quyển 2", "Tập 1 – Quyển hạ", "第一册 下", "Sinh hoạt hằng ngày: thói quen, hẹn giờ, phương hướng, 了, bổ ngữ trạng thái và kết quả."),
    3: ("Quyển 3", "Tập 2 – Quyển thượng", "第二册 上", "So sánh, 过, 是…的, bổ ngữ xu hướng và kết quả, 着."),
    4: ("Quyển 4", "Tập 2 – Quyển hạ", "第二册 下", "Câu 把, câu 被, bổ ngữ khả năng, câu phức, phản vấn."),
    5: ("Quyển 5", "Tập 3 – Quyển thượng", "第三册 上", "Bài đọc dài: xa nhà, lý tưởng, thành ngữ, hạnh phúc; từ nối và phó từ."),
    6: ("Quyển 6", "Tập 3 – Quyển hạ", "第三册 下", "Bài đọc nâng cao: gia đình, nghị lực, tình mẹ, trí tuệ cảm xúc; phân biệt từ gần nghĩa."),
}
SITE = "Giáo trình Hán Ngữ"


def say(t, slow=False):
    r = ' data-rate="0.55"' if slow else ""
    return f'<button class="say{" slow" if slow else ""}" data-say="{e(t)}"{r} title="{"Nghe chậm" if slow else "Nghe"}">{"🐢" if slow else "🔊"}</button>'


def both(t):
    return say(t) + " " + say(t, True)


ZH_INLINE = re.compile(r"[\u4e00-\u9fff][\u4e00-\u9fff，、…]*")


def macro(h):
    return re.sub(r"\[\[([\u4e00-\u9fff]+) ([^\]]+)\]\]", lambda m: f'<span class="syl" data-say="{m[1]}"><span class="zh">{m[1]}</span> <span style="color:#8e24aa">{m[2]}</span></span>', h)


# ---------------------------------------------------------------- chuẩn bị dữ liệu

def prep(L):
    L["id"] = f"q{L['q']}-{L['n']:02d}"
    L["href"] = f"quyen{L['q']}/bai{L['n']:02d}.html"
    for v in L["vocab"]:
        v["py"] = P.vocab_py(v["w"].replace("…", ""), v["py"])
        if v["pos"] == "r":
            v["py"] = v["py"][0].upper() + v["py"][1:]
        v["pos"] = P.POS[v["pos"]]
    S = []
    def conv(zh, vi, kind):
        c, py, tk = P.sentence(zh)
        s = {"zh": c, "py": py, "vi": vi, "tk": tk, "k": kind}
        S.append(s)
        return s
    for g in L["grammar"]:
        g["ex"] = [conv(a, b, "g") for a, b in g["ex"]]
    for d in L["dialogues"]:
        d["lines"] = [(w, conv(a, b, "d")) for w, a, b in d["lines"]]
    for r in L.get("readings", []):
        r["sents"] = [conv(a, b, "r") for a, b in r["sents"]]
    if "essay" in L:
        c, py, _ = P.sentence(L["essay"][1])
        L["essay"] = (L["essay"][0], c, py, L["essay"][2])
    L["S"] = S
    L["zh"] = L["zh"]
    L["zhpy"] = P.sentence(L["zh"])[1]


def extra_examples():
    """noidung/vi-du.txt: từ|câu|dịch, dùng khi không câu nào trong bài chứa từ đó."""
    out, f = {}, ROOT / "noidung" / "vi-du.txt"
    for ln in f.read_text(encoding="utf-8").splitlines() if f.exists() else []:
        if ln.strip() and not ln.startswith("#"):
            w, zh, vi = ln.split("|")
            if w not in zh:
                P.err(f, f"câu ví dụ không chứa từ {w}")
            out[w] = {"zh": zh, "vi": vi}
    return out


def find_examples(lessons):
    extra = extra_examples()
    allS = [(i, s) for i, L in enumerate(lessons) for s in L["S"]]
    miss = []
    for i, L in enumerate(lessons):
        for v in L["vocab"]:
            w = v["w"].replace("…", "")
            best = None
            for j, s in allS:
                if j < i or j > i + 25:
                    continue
                if w in s["zh"] and (len(w) > 1 or w in s["tk"]) and len(s["zh"]) <= 45:
                    score = (j != i, j - i, s["k"] == "r", abs(len(s["zh"]) - 11))
                    if best is None or score < best[0]:
                        best = (score, s)
                if best and j > i + 1 and best[0][0] is False:
                    break
            v["ex"] = best[1] if best else extra.get(w)
            if not v["ex"]:
                miss.append(L["id"] + w)
    return miss


# ---------------------------------------------------------------- khối trang

def topbar(prefix, a=None, b=None):
    nav = ""
    if a is not None or b is not None:
        for d, lab in ((a, "← Bài trước"), (b, "Bài sau →")):
            nav += f'<a class="navbtn" href="{prefix}{d["href"]}">{lab}</a>' if d else f'<a class="navbtn disabled">{lab}</a>'
    return f'''<header class="topbar"><div class="in">
<a class="brand" href="{prefix}index.html"><span>汉语教程</span>Tự học Hán Ngữ</a>
<a class="navbtn" href="{prefix}lo-trinh.html">Lộ trình</a><a class="navbtn" href="{prefix}tu-vung.html">Từ vựng</a>
<span class="spacer"></span>{nav}
<span class="voice-ctl">🔊 <select id="voiceSel" title="Giọng đọc" aria-label="Giọng đọc"></select>
<select id="rateSel" title="Tốc độ" aria-label="Tốc độ đọc"><option value="0.6">Chậm</option><option value="0.85">Vừa</option><option value="1">Nhanh</option></select></span>
</div></header>'''


WARN = ('<div class="warn-voice" id="warnVoice">Không tìm thấy giọng đọc tiếng Trung trên máy này nên chưa nghe được. Hãy mở trang bằng <b>Microsoft Edge</b> '
        'hoặc <b>Google Chrome</b>, hoặc cài thêm giọng tiếng Trung trong Windows: Settings → Time &amp; Language → Speech → Add voices → Chinese (Simplified).</div>')


def page(title, body, prefix="", did="", scripts=""):
    return f'''<!DOCTYPE html>
<html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title><link rel="stylesheet" href="{prefix}assets/style.css"></head>
<body data-day="{e(did)}">
{body}
{scripts}<script src="{prefix}assets/app.js"></script>
</body></html>
'''


def block(i, h, inner):
    return (i, h, f'<section class="block" id="{i}"><h2>{h}</h2>{inner}</section>')


def r_vocab(L):
    rows = ""
    for i, v in enumerate(L["vocab"], 1):
        ex = ""
        if v["ex"]:
            ex = f'<span class="zh">{e(v["ex"]["zh"])}</span> {say(v["ex"]["zh"])}<br><span class="vi">{e(v["ex"]["vi"])}</span>'
        w = v["w"]
        rows += (f'<tr><td>{i}</td><td class="hz">{e(w)}</td><td style="white-space:nowrap">{both(w.replace("…", "，"))}</td><td class="py">{e(v["py"])}</td>'
                 f'<td class="pos">{e(v["pos"])}</td><td class="vi">{e(v["vi"])}</td><td class="ex">{ex}</td></tr>')
    return block("tuvung", f"📖 Từ mới ({len(L['vocab'])} từ)", f'''<div class="vocab-tools">
<button class="btn small" data-toggle-class="hide-py" data-target="#tuvung">Ẩn/hiện pinyin</button>
<button class="btn small" data-toggle-class="hide-vi" data-target="#tuvung">Ẩn/hiện nghĩa</button></div>
<div class="scroll"><table class="vocab"><thead><tr><th>#</th><th>Chữ Hán</th><th>Nghe</th><th>Pinyin</th><th class="pos">Loại</th><th>Nghĩa (âm Hán Việt)</th><th class="ex">Ví dụ</th></tr></thead><tbody>{rows}</tbody></table></div>''')


def r_grammar(L):
    out = ""
    for i, g in enumerate(L["grammar"], 1):
        f = f'<div class="formula">{e(g["formula"])}</div>' if g["formula"] else ""
        ex = "".join(f'<li>{say(s["zh"])}<div><div class="zh">{e(s["zh"])}</div><div class="py">{e(s["py"])}</div><div class="vi">{e(s["vi"])}</div></div></li>' for s in g["ex"])
        note = f'<div class="note">{g["note"]}</div>' if g.get("note") else ""
        out += f'<div class="grammar"><h3>{i}. {g["title"]}</h3>{f}<div>{"<br>".join(g["exp"])}</div><ul class="ex-list">{ex}</ul>{note}</div>'
    return block("nguphap", "🧩 Ngữ pháp", out)


def tools(did):
    return f'''<div class="dialogue-tools"><button class="btn small solid" data-play-dialogue="{did}">▶ Nghe cả bài</button>
<button class="btn small" data-play-dialogue="{did}" data-slow>🐢 Nghe chậm</button>
<button class="btn small" data-toggle-class="hide-py" data-target="#{did}">Ẩn/hiện pinyin</button>
<button class="btn small" data-toggle-class="hide-vi" data-target="#{did}">Ẩn/hiện tiếng Việt</button></div>'''


def r_dialogues(L):
    out = '<div class="tip">Cách luyện: nghe cả bài hai lần không nhìn chữ, nghe chậm và đọc theo từng câu, sau đó ẩn pinyin và tiếng Việt rồi tự đọc lại.</div>'
    for i, d in enumerate(L["dialogues"], 1):
        ls = "".join(f'<div class="line" data-text="{e(s["zh"])}"><span class="who zh">{e(w)}</span>{say(s["zh"])}<div><div class="zh">{e(s["zh"])}</div><div class="py">{e(s["py"])}</div><div class="vi">{e(s["vi"])}</div></div></div>' for w, s in d["lines"])
        sc = f'<div class="scene">{e(d["scene"])}</div>' if d["scene"] else ""
        out += f'<h3>Bài khóa {i}: {e(d["title"])}</h3>{sc}{tools(f"dlg{i}")}<div class="dialogue" id="dlg{i}">{ls}</div>'
    return block("baikhoa", "💬 Bài khóa: hội thoại", out)


def r_readings(L):
    out = '<div class="tip">Đọc thầm một lần và đoán nghĩa, sau đó nghe cả bài và dò theo. Bấm vào từng câu để nghe riêng. Pinyin và bản dịch đang ẩn, bấm nút để mở.</div>'
    for i, r in enumerate(L["readings"], 1):
        ss = "".join(f'<span class="line rs" data-text="{e(s["zh"])}"><span class="zh" data-say="{e(s["zh"])}">{e(s["zh"])}</span><span class="py">{e(s["py"])}</span><span class="vi">{e(s["vi"])}</span></span>' for s in r["sents"])
        out += f'<h3>{e(r["title"])}</h3>{tools(f"doc{i}")}<div class="reading hide-py hide-vi" id="doc{i}">{ss}</div>'
    return block("baidoc", "📖 Bài đọc", out)


# ---------------------------------------------------------------- bài tập

LAB = {"listen": "🎧 Nghe", "read": "📘 Đọc", "write": "✍️ Viết"}


class Ex:
    def __init__(self):
        self.n = 0
        self.g = {"listen": "", "read": "", "write": ""}

    def add(self, skill, title, inner, instr=""):
        self.g[skill] += f'\0{skill}\1{title}\1{instr}\1{inner}\2'

    def html(self):
        out, n = "", 0
        for sk, name in (("listen", "A. Luyện nghe"), ("read", "B. Từ vựng, đọc và ngữ pháp"), ("write", "C. Luyện viết")):
            if not self.g[sk]:
                continue
            out += f"<h3>{name}</h3>"
            for p in self.g[sk].split("\2")[:-1]:
                s, title, instr, inner = p[1:].split("\1")
                n += 1
                ins = f'<div style="color:var(--muted);font-size:.92rem;margin-bottom:4px">{instr}</div>' if instr else ""
                out += (f'<div class="exercise"><div class="ex-head"><span class="ex-num">Bài {n}</span><span class="ex-type {s}">{LAB[s]}</span>'
                        f'<span class="ex-title">{title}</span></div>{ins}{inner}<div class="ex-actions"><button class="btn solid" data-check>Kiểm tra</button>'
                        f'<button class="btn" data-toggle-ans>Xem đáp án</button><button class="btn" data-reset>Làm lại</button><span class="score"></span></div></div>')
        self.n = n
        return out


def mcq(items, L=None, shuffle=True):
    out = ""
    last = None
    for i, it in enumerate(items, 1):
        opts, a = list(it["opts"]), it["a"]
        if shuffle and len(opts) > 2 and not re.match(r"^(\w)?[āáǎàēéěèīíǐìōóǒòūúǔù]", opts[0]):
            rng = random.Random((it["say"] + it["q"] + "".join(opts)))
            o = list(range(len(opts))); rng.shuffle(o)
            opts, a = [opts[k] for k in o], o.index(a)
        s, head = it["say"], ""
        if s.startswith("@"):
            if s != last:
                txt = "　".join(x["zh"] for x in ([y for _, y in L["dialogues"][int(s[2]) - 1]["lines"]] if s[1] == "D" else L["readings"][int(s[2]) - 1]["sents"]))
                nm = ("Bài khóa " if s[1] == "D" else "Bài đọc ") + s[2]
                box = ("dlg" if s[1] == "D" else "doc") + s[2]
                head = f'<div class="playall"><button class="btn small solid" data-play-dialogue="{box}">▶ Nghe {nm}</button> <button class="btn small" data-play-dialogue="{box}" data-slow>🐢 Nghe chậm</button></div>'
            last = s
            snd = ""
        else:
            snd = both(s) if s else ""
        q = f'<span class="qtext zh">{e(it["q"])}</span>' if it["q"] else ""
        os_ = "".join(f'<button class="opt zh" data-i="{k}">{chr(65 + k)}. {e(o)}</button>' for k, o in enumerate(opts))
        exp = f' — {e(it["exp"])}' if it.get("exp") else ""
        out += f'{head}<div class="q" data-kind="mcq" data-answer="{a}"><span class="qn">{i}.</span>{snd}{q}<div class="opts">{os_}</div><div class="answer">Đáp án: <b>{chr(65 + a)}. {e(opts[a])}</b>{exp}</div></div>'
    return out


def text(items):
    out = ""
    for i, it in enumerate(items, 1):
        snd = both(it["say"]) if it.get("say") else ""
        q, acc = it.get("q", ""), it["a"]
        if "___" in q:
            ps = q.split("___")
            body = ""
            for k, p in enumerate(ps):
                body += f'<span class="qtext zh">{e(p)}</span>'
                if k < len(ps) - 1:
                    w = min(320, 60 + 24 * max(len(x) for x in acc[k]))
                    body += f'<input class="ans" aria-label="Đáp án" style="min-width:60px;width:{w}px">'
        else:
            body = (f'<span class="qtext">{e(q)}</span>' if q else "") + f'<input class="ans wide" aria-label="Đáp án" placeholder="{e(it.get("ph", "Nhập đáp án"))}">'
        hint = f'<span class="qtext" style="color:var(--muted);font-size:.95rem">({e(it["hint"])})</span>' if it.get("hint") else ""
        show = it.get("show") or " / ".join(a[0] for a in acc)
        data = acc if len(acc) > 1 else acc[0]
        out += f'<div class="q" data-kind="text" data-answer="{e(json.dumps(data, ensure_ascii=False))}"><span class="qn">{i}.</span>{snd}{body}{hint}<div class="answer">Đáp án: <b class="zh">{e(show)}</b></div></div>'
    return out


TIMEW = {"今天", "明天", "昨天", "下午", "上午", "中午", "晚上", "早上", "现在", "最近", "周末", "明年", "去年", "今年", "以前", "后来"}


def order(items):
    out = ""
    for i, it in enumerate(items, 1):
        ws = it["words"]
        sh = ws[:]
        rng = random.Random("".join(ws))
        for _ in range(20):
            rng.shuffle(sh)
            if sh != ws:
                break
        acc = ["".join(ws)] + it.get("alt", [])
        if len(ws) > 2 and ws[1] in TIMEW:
            acc.append("".join([ws[1], ws[0]] + ws[2:]))
        elif len(ws) > 2 and ws[0] in TIMEW and ws[1] in ("我", "你", "他", "她", "我们", "他们", "你们"):
            acc.append("".join([ws[1], ws[0]] + ws[2:]))
        chips = "".join(f'<button class="chip zh" data-id="{k}">{e(w)}</button>' for k, w in enumerate(sh))
        out += (f'<div class="q" data-kind="order" data-answer="{e(json.dumps(acc, ensure_ascii=False))}"><span class="qn">{i}.</span><span class="qtext" style="color:var(--muted)">{e(it["vi"])}</span>'
                f'<div class="chips">{chips}</div><div class="built"></div><div class="answer">Đáp án: <b class="zh">{e(" / ".join(acc))}</b></div></div>')
    return out


def variants(zh):
    """他/她/它 nghe giống nhau nên chấp nhận cả hai."""
    out = [zh]
    for a, b in (("她", "他"), ("他", "她"), ("它", "他")):
        if a in zh:
            out.append(zh.replace(a, b))
    return out


def clean_tokens(s):
    return [t for t in s["tk"] if P.is_han(t[0])]


def inner_punct(s):
    return re.search(r"[，。？！、：；“”……]", s["zh"].rstrip("。？！"))


def auto(L, ex, rng, big=False):
    V = [v for v in L["vocab"] if "…" not in v["w"]]
    S, seen = [], set()
    for s in L["S"]:
        if s["zh"] not in seen:
            seen.add(s["zh"]); S.append(s)
    k = 2 if big else 1
    def opts4(v, key):
        pool = [x for x in V if x is not v and x[key] != v[key] and x["w"] != v["w"]]
        same = [x for x in pool if x["pos"] == v["pos"]]
        c = []
        for x in rng.sample(same, len(same)) + rng.sample(pool, len(pool)):
            if x[key] not in c:
                c.append(x[key])
            if len(c) == 3:
                break
        o = c + [v[key]]
        rng.shuffle(o)
        return o
    homo = {}
    for v in V:
        homo.setdefault(P_strip(v["py"]), []).append(v)
    its = []
    for v in rng.sample(V, min(6 * k, len(V))):
        o = [x for x in opts4(v, "w") if x == v["w"] or v not in homo[P_strip(v["py"])] or x not in [y["w"] for y in homo[P_strip(v["py"])]]]
        its.append({"say": v["w"], "q": "", "opts": o, "a": o.index(v["w"]), "exp": f'{v["py"]}: {v["vi"]}'})
    ex.add("listen", "Nghe và chọn chữ Hán đúng", mcq(its, shuffle=False), "Bấm 🔊 để nghe, 🐢 để nghe chậm.")
    sl = [s for s in S if 5 <= len(s["zh"]) <= 26]
    if len(sl) >= 4:
        its = []
        for s in rng.sample(sl, min(5 * k, len(sl))):
            o = [x["vi"] for x in rng.sample([x for x in sl if x["vi"] != s["vi"]], 2)] + [s["vi"]]
            if len(set(o)) < 3:
                continue
            rng.shuffle(o)
            its.append({"say": s["zh"], "q": "", "opts": o, "a": o.index(s["vi"]), "exp": s["zh"]})
        ex.add("listen", "Nghe câu và chọn nghĩa đúng", mcq(its, shuffle=False), "Không nhìn bài khóa. Nghe tối đa ba lần.")
    its = [{"say": v["w"], "a": [[v["py"], v["py"].replace("ú", "ù") if v["w"].startswith("不") else v["py"]]], "show": f'{v["py"]} ({v["w"]})', "ph": "Pinyin có dấu, ví dụ nǐ hǎo"} for v in rng.sample(V, min(5 * k, len(V)))]
    ex.add("listen", "Nghe và viết pinyin", text(its), "Gõ pinyin có dấu thanh. Nếu gõ đúng chữ nhưng thiếu dấu thì được nửa điểm.")
    dic = [s for s in S if 3 <= len(P.HAN.findall(s["zh"])) <= 14 and not re.search(r"\d", s["zh"])]
    if dic:
        its = [{"say": s["zh"], "a": [variants(s["zh"])], "show": s["zh"] + "  " + s["py"], "ph": "Viết chữ Hán", "hint": ""} for s in rng.sample(dic, min(4 * k, len(dic)))]
        ex.add("listen", "Chính tả: nghe và viết cả câu bằng chữ Hán", text(its), "Có thể chép ra giấy rồi bấm Xem đáp án để so sánh. Dấu câu không tính.")
    its = []
    for v in rng.sample(V, min(6 * k, len(V))):
        o = opts4(v, "vi")
        its.append({"say": "", "q": v["w"], "opts": o, "a": o.index(v["vi"]), "exp": v["py"]})
    ex.add("read", "Đọc chữ Hán, chọn nghĩa", mcq(its, shuffle=False))
    # điền từ
    its, used = [], set()
    cand = [(s, v) for s in S for v in V if (len(v["w"]) > 1 or v["pos"] not in ("trợ từ",)) and v["w"] in s["tk"] and s["zh"].count(v["w"]) == 1 and len(s["zh"]) <= 32 and s["zh"].rstrip("。？！") != v["w"]]
    rng.shuffle(cand)
    for s, v in cand:
        if s["zh"] in used or v["w"] in used:
            continue
        used |= {s["zh"], v["w"]}
        o = [x for x in opts4(v, "w") if x == v["w"] or x not in s["zh"]]
        if len(o) < 3:
            continue
        its.append({"say": "", "q": s["zh"].replace(v["w"], "____") + f' ({s["vi"]})', "opts": o, "a": o.index(v["w"]), "exp": v["py"] + ": " + v["vi"]})
        if len(its) == 6 * k:
            break
    if len(its) >= 3:
        ex.add("read", "Chọn từ điền vào chỗ trống theo nghĩa tiếng Việt", mcq(its, shuffle=False))
    od = [s for s in S if 4 <= len(clean_tokens(s)) <= 10 and not inner_punct(s) and not re.search(r"\d", s["zh"]) and len(set(clean_tokens(s))) == len(clean_tokens(s))]
    if len(od) >= 2:
        pick = rng.sample(od, min(5 * k, len(od)))
        ex.add("write", "Sắp xếp từ thành câu", order([{"words": clean_tokens(s), "vi": s["vi"]} for s in pick]), "Bấm lần lượt vào các từ. Bấm lại từ ở dòng dưới để bỏ ra.")
        rest = [s for s in S if s not in pick and 4 <= len(s["zh"]) <= 24]
    else:
        rest = [s for s in S if 4 <= len(s["zh"]) <= 24]
    if len(rest) >= 2:
        its = [{"q": s["vi"], "a": [variants(s["zh"])], "show": s["zh"] + "  " + s["py"], "ph": "Viết bằng chữ Hán"} for s in rng.sample(rest, min(4 * k, len(rest)))]
        ex.add("write", "Dịch sang tiếng Trung", text(its), "Máy chỉ chấm đúng khi trùng câu mẫu. Nếu bạn viết cách khác mà đúng nghĩa thì hãy tự đối chiếu với đáp án.")


def P_strip(py):
    return re.sub(r"[ ']", "", py.lower())


def r_exercises(L):
    ex, rng = Ex(), random.Random(L["id"])
    custom = {"listen": [], "read": [], "write": []}
    for x in L["ex"]:
        custom[x["skill"]].append(x)
    auto_ex = Ex()
    auto(L, auto_ex, rng)
    for sk in ("listen", "read", "write"):
        ex.g[sk] += auto_ex.g[sk]
        for x in custom[sk]:
            ks = {i["k"] for i in x["items"]}
            if len(ks) != 1:
                P.err(L["file"], f"bài tập trộn loại: {x['title']}")
            k = ks.pop()
            inner = mcq(x["items"], L) if k == "mcq" else text(x["items"]) if k == "text" else order(x["items"])
            ex.add(sk, x["title"], inner, x["instr"])
    h = ex.html()
    L["nex"] = ex.n
    return block("baitap", "📝 Bài tập và đáp án", '<p>Làm xong bấm <b>Kiểm tra</b> để chấm, <b>Xem đáp án</b> để đối chiếu. Để gõ chữ Hán trên Windows, thêm bàn phím Chinese (Simplified) – Microsoft Pinyin rồi gõ pinyin không dấu.</p>' + h)


def r_essay(L):
    p, zh, py, vi = L["essay"]
    return block("vietdoan", "✍️ Viết đoạn văn", f'''<div class="essay" id="essay-box"><p>{e(p)}</p>
<textarea class="essay-input" rows="5" aria-label="Bài viết" placeholder="Viết bằng chữ Hán ở đây…"></textarea>
<div class="ex-actions"><button class="btn small" data-toggle-class="show-ans" data-target="#essay-box">Xem bài mẫu</button></div>
<div class="answer" style="padding-left:0"><b>Bài mẫu</b> {say(zh)}<br><span class="zh" style="font-size:1.15rem">{e(zh)}</span><br><span style="color:#8e24aa">{e(py)}</span><br><i>{e(vi)}</i></div></div>''')


SEEN = set()


def chars(L):
    if "write" in L:
        cs = L["write"]
    else:
        cs = []
        for v in L["vocab"]:
            for c in v["w"]:
                if P.is_han(c) and c not in cs and c not in SEEN:
                    cs.append(c)
        cs = cs[:14]
        if len(cs) < 6:
            for v in L["vocab"]:
                for c in v["w"]:
                    if P.is_han(c) and c not in cs and len(cs) < 8:
                        cs.append(c)
    SEEN.update(cs)
    return cs


def char_info(L, c):
    for v in L["vocab"]:
        if v["w"] == c:
            return v["py"], v["vi"]
    for v in L["vocab"]:
        if c in v["w"]:
            _, py, _ = P.sentence(v["w"])
            tk = P.OVERRIDE.get(v["w"]) or P.word_py(v["w"])
            han = [x for x in v["w"] if P.is_han(x)]
            i = han.index(c)
            py1 = tk[i] if i < len(tk) and tk[i] != "r" else ""
            if not P.tone_of(py1):      # chữ đọc nhẹ trong từ: ghi thanh gốc
                py1 = {"子": "zǐ", "儿": "ér", "么": "me", "们": "men"}.get(c) or P.tone_syllables(c)[0]
            return py1, f"trong {v['w']}"
    return "", ""


def r_writing(L):
    cs = chars(L)
    L["chars"] = cs
    cards = rows = ""
    for c in cs:
        py, vi = char_info(L, c)
        cards += (f'<div class="wcard" data-char="{c}" data-say="{c}"><div class="wtarget tian"><div class="fallback">{c}</div></div>'
                  f'<div class="meta"><b class="zh" style="font-size:1.3rem">{c}</b> <span class="py">{e(py)}</span><br><small>{e(vi)}</small> <span class="qres" style="color:var(--ok)"></span></div><div class="wbtns"></div></div>')
        rows += '<div class="copy-row">' + f'<div class="cell tian first">{c}</div>' + "".join(f'<div class="cell tian">{c if k < 3 else ""}</div>' for k in range(9)) + "</div>"
    return block("luyenviet", f"🖌️ Tập viết chữ Hán ({len(cs)} chữ)", f'''<p>Bấm <b>▶ Xem nét</b> để xem thứ tự nét, rồi bấm <b>✍ Tự viết</b> và dùng chuột hoặc ngón tay viết từng nét. Viết sai hai lần sẽ có gợi ý. Phần này chạy được khi không có mạng.</p>
<div class="write-grid">{cards}</div><details style="margin-top:14px"><summary style="cursor:pointer;color:var(--accent-dark);font-weight:600">Mở bảng chép chữ để in ra giấy</summary>{rows}</details>''')


def src_note(L):
    if L["q"] == 1:
        return (f'<p class="src"><b>Đối chiếu sách:</b> Quyển 1 (Tập 1, quyển thượng), trang {e(L["pages"])}. Chủ đề, từ mới và ngữ pháp lấy theo file PDF giáo trình bạn gửi; hội thoại, ví dụ và bài tập được soạn mới.</p>')
    return ('<p class="src"><b>Nguồn:</b> tên bài, danh sách từ và điểm ngữ pháp dựa trên tài liệu tra cứu trên mạng về giáo trình (xem <a href="../lo-trinh.html#nguon">Lộ trình</a>), chưa đối chiếu với sách giấy; bài khóa, ví dụ và bài tập được soạn mới.</p>')


def strip(t):
    return re.sub("<.*?>", "", t)


def render(L, a, b):
    vol = VOLS[L["q"]]
    goals = "".join(f"<li>{g}</li>" for g in L["goals"])
    hero = f'''<div class="hero"><span class="badge">{vol[0]} · Bài {L["n"]}</span><h1><span class="zh">{e(L["zh"])}</span> {say(L["zh"])}</h1>
<p class="sub">{e(L["zhpy"])} — <b>{e(L["vi"])}</b><br>{e(L["sub"])}</p>{f'<ul class="goals">{goals}</ul>' if goals else ""}{src_note(L)}</div>'''
    B = [block(f"muc{i}", s["title"], macro(s["html"])) for i, s in enumerate(L["sections"], 1)]
    B.append(r_vocab(L))
    if L["dialogues"]: B.append(r_dialogues(L))
    if L.get("readings"): B.append(r_readings(L))
    B.append(r_grammar(L))
    if L["culture"]: B.append(block("vanhoa", "🏮 Góc văn hóa", L["culture"]))
    B.append(r_writing(L))
    B.append(r_exercises(L))
    if "essay" in L: B.append(r_essay(L))
    return finish(L, B, hero, a, b, f'{vol[0]} Bài {L["n"]}: {L["zh"]}')


def finish(L, B, hero, a, b, title):
    toc = "".join(f'<a href="#{i}">{h}</a>' for i, h, _ in B)
    pager = '<nav class="pager">'
    pager += f'<a class="prev" href="../{a["href"]}"><small>← Bài trước</small>{e(a["zh"])}</a>' if a else "<span></span>"
    pager += f'<a class="next" href="../{b["href"]}"><small>Bài sau →</small>{e(b["zh"])}</a>' if b else "<span></span>"
    body = (topbar("../", a or False, b or False) + "<main>" + WARN + hero + f'<div class="toc">{toc}</div>' + "".join(x[2] for x in B)
            + '<div class="complete-box"><button class="btn" data-mark-done>Đánh dấu đã học xong bài này</button></div>' + pager + "</nav></main>")
    sc = ""
    if L.get("chars"):
        data = {}
        for c in L["chars"]:
            f = STROKES / f"{c}.json"
            if not f.exists():
                P.err(L["id"], f"không có dữ liệu nét chữ {c}")
            data[c] = json.loads(f.read_text(encoding="utf-8"))
        out = ROOT / "assets" / "net" / f"{L['id']}.js"
        out.parent.mkdir(exist_ok=True)
        out.write_text("window.HN_STROKES=" + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";", encoding="utf-8")
        sc = f'<script src="../assets/hanzi-writer.min.js"></script><script src="../assets/net/{L["id"]}.js"></script>'
    return page(title, body, "../", L["id"], sc)


# ---------------------------------------------------------------- kiểm tra cuối quyển

def make_test(q, Ls):
    vol = VOLS[q]
    T = {"q": q, "n": 99, "id": f"q{q}-kt", "href": f"quyen{q}/kiem-tra.html", "zh": f"Kiểm tra {vol[0]}", "vi": "Ôn tập và kiểm tra cuối quyển", "test": True,
         "vocab": [v for L in Ls for v in L["vocab"]], "S": [s for L in Ls for s in L["S"]], "ex": []}
    return T


def render_test(T, Ls, a, b):
    vol = VOLS[T["q"]]
    ex, rng = Ex(), random.Random(T["id"])
    auto(T, ex, rng, big=True)
    for sk, name in (("listen", "Nghe bài khóa và trả lời"), ("read", "Ngữ pháp tổng hợp")):
        its = []
        for L in Ls:
            c = [i for x in L["ex"] if x["skill"] == sk for i in x["items"] if i["k"] == "mcq" and not i["say"].startswith("@") and (i["q"] or i["say"])]
            if sk == "read" and c:
                its += rng.sample(c, min(2, len(c)))
        if sk == "read" and its:
            ex.add(sk, name, mcq(its))
    rows = "".join(f'<tr><td>Bài {L["n"]}</td><td class="zh">{e(L["zh"])}</td><td>{"; ".join(e(strip(g["title"])) for g in L["grammar"])}</td></tr>' for L in Ls)
    B = [block("ontap", "🔁 Ôn nhanh ngữ pháp cả quyển", f'<div class="scroll"><table class="plan"><tr><th>Bài</th><th>Tên bài</th><th>Ngữ pháp</th></tr>{rows}</table></div>'),
         block("baitap", "📝 Đề kiểm tra và đáp án", "<p>Làm liền một mạch khoảng 60 phút, không mở lại bài học. Đúng từ 80% trở lên thì chuyển sang quyển tiếp theo; phần nào dưới 60% hãy ôn lại các bài liên quan.</p>" + ex.html())]
    hero = f'<div class="hero"><span class="badge">{vol[0]} · Kiểm tra</span><h1>Ôn tập và kiểm tra {vol[0]}</h1><p class="sub">{vol[1]}: {len(Ls)} bài, {len(T["vocab"])} từ. Đề gồm nghe, đọc, ngữ pháp và viết, có đáp án.</p></div>'
    return finish(T, B, hero, a, b, f"Kiểm tra {vol[0]}")


# ---------------------------------------------------------------- trang chung

def index(pages, LQ):
    cards = ""
    for q, vol in VOLS.items():
        ps = [p for p in pages if p["q"] == q]
        if not ps:
            continue
        li = ""
        for p in ps:
            if p.get("test"):
                li += f'<li data-day="{p["id"]}"><span class="dnum">Kiểm tra</span><a href="{p["href"]}">Ôn tập và kiểm tra cuối quyển</a><span class="done-mark">✓</span></li>'
            else:
                li += f'<li data-day="{p["id"]}"><span class="dnum">Bài {p["n"]}</span><a href="{p["href"]}"><span class="zh">{e(p["zh"])}</span><br><small style="color:var(--muted)">{e(p["vi"])}</small></a><span class="done-mark">✓</span></li>'
        cards += f'''<div class="level-card" data-level="{q}" id="quyen{q}"><h3>{vol[0]} <span class="zh">{vol[2]}</span></h3><div class="meta">{vol[1]}. {vol[3]}</div>
<div class="progressbar"><div></div></div><div class="ptext" style="font-size:.85rem;color:var(--muted)"></div><ul class="days">{li}</ul></div>'''
    nl = sum(1 for p in pages if not p.get("test"))
    nv = len({v["w"] for p in pages if not p.get("test") for v in p["vocab"]})
    body = topbar("") + f'''<main>{WARN}<div class="hero"><h1>Tự học tiếng Trung theo Giáo trình Hán Ngữ <span class="zh">汉语教程</span></h1>
<p class="sub">Bộ 6 quyển, phiên bản mới (Dương Ký Châu chủ biên, NXB Đại học Quốc gia Hà Nội). Trang này có {nl} bài học, {nv} từ và 6 bài kiểm tra cuối quyển, giải thích bằng tiếng Việt.</p>
<ul class="goals"><li>Mỗi bài gồm từ mới, bài khóa, ngữ pháp, tập viết chữ Hán và bài tập nghe, đọc, viết có đáp án.</li>
<li>Bấm 🔊 để nghe, 🐢 để nghe chậm. Nên dùng Microsoft Edge để có giọng đọc tự nhiên nhất.</li>
<li>Chưa biết học theo nhịp nào thì xem <a href="lo-trinh.html">Lộ trình</a>. Ôn từ bằng thẻ ghi nhớ ở trang <a href="tu-vung.html">Từ vựng</a>.</li></ul></div>
<div class="levels">{cards}</div></main>'''
    return page("Tự học theo Giáo trình Hán Ngữ", body)


def vocab_page(pages):
    js, rows, seen = [], "", set()
    for p in pages:
        if p.get("test"):
            continue
        for v in p["vocab"]:
            if (v["w"], v["py"]) in seen:
                continue
            seen.add((v["w"], v["py"]))
            js.append([v["w"], v["py"], v["vi"], p["q"], p["n"]])
    opts = "".join(f'<option value="{q}">{v[0]}</option>' for q, v in VOLS.items())
    body = topbar("") + f'''<main>{WARN}<div class="hero"><h1>Từ vựng ({len(js)} từ)</h1><p class="sub">Chọn quyển và bài để ôn bằng thẻ ghi nhớ hoặc tra trong bảng.</p>
<p><select id="fq" aria-label="Chọn quyển"><option value="">Tất cả các quyển</option>{opts}</select> <select id="fb" aria-label="Chọn bài"><option value="">Tất cả các bài</option></select>
<input id="fs" class="ans" placeholder="Tìm chữ Hán, pinyin hoặc nghĩa" aria-label="Tìm từ"></p></div>
<section class="block"><h2>🃏 Thẻ ghi nhớ</h2><div class="flash" id="flash"><div class="card"></div><div class="ctl"><button class="btn" data-f="prev">← Trước</button><button class="btn" data-f="say">🔊</button><button class="btn" data-f="shuffle">Xáo trộn</button><button class="btn solid" data-f="next">Tiếp →</button></div></div></section>
<section class="block" id="bang"><h2>📋 Bảng từ</h2><div class="vocab-tools"><button class="btn small" data-toggle-class="hide-py" data-target="#bang">Ẩn/hiện pinyin</button><button class="btn small" data-toggle-class="hide-vi" data-target="#bang">Ẩn/hiện nghĩa</button></div>
<div class="scroll"><table class="vocab"><thead><tr><th>Bài</th><th>Chữ Hán</th><th></th><th>Pinyin</th><th>Nghĩa</th></tr></thead><tbody id="tb"></tbody></table></div></section></main>'''
    return page("Từ vựng Giáo trình Hán Ngữ", body, scripts=f'<script>window.HN_WORDS={json.dumps(js, ensure_ascii=False, separators=(",", ":"))};</script>')


def plan_page(pages):
    f = P.SRC / "lo-trinh.html"
    t = f.read_text(encoding="utf-8")
    tb = ""
    for q, vol in VOLS.items():
        ls = [p for p in pages if p["q"] == q and not p.get("test")]
        if not ls:
            continue
        rows = "".join(f'<tr><td><a href="{L["href"]}">Bài {L["n"]}</a></td><td><span class="zh">{e(L["zh"])}</span><br><small>{e(L["vi"])}</small></td><td>{"; ".join(e(strip(g["title"])) for g in L["grammar"])}</td><td>{len(L["vocab"])}</td></tr>' for L in ls)
        tb += f'<section class="block" id="q{q}"><h2>{vol[0]}: {vol[1]} <span class="zh">{vol[2]}</span></h2><p>{vol[3]}</p><div class="scroll"><table class="plan"><tr><th>Bài</th><th>Tên bài</th><th>Ngữ pháp, trọng điểm</th><th>Số từ</th></tr>{rows}</table></div></section>'
    return page("Lộ trình học Giáo trình Hán Ngữ", topbar("") + "<main>" + t.replace("{{BANG}}", tb) + "</main>")


def main():
    Ls = P.load_all()
    for L in Ls:
        prep(L)
    miss = find_examples(Ls)
    pages = []
    for q in VOLS:
        ql = [L for L in Ls if L["q"] == q]
        if ql:
            pages += ql + [make_test(q, ql)]
    for i, p in enumerate(pages):
        a = pages[i - 1] if i else None
        b = pages[i + 1] if i + 1 < len(pages) else None
        out = ROOT / p["href"]
        out.parent.mkdir(exist_ok=True)
        out.write_text(render_test(p, [L for L in Ls if L["q"] == p["q"]], a, b) if p.get("test") else render(p, a, b), encoding="utf-8")
    (ROOT / "index.html").write_text(index(pages, None), encoding="utf-8")
    (ROOT / "tu-vung.html").write_text(vocab_page(pages), encoding="utf-8")
    (ROOT / "lo-trinh.html").write_text(plan_page(pages), encoding="utf-8")
    print(f"{len(Ls)} bài, {len(pages) - len(Ls)} bài kiểm tra; từ chưa có ví dụ: {len(miss)}")
    if "-v" in sys.argv:
        print(" ".join(miss))
    return Ls


if __name__ == "__main__":
    main()
