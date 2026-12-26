"""Đọc bài học dạng văn bản trong noidung/ và sinh pinyin cho câu."""
import re, sys
from pathlib import Path
from pypinyin import pinyin, Style, load_phrases_dict
import rjieba

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "noidung"
HAN = re.compile(r"[\u4e00-\u9fff]")
is_han = lambda c: "\u4e00" <= c <= "\u9fff"
VOWEL = "aāáǎàoōóǒòeēéěèiīíǐìuūúǔùüǖǘǚǜ"
POS = {"d": "danh từ", "đ": "động từ", "t": "tính từ", "p": "phó từ", "đt": "đại từ", "s": "số từ", "l": "lượng từ",
       "tr": "trợ từ", "g": "giới từ", "n": "liên từ", "nn": "đt năng nguyện", "th": "thán từ", "c": "cụm từ",
       "r": "tên riêng", "lh": "đt ly hợp", "tn": "thành ngữ", "dđ": "danh/động từ", "td": "tính/danh từ", "tp": "tính từ/phó từ"}

WORDS = {}      # từ -> list pinyin từng chữ
OVERRIDE = {}   # đọc từ noidung/pinyin.txt


def err(where, msg):
    sys.exit(f"LỖI {where}: {msg}")


def split_py(py, n):
    """Tách 'xiànzài' thành n âm tiết; chỉ dùng để gán cho từng chữ."""
    return None


def tone_syllables(text):
    return [x[0] for x in pinyin(text, style=Style.TONE)]


def tone_of(s):
    for c in s:
        for i, g in enumerate(("āēīōūǖ", "áéíóúǘ", "ǎěǐǒǔǚ", "àèìòùǜ"), 1):
            if c in g:
                return i
    return 0


def load_overrides():
    f = SRC / "pinyin.txt"
    for ln in f.read_text(encoding="utf-8").splitlines():
        ln = ln.split("#")[0].strip()
        if ln:
            w, py = ln.split("|")
            OVERRIDE[w] = py.split()
            if len(OVERRIDE[w]) != len(w):
                err("pinyin.txt", ln)


def word_py(w):
    if w in OVERRIDE:
        return OVERRIDE[w][:]
    han = [c for c in w if is_han(c)]
    return tone_syllables("".join(han)) if han else []


FUNC = set("我你您他她它这那哪不很太是有在的了吗呢吧着过就也都还又再没要和跟给把被让比从向对与每各几")
LEAD = set("吃喝买卖去看听说读写学换住坐骑等找问取寄叫姓穿拿想会能真")
NUMS = "零一二三四五六七八九十百千万亿两"
MEAS = set("个件本张把支瓶位辆碗杯块斤家口岁天年次种条只双份遍座层套句页号楼门元毛分月")
SINGLES = set()


def words_in(t):
    return any(t[i:j] in WORDS for i in range(len(t)) for j in range(i + 2, len(t) + 1) if j - i < len(t))


