# spell.py - context aware spell checker (proposed), baseline checker and Hindi extension
import os, re, math, pickle, unicodedata
from collections import Counter, defaultdict
import nltk

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
CACHE = os.path.join(HERE, "model.pkl")

EN_TOK = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)?")
ML_TOK = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)?|[\u0900-\u0963\u0966-\u097F]+")  # + Devanagari (matras are not \w)
LETTERS = "abcdefghijklmnopqrstuvwxyz"

# ranking parameters (see report section 3.4 for how these were picked)
LAMBDA = 4.0      # weight per edit in channel model
PHON = 1.0        # bonus if soundex code matches
TAU = 0.55        # min posterior to auto-correct a non-word, else keep original
ALPHA = 0.95      # P(word typed = word intended) for real-word errors
DELTA = 2.0       # log margin a real-word candidate must win by to auto-correct

# common confusion sets for real-word errors
CONFUSION = [
    "their there they're", "to too two", "then than", "its it's", "your you're", "affect effect",
    "accept except", "lose loose", "weather whether", "peace piece", "quite quiet", "form from",
    "advice advise", "desert dessert", "principal principle", "brake break", "hear here",
    "know no now", "write right", "sea see", "buy by", "week weak", "wear where were",
    "plane plain", "site sight cite", "whose who's", "passed past", "bear bare", "meat meet",
    "fair fare", "mail male", "piece peace", "cloth clothe", "lead led", "dairy diary",
    "council counsel", "stationary stationery", "complement compliment", "role roll", "steal steel",
    "tail tale", "waist waste", "wait weight", "hole whole", "for four", "one won", "our hour",
    "flour flower", "new knew", "red read", "allowed aloud", "band banned", "board bored",
]


def load_nltk():
    for name in ["brown", "reuters", "words", "names"]:
        try:
            getattr(nltk.corpus, name).words()[:1]
        except LookupError:
            nltk.download(name, quiet=True)
    from nltk.corpus import brown, reuters, words, names
    return brown, reuters, words, names


def soundex(w):
    w = w.lower()
    codes = {c: str(d) for d, grp in enumerate(["aeiouyhw", "bfpv", "cgjkqsxz", "dt", "l", "mn", "r"]) for c in grp}
    out, last = w[0].upper(), codes.get(w[0], "")
    for ch in w[1:]:
        d = codes.get(ch, "")
        if d != "0" and d != last:
            out += d
        if ch not in "hw":
            last = d
    return (out + "000")[:4]


def dist(a, b):
    # Damerau-Levenshtein (optimal string alignment), works for Devanagari too
    d = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in range(len(a) + 1): d[i][0] = i
    for j in range(len(b) + 1): d[0][j] = j
    for i in range(1, len(a) + 1):
        for j in range(1, len(b) + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + cost)
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                d[i][j] = min(d[i][j], d[i - 2][j - 2] + 1)
    return d[-1][-1]


def edit_type(typed, cand):
    if len(typed) > len(cand): return "insertion (extra letter)"
    if len(typed) < len(cand): return "deletion (missing letter)"
    diff = [i for i in range(len(typed)) if typed[i] != cand[i]]
    if len(diff) == 2 and typed[diff[0]] == cand[diff[1]] and typed[diff[1]] == cand[diff[0]]:
        return "transposition (swapped letters)"
    return "substitution (wrong letter)"


def edits1(w, alphabet=LETTERS):
    splits = [(w[:i], w[i:]) for i in range(len(w) + 1)]
    dels = [a + b[1:] for a, b in splits if b]
    trans = [a + b[1] + b[0] + b[2:] for a, b in splits if len(b) > 1]
    subs = [a + c + b[1:] for a, b in splits if b for c in alphabet]
    ins = [a + c + b for a, b in splits for c in alphabet]
    return set(dels + trans + subs + ins)


def sents(corpus):
    # split on . ? ! ourselves, reuters .sents() needs the punkt tokenizer which is not always available
    for fid in corpus.fileids():
        s = []
        for w in corpus.words(fid):
            s.append(w)
            if w in ".?!":
                yield s
                s = []
        if s:
            yield s


