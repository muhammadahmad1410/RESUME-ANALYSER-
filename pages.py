"""Streamlit page views for the AI Resume Matching System."""

from datetime import datetime
import pandas as pd
import streamlit as st

from src.config import MODEL_OPTIONS, SOFT_MAP
from src.extractor import esc, mask_contact, read_uploaded_file
from src.model import analyze_resume, get_training_metrics
from src.ui import page_header, render_results


def analyzer_page(colors: dict[str, str]) -> None:
    """Render the Resume Analyzer upload, processing, and results page."""
    page_header(
        "Resume Analyzer",
        "Upload a resume and job description to analyze the candidate's profile, skills and get ATS score with detailed insights.",
    )
    with st.container(border=True):
        u1, u2, act = st.columns([1, 1, 0.62], gap="large")
        with u1:
            st.markdown('<div class="sec-title">1. Upload Resume</div>', unsafe_allow_html=True)
            resume_file = st.file_uploader(
                "Resume",
                type=["pdf", "docx", "txt"],
                label_visibility="collapsed",
                key="resume_up",
            )
        with u2:
            st.markdown('<div class="sec-title">2. Upload Job Description</div>', unsafe_allow_html=True)
            jd_file = st.file_uploader(
                "Job Description",
                type=["pdf", "docx", "txt"],
                label_visibility="collapsed",
                key="jd_up",
            )
            with st.expander("Or paste job description text"):
                jd_text = st.text_area(
                    "Job Description text",
                    height=120,
                    placeholder="Paste the complete job description here...",
                    label_visibility="collapsed",
                )
        with act:
            st.markdown('<div style="height:34px"></div>', unsafe_allow_html=True)
            if st.button("🔍  Analyze Resume", type="primary", use_container_width=True):
                st.session_state._run_analysis = True
            st.markdown(
                '<div class="act-note">AI will extract key information, match skills and calculate your ATS score.</div>',
                unsafe_allow_html=True,
            )

    resume_text, job_text = "", ""
    try:
        resume_text = read_uploaded_file(resume_file)
        job_text = read_uploaded_file(jd_file) if jd_file else jd_text
    except Exception as exc:
        st.error(f"Unable to read file: {exc}")

    if resume_text:
        with st.expander("📄 Preview extracted resume (contact details masked)", expanded=False):
            st.markdown(
                f'<div class="preview">{esc(mask_contact(resume_text)[:8000])}</div>',
                unsafe_allow_html=True,
            )

    if st.session_state.pop("_run_analysis", False):
        if not resume_file:
            st.warning("Please upload your resume first.")
            return
        if not job_text.strip():
            st.warning("Please upload or paste a job description.")
            return
        if not resume_text.strip():
            st.error("Could not extract readable text from your resume.")
            return

        with st.spinner("🤖 AI is analyzing your resume..."):
            result = analyze_resume(
                resume_text,
                job_text,
                model_name=st.session_state.model_name,
            )
        result.update(
            {
                "filename": resume_file.name,
                "date": datetime.now().strftime("%d %b %Y, %I:%M %p"),
            }
        )
        st.session_state.analysis = result
        st.session_state.history.append(
            {
                "filename": resume_file.name,
                "score": result["ats_score"],
                "semantic": result["semantic"],
                "status": result["status"],
                "date": result["date"],
            }
        )
        st.success("🎉 Analysis completed successfully!")

    result = st.session_state.analysis
    if not result:
        return
    st.markdown("<br>", unsafe_allow_html=True)
    render_results(result, colors)
    if st.button("🗑️ Clear Current Result"):
        st.session_state.analysis = None
        st.rerun()


def dashboard_page(colors: dict[str, str]) -> None:
    """Render the Overview Dashboard with aggregate metrics and charts."""
    page_header(
        "Welcome to AI Resume Matching System 👋",
        "Analyze resumes against job descriptions and get AI-powered match, ATS and skill insights.",
    )
    history = st.session_state.history
    total = len(history)
    avg = sum(x["score"] for x in history) / total if total else 0
    strong = sum(1 for x in history if x["score"] >= 70)
    moderate = sum(1 for x in history if 40 <= x["score"] < 70)
    weak = sum(1 for x in history if x["score"] < 40)
    latest = history[-1] if history else None

    st.markdown(
        '<div class="hero"><div class="hero-title">Find your perfect job match.</div>'
        '<div class="hero-subtitle">Upload a resume and job description to calculate semantic similarity, '
        "ATS compatibility, matched skills and missing requirements.</div></div>",
        unsafe_allow_html=True,
    )

    cols = st.columns(5)
    stats = [
        ("📄", "Total Resumes", total, "Analyzed"),
        ("🎯", "Average ATS", f"{avg:.1f}", "Out of 100"),
        ("🏆", "Strong Matches", strong, "70–100"),
        ("📈", "Moderate Matches", moderate, "40–69"),
        ("⚠️", "Weak Matches", weak, "Below 40"),
    ]
    for col, (icon, label, value, note) in zip(cols, stats):
        with col:
            st.markdown(
                f'<div class="stat-card"><div class="stat-icon">{icon}</div>'
                f'<div class="stat-label">{label}</div><div class="stat-value">{value}</div>'
                f'<div class="small-note">{note}</div></div>',
                unsafe_allow_html=True,
            )

    st.markdown("<br>", unsafe_allow_html=True)
    a, b = st.columns([1.25, 1])
    with a:
        st.markdown(
            '<div class="card"><div class="card-title">📄 Resume Analyzer</div>'
            '<div class="card-subtitle">Upload a resume and compare it with a target job description.</div></div>',
            unsafe_allow_html=True,
        )
        if st.button("🔍 Open Resume Analyzer", type="primary", use_container_width=True):
            st.session_state.page = "Analyzer"
            st.rerun()
    with b:
        if latest:
            badge = {"Strong Match": "GREEN", "Moderate Match": "YELLOW", "Weak Match": "RED"}[latest["status"]]
            st.markdown(
                f'<div class="card"><div class="card-title">🕘 Latest Analysis</div>'
                f'<div style="font-size:27px;font-weight:850;">{latest["score"]:.0f}/100</div>'
                f'<span class="cat-pill sm" style="background:{colors[SOFT_MAP[badge]]};color:{colors[badge]}">'
                f'{latest["status"]}</span></div>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                '<div class="card"><div class="card-title">🕘 Latest Analysis</div>'
                '<div class="small-note">No analysis yet. Start with Resume Analyzer.</div></div>',
                unsafe_allow_html=True,
            )

    if history:
        left, right = st.columns([1.35, 1])
        with left:
            st.markdown('<div class="card"><div class="card-title">📈 ATS Score Trend</div></div>', unsafe_allow_html=True)
            st.line_chart(
                pd.DataFrame({"Analysis": range(1, total + 1), "ATS Score": [x["score"] for x in history]}).set_index(
                    "Analysis"
                ),
                height=260,
            )
        with right:
            st.markdown(
                '<div class="card"><div class="card-title">📊 Match Category Distribution</div></div>',
                unsafe_allow_html=True,
            )
            st.bar_chart(
                pd.DataFrame({"Category": ["Strong", "Moderate", "Weak"], "Count": [strong, moderate, weak]}).set_index(
                    "Category"
                ),
                height=260,
            )
        rows = [
            {
                "Resume": x["filename"],
                "ATS Score": f'{x["score"]:.0f}/100',
                "Status": x["status"],
                "Date": x["date"],
            }
            for x in reversed(history[-8:])
        ]
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    else:
        st.markdown(
            '<div class="card" style="text-align:center;padding:45px"><div style="font-size:42px">📊</div>'
            '<h3>No analytics yet</h3><div class="small-note">Analyze your first resume to populate the dashboard charts.</div></div>',
            unsafe_allow_html=True,
        )


