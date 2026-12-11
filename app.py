"""
AIRA - AI Resume and Job Description Matcher with Smart Suggestions
Run:  python app.py      then open  http://127.0.0.1:5000
"""
import json
import os
import re
import time
import uuid
from pathlib import Path

from flask import Flask, abort, flash, redirect, render_template, request, send_file, url_for
import io

from aira import analyzer, model_service, parser, resume_builder
from aira.config import EXPERIENCE_YEARS, ROLE_NAMES, ROLES, sample_jd

BASE_DIR = Path(__file__).resolve().parent
SESSION_DIR = BASE_DIR / "instance" / "sessions"
SESSION_DIR.mkdir(parents=True, exist_ok=True)
SESSION_TTL = 6 * 3600  # uploaded/parsed data is deleted after 6 hours

app = Flask(__name__)
app.secret_key = os.environ.get("AIRA_SECRET_KEY", "aira-local-development-key")
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024
app.config["MAX_FORM_MEMORY_SIZE"] = 16 * 1024 * 1024
app.config["MAX_FORM_PARTS"] = 200

SID_RE = re.compile(r"^[0-9a-f]{32}$")


# ----------------------------------------------------------------------------- tiny session store


def cleanup_sessions():
    cutoff = time.time() - SESSION_TTL
    for f in SESSION_DIR.glob("*.json"):
        try:
            if f.stat().st_mtime < cutoff:
                f.unlink()
        except OSError:
            pass


def save_session(data):
    cleanup_sessions()
    sid = uuid.uuid4().hex
    (SESSION_DIR / f"{sid}.json").write_text(json.dumps(data), encoding="utf-8")
    return sid


def load_session(sid):
    if not SID_RE.match(sid or ""):
        abort(404)
    path = SESSION_DIR / f"{sid}.json"
    if not path.exists():
        abort(404)
    return json.loads(path.read_text(encoding="utf-8"))


# ----------------------------------------------------------------------------- template helpers


@app.context_processor
def inject_globals():
    return {"metrics": model_service.metrics(), "model_ok": model_service.is_available()}


@app.template_filter("pct")
def pct(value):
    return "–" if value is None else f"{value:.0f}"


# ----------------------------------------------------------------------------- pages


@app.route("/")
def index():
    jds = {r: sample_jd(r) for r in ROLE_NAMES}
    return render_template("index.html", roles=ROLE_NAMES, levels=list(EXPERIENCE_YEARS), sample_jds=jds, page="analyze")


@app.post("/analyze")
def analyze_route():
    upload = request.files.get("resume")
    role = request.form.get("target", "")
    role = role if role in ROLES else ROLE_NAMES[0]
    level = request.form.get("experience", "Entry Level / Fresh Graduate")
    jd_text = (request.form.get("job_description") or "").strip()

    if not upload or not upload.filename:
        flash("Please choose your resume file (PDF or DOCX).")
        return redirect(url_for("index"))
    if not upload.filename.lower().endswith((".pdf", ".docx")):
        flash("Only PDF and DOCX resumes are supported. (Old .doc files: open in Word and Save As .docx.)")
        return redirect(url_for("index"))
    if len(jd_text) < 40:
        flash("Please paste a longer job description (at least a few lines) so AIRA can compare skills properly.")
        return redirect(url_for("index"))
    if not request.form.get("accept_terms"):
        flash("Please tick the confirmation box before analysing.")
        return redirect(url_for("index"))

    data = upload.read()
    try:
        text = parser.extract_text(upload.filename, data)
    except ValueError as exc:
        flash(str(exc))
        return redirect(url_for("index"))
    except Exception:
        flash("This file could not be read. It may be corrupted; try exporting it again as PDF or DOCX.")
        return redirect(url_for("index"))
    photo_b64 = parser.extract_photo_b64(upload.filename, data) or ""

    result = analyzer.analyze(text, role, jd_text, level)
    parsed_for_check = {"sections": result["sections"], "contact": result["contact"]}
    if parser.is_blank_template(text):
        result["warning"] = "This looks like the blank AIRA template with placeholder text. Fill in your real details first; these results are not meaningful."
    elif not parser.looks_like_resume(text, parsed_for_check):
        result["warning"] = ("This file does not look like a typical resume (no contact details, too long, or few resume sections found). "
                             "Results may be inaccurate. Check the extracted details in the resume builder.")
    else:
        result["warning"] = ""
    values, suggested, fixes = resume_builder.prefill(result, ROLES[role]["cluster"])
    sid = save_session({
        "created": time.time(), "filename": upload.filename, "jd_text": jd_text, "level": level,
        "analysis": result, "resume_text": text, "form": values, "suggested_summary": suggested,
        "fixes": fixes, "photo_b64": photo_b64,
    })
    return redirect(url_for("results", sid=sid))


@app.route("/results/<sid>")
def results(sid):
    s = load_session(sid)
    return render_template("results.html", s=s, a=s["analysis"], sid=sid, page="results")


@app.route("/builder")
@app.route("/builder/<sid>")
def builder(sid=None):
    if sid:
        s = load_session(sid)
        values, photo = s["form"], s["photo_b64"]
        missing = s["analysis"]["skills"]["required_missing"] + s["analysis"]["skills"]["preferred_missing"]
        suggested, fixes, role = s["suggested_summary"], s["fixes"], s["analysis"]["target_role"]
    else:
        values = {k: "" for k in resume_builder.FORM_FIELDS}
        photo, missing, suggested, fixes, role = "", [], "", 0, ""
    return render_template("builder.html", v=values, photo=photo, missing=missing, suggested=suggested, fixes=fixes,
                           role=role, sid=sid, page="builder")


@app.post("/preview")
def preview():
    model = resume_builder.build_model(request.form, request.form.get("photo_b64", ""))
    return render_template("_preview.html", m=model)


@app.post("/download/<fmt>")
def download(fmt):
    if fmt not in ("docx", "pdf"):
        abort(404)
    model = resume_builder.build_model(request.form, request.form.get("photo_b64", ""))
    if fmt == "docx":
        content, name = resume_builder.make_docx(model)
        mime = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    else:
        content, name = resume_builder.make_pdf(model)
        mime = "application/pdf"
    return send_file(io.BytesIO(content), as_attachment=True, download_name=name, mimetype=mime)


@app.route("/model")
def model_page():
    return render_template("model.html", page="model")


# ----------------------------------------------------------------------------- errors


@app.errorhandler(413)
def too_large(_):
    flash("The file is too large (maximum 8 MB).")
    return redirect(url_for("index"))


@app.errorhandler(404)
def not_found(_):
    return render_template("error.html", title="Page not found",
                           message="This page does not exist, or the analysis expired (results are kept for 6 hours)."), 404


@app.errorhandler(500)
def server_error(_):
    return render_template("error.html", title="Something went wrong", message="An unexpected error occurred. Please try again."), 500


if __name__ == "__main__":
    app.run(debug=True)
