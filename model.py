"""NLP similarity model loading, 60-resume trained ATS model, and scoring engine."""

from __future__ import annotations

import json
from pathlib import Path
import joblib
import numpy as np
import streamlit as st
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from src.config import DEFAULT_MODEL
from src.extractor import (
    clean_text,
    edu_levels,
    extract_candidate_info,
    extract_skills,
    required_years,
    resume_years,
    section_score,
    skill_count,
)

ROOT_DIR = Path(__file__).resolve().parent.parent
TRAINED_MODEL_PATH = ROOT_DIR / "models" / "ats_model.joblib"
METRICS_PATH = ROOT_DIR / "models" / "training_metrics.json"


@st.cache_resource(show_spinner=False)
def load_transformer_model(model_name: str):
    """Load and cache a SentenceTransformer model on CPU for cloud stability."""
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(model_name, device="cpu")


@st.cache_resource(show_spinner=False)
def load_trained_ats_bundle():
    """Load the 60-resume trained TF-IDF + Ridge regression bundle if present."""
    if not TRAINED_MODEL_PATH.exists():
        return None
    return joblib.load(TRAINED_MODEL_PATH)


def get_training_metrics() -> dict | None:
    """Return saved 5-fold cross-validation metrics for the trained model."""
    if not METRICS_PATH.exists():
        return None
    try:
        return json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    except Exception:
        return None


def compute_tfidf_similarity(text_a: str, text_b: str, vectorizer: TfidfVectorizer | None = None) -> float:
    """Compute cosine similarity (0-100) using either a trained corpus vectorizer or pairwise TF-IDF."""
    cleaned_a = clean_text(text_a)
    cleaned_b = clean_text(text_b)
    if not cleaned_a or not cleaned_b:
        return 0.0
    if vectorizer is not None:
        matrix = vectorizer.transform([cleaned_a, cleaned_b])
    else:
        pairwise = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
        matrix = pairwise.fit_transform([cleaned_a, cleaned_b])
    score = float(cosine_similarity(matrix[0:1], matrix[1:2])[0][0]) * 100.0
    return max(0.0, min(100.0, score))


def compute_semantic_similarity(
    resume_text: str,
    job_description: str,
    model_name: str = DEFAULT_MODEL,
) -> tuple[float, str, str | None]:
    """Compute text similarity (0-100) with graceful fallback to TF-IDF.

    Returns (similarity_score, engine_used, fallback_warning).
    """
    if model_name == "trained_60":
        bundle = load_trained_ats_bundle()
        if bundle is not None:
            sim = compute_tfidf_similarity(resume_text, job_description, vectorizer=bundle["vectorizer"])
            return sim, "trained_60", None
        return (
            compute_tfidf_similarity(resume_text, job_description),
            "tfidf (fallback)",
            "Trained model artifact not found. Switched automatically to pairwise TF-IDF.",
        )

    if model_name == "tfidf":
        return compute_tfidf_similarity(resume_text, job_description), "tfidf", None

    try:
        from sentence_transformers import util

        model = load_transformer_model(model_name)
        embeddings = model.encode(
            [clean_text(resume_text), clean_text(job_description)],
            convert_to_tensor=True,
        )
        score = float(util.cos_sim(embeddings[0], embeddings[1]).item()) * 100.0
        return max(0.0, min(100.0, score)), model_name, None
    except Exception as exc:
        fallback_score = compute_tfidf_similarity(resume_text, job_description)
        warning = (
            f"Transformer model '{model_name}' unavailable ({exc.__class__.__name__}). "
            "Switched automatically to TF-IDF similarity."
        )
        return fallback_score, "tfidf (fallback)", warning


def categorize(score: float) -> tuple[str, str]:
    """Map numeric ATS score to match category label and color key."""
    if score >= 70:
        return "Strong Match", "GREEN"
    if score >= 40:
        return "Moderate Match", "YELLOW"
    return "Weak Match", "RED"


def analyze_resume(
    resume_text: str,
    job_description: str,
    model_name: str = DEFAULT_MODEL,
) -> dict:
    """Run full semantic, skill, experience, education, and ATS scoring pipeline."""
    semantic, engine_used, engine_warning = compute_semantic_similarity(
        resume_text, job_description, model_name=model_name
    )

    resume_skills = extract_skills(resume_text)
    job_skills = extract_skills(job_description)
    matched = sorted(set(resume_skills) & set(job_skills))
    missing = sorted(set(job_skills) - set(resume_skills))
    extra = sorted(set(resume_skills) - set(job_skills))
    keyword_score = (len(matched) / len(job_skills) * 100.0) if job_skills else min(100.0, semantic)

    have_y = resume_years(resume_text)
    need_y = required_years(job_description)
    if need_y > 0:
        exp_score = min(100.0, have_y / need_y * 100.0)
    else:
        exp_score = 100.0 if have_y > 0 else semantic

    have_lvl = max(edu_levels(resume_text), default=0)
    need_set = edu_levels(job_description)
    need_lvl = min(need_set) if need_set else 0
    if need_lvl > 0:
        edu_score = min(100.0, have_lvl / need_lvl * 100.0)
    else:
        edu_score = 100.0 if have_lvl > 0 else 50.0

    formatting = section_score(resume_text)

    bundle = load_trained_ats_bundle() if engine_used == "trained_60" else None
    if bundle is not None:
        features = np.array([[semantic, keyword_score, exp_score, edu_score, formatting]], dtype=np.float64)
        raw_pred = float(bundle["regressor"].predict(features)[0])
        ats = round(max(0.0, min(100.0, raw_pred)), 1)
    else:
        # Heuristic ATS score: semantic relevance + skills + experience + education + structure
        ats = round(
            semantic * 0.35
            + keyword_score * 0.35
            + exp_score * 0.15
            + edu_score * 0.10
            + formatting * 0.05,
            1,
        )
    status, color = categorize(ats)

    # Skill prominence (mentions) for the breakdown chart
    pool = matched or job_skills
    pool = sorted(pool, key=lambda s: -skill_count(job_description, s))[:5]
    levels = []
    for skill in pool:
        you_count = skill_count(resume_text, skill)
        req_count = skill_count(job_description, skill)
        you = min(100, 55 + 15 * you_count) if you_count else 0
        req = min(100, 55 + 15 * req_count)
        levels.append((skill, you, req))

    return {
        "semantic": semantic,
        "ats_score": ats,
        "status": status,
        "color": color,
        "matched": matched,
        "missing": missing,
        "extra": extra,
        "resume_skills": resume_skills,
        "job_skills": job_skills,
        "keyword_score": keyword_score,
        "exp_score": exp_score,
        "edu_score": edu_score,
        "formatting_score": formatting,
        "levels": levels,
        "info": extract_candidate_info(resume_text),
        "have_years": have_y,
        "need_years": need_y,
        "have_lvl": have_lvl,
        "need_lvl": need_lvl,
        "engine_used": engine_used,
        "engine_warning": engine_warning,
    }