def build_model():
    if os.path.exists(CACHE):
        with open(CACHE, "rb") as f:
            return pickle.load(f)
    brown, reuters, words, names = load_nltk()
    uni, bi, tri, cap, low = Counter(), Counter(), Counter(), Counter(), Counter()
    for corpus in (brown, reuters):
        for sent in sents(corpus):
            toks = [t for t in sent if t[0].isalpha()]
            for i, t in enumerate(toks):
                if i > 0 and t[0].isupper(): cap[t.lower()] += 1
                elif t.islower(): low[t] += 1
            s = ["<s>", "<s>"] + [t.lower() for t in toks] + ["</s>"]
            uni.update(s[1:])
            bi.update(zip(s, s[1:]))
            tri.update(zip(s, s[1:], s[2:]))
    m = {"uni": uni, "bi": bi, "tri": tri}
    m["proper"] = {w for w in cap if cap[w] > 2 * low[w]} | {n.lower() for n in names.words()}
    m["wordlist"] = {w.lower() for w in words.words()}
    m["dict"] = m["wordlist"] | {w for w, c in uni.items() if c >= 5 and w.isalpha()}
    with open(CACHE, "wb") as f:
        pickle.dump(m, f)
    return m


def read_list(name):
    path = os.path.join(DATA, name)
    if not os.path.exists(path): return []
    with open(path, encoding="utf-8") as f:
        return [l.strip() for l in f if l.strip() and not l.startswith("#")]


def rom_key(w):
    # normalise romanised Hindi spelling variants: accha/acha/achha, nahin/nahi, bohot/bahut...
    w = w.lower()
    for a, b in [("cch", "ch"), ("chh", "ch"), ("aa", "a"), ("ee", "i"), ("oo", "u"), ("w", "v"), ("z", "j"), ("q", "k"), ("ph", "f")]:
        w = w.replace(a, b)
    w = re.sub(r"(.)\1+", r"\1", w)
    w = re.sub(r"([aeiou])n$", r"\1", w)
    return w[0] + re.sub(r"[aeiou]", "", w[1:]) if len(w) > 3 else w  # consonant skeleton for longer words


def dev_norm(w):
    # nukta and chandrabindu variations treated as same word
    w = unicodedata.normalize("NFD", w).replace("\u093c", "")
    return unicodedata.normalize("NFC", w).replace("\u0901", "\u0902")


