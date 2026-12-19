# evaluate.py - runs baseline vs proposed on the English set and before/after on the Hindi set
# usage: python evaluate.py            (writes everything into results/)
#        python evaluate.py --lt       (also checks a subset with LanguageTool public API)
import csv, os, sys, json, urllib.request, urllib.parse
import spell
from spell import SpellChecker, BaselineChecker, ML_TOK, apply

OUT = os.path.join(spell.HERE, "results")
os.makedirs(OUT, exist_ok=True)


def load(name):
    with open(os.path.join(spell.DATA, name), encoding="utf-8") as f:
        return list(csv.DictReader(f))


def run(checker, rows, ml=False):
    """token level comparison of system output with gold; returns counts + per sentence rows"""
    c = dict(tp=0, fp=0, fn=0, errors=0, fixed=0, ok_tokens=0, false_corr=0)
    per = []
    for r in rows:
        src = [m for m in ML_TOK.finditer(r["input"])]
        gold = [m.group() for m in ML_TOK.finditer(r["expected"])]
        assert len(src) == len(gold), r["id"]
        toks = {t["start"]: t for t in checker.check(r["input"], ml)}
        for m, g in zip(src, gold):
            t = toks.get(m.start(), {"flag": False, "suggestion": m.group()})
            is_err = m.group().lower() != g.lower()
            out = t["suggestion"]
            if is_err:
                c["errors"] += 1
                c["tp" if t["flag"] else "fn"] += 1
                c["fixed"] += out.lower() == g.lower()
            else:
                c["ok_tokens"] += 1
                c["fp"] += t["flag"]
                c["false_corr"] += out.lower() != m.group().lower()
        output = apply(r["input"], list(toks.values()))
        per.append({**r, "output": output, "exact": output == r["expected"],
                    "flagged": " ".join(t["text"] for t in toks.values() if t["flag"])})
    return c, per


def metrics(c):
    p = c["tp"] / (c["tp"] + c["fp"]) if c["tp"] + c["fp"] else 0
    r = c["tp"] / (c["tp"] + c["fn"]) if c["tp"] + c["fn"] else 0
    f1 = 2 * p * r / (p + r) if p + r else 0
    return {"precision": p, "recall": r, "f1": f1,
            "corr_acc": c["fixed"] / c["errors"] if c["errors"] else 0,
            "false_corr_rate": c["false_corr"] / c["ok_tokens"] if c["ok_tokens"] else 0}


def table(rows, title):
    head = "| System | Precision | Recall | F1 | Correction acc. | False corr. rate | Exact sentences |"
    lines = [f"### {title}", "", head, "|" + "---|" * 7]
    for name, c, per in rows:
        m = metrics(c)
        ex = sum(p["exact"] for p in per)
        lines.append(f"| {name} | {m['precision']:.3f} | {m['recall']:.3f} | {m['f1']:.3f} | {m['corr_acc']:.3f} "
                     f"| {m['false_corr_rate']:.3f} | {ex}/{len(per)} |")
    return "\n".join(lines) + "\n"


def by_category(per_a, per_b, names):
    cats = sorted(set(p["category"] for p in per_a), key=[p["category"] for p in per_a].index)
    lines = ["| Category | " + " | ".join(f"{n} exact" for n in names) + " |", "|---|---|---|"]
    for cat in cats:
        a = [p for p in per_a if p["category"] == cat]
        b = [p for p in per_b if p["category"] == cat]
        lines.append(f"| {cat} | {sum(x['exact'] for x in a)}/{len(a)} | {sum(x['exact'] for x in b)}/{len(b)} |")
    return "\n".join(lines) + "\n"


def save(per, name):
    with open(os.path.join(OUT, name), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["id", "category", "input", "expected", "output", "flagged", "exact"])
        w.writeheader(); w.writerows(per)