def segment(text):
    """Cắt từ bằng quy hoạch động: ưu tiên từ đã học trong giáo trình, sau đó đến từ của rjieba."""
    out = []
    for run in re.findall(r"[\u4e00-\u9fff]+|[^\u4e00-\u9fff]+", text):
        if not is_han(run[0]):
            out.append(run)
            continue
        jb, p = {}, 0
        for t in rjieba.cut(run, False):
            jb[p] = t
            p += len(t)
        n = len(run)
        best = [(0, None)] + [(1e9, None)] * n
        for i in range(n):
            if best[i][0] >= 1e9:
                continue
            opts = [(1.0 if run[i] in FUNC or run[i] in SINGLES or run[i] in MEAS else 1.4, 1)]
            for k in range(2, 8):
                w = run[i:i + k]
                if len(w) == k and w in WORDS:
                    opts.append((1.0, k))
            m = re.match(f"[{NUMS}]{{2,}}", run[i:])
            if m and not (i and run[i - 1] in NUMS):
                opts.append((0.5, m.end()))
            t = jb.get(i)
            if t and len(t) > 1 and t not in WORDS:
                bad = any(c in FUNC for c in t) or t[0] in LEAD or t[0] in "本支瓶辆" or t[0] in NUMS or (len(t) > 2 and words_in(t))
                opts.append((3.6 if bad else 1.3, len(t)))
            for c, k in opts:
                v = best[i][0] + c
                if v < best[i + k][0] - 1e-9:
                    best[i + k] = (v, i)
        toks, j = [], n
        while j:
            i = best[j][1]
            toks.append(run[i:j])
            j = i
        toks.reverse()
        for t in toks:
            if (t == "们" and out and is_han(out[-1][0])) or (t == "人们" and out and out[-1] in list("客老大亲工病商军")):
                out[-1] += t
            elif t == "问好" and out and out[-1] == "学":
                out[-1:] = ["学问", "好"]
            elif t == "别的" and out and out[-1] == "分":
                out[-1:] = ["分别", "的"]
            elif t == "得到" and out and out[-1] in list("找看听买做办想见遇碰吃拿学"):
                out += ["得", "到"]
            elif len(t) == 3 and (t[1:] in ("得了", "不了") and t not in KEEP_LE or t[1] in "一了" and t[0] == t[2]):
                out += list(t)
            elif len(t) >= 3 and t[0] == "越" and t[2] == "越" and t not in WORDS:
                out += [c for c in (t[0], t[1], t[2], t[3:]) if c]
            elif len(t) > 1 and t[-1] == "了" and t not in KEEP_LE:
                out += [t[:-1], "了"]
            elif t in SPLIT:
                out += SPLIT[t]
            elif t == "个人" and out and out[-1][-1] in NUMS + "这那每几半":
                out += ["个", "人"]
            elif re.fullmatch(f"第[{NUMS}]+.", t) and t[-1] not in NUMS:
                out += [t[:-1], t[-1]]
            else:
                out.append(t)
    return out


KEEP_LE = {"为了", "除了", "罢了", "得了", "不得了", "未了", "大不了", "免不了", "受不了", "少不了", "忘不了"}
SPLIT = {"手摸": ["手", "摸"], "点头": ["点", "头"], "多月": ["多", "月"], "多年": ["多", "年"], "多天": ["多", "天"], "写毛笔字": ["写", "毛笔字"], "差得远": ["差", "得", "远"],
         "多得多": ["多", "得", "多"], "回老家": ["回", "老家"], "流行歌曲": ["流行", "歌曲"], "半个": ["半", "个"], "字贴": ["字", "贴"], "还给": ["还", "给"], "手扶": ["手", "扶"], "多难": ["多", "难"], "难当": ["难", "当"], "血滴": ["血", "滴"], "母子俩": ["母子", "俩"], "另一只": ["另", "一", "只"], "再试一次": ["再", "试", "一", "次"], "编者的话": ["编者", "的", "话"], "怕冷": ["怕", "冷"], "朵花": ["朵", "花"],
         "张贴": ["张", "贴"], "雨淋": ["雨", "淋"], "大雨淋": ["大雨", "淋"]}
INLINE = re.compile(r"(.)\{([^}]+)\}")
PUNC = {"，": ",", "。": ".", "？": "?", "！": "!", "、": ",", "：": ":", "；": ";", "“": " “", "”": "”", "《": " «", "》": "»",
        "……": "…", "—": "–", "（": " (", "）": ")", "…": "…", "·": "·", "‘": "‘", "’": "’"}
NUM = set("〇零一二三四五六七八九十百千万亿")
NAMES = set()


