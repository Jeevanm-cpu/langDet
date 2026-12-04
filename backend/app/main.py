import re, time, collections
from datetime import datetime
from pathlib import Path
from typing import List, Optional
import joblib
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

MODEL_PATH = Path(__file__).parent / "model.joblib"
BUNDLE = joblib.load(MODEL_PATH) if MODEL_PATH.exists() else None  # loaded once, reused

META = {  # name: (ISO 639-1, native name, script)
 "English":("en","English","Latin"),"Kannada":("kn","ಕನ್ನಡ","Kannada"),"Hindi":("hi","हिन्दी","Devanagari"),
 "Tamil":("ta","தமிழ்","Tamil"),"Telugu":("te","తెలుగు","Telugu"),"Malayalam":("ml","മലയാളം","Malayalam"),
 "Bengali":("bn","বাংলা","Bengali"),"Marathi":("mr","मराठी","Devanagari"),"Gujarati":("gu","ગુજરાતી","Gujarati"),
 "Punjabi":("pa","ਪੰਜਾਬੀ","Gurmukhi"),"Urdu":("ur","اردو","Arabic"),"Sanskrit":("sa","संस्कृतम्","Devanagari"),
 "French":("fr","Français","Latin"),"German":("de","Deutsch","Latin"),"Spanish":("es","Español","Latin"),
 "Portuguese":("pt","Português","Latin"),"Italian":("it","Italiano","Latin"),"Dutch":("nl","Nederlands","Latin"),
 "Russian":("ru","Русский","Cyrillic"),"Arabic":("ar","العربية","Arabic"),"Chinese":("zh","中文","Han"),
 "Japanese":("ja","日本語","Japanese"),"Korean":("ko","한국어","Hangul"),"Turkish":("tr","Türkçe","Latin"),
 "Indonesian":("id","Bahasa Indonesia","Latin"),"Danish":("da","Dansk","Latin"),"Greek":("el","Ελληνικά","Greek"),
 "Swedish":("sv","Svenska","Latin"),"Sweedish":("sv","Svenska","Latin"),
}
SCRIPTS = {"Latin":"A-Za-zÀ-ɏ","Devanagari":"\u0900-\u097F","Bengali":"\u0980-\u09FF","Gurmukhi":"\u0A00-\u0A7F",
 "Gujarati":"\u0A80-\u0AFF","Tamil":"\u0B80-\u0BFF","Telugu":"\u0C00-\u0C7F","Kannada":"\u0C80-\u0CFF",
 "Malayalam":"\u0D00-\u0D7F","Arabic":"\u0600-\u06FF","Cyrillic":"\u0400-\u04FF","Greek":"\u0370-\u03FF",
 "Hangul":"\uAC00-\uD7AF","Japanese":"\u3040-\u30FF","Han":"\u4E00-\u9FFF"}

def script_of(t):
    c = {k: len(re.findall(f"[{v}]", t)) for k, v in SCRIPTS.items()}
    k = max(c, key=c.get); return (k if c[k] else "None"), sum(c.values())

def clean(t): return re.sub(r"\s+", " ", re.sub(r"https?://\S+|\d+", " ", t)).strip().lower()

_cache = {}
def classify(text: str):
    t = text.strip()
    if not t: raise HTTPException(422, "Input is empty.")
    script, letters = script_of(t)
    if letters < 3:
        return dict(status="insufficient", message="Not enough letters to identify a language (numbers, emojis and symbols carry no language signal).", script=script)
    if BUNDLE is None: raise HTTPException(503, "Model not trained yet. Run training/train.py.")
    if t in _cache: return _cache[t]
    m = BUNDLE["model"]; p = m.predict_proba([clean(t)])[0]
    order = p.argsort()[::-1][:3]; cls = [str(c) for c in m.classes_]
    top = [dict(language=cls[i], **dict(zip(("code","native","script"), META.get(cls[i], ("?", cls[i], "?")))), probability=round(float(p[i]), 4)) for i in order]
    best, margin = p[order[0]], p[order[0]] - p[order[1]]
    n_words = len(t.split())
    status, msg = "ok", None
    if best < 0.5 or margin < 0.15 or (n_words < 2 and letters < 6):
        status, msg = "uncertain", "Low confidence: the text is short, ambiguous, or mixes languages. Treat the result as a guess."
    elif script == "Latin" and top[0]["script"] != "Latin" or (script == "Latin" and top[0]["code"] in ("hi","ta","te","kn","ml","bn","mr","gu","pa","ur")):
        status, msg = "uncertain", "Romanized text: several languages share the Latin script, so this result may be unreliable."
    res = dict(status=status, message=msg, script=script, predictions=top)
    if len(_cache) < 2000: _cache[t] = res
    return res