def languagetool(rows):
    # quick test of LanguageTool public API on a subset (language auto detected)
    lines = ["| id | input | LanguageTool suggestions |", "|---|---|---|"]
    for r in rows:
        data = urllib.parse.urlencode({"text": r["input"], "language": "auto"}).encode()
        try:
            res = json.load(urllib.request.urlopen("https://api.languagetool.org/v2/check", data, timeout=20))
            lang = res["language"]["detectedLanguage"]["name"]
            sug = "; ".join(f"{r['input'][m['offset']:m['offset'] + m['length']]} -> "
                            f"{'/'.join(x['value'] for x in m['replacements'][:3]) or '?'}" for m in res["matches"]) or "no change"
            lines.append(f"| {r['id']} | {r['input']} | [{lang}] {sug} |")
        except Exception as e:
            lines.append(f"| {r['id']} | {r['input']} | error: {e} |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    sc = SpellChecker()
    base = BaselineChecker(sc)
    en, hi = load("english_test.csv"), load("hindi_test.csv")
    report = ["# Evaluation results\n"]

    # Task A: baseline vs proposed
    cb, pb = run(base, en)
    cp, pp = run(sc, en)
    save(pb, "english_baseline.csv"); save(pp, "english_proposed.csv")
    report.append(table([("Baseline (dict + edit distance)", cb, pb), ("Proposed (context aware)", cp, pp)],
                        f"Task A - English test set ({len(en)} sentences)"))
    report.append(by_category(pb, pp, ["Baseline", "Proposed"]))
    report.append("Raw counts: baseline " + str(cb) + "\n\nproposed " + str(cp) + "\n")

    # parameter sensitivity, one parameter changed at a time
    report.append("### Parameter sensitivity (proposed, English set)\n\n| Setting | Precision | Recall | F1 | Corr. acc. | False corr. |\n|---|---|---|---|---|---|")
    for name, vals in [("LAMBDA", [0, 1, 2.5, 4, 6]), ("TAU", [0, 0.3, 0.55, 0.8]), ("DELTA", [0, 1, 2, 4]), ("ALPHA", [0.8, 0.95, 0.99])]:
        old = getattr(spell, name)
        for v in vals:
            setattr(spell, name, v)
            m = metrics(run(sc, en)[0])
            report.append(f"| {name}={v}{' (chosen)' if v == old else ''} | {m['precision']:.3f} | {m['recall']:.3f} | {m['f1']:.3f} | {m['corr_acc']:.3f} | {m['false_corr_rate']:.3f} |")
        setattr(spell, name, old)
    report.append("")

    # Task B: Hindi / Hinglish before vs after enhancement
    hb, phb = run(base, hi, ml=True)
    h0, ph0 = run(sc, hi, ml=False)
    h1, ph1 = run(sc, hi, ml=True)
    save(ph0, "hindi_before.csv"); save(ph1, "hindi_after.csv")
    report.append(table([("Baseline", hb, phb), ("Task A checker (before)", h0, ph0), ("With Hindi enhancement (after)", h1, ph1)],
                        f"Task B - Hindi/Hinglish set ({len(hi)} sentences)"))
    report.append(by_category(ph0, ph1, ["Before", "After"]))
    # regression check: English set with the multilingual mode switched on
    e1, pe1 = run(sc, en, ml=True)
    report.append(table([("Proposed, multilingual off", cp, pp), ("Proposed, multilingual on", e1, pe1)], "Regression check on English set"))

    # list of failures for the report
    report.append("### Sentences not fully correct\n")
    for tag, per in [("EN proposed", pp), ("HI before", ph0), ("HI after", ph1)]:
        for p in per:
            if not p["exact"]:
                report.append(f"- [{tag}] #{p['id']} ({p['category']}): `{p['input']}` -> `{p['output']}` (expected `{p['expected']}`)")
    report.append("")

    if "--lt" in sys.argv:
        subset = [r for r in hi if r["id"] in {"4", "5", "9", "10", "12", "17", "19", "20"}]
        report.append("### LanguageTool (public API) on common subset\n")
        report.append(languagetool(subset))

    text = "\n".join(report)
    with open(os.path.join(OUT, "summary.md"), "w", encoding="utf-8") as f:
        f.write(text)
    print(text)