def sentence(zh_raw):
    """trả về (chữ Hán sạch, pinyin, danh sách từ)."""
    forced = {}
    clean = ""
    pos = 0
    zh_raw = zh_raw.replace("〇", "零")
    for m in INLINE.finditer(zh_raw):
        clean += zh_raw[pos:m.start()] + m.group(1)
        forced[len(clean) - 1] = m.group(2)
        pos = m.end()
    clean += zh_raw[pos:]
    toks = segment(clean)
    # pinyin theo ngữ cảnh cho cả câu
    ctx = {}
    for m in re.finditer(r"[\u4e00-\u9fff]+", clean):
        for k, s in enumerate(tone_syllables(m.group())):
            ctx[m.start() + k] = s
    syl, spelled = {}, set()
    p = 0
    for t in toks:
        if is_han(t[0]):
            w = OVERRIDE.get(t)
            for k, c in enumerate(t):
                syl[p + k] = w[k] if w else ctx[p + k]
            if len(t) > 1 and t[-1] == "们":
                syl[p + len(t) - 1] = "men"
                w2 = OVERRIDE.get(t[:-1])
                if w2:
                    for k in range(len(w2)):
                        syl[p + k] = w2[k]
            elif re.fullmatch("[零一二三四五六七八九]{3,}", t):
                for k, c in enumerate(t):
                    syl[p + k] = "yāo" if c == "一" else tone_syllables(c)[0]
                spelled.add(p)
        p += len(t)
    p = 0
    for t in toks:   # mặc định cho chữ đứng một mình
        if len(t) == 1 and t in SINGLE and t not in OVERRIDE:
            syl[p] = SINGLE[t]
            prev, nxt = clean[max(p - 1, 0):p], clean[p + 1:p + 2]
            if t == "只" and not (prev and prev in NUMS + "这那几每半多"):
                syl[p] = "zhǐ"
            elif t == "了" and prev and prev in "得不" and p > 1 and is_han(clean[p - 2]):
                syl[p] = "liǎo"
            elif t == "着" and prev and prev in "不得" and p > 1 and is_han(clean[p - 2]):
                syl[p] = "zháo"
            elif t == "过" and not (prev and is_han(prev)):
                syl[p] = "guò"
            elif t == "还" and nxt == "给" and "把" in re.split("[，。？！；]", clean[:p])[-1]:
                syl[p] = "huán"
            elif t == "种" and nxt and nxt in "着了过在满的上东":
                syl[p] = "zhòng"
            elif t == "觉" and "睡" in re.split("[，。？！；]", clean[:p])[-1]:
                syl[p] = "jiào"
            elif t == "长" and nxt and nxt in "得大高了什":
                syl[p] = "zhǎng"
        p += len(t)
    syl.update(forced)
    # biến điệu 一, 不
    for i, c in enumerate(clean):
        if i in forced or i not in syl:
            continue
        nxt = syl.get(i + 1)
        prv = clean[i - 1] if i else ""
        if c == "不" and nxt and syl[i] in ("bù", "bú"):
            syl[i] = "bú" if tone_of(nxt) == 4 else "bù"
            if prv and i + 1 < len(clean) and prv == clean[i + 1] and clean[i:i + 3] != "不得了":
                syl[i] = "bu"
        elif c == "一" and syl[i] in ("yī", "yí", "yì"):
            nc = clean[i + 1] if i + 1 < len(clean) else ""
            if prv and prv == nc:
                syl[i] = "yi"
            elif prv in NUM or prv in "第期初月" and prv or (nc in NUM and nc not in "百千万亿") or nc in "月号楼日班" or not nxt:
                syl[i] = "yī"
            else:
                t = tone_of(nxt)
                syl[i] = "yí" if t == 4 or (t == 0 and nc in "个") else "yì"
                if prv and OVERRIDE.get(prv + "一"):
                    syl[i] = "yī"
    out, p = "", 0
    cap = True
    for t in toks:
        if is_han(t[0]):
            s = ""
            for k, c in enumerate(t):
                x = syl[p + k]
                if x == "r":          # nhi hoá
                    s += "r"
                    continue
                if s and (p in spelled or (len(t) > 3 and all(z in NUMS for z in t) and (t[k - 1] in "百千万亿零"))):
                    s += " "
                elif s and x[0] in "aāáǎàoōóǒòeēéěè":
                    s += "'"
                s += (" " + x[0].upper() + x[1:]) if k == 1 and t in PEOPLE else x
            if cap or (t in NAMES and not (t == "小雨" and p and clean[p - 1] in "下场阵着是") and not (len(t) == 1 and p and (clean[p - 1] in NUMS + "这那几每半" or clean[p - 1] == t or clean[p + 1:p + 2] == t))):
                s = s[0].upper() + s[1:]
            if s == "r" and out:
                out += "r"
            else:
                out += ("" if not out or out[-1] in " (“«‘" else " ") + s
            cap = False
        else:
            q = t
            for a, b in PUNC.items():
                q = q.replace(a, b)
            if out and re.match(r"[A-Za-z0-9]", q):
                q = " " + q
            out += q
            if re.search(r"[A-Za-z0-9]$", t):
                cap = False
            elif re.search(r"[。？！.?!]|：“", t):
                cap = True
            elif re.search(r"[A-Za-z0-9]", t):
                cap = False
        p += len(t)
    out = re.sub(r"([.,?!:;…”»])(?=[^\s.,?!:;…”»’)])", r"\1 ", out)
    return clean, re.sub(r"\s+", " ", out).strip(), toks