HISTORY: List[dict] = []
TIMES: List[float] = []

class DetectReq(BaseModel):
    text: str = Field(..., max_length=20000)
    mode: str = Field("full", pattern="^(full|segments)$")
class BatchReq(BaseModel):
    texts: List[str] = Field(..., min_length=1, max_length=100)

def run(text, mode="full"):
    t0 = time.perf_counter()
    r = classify(text)
    if mode == "segments":
        segs = [s.strip() for s in re.split(r"(?<=[.!?।])\s+|\n+", text) if s.strip()]
        r["segments"] = [dict(text=s, **{k: v for k, v in classify(s).items() if k in ("status", "predictions")}) for s in segs if script_of(s)[1] >= 3]
    ms = round((time.perf_counter() - t0) * 1000, 2)
    r.update(time_ms=ms, model=BUNDLE["name"] if BUNDLE else None,
             stats=dict(chars=len(text), words=len(text.split()), sentences=len(re.findall(r"[.!?।]+", text)) or 1))
    TIMES.append(ms)
    top = r.get("predictions", [{}])[0]
    HISTORY.append(dict(time=datetime.utcnow().isoformat(timespec="seconds"), preview=text[:80], status=r["status"],
        language=top.get("language") if r["status"] != "insufficient" else None, probability=top.get("probability"), script=r["script"], time_ms=ms))
    return r

app = FastAPI(title="LinguaSense AI")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

@app.post("/api/detect")
async def detect(req: DetectReq): return run(req.text, req.mode)
@app.post("/api/detect/batch")
async def batch(req: BatchReq): return [run(t) if t.strip() else dict(status="insufficient", message="Empty input") for t in req.texts]
@app.get("/api/languages")
async def languages():
    return [dict(language=l, **dict(zip(("code","native","script"), META.get(l, ("?", l, "?"))))) for l in (BUNDLE["languages"] if BUNDLE else [])]
@app.get("/api/statistics")
async def statistics():
    langs = collections.Counter(h["language"] for h in HISTORY if h["language"])
    return dict(total_detections=len(HISTORY), supported_languages=len(BUNDLE["languages"]) if BUNDLE else 0,
        most_detected=langs.most_common(1)[0][0] if langs else None, avg_time_ms=round(sum(TIMES)/len(TIMES), 2) if TIMES else None,
        accuracy=max(v["accuracy"] for v in BUNDLE["report"].values()) if BUNDLE else None,
        by_language=[dict(name=k, value=v) for k, v in langs.items()],
        by_script=[dict(name=k, value=v) for k, v in collections.Counter(h["script"] for h in HISTORY).items()])
@app.get("/api/history")
async def history(limit: int = 50): return HISTORY[-limit:][::-1]
@app.get("/api/model-info")
async def model_info():
    if not BUNDLE: raise HTTPException(503, "Model not trained yet.")
    return dict(selected=BUNDLE["name"], report=BUNDLE["report"], train_size=BUNDLE["train_size"], test_size=BUNDLE["test_size"],
        note="Probabilities are calibrated only for the SVM; Naive Bayes scores are over-confident. Accuracy is on a held-out split of the same dataset and will be lower on real-world text.")
@app.get("/api/health")
async def health(): return dict(status="ok", model_loaded=BUNDLE is not None)
