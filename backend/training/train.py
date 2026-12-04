"""Train + compare Naive Bayes and Linear SVM on char n-grams. Run from backend/: python training/train.py
Reads every CSV in backend/datasets/ (columns: Text,Language). Saves backend/app/model.joblib."""
import glob, json, re, joblib, pandas as pd
from pathlib import Path
from sklearn.calibration import CalibratedClassifierCV
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import accuracy_score, precision_recall_fscore_support
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import make_pipeline
from sklearn.svm import LinearSVC

ROOT = Path(__file__).resolve().parents[1]

def clean(t):  # keep Unicode letters; drop URLs, digits, extra whitespace
    t = re.sub(r"https?://\S+|\d+", " ", str(t))
    return re.sub(r"\s+", " ", t).strip().lower()

def main():
    files = glob.glob(str(ROOT / "datasets" / "*.csv"))
    if not files: raise SystemExit("No CSV files in backend/datasets/ - see README for download steps.")
    df = pd.concat([pd.read_csv(f)[["Text", "Language"]] for f in files]).dropna()
    df["Text"] = df["Text"].map(clean); df = df[df.Text.str.len() > 2].drop_duplicates("Text")
    print(df.Language.value_counts().to_string())
    Xtr, Xte, ytr, yte = train_test_split(df.Text, df.Language, test_size=0.2, stratify=df.Language, random_state=42)
    vec = lambda: TfidfVectorizer(analyzer="char_wb", ngram_range=(1, 3), sublinear_tf=True, max_features=60000)
    models = {"Multinomial Naive Bayes": make_pipeline(vec(), MultinomialNB(alpha=0.05)),
              "Linear SVM (calibrated)": make_pipeline(vec(), CalibratedClassifierCV(LinearSVC(), cv=3))}
    report = {}
    for name, m in models.items():
        m.fit(Xtr, ytr); p = m.predict(Xte)
        pr, rc, f1, _ = precision_recall_fscore_support(yte, p, average="macro", zero_division=0)
        report[name] = dict(accuracy=accuracy_score(yte, p), precision=pr, recall=rc, f1=f1)
        print(name, {k: round(v, 4) for k, v in report[name].items()})
    best = max(report, key=lambda k: report[k]["f1"])
    joblib.dump({"model": models[best], "name": best, "report": report, "languages": sorted(df.Language.unique()),
                 "train_size": len(Xtr), "test_size": len(Xte)}, ROOT / "app" / "model.joblib",compress=3)
    print("Saved best model:", best)

if __name__ == "__main__": main()
