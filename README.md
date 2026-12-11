# AIRA – AI Resume and Job Description Matcher with Smart Suggestions

Flask web app + trained ML model + resume builder (DOCX / PDF in your AIRA template style).

## VS Code mein chalane ka tareeqa (Windows)

1. ZIP ko extract karein, folder ko VS Code mein kholein (`File > Open Folder`).
2. VS Code terminal kholein (`Ctrl + ~`) aur ye commands chalayein:

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python scripts\train_model.py
python app.py
```

3. Browser mein kholein: http://127.0.0.1:5000

Shortcut: `run.bat` par double-click karein (pehli dafa khud venv + install + training kar deta hai).
Mac/Linux: `./run.sh`

> **Zaroori:** `python scripts\train_model.py` apne computer par zaroor chalayein. Saved model aapke scikit-learn
> version se match hona chahiye, warna app "model not loaded" dikhayegi.

## Project structure

| Path | Kaam |
|---|---|
| `app.py` | Flask routes (upload, results, builder, downloads, model page) |
| `aira/skills.py` | 239 skills ki taxonomy + fast skill extractor |
| `aira/config.py` | 21 target IT roles aur unki skills |
| `aira/parser.py` | PDF/DOCX text, photo, contact, sections, experience years |
| `aira/features.py` | ML features (TF-IDF cosine, skill coverage, overlap) |
| `aira/model_service.py` | Model load + predict |
| `aira/analyzer.py` | Scores, strengths, weaknesses, suggestions |
| `aira/grammar.py` | Offline spelling / grammar / wording checker + safe auto-fix |
| `aira/resume_builder.py` | Improved resume: live preview, DOCX, PDF |
| `scripts/generate_dataset.py` | 10,000 match + 2,500 non-match CSV banata hai |
| `scripts/train_model.py` | Model train + evaluate + save |
| `scripts/test_model.py` | Model ka quick test |
| `data/AIRA_Match_Dataset.csv` | Training data |
| `models/` | `resume_match_model.joblib`, `metrics.json` |
| `sample_files/` | Test ke liye sample resume (DOCX, PDF) aur job description |

## Model dobara train karna

```
python scripts\generate_dataset.py          # naya synthetic dataset (optional)
python scripts\train_model.py               # data/AIRA_Match_Dataset.csv par train
python scripts\train_model.py --data my_real_data.csv   # apna real data
```

CSV columns: `resume_text`, `job_description`, `match_label` (1 = Match, 0 = Non-match).
Real labelled data jitna zyada hoga, model utna behtar hoga.

### Zaroori note (viva ke liye)
Bundled dataset **synthetic** hai (templates + skill pools se bana). Labels recruiter jaisi soch simulate karte hain
(skill coverage + role fit + experience + thora noise). Isliye test accuracy (~97%) is dataset par hai,
**real-world accuracy nahi**. Report mein ye clearly likhein, aur mumkin ho to real resume/JD pairs add karein.

## Resume analysis kaise hota hai
- **ML match (35%)**: Match / Non-match + probability
- **Skill coverage (35%)**: JD ki required skills mein se kitni resume mein hain
- **Resume quality (30%)**: contact, sections, numbers wale bullets, action verbs, length, language

Strengths / weaknesses / suggestions in sab se rule-based aur explainable tareeqe se nikalte hain.
AIRA kabhi nayi experience ya skills khud se resume mein nahi daalta; missing skills sirf tab add hoti hain jab user khud click kare.

## Limits
- Scanned (image) PDF ka text nahi parha ja sakta; DOCX ya text-based PDF upload karein.
- Do-column PDFs mein text kabhi mix ho sakta hai; builder mein check karke edit karein.
- PDF export Latin characters support karta hai; Urdu/Arabic text ke liye DOCX use karein.
- Uploaded resume ka parsed data `instance/sessions/` mein 6 ghante baad khud delete ho jata hai.
