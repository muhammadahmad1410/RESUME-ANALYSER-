"""Generate a 60-resume training dataset and train the ATS matching model.

Run:
    python scripts/train_model.py
"""

from __future__ import annotations

import json
import random
from pathlib import Path
import sys

import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import Ridge
from sklearn.metrics import accuracy_score, mean_absolute_error, mean_squared_error, r2_score
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.model_selection import KFold

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from src.config import SKILLS  # noqa: E402
from src.extractor import (  # noqa: E402
    clean_text,
    edu_levels,
    extract_skills,
    required_years,
    resume_years,
    section_score,
)


ROLE_TEMPLATES = [
    {
        "title": "Machine Learning Engineer",
        "core_skills": ["python", "machine learning", "deep learning", "tensorflow", "pytorch", "scikit-learn", "docker", "aws", "git", "sql"],
        "jd": (
            "We are hiring a Machine Learning Engineer with {need_years}+ years of experience. "
            "Required skills: Python, Machine Learning, Deep Learning, TensorFlow, PyTorch, Scikit-learn, SQL, Docker, AWS, and Git. "
            "A {need_edu} degree in Computer Science or related field is required."
        ),
    },
    {
        "title": "Data Scientist",
        "core_skills": ["python", "data science", "data analysis", "pandas", "numpy", "scikit-learn", "nlp", "sql", "matplotlib", "jupyter notebook"],
        "jd": (
            "Seeking a Data Scientist with {need_years}+ years of experience in predictive modeling and analytics. "
            "Must know Python, Data Science, Data Analysis, Pandas, NumPy, Scikit-learn, NLP, SQL, Matplotlib, and Jupyter Notebook. "
            "Minimum qualification: {need_edu} degree."
        ),
    },
    {
        "title": "Backend Python Developer",
        "core_skills": ["python", "fastapi", "django", "flask", "postgresql", "mysql", "docker", "rest api", "git", "linux"],
        "jd": (
            "Looking for a Backend Python Developer with {need_years}+ years of experience building scalable APIs. "
            "Key requirements: Python, FastAPI, Django, Flask, PostgreSQL, MySQL, REST API, Docker, Linux, and Git. "
            "{need_edu} degree preferred."
        ),
    },
    {
        "title": "Full Stack JavaScript Developer",
        "core_skills": ["javascript", "typescript", "react", "node.js", "html", "css", "mongodb", "postgresql", "rest api", "git"],
        "jd": (
            "Hiring a Full Stack Developer with {need_years}+ years of experience. "
            "Stack includes JavaScript, TypeScript, React, Node.js, HTML, CSS, MongoDB, PostgreSQL, REST API, and Git. "
            "Candidates should hold a {need_edu} degree."
        ),
    },
    {
        "title": "NLP & AI Engineer",
        "core_skills": ["python", "nlp", "natural language processing", "artificial intelligence", "pytorch", "streamlit", "scikit-learn", "docker", "github", "rest api"],
        "jd": (
            "Join our AI team as an NLP Engineer ({need_years}+ years experience). "
            "Skills needed: Python, NLP, Natural Language Processing, Artificial Intelligence, PyTorch, Scikit-learn, Streamlit, REST API, Docker, and GitHub. "
            "Requires a {need_edu} degree."
        ),
    },
    {
        "title": "Data & BI Analyst",
        "core_skills": ["sql", "excel", "power bi", "tableau", "python", "pandas", "data analysis", "mysql", "communication", "problem solving"],
        "jd": (
            "We need a Data & BI Analyst with {need_years}+ years of experience in reporting and dashboards. "
            "Required: SQL, Excel, Power BI, Tableau, Python, Pandas, Data Analysis, MySQL, Communication, and Problem Solving. "
            "{need_edu} degree required."
        ),
    },
    {
        "title": "Cloud & DevOps Engineer",
        "core_skills": ["aws", "azure", "docker", "kubernetes", "linux", "ci/cd", "git", "github", "python", "problem solving"],
        "jd": (
            "Cloud & DevOps Engineer needed with {need_years}+ years of experience automating cloud infrastructure. "
            "Skills: AWS, Azure, Docker, Kubernetes, Linux, CI/CD, Git, GitHub, Python, and Problem Solving. "
            "{need_edu} degree required."
        ),
    },
    {
        "title": "Computer Vision Engineer",
        "core_skills": ["python", "opencv", "deep learning", "tensorflow", "pytorch", "numpy", "machine learning", "c++", "docker", "git"],
        "jd": (
            "Computer Vision Engineer ({need_years}+ years experience) to build production vision pipelines. "
            "Required: Python, OpenCV, Deep Learning, TensorFlow, PyTorch, NumPy, Machine Learning, C++, Docker, and Git. "
            "{need_edu} degree required."
        ),
    },
]

