# LinguaSense AI

React + FastAPI language detector. Char n-gram TF-IDF with Multinomial Naive Bayes vs. calibrated Linear SVM; the better one (by macro-F1 on a held-out 20% split) is saved and served.

## 1. Dataset (not included - download it yourself)
Put CSV files with columns `Text,Language` into `backend/datasets/`. Language values must be English names (e.g. `Kannada`).
- Kaggle "Language Detection" (Basil Saji): English, Malayalam, Hindi, Tamil, Kannada, French, Spanish, Portuguese, Italian, Russian, Swedish, Dutch, Arabic, Turkish, German, Danish, Greek.
- For Telugu, Bengali, Marathi, Gujarati, Punjabi, Urdu, Sanskrit, Chinese, Japanese, Korean, Indonesian: download Tatoeba sentences (tatoeba.org/downloads) or Wikipedia text and convert to the same two columns.
- Romanized Indian-language text is NOT covered unless you add such data.

## 2. Backend
    cd backend
    python -m venv .venv && source .venv/bin/activate    # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    python training/train.py                  # prints metrics, writes app/model.joblib
    uvicorn app.main:app --reload             # http://127.0.0.1:8000/docs

## 3. Frontend
    cd frontend
    npm install
    npm run dev                               # http://localhost:5173 (proxies /api to :8000)

## 4. Testing
Open /docs and try POST /api/detect with: English, Kannada, Hindi, Tamil, a one-word input, `12345 😀`, an empty string, and a mixed-language paragraph with `"mode":"segments"`.

## Limitations
No detector is 100% accurate or covers every language. Test accuracy is measured on the same dataset and overstates real-world accuracy. Very short, mixed, or Romanized text is flagged as uncertain. History and statistics live in memory and reset when the server restarts.

## Using WiLI-2018
1. Download `wili-2018.zip` from Zenodo (search "WiLI-2018 Zenodo") and unzip it.
2. From `backend/`: `python training/prepare_wili.py path/to/wili-2018`
3. Then `python training/train.py`