class SpellChecker:
    def __init__(self):
        m = build_model()
        self.uni, self.bi, self.tri = m["uni"], m["bi"], m["tri"]
        self.N, self.V = sum(self.uni.values()), len(self.uni)
        self.domain = {w.lower() for w in read_list("domain_terms.txt")}
        for w in self.domain: self.uni[w] = max(self.uni[w], 50)  # pseudo count so domain words are not unlikely in the LM
        self.dict = m["dict"] | self.domain
        self.proper = m["proper"]
        self.conf = defaultdict(set)
        for line in CONFUSION:
            ws = line.split()
            for w in ws: self.conf[w] |= set(ws) - {w}
        # candidate vocabulary = reasonably frequent words + domain terms (avoids obscure word-list entries)
        self.cvocab = {w for w, c in self.uni.items() if w.isalpha() and (c >= 10 or (c >= 2 and w in m["wordlist"]))}
        self.cvocab |= self.domain | set(self.conf)
        self.sdx = defaultdict(set)
        for w in self.cvocab:
            self.sdx[soundex(w)].add(w)
        # Hindi resources (used only when multilingual=True)
        self.hi_dev, self.hi_rom, self.hi_rank = set(), {}, {}
        for i, line in enumerate(read_list("hindi_lexicon.txt")):
            dev, *roms = line.split()
            self.hi_dev.add(dev_norm(dev)); self.hi_rank[dev_norm(dev)] = i
            for r in roms: self.hi_rom[rom_key(r)] = dev

    # ---------- language model (trigram, stupid backoff) ----------
    def p(self, w, u, v):
        if self.tri[(u, v, w)]: return math.log(self.tri[(u, v, w)] / self.bi[(u, v)])
        if self.bi[(v, w)]: return math.log(0.4 * self.bi[(v, w)] / self.uni[v])
        return math.log(0.16 * (self.uni[w] + 1) / (self.N + self.V))

    def ctx(self, c, L, R):
        # log prob of the trigrams that contain c, L = 2 left words, R = 2 right words
        s = L + [c] + R
        return sum(self.p(s[i], s[i - 2], s[i - 1]) for i in range(2, len(s)))

    # ---------- candidate generation ----------
    def candidates(self, w):
        c = {x for x in edits1(w) if x in self.cvocab}
        if len(w) > 3:
            c |= {y for x in edits1(w) for y in edits1(x) if y in self.cvocab}
        c |= {x for x in self.sdx[soundex(w)] if abs(len(x) - len(w)) <= 2 and dist(w, x) <= 3}
        c.discard(w)
        return c

    def rank(self, w, cands, L, R):
        res = []
        for c in cands:
            d = dist(w, c)
            ph = soundex(c) == soundex(w)
            lm = self.ctx(c, L, R)
            res.append({"word": c, "dist": d, "phonetic": ph, "lm": round(lm, 2),
                        "score": lm - LAMBDA * d + (PHON if ph else 0)})
        res.sort(key=lambda r: -r["score"])
        if res:
            mx = res[0]["score"]
            z = sum(math.exp(r["score"] - mx) for r in res)
            for r in res: r["conf"] = round(math.exp(r["score"] - mx) / z, 3)
            for r in res: r["score"] = round(r["score"], 2)
        return res[:6]

    # ---------- helpers ----------
    def tokens(self, text, multilingual):
        tok = ML_TOK if multilingual else EN_TOK
        out = []
        for m in tok.finditer(text):
            before = text[:m.start()].rstrip()
            start = (not before) or before[-1] in ".!?\n"
            near = text[max(0, m.start() - 1):m.start()] + text[m.end():m.end() + 1]
            out.append({"text": m.group(), "start": m.start(), "end": m.end(), "sent_start": start,
                        "code_like": any(ch.isdigit() or ch in "@_/\\#" for ch in near)})
        return out

    def skip_reason(self, t):
        w = t["text"]
        if t["code_like"]: return "part of number/email/code"
        if len(w) > 1 and w.isupper(): return "abbreviation (all caps)"
        if w.lower() in self.domain: return "domain term"
        if w[0].isupper() and not t["sent_start"]: return "proper noun (capitalised mid-sentence)"
        if w[0].isupper() and w.lower() in self.proper and w.lower() not in self.dict: return "known proper noun"
        return None

    def match_case(self, src, c):
        if src.isupper() and len(src) > 1: return c.upper()
        if src[0].isupper(): return c[0].upper() + c[1:]
        return c

    # ---------- main entry ----------
    def check(self, text, multilingual=False):
        toks = self.tokens(text, multilingual)
        words = [t["text"].lower() for t in toks]
        if multilingual: self.tag_language(toks)
        for i, t in enumerate(toks):
            t.update(flag=False, kind=None, suggestion=t["text"], candidates=[], reason="", changed=False)
            L = ["<s>", "<s>"] + words[:i]; L = L[-2:]
            R = (words[i + 1:] + ["</s>"])[:2]
            w = words[i]
            if multilingual and t["lang"] == "hi":
                self.check_hindi(t, toks, i)
                continue
            if t.get("lang") == "dev": continue
            why = self.skip_reason(t)
            if why:
                t["reason"] = "Skipped: " + why
                continue
            if w not in self.dict:
                self.nonword(t, w, L, R)
            elif not (multilingual and t.get("hi_near")):
                self.realword(t, w, L, R)
            if t["changed"]: words[i] = t["suggestion"].lower()  # later words see corrected context
        return toks

    def nonword(self, t, w, L, R):
        t.update(flag=True, kind="non-word")
        cands = self.rank(w, self.candidates(w), L, R)
        t["candidates"] = cands
        if not cands:
            t["reason"] = f"'{t['text']}' is not in the dictionary and no close candidate was found, so it is kept."
            return
        b = cands[0]
        why = f"'{t['text']}' is not in the dictionary. '{b['word']}' is {b['dist']} edit(s) away"
        if b["dist"] == 1: why += f" [{edit_type(w, b['word'])}]"
        if b["phonetic"]: why += ", sounds similar (same Soundex)"
        why += f" and fits the context best (confidence {b['conf']:.2f})."
        if b["conf"] >= TAU:
            t.update(suggestion=self.match_case(t["text"], b["word"]), changed=True, reason=why)
        else:
            t["reason"] = why + f" Confidence below {TAU}, so original is kept - please choose."

    def realword(self, t, w, L, R):
        cs = set(self.conf.get(w, ()))
        ed = set()
        if len(w) >= 3 and self.uni[w] < 2000:
            ed = {c for c in edits1(w) if c in self.cvocab and self.uni[c] >= 300 and len(c) >= 3} - cs
        if not cs and not ed: return
        keep = self.ctx(w, L, R) + math.log(ALPHA)
        best, bs = None, -1e9
        for c in cs | ed:
            prior = (1 - ALPHA) / len(cs | ed) * (1 if c in cs else 0.1)  # known confusion pairs are 10x more likely
            s = self.ctx(c, L, R) + math.log(prior)
            if s > bs: best, bs = c, s
        if bs <= keep: return
        cands = self.rank(w, cs | ed, L, R)
        why = (f"'{t['text']}' is a valid word but '{best}' is much more likely in this context "
               f"(log-prob {bs:.1f} vs {keep:.1f}).")
        t.update(flag=True, kind="real-word", candidates=cands)
        if bs - keep >= DELTA:
            t.update(suggestion=self.match_case(t["text"], best), changed=True, reason=why)
        else:
            t["reason"] = why + " Evidence is weak, so original is kept - please confirm."

    # ---------- Task B: lightweight Hindi / Hinglish extension ----------
    def tag_language(self, toks):
        for t in toks:
            w = t["text"]
            if re.match(r"[\u0900-\u097F]", w): t["lang"] = "hi"
            else:
                en, hi = w.lower() in self.dict, rom_key(w) in self.hi_rom
                t["lang"] = "amb" if en and hi else "hi" if hi else "en"
        # ambiguous words (main, the, to, par...) take the majority language of their neighbours
        for i, t in enumerate(toks):
            if t["lang"] != "amb": continue
            nb = [x["lang"] for x in toks[max(0, i - 3):i] + toks[i + 1:i + 4]]
            t["lang"] = "hi" if nb.count("hi") > nb.count("en") else "en"
            t["amb"] = True
        for i, t in enumerate(toks):
            t["hi_near"] = any(x["lang"] == "hi" for x in toks[max(0, i - 2):i + 3])

    def check_hindi(self, t, toks, i):
        w = t["text"]
        if not re.match(r"[\u0900-\u097F]", w):
            t["reason"] = "Hindi (romanised) word" + (", ambiguous - decided from neighbouring words" if t.get("amb") else "") + ": not corrected."
            return
        n = dev_norm(w)
        if n in self.hi_dev:
            t["reason"] = "Valid Hindi word (lexicon match after nukta/chandrabindu normalisation)."
            return
        cands = sorted((dist(n, h), self.hi_rank[h], h) for h in self.hi_dev if abs(len(h) - len(n)) <= 1)
        cands = [c for c in cands if c[0] <= 1][:5]
        t.update(flag=True, kind="non-word (hi)",
                 candidates=[{"word": h, "dist": d, "phonetic": False, "lm": 0, "score": -d, "conf": 0} for d, _, h in cands])
        if len(cands) == 1 or (len(cands) > 1 and cands[1][1] - cands[0][1] > 50):
            t.update(suggestion=cands[0][2], changed=True,
                     reason=f"'{w}' not in Hindi lexicon; '{cands[0][2]}' is the closest lexicon word (1 edit).")
        else:
            t["reason"] = f"'{w}' not in Hindi lexicon; " + ("several equally close words, so kept - please choose." if cands else "no close word found, kept.")