FIRST_NAMES = [
    "Muhammad", "Ayesha", "Ali", "Fatima", "Hassan", "Zainab", "Omar", "Sana",
    "Bilal", "Hira", "Usman", "Mariam", "Hamza", "Noor", "Saad", "Amna",
    "Daniyal", "Khadija", "Tariq", "Sara",
]
LAST_NAMES = [
    "Ahmad", "Khan", "Raza", "Malik", "Siddiqui", "Hussain", "Sheikh", "Qureshi",
    "Farooq", "Tariq", "Javed", "Nawaz", "Iqbal", "Chaudhry", "Abbas",
]
CITIES = [
    "Lahore, Pakistan", "Karachi, Pakistan", "Islamabad, Pakistan",
    "Rawalpindi, Pakistan", "Faisalabad, Pakistan", "Dubai, UAE",
]
EDU_CHOICES = [
    (1, "Diploma in Software Engineering"),
    (2, "Bachelor of Science in Computer Science"),
    (3, "Master of Science in Data Science"),
    (4, "PhD in Artificial Intelligence"),
]
NEED_EDU_TEXT = {
    1: "Diploma",
    2: "Bachelor's",
    3: "Master's",
    4: "PhD",
}


def format_skill_label(skill: str) -> str:
    return skill.upper() if skill in {"sql", "nlp", "aws", "css", "html"} else skill.title()


def compute_hiring_label(
    resume_text: str,
    jd_text: str,
    semantic_proxy: float,
    tier: str,
    rng: random.Random,
) -> tuple[float, str]:
    """Compute realistic hiring-panel target score (0-100) and category for training."""
    r_skills = set(extract_skills(resume_text))
    j_skills = set(extract_skills(jd_text))
    matched = r_skills & j_skills
    kw = (len(matched) / len(j_skills) * 100.0) if j_skills else semantic_proxy

    have_y = resume_years(resume_text)
    need_y = required_years(jd_text)
    exp = min(100.0, have_y / need_y * 100.0) if need_y > 0 else (100.0 if have_y > 0 else semantic_proxy)

    have_lvl = max(edu_levels(resume_text), default=0)
    need_set = edu_levels(jd_text)
    need_lvl = min(need_set) if need_set else 0
    edu = min(100.0, have_lvl / need_lvl * 100.0) if need_lvl > 0 else (100.0 if have_lvl > 0 else 50.0)

    fmt = section_score(resume_text)
    base = semantic_proxy * 0.32 + kw * 0.38 + exp * 0.16 + edu * 0.09 + fmt * 0.05
    tier_anchor = {"strong": 84.0, "moderate": 55.0, "weak": 24.0}[tier]
    target = round(0.75 * base + 0.25 * tier_anchor + rng.uniform(-2.5, 2.5), 1)
    target = float(max(0.0, min(100.0, target)))
    cat = "Strong Match" if target >= 70 else ("Moderate Match" if target >= 40 else "Weak Match")
    return target, cat


