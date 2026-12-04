"""Language detection service: text cleaning, script analysis, model inference."""
import re, time, unicodedata
from pathlib import Path
import joblib

ARTIFACT = Path(__file__).resolve().parents[2] / "artifacts" / "model.joblib"

# code -> (name, native name, ISO 639-1, script)   (codes follow WiLI-2018 / ISO 639-3)
LANGS = {
 "eng": ("English", "English", "en", "Latin"), "kan": ("Kannada", "ಕನ್ನಡ", "kn", "Kannada"),
 "hin": ("Hindi", "हिन्दी", "hi", "Devanagari"), "tam": ("Tamil", "தமிழ்", "ta", "Tamil"),
 "tel": ("Telugu", "తెలుగు", "te", "Telugu"), "mal": ("Malayalam", "മലയാളം", "ml", "Malayalam"),
 "ben": ("Bengali", "বাংলা", "bn", "Bengali"), "mar": ("Marathi", "मराठी", "mr", "Devanagari"),
 "guj": ("Gujarati", "ગુજરાતી", "gu", "Gujarati"), "pan": ("Punjabi", "ਪੰਜਾਬੀ", "pa", "Gurmukhi"),
 "urd": ("Urdu", "اردو", "ur", "Arabic"), "san": ("Sanskrit", "संस्कृतम्", "sa", "Devanagari"),
 "fra": ("French", "Français", "fr", "Latin"), "deu": ("German", "Deutsch", "de", "Latin"),
 "spa": ("Spanish", "Español", "es", "Latin"), "por": ("Portuguese", "Português", "pt", "Latin"),
 "ita": ("Italian", "Italiano", "it", "Latin"), "nld": ("Dutch", "Nederlands", "nl", "Latin"),
 "rus": ("Russian", "Русский", "ru", "Cyrillic"), "ara": ("Arabic", "العربية", "ar", "Arabic"),
 "zho": ("Chinese", "中文", "zh", "Han"), "jpn": ("Japanese", "日本語", "ja", "Japanese"),
 "kor": ("Korean", "한국어", "ko", "Hangul"), "tur": ("Turkish", "Türkçe", "tr", "Latin"),
 "ind": ("Indonesian", "Bahasa Indonesia", "id", "Latin"),
}
INDIC = {"kan", "hin", "tam", "tel", "mal", "ben", "mar", "guj", "pan", "urd", "san"}
RANGES = [("Devanagari", 0x900, 0x97F), ("Bengali", 0x980, 0x9FF), ("Gurmukhi", 0xA00, 0xA7F),
 ("Gujarati", 0xA80, 0xAFF), ("Tamil", 0xB80, 0xBFF), ("Telugu", 0xC00, 0xC7F),
 ("Kannada", 0xC80, 0xCFF), ("Malayalam", 0xD00, 0xD7F), ("Arabic", 0x600, 0x6FF),
 ("Cyrillic", 0x400, 0x4FF), ("Hangul", 0xAC00, 0xD7AF), ("Hangul", 0x1100, 0x11FF),
 ("Japanese", 0x3040, 0x30FF), ("Han", 0x4E00, 0x9FFF), ("Latin", 0x41, 0x24F)]


def clean(text: str) -> str:
    """Keep letters and combining marks (needed for Indic scripts); drop digits, punctuation, emoji."""
    text = unicodedata.normalize("NFKC", text).lower()
    return re.sub(r"\s+", " ", "".join(c if c.isalpha() or unicodedata.category(c) in ("Mn", "Mc") else " " for c in text)).strip()


def script_of(text: str):
    counts = {}
    for c in text:
        if not c.isalpha():
            continue
        o = ord(c)
        for name, lo, hi in RANGES:
            if lo <= o <= hi:
                counts[name] = counts.get(name, 0) + 1
                break
    return max(counts, key=counts.get) if counts else "Unknown"


def text_stats(text: str):
    return {"characters": len(text), "words": len(text.split()),
            "sentences": len([s for s in re.split(r"[.!?।。！？؟]+", text) if s.strip()])}


class Detector:
    def __init__(self):
        self.art = None

    def load(self):
        if ARTIFACT.exists():
            self.art = joblib.load(ARTIFACT)
        return self.art is not None

    def _core(self, text: str):
        letters = clean(text)
        script = script_of(text)
        base = {"script": script, "language": None, "native_name": None, "iso_code": None, "confidence": 0.0,
                "alternatives": [], "status": "insufficient", "message": ""}
        if len(letters.replace(" ", "")) < 3:
            base["message"] = "Not enough letters to identify a language. Please enter more text."
            return base
        proba = self.art["model"].predict_proba([letters])[0]
        classes = self.art["model"].classes_
        order = proba.argsort()[::-1][:3]
        top = [(classes[i], float(proba[i])) for i in order]
        code, p = top[0]
        name, native, iso, _ = LANGS.get(code, (code, code, code, script))
        status, msg = "ok", ""
        if p < 0.5 or (p - top[1][1]) < 0.15 or (len(letters) < 8 and p < 0.8):
            status, msg = "uncertain", "Low confidence: the text is short or ambiguous. Treat this as a best guess."
        if script == "Latin" and any(c in INDIC and q > 0.1 for c, q in top):
            status = "uncertain"
            msg = "Possible romanized Indian-language text. Many languages share the Latin script, so this is unreliable."
        base.update(language=name, native_name=native, iso_code=iso, confidence=round(p, 4), status=status, message=msg,
                    alternatives=[{"language": LANGS.get(c, (c,))[0], "code": LANGS.get(c, (0, 0, c))[2], "probability": round(q, 4)} for c, q in top])
        return base

    def detect(self, text: str, mode: str = "document"):
        t0 = time.perf_counter()
        res = self._core(text)
        if mode == "segments":
            segs = []
            for s in [x.strip() for x in re.split(r"(?<=[.!?।。！？؟])\s+|\n+", text) if x.strip()]:
                r = self._core(s)
                segs.append({"text": s, "language": r["language"], "iso_code": r["iso_code"], "confidence": r["confidence"], "status": r["status"]})
            res["segments"] = segs
            langs = {s["language"] for s in segs if s["language"] and s["status"] != "insufficient"}
            if len(langs) > 1:
                res["message"] = "Multiple languages detected across segments: " + ", ".join(sorted(langs))
        res.update(stats=text_stats(text), model=self.art["name"], calibrated=self.art["calibrated"],
                   detection_ms=round((time.perf_counter() - t0) * 1000, 2))
        return res


detector = Detector()
