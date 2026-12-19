# app.py - Flask backend, run: python app.py  then open http://localhost:5000
from flask import Flask, request, jsonify, render_template
from spell import SpellChecker, BaselineChecker, apply

app = Flask(__name__)
print("Loading dictionary and n-gram model (first run takes ~30s)...")
sc = SpellChecker()
base = BaselineChecker(sc)
print("Ready.")


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/check", methods=["POST"])
def check():
    d = request.get_json()
    text, mode, ml = d.get("text", ""), d.get("mode", "proposed"), bool(d.get("multilingual"))
    toks = (base if mode == "baseline" else sc).check(text, ml)
    corrected = apply(text, toks)
    print(f"\n===== {mode}{' + hindi' if ml else ''} =====")
    print("ORIGINAL :", text)
    print("CORRECTED:", corrected)
    for t in toks:
        if t["flag"]:
            print(f"  {t['text']} -> {t['suggestion']}  [{t['kind']}] {t['reason']}")
    keep = ["start", "end", "text", "suggestion", "flag", "kind", "changed", "reason", "candidates"]
    return jsonify(corrected=corrected, tokens=[{k: t[k] for k in keep} for t in toks if t["reason"]])


@app.route("/final", methods=["POST"])
def final():
    d = request.get_json()
    print("\n===== after user review =====")
    print("ORIGINAL :", d.get("original"))
    print("FINAL    :", d.get("final"))
    return jsonify(ok=True)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