SINGLE = {"还": "hái", "都": "dōu", "得": "de", "地": "de", "着": "zhe", "长": "cháng", "了": "le", "只": "zhī", "种": "zhǒng",
          "觉": "jué", "行": "xíng", "好": "hǎo", "教": "jiāo", "数": "shǔ", "为": "wèi", "空": "kòng", "发": "fā", "当": "dāng",
          "倒": "dào", "背": "bèi", "乐": "lè", "重": "zhòng", "谁": "shéi", "那": "nà", "哪": "nǎ", "过": "guo", "分": "fēn",
          "上": "shàng", "看": "kàn", "便": "biàn", "把": "bǎ", "给": "gěi", "和": "hé", "干": "gàn", "吧": "ba", "呢": "ne", "吗": "ma",
          "差": "chà", "正": "zhèng", "啊": "a", "转": "zhuǎn", "系": "xì", "应": "yīng", "相": "xiāng", "少": "shǎo", "间": "jiān",
          "熟": "shú", "血": "xiě", "切": "qiē", "没": "méi", "假": "jiǎ", "载": "zài", "累": "lèi", "散": "sàn", "尽": "jìn", "待": "dài",
          "结": "jié", "挑": "tiāo", "闷": "mèn", "占": "zhàn", "担": "dān", "扇": "shàn", "钉": "dīng", "中": "zhōng", "角": "jiǎo",
          "个": "ge", "一": "yī", "不": "bù", "的": "de", "藏": "cáng", "弹": "tán", "钻": "zuān", "露": "lù", "圈": "quān", "处": "chù", "兴": "xìng"}


PEOPLE = {"张东", "田芳", "李昌浩", "李明", "林黛", "梁山伯", "祝英台"}   # họ và tên viết rời


def vocab_py(w, given):
    if given:
        return given
    if w == "个":
        return "gè"
    han = "".join(c for c in w if is_han(c))
    if w in OVERRIDE:
        syl = OVERRIDE[w]
    elif len(han) == 1:
        syl = [SINGLE.get(han) or tone_syllables(han)[0]]
    else:
        syl = tone_syllables(han)
    syl = syl[:]
    for i in range(len(syl) - 1):
        if han[i] == "不" and syl[i] == "bù" and tone_of(syl[i + 1]) == 4:
            syl[i] = "bú"
        if han[i] == "一" and syl[i] == "yī" and not (i and han[i - 1] in "第期"):
            syl[i] = "yí" if tone_of(syl[i + 1]) == 4 else "yì"
    s = ""
    for x in syl:
        if x == "r":
            s += "r"
            continue
        if s and x[0] in "aāáǎàoōóǒòeēéěè":
            s += "'"
        s += x
    return s[0].upper() + s[1:] if w in NAMES else s


# ------------------------------------------------------------------ bộ đọc