def build_60_resumes(seed: int = 42) -> list[dict]:
    """Create 60 distinct resumes paired with job descriptions across Strong, Moderate, and Weak tiers."""
    rng = random.Random(seed)
    dataset: list[dict] = []

    # 20 Strong, 20 Moderate, 20 Weak profiles = 60 distinct resumes
    tiers = ["strong"] * 20 + ["moderate"] * 20 + ["weak"] * 20
    rng.shuffle(tiers)

    for idx, tier in enumerate(tiers, start=1):
        role = ROLE_TEMPLATES[(idx - 1) % len(ROLE_TEMPLATES)]
        first = FIRST_NAMES[(idx * 3) % len(FIRST_NAMES)]
        last = LAST_NAMES[(idx * 5) % len(LAST_NAMES)]
        full_name = f"{first} {last}"
        city = CITIES[idx % len(CITIES)]
        email = f"{first.lower()}.{last.lower()}{idx}@example.com"
        phone = f"+92 30{idx % 10} {1000000 + idx * 13579:07d}"[:16]

        need_years = rng.choice([2, 3, 4, 5])
        need_edu_rank = rng.choice([2, 2, 3])
        jd_text = role["jd"].format(need_years=need_years, need_edu=NEED_EDU_TEXT[need_edu_rank])

        core = list(role["core_skills"])
        unrelated_pool = [s for s in SKILLS if s not in core]

        if tier == "strong":
            chosen_core = rng.sample(core, k=rng.randint(8, 10))
            extra = rng.sample(unrelated_pool, k=rng.randint(2, 4))
            have_years = need_years + rng.choice([0, 1, 2, 3])
            edu_rank, edu_label = EDU_CHOICES[min(3, max(need_edu_rank - 1, rng.choice([1, 2])))]
            sections = ["Summary", "Skills", "Experience", "Education", "Projects", "Certification"]
            project_line = (
                f"Built production {role['title']} systems using "
                f"{', '.join(format_skill_label(s) for s in chosen_core[:4])}."
            )
        elif tier == "moderate":
            chosen_core = rng.sample(core, k=rng.randint(4, 6))
            extra = rng.sample(unrelated_pool, k=rng.randint(2, 5))
            have_years = max(1, need_years - rng.choice([0, 1, 2]))
            edu_rank, edu_label = EDU_CHOICES[rng.choice([1, 2])]
            sections = ["Summary", "Skills", "Experience", "Education"]
            project_line = (
                f"Developed academic and freelance applications involving "
                f"{', '.join(format_skill_label(s) for s in chosen_core[:3])}."
            )
        else:
            chosen_core = rng.sample(core, k=rng.randint(0, 2))
            extra = rng.sample(unrelated_pool, k=rng.randint(4, 7))
            have_years = rng.choice([0, 1])
            edu_rank, edu_label = EDU_CHOICES[rng.choice([0, 1])]
            sections = ["Skills", "Education"]
            project_line = (
                f"Worked on general tasks with "
                f"{', '.join(format_skill_label(s) for s in extra[:3])}."
            )

        all_skills = chosen_core + extra
        rng.shuffle(all_skills)
        skills_str = ", ".join(format_skill_label(s) for s in all_skills)

        lines = [
            full_name,
            f"Location: {city}",
            f"Email: {email} | Phone: {phone}",
            "",
        ]
        if "Summary" in sections:
            lines.append(
                f"Summary: Motivated candidate targeting {role['title'] if tier != 'weak' else 'entry-level'} roles "
                f"with {have_years} years of hands-on experience."
            )
        lines.append(f"Skills: {skills_str}")
        if "Experience" in sections:
            lines.append(
                f"Experience: {have_years} years working with {skills_str}. {project_line}"
            )
        else:
            lines.append(f"Background: {have_years} year exposure. {project_line}")
        if "Education" in sections:
            lines.append(f"Education: {edu_label}")
        if "Projects" in sections:
            lines.append(f"Projects: {project_line}")
        if "Certification" in sections:
            lines.append(f"Certification: Verified Specialist in {role['title']}")

        resume_text = "\n".join(lines)
        dataset.append(
            {
                "id": idx,
                "tier_hint": tier,
                "target_role": role["title"],
                "candidate_name": full_name,
                "resume_text": resume_text,
                "job_description": jd_text,
            }
        )

    return dataset


def extract_feature_vector(
    resume_text: str,
    jd_text: str,
    vectorizer: TfidfVectorizer,
) -> tuple[np.ndarray, float]:
    """Compute [tfidf_sim, keyword_score, exp_score, edu_score, formatting_score]."""
    vecs = vectorizer.transform([clean_text(resume_text), clean_text(jd_text)])
    tfidf_sim = float(cosine_similarity(vecs[0:1], vecs[1:2])[0][0]) * 100.0
    tfidf_sim = max(0.0, min(100.0, tfidf_sim))

    r_skills = set(extract_skills(resume_text))
    j_skills = set(extract_skills(jd_text))
    matched = r_skills & j_skills
    kw = (len(matched) / len(j_skills) * 100.0) if j_skills else min(100.0, tfidf_sim)

    have_y = resume_years(resume_text)
    need_y = required_years(jd_text)
    exp = min(100.0, have_y / need_y * 100.0) if need_y > 0 else (100.0 if have_y > 0 else tfidf_sim)

    have_lvl = max(edu_levels(resume_text), default=0)
    need_set = edu_levels(jd_text)
    need_lvl = min(need_set) if need_set else 0
    edu = min(100.0, have_lvl / need_lvl * 100.0) if need_lvl > 0 else (100.0 if have_lvl > 0 else 50.0)

    fmt = section_score(resume_text)
    return np.array([tfidf_sim, kw, exp, edu, fmt], dtype=np.float64), tfidf_sim


