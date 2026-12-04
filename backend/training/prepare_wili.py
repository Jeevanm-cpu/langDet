"""Convert WiLI-2018 into backend/datasets/wili_25.csv (columns: Text,Language).
Usage (from backend/):  python training/prepare_wili.py path/to/wili-2018
The folder must contain x_train.txt, y_train.txt, x_test.txt, y_test.txt."""
import re, sys, random
import pandas as pd
from pathlib import Path

CODES = {"eng":"English","kan":"Kannada","hin":"Hindi","tam":"Tamil","tel":"Telugu","mal":"Malayalam",
 "ben":"Bengali","mar":"Marathi","guj":"Gujarati","pan":"Punjabi","urd":"Urdu","san":"Sanskrit",
 "fra":"French","deu":"German","spa":"Spanish","por":"Portuguese","ita":"Italian","nld":"Dutch",
 "rus":"Russian","ara":"Arabic","zho":"Chinese","jpn":"Japanese","kor":"Korean","tur":"Turkish","ind":"Indonesian"}
MAX_PER_LANG = 6000
random.seed(42)

def read(folder, part):
    x = (folder / f"x_{part}.txt").read_text(encoding="utf-8").splitlines()
    y = (folder / f"y_{part}.txt").read_text(encoding="utf-8").splitlines()
    assert len(x) == len(y), f"x_{part}/y_{part} line counts differ"
    return list(zip(x, y))

def main():
    if len(sys.argv) < 2: raise SystemExit(__doc__)
    folder = Path(sys.argv[1]); rows = []
    for part in ("train", "test"):
        for text, code in read(folder, part):
            if code not in CODES: continue
            lang = CODES[code]
            rows.append((text[:300], lang))                                  # paragraph (trimmed)
            for s in re.split(r"(?<=[.!?।。！？])\s*", text):               # sentence-level, helps short text
                if 15 <= len(s) <= 200: rows.append((s.strip(), lang))
    df = pd.DataFrame(rows, columns=["Text", "Language"]).drop_duplicates("Text")
    df = df.sample(frac=1, random_state=42).groupby("Language").head(MAX_PER_LANG)
    out = Path(__file__).resolve().parents[1] / "datasets" / "wili_25.csv"
    out.parent.mkdir(exist_ok=True); df.to_csv(out, index=False)
    print(df.Language.value_counts().to_string()); print("Saved", out)
    missing = set(CODES.values()) - set(df.Language)
    if missing: print("WARNING - no data for:", sorted(missing))

if __name__ == "__main__": main()
