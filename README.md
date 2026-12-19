# NLP Applications - Assignment 1: Context Aware Spell Checker

Group:
- KANAKALA VIGHNESH (2025ab05037)
- Karicharla GNV SWAMY Naidu (2025ab05038)
- KAPIL VERMA (2025aa05748)
- KASHIF ZUHAIR (2025aa05699)

## Files
| File | What it does |
|---|---|
| `spell.py` | proposed checker (candidate generation + n-gram context ranking), baseline checker, Hindi extension |
| `app.py` | Flask backend (`/check`, `/final`) |
| `templates/index.html` | frontend (HTML + JS) |
| `evaluate.py` | evaluation of baseline vs proposed, Hindi before/after, parameter sensitivity |
| `data/english_test.csv` | 38 labelled English sentences (6 categories) |
| `data/hindi_test.csv` | 25 Hindi / Hinglish sentences (5 categories) |
| `data/domain_terms.txt` | domain terms that must not be corrected |
| `data/hindi_lexicon.txt` | small Hindi lexicon (Devanagari + romanised spellings) |
| `results/` | output of `evaluate.py` |

## Running in the Virtual Lab (Prayogshala)
```bash
cd code
cd nlp-spellchecker
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -c "import nltk; [nltk.download(c) for c in ['brown','reuters','words','names']]"

python app.py              # open http://localhost:5000 (or the VM's forwarded port)
python evaluate.py         # writes results/summary.md and per sentence csv files
python evaluate.py --lt    # same + LanguageTool API check (needs internet)
```
First start builds the n-gram model from Brown + Reuters (~30 s) and caches it in `model.pkl`.
Delete `model.pkl` if the corpora or `spell.py` model code changes.

If the VM has no internet for `nltk.download`, copy the `nltk_data` folder from another machine
into the home directory (`~/nltk_data`).