class BaselineChecker:
    # conventional checker: dictionary lookup + most frequent candidate at smallest edit distance, no context
    def __init__(self, sc):
        self.sc = sc

    def check(self, text, multilingual=False):
        toks = self.sc.tokens(text, multilingual)
        for t in toks:
            w = t["text"].lower()
            t.update(flag=False, kind=None, suggestion=t["text"], candidates=[], reason="", changed=False)
            if not re.match(r"[a-z]", w) or w in self.sc.dict: continue
            t.update(flag=True, kind="non-word")
            e1 = [c for c in edits1(w) if c in self.sc.cvocab]
            e2 = [] if e1 else [y for x in edits1(w) for y in edits1(x) if y in self.sc.cvocab]
            best = sorted(set(e1 or e2), key=lambda c: -self.sc.uni[c])
            t["candidates"] = [{"word": c, "dist": 1 if e1 else 2, "phonetic": False, "lm": 0, "score": self.sc.uni[c], "conf": 0} for c in best[:6]]
            if best:
                t.update(suggestion=self.sc.match_case(t["text"], best[0]), changed=True,
                         reason=f"Not in dictionary; '{best[0]}' is the most frequent word at edit distance {t['candidates'][0]['dist']}.")
        return toks


def apply(text, toks):
    out, last = [], 0
    for t in toks:
        out.append(text[last:t["start"]]); out.append(t["suggestion"]); last = t["end"]
    return "".join(out) + text[last:]


if __name__ == "__main__":
    sc = SpellChecker()
    for s in ["I recieved teh letter from there office yesterday.", "She went to the libary to by a book."]:
        print(s, "->", apply(s, sc.check(s)))