def history_page() -> None:
    """Render the Analysis History table."""
    page_header("Analysis History", "Review your previous resume matching sessions.")
    history = st.session_state.history
    if not history:
        st.info("No previous analyses found.")
        return
    df = pd.DataFrame(history).rename(
        columns={
            "filename": "Resume",
            "score": "ATS Score",
            "semantic": "Semantic %",
            "status": "Status",
            "date": "Date",
        }
    )
    st.dataframe(df[["Resume", "ATS Score", "Semantic %", "Status", "Date"]], use_container_width=True, hide_index=True)
    if st.button("🗑️ Clear Analysis History"):
        st.session_state.history = []
        st.rerun()


def settings_page() -> None:
    """Render Settings including model selection and privacy details."""
    page_header("Settings", "Configure your Resume Matching experience.")

    keys = list(MODEL_OPTIONS.keys())
    current_idx = keys.index(st.session_state.model_name) if st.session_state.model_name in keys else 0
    selected = st.selectbox(
        "🤖 Semantic Matching Model",
        options=keys,
        index=current_idx,
        format_func=lambda k: MODEL_OPTIONS[k],
    )
    if selected != st.session_state.model_name:
        st.session_state.model_name = selected
        st.success(f"Model switched to {MODEL_OPTIONS[selected]}")

    st.markdown(
        '<div class="card"><div class="card-title">🎨 Appearance</div>'
        '<div class="card-subtitle">Use the sun/moon button at the top right to switch between light and dark modes.</div></div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<div class="card"><div class="card-title">🔐 Privacy</div>'
        '<div class="card-subtitle">Files are processed in your session. Email addresses and phone numbers are masked in the resume preview.</div></div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        f'<div class="card"><div class="card-title">🤖 Active AI Engine</div>'
        f'<div class="card-subtitle">{esc(MODEL_OPTIONS.get(st.session_state.model_name, st.session_state.model_name))}</div></div>',
        unsafe_allow_html=True,
    )
    metrics = get_training_metrics()
    if metrics:
        st.markdown(
            f'<div class="card"><div class="card-title">📊 Trained Model Benchmarks</div>'
            f'<div class="card-subtitle">Trained on {metrics["dataset_size"]} resumes ({metrics["cv_folds"]}-fold CV): '
            f'MAE = {metrics["cv_mae"]}, R² = {metrics["cv_r2"]}, '
            f'Category Accuracy = {metrics["cv_category_accuracy_pct"]}% '
            f'({metrics["vocab_size"]} TF-IDF features).</div></div>',
            unsafe_allow_html=True,
        )
    st.markdown(
        '<div class="card"><div class="card-title">🧮 ATS Score Formula</div>'
        '<div class="card-subtitle">35% semantic similarity + 35% skills match + 15% experience match + 10% education match + 5% resume structure.</div></div>',
        unsafe_allow_html=True,
    )
    st.warning("The ATS score is a heuristic compatibility estimate, not a score from a specific commercial ATS platform.")


def about_page() -> None:
    """Render the About page."""
    page_header("About", "AI-powered resume matching built with NLP.")
    st.markdown(
        '<div class="card"><div class="card-title">AI Resume Matching System</div>'
        '<div class="card-subtitle">Compares a resume with a job description using sentence embeddings '
        "(or TF-IDF fallback), skill extraction, experience and education matching, then produces an ATS-style "
        "score with recommendations.</div></div>",
        unsafe_allow_html=True,
    )
    st.markdown(
        '<div class="card"><div class="card-title">Tech stack</div>'
        '<div class="card-subtitle">Python • NLP • Sentence Transformers • Streamlit • Scikit-learn</div></div>',
        unsafe_allow_html=True,
    )