def parse_file(f, q):
    L = {"q": q, "goals": [], "vocab": [], "grammar": [], "dialogues": [], "sections": [], "ex": [], "culture": "", "file": f,
         "sub": "", "pages": ""}
    cur = None
    for no, ln in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
        ln = ln.rstrip()
        where = f"{f.name}:{no}"
        if not ln:
            continue
        if ln.startswith("# "):
            n, zh, vi = ln[2:].split("|")
            L.update(n=int(n), zh=zh, vi=vi)
        elif ln.startswith("s: "):
            L["sub"] = ln[3:]
        elif ln.startswith("p: "):
            L["pages"] = ln[3:]
        elif ln.startswith("g: "):
            L["goals"].append(ln[3:])
        elif ln.startswith("w: "):
            L["write"] = [c for c in ln[3:] if is_han(c)]
        elif ln == "V":
            cur = "V"
        elif ln.startswith("G "):
            t = ln[2:].split("|")
            cur = {"title": t[0], "formula": t[1] if len(t) > 1 else "", "exp": [], "ex": []}
            L["grammar"].append(cur); mode = "G"
        elif ln.startswith("D "):
            t = ln[2:].split("|")
            cur = {"title": t[0], "scene": t[1] if len(t) > 1 else "", "lines": []}
            L["dialogues"].append(cur); mode = "D"
        elif ln.startswith("R "):
            cur = {"title": ln[2:], "sents": []}
            L.setdefault("readings", []).append(cur); mode = "R"
        elif ln.startswith("S "):
            cur = {"title": ln[2:], "html": ""}
            L["sections"].append(cur); mode = "S"
        elif ln.startswith("C "):
            L["culture"] = ln[2:]; cur = None
        elif ln.startswith("E "):
            t = ln[2:].split("|")
            if len(t) != 3:
                err(where, "E cần đề|bài mẫu|dịch")
            L["essay"] = t; cur = None
        elif ln.startswith("X "):
            t = ln[2:].split("|")
            cur = {"skill": t[0], "title": t[1], "instr": t[2] if len(t) > 2 else "", "items": []}
            L["ex"].append(cur); mode = "X"
        elif cur is None:
            err(where, f"dòng lạ: {ln}")
        elif cur == "V":
            t = ln.split("|")
            if len(t) < 3 or t[1] not in POS:
                err(where, f"từ vựng: {ln}")
            L["vocab"].append({"w": t[0], "pos": t[1], "vi": t[2], "py": t[3] if len(t) > 3 else ""})
        elif mode == "G":
            if ln.startswith(">"):
                cur["exp"].append(ln[1:].strip())
            elif ln.startswith("!"):
                cur["note"] = ln[1:].strip()
            else:
                t = ln.split("|")
                if len(t) != 2: err(where, ln)
                cur["ex"].append(t)
        elif mode == "D":
            t = ln.split("|")
            if len(t) != 3: err(where, ln)
            cur["lines"].append(t)
        elif mode == "R":
            t = ln.split("|")
            if len(t) != 2: err(where, ln)
            cur["sents"].append(t)
        elif mode == "S":
            cur["html"] += ln + "\n"
        elif mode == "X":
            k = ln[0]
            t = ln[1:].split("|")
            if k == "?":        # ?đọc|câu hỏi|*đúng|sai|sai|=giải thích
                exp = t.pop()[1:] if t[-1].startswith("=") else ""
                opts = t[2:]
                right = [i for i, o in enumerate(opts) if o.startswith("*")]
                if len(right) != 1 or len(opts) < 2: err(where, f"trắc nghiệm: {ln}")
                opts = [o.lstrip("*") for o in opts]
                if len(set(opts)) != len(opts): err(where, "trùng phương án")
                cur["items"].append({"k": "mcq", "say": t[0], "q": t[1], "opts": opts, "a": right[0], "exp": exp})
            elif k == "_":      # _câu có ___|đáp án;đáp án 2|gợi ý
                n = t[0].count("___")
                ans = t[1].split(" / ") if n > 1 else [t[1]]
                if n > 1 and len(ans) != n: err(where, "số chỗ trống")
                cur["items"].append({"k": "text", "q": t[0], "a": [a.split(";") for a in ans], "hint": t[2] if len(t) > 2 else ""})
            elif k == "~":      # ~từ/từ/từ|nghĩa|đáp án khác
                cur["items"].append({"k": "order", "words": t[0].split("/"), "vi": t[1], "alt": t[2].split(";") if len(t) > 2 else []})
            else:
                err(where, f"bài tập: {ln}")
    for k in ("n", "zh", "vi"):
        if k not in L: err(f, "thiếu tiêu đề")
    return L


def load_all():
    load_overrides()
    for w in OVERRIDE:
        WORDS[w] = 1
    names = SRC / "ten-rieng.txt"
    for w in names.read_text(encoding="utf-8").split():
        NAMES.add(w); WORDS[w] = 1
    lessons = []
    for q in range(1, 7):
        for f in sorted((SRC / f"q{q}").glob("b*.txt")):
            lessons.append(parse_file(f, q))
    for L in lessons:
        for v in L["vocab"]:
            w = v["w"].replace("…", "")
            if v["pos"] == "r" and w not in OVERRIDE:
                NAMES.add(w)
            if v["py"] and re.fullmatch(r"[\u4e00-\u9fff]+", w) and " " in v["py"]:
                OVERRIDE.setdefault(w, v["py"].lower().split())
                v["py"] = ""
            if len(w) > 1:
                WORDS[w] = 1
            else:
                SINGLES.add(w)
    return lessons