def categorize(score: float) -> str:
    if score >= 70.0:
        return "Strong Match"
    if score >= 40.0:
        return "Moderate Match"
    return "Weak Match"


def train_and_export() -> dict:
    data_dir = ROOT_DIR / "data"
    models_dir = ROOT_DIR / "models"
    docs_dir = ROOT_DIR / "docs"
    data_dir.mkdir(exist_ok=True)
    models_dir.mkdir(exist_ok=True)
    docs_dir.mkdir(exist_ok=True)

    dataset = build_60_resumes(seed=42)
    assert len(dataset) == 60
    assert len({d["resume_text"] for d in dataset}) == 60, "All 60 resumes must be unique"

    # Fit corpus TF-IDF across all 60 resumes + job descriptions
    corpus = [clean_text(d["resume_text"]) for d in dataset] + [clean_text(d["job_description"]) for d in dataset]
    vectorizer = TfidfVectorizer(
        stop_words="english",
        ngram_range=(1, 2),
        max_features=1200,
        sublinear_tf=True,
    )
    vectorizer.fit(corpus)

    label_rng = random.Random(101)
    features = []
    targets = []
    target_cats = []
    for item in dataset:
        feat, tfidf_sim = extract_feature_vector(item["resume_text"], item["job_description"], vectorizer)
        target_score, target_cat = compute_hiring_label(
            item["resume_text"],
            item["job_description"],
            tfidf_sim,
            item["tier_hint"],
            label_rng,
        )
        item["target_score"] = target_score
        item["target_category"] = target_cat
        features.append(feat)
        targets.append(target_score)
        target_cats.append(target_cat)

    X = np.vstack(features)
    y = np.array(targets, dtype=np.float64)

    # 5-fold cross-validation across the 60 resumes
    kf = KFold(n_splits=5, shuffle=True, random_state=42)
    oof_preds = np.zeros_like(y)
    for train_idx, val_idx in kf.split(X):
        fold_reg = Ridge(alpha=1.0)
        fold_reg.fit(X[train_idx], y[train_idx])
        oof_preds[val_idx] = np.clip(fold_reg.predict(X[val_idx]), 0.0, 100.0)

    mae = float(mean_absolute_error(y, oof_preds))
    rmse = float(np.sqrt(mean_squared_error(y, oof_preds)))
    r2 = float(r2_score(y, oof_preds))
    oof_cats = [categorize(p) for p in oof_preds]
    cat_acc = float(accuracy_score(target_cats, oof_cats) * 100.0)

    # Fit final model on all 60 resumes
    final_reg = Ridge(alpha=1.0)
    final_reg.fit(X, y)

    metrics = {
        "dataset_size": len(dataset),
        "cv_folds": 5,
        "vocab_size": len(vectorizer.vocabulary_),
        "cv_mae": round(mae, 3),
        "cv_rmse": round(rmse, 3),
        "cv_r2": round(r2, 4),
        "cv_category_accuracy_pct": round(cat_acc, 2),
        "feature_names": ["tfidf_sim", "keyword_score", "exp_score", "edu_score", "formatting_score"],
        "weights": [round(float(w), 6) for w in final_reg.coef_],
        "intercept": round(float(final_reg.intercept_), 6),
    }

    # Save dataset, sklearn joblib artifact, and metrics
    (data_dir / "training_resumes_60.json").write_text(json.dumps(dataset, indent=2), encoding="utf-8")
    (models_dir / "training_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    joblib.dump({"vectorizer": vectorizer, "regressor": final_reg, "metrics": metrics}, models_dir / "ats_model.joblib")

    # Export corpus IDF vocabulary & learned weights for browser JS (GitHub Pages)
    idf_map = {
        term: round(float(vectorizer.idf_[idx]), 5)
        for term, idx in vectorizer.vocabulary_.items()
    }
    js_payload = {
        "datasetSize": metrics["dataset_size"],
        "cvCategoryAccuracyPct": metrics["cv_category_accuracy_pct"],
        "cvR2": metrics["cv_r2"],
        "weights": metrics["weights"],
        "intercept": metrics["intercept"],
        "idf": idf_map,
    }
    (docs_dir / "trained_model.js").write_text(
        "window.TRAINED_ATS_MODEL = " + json.dumps(js_payload) + ";\n",
        encoding="utf-8",
    )

    return metrics


if __name__ == "__main__":
    summary = train_and_export()
    print(json.dumps(summary, indent=2))
