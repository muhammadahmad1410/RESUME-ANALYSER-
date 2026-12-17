"""Reusable Streamlit UI components and HTML renderers."""

import streamlit as st

from src.config import LEVEL_NAMES, SOFT_MAP, USER_NAME
from src.extractor import esc, pretty_skill

DOC_ICON = (
    '<svg width="30" height="30" viewBox="0 0 48 48" fill="none" stroke="#2675ee" stroke-width="3" '
    'stroke-linecap="round" stroke-linejoin="round"><path d="M10 6h18l8 8v8"/><path d="M10 6v34h12"/>'
    '<path d="M28 6v8h8"/><path d="M16 22h12M16 29h6"/><circle cx="32" cy="33" r="7"/>'
    '<path d="M37 38l6 6"/></svg>'
)
LOGO = DOC_ICON.replace('width="30" height="30"', 'width="46" height="46"').replace("#2675ee", "#3b8cff")


def page_header(title: str, subtitle: str) -> None:
    """Render the top page header with icon, title, and subtitle."""
    st.markdown(
        f'<div class="ph"><div class="ph-icon">{DOC_ICON}</div><div>'
        f'<div class="page-title">{title}</div>'
        f'<div class="page-subtitle">{subtitle}</div></div></div>',
        unsafe_allow_html=True,
    )


def nav_button(label: str, icon: str, page: str) -> None:
    """Render a sidebar navigation button with active-page highlighting."""
    kind = "primary" if st.session_state.page == page else "secondary"
    try:
        clicked = st.button(label, icon=icon, use_container_width=True, key="nav_" + page, type=kind)
    except TypeError:  # Older Streamlit without the icon argument
        clicked = st.button(label, use_container_width=True, key="nav_" + page, type=kind)
    if clicked:
        st.session_state.page = page
        st.rerun()


def render_sidebar() -> None:
    """Render the left navigation sidebar."""
    with st.sidebar:
        st.markdown(
            f'<div class="brand">{LOGO}<div><div class="brand-title">AI Resume Matching<br>System</div>'
            '<div class="brand-subtitle">NLP-Powered &bull; Smarter Hiring</div></div></div>',
            unsafe_allow_html=True,
        )
        nav_button("Dashboard", ":material/home:", "Dashboard")
        nav_button("Resume Analyzer", ":material/description:", "Analyzer")
        nav_button("Settings", ":material/settings:", "Settings")
        nav_button("Analysis History", ":material/history:", "History")
        nav_button("About", ":material/info:", "About")
        st.markdown('<div style="height:30vh"></div>', unsafe_allow_html=True)
        st.markdown(
            '<div class="side-foot">Built with <span style="color:#ff4d5e !important">&#10084;</span> '
            "using Python, NLP,<br>Sentence Transformers, Streamlit<br>&amp; Scikit-learn</div>",
            unsafe_allow_html=True,
        )


def render_topbar() -> None:
    """Render the top-right theme toggle and user profile chip."""
    _, c1, c2 = st.columns([8, 0.5, 2.4])
    with c1:
        if st.button("☀️" if st.session_state.theme == "Light" else "🌙", key="theme_toggle"):
            st.session_state.theme = "Dark" if st.session_state.theme == "Light" else "Light"
            st.rerun()
    with c2:
        initials = "".join(w[0] for w in USER_NAME.split()[:2]).upper()
        st.markdown(
            f'<div class="user-chip"><div class="avatar">{initials}</div>'
            f'<div class="user-name">{esc(USER_NAME)} &#8964;</div></div>',
            unsafe_allow_html=True,
        )


def chips_html(items: list[str], kind: str) -> str:
    """Render skill pill chips."""
    if not items:
        return '<span class="small-note">None</span>'
    inner = "".join(f'<span class="chip chip-{kind}">{esc(pretty_skill(s))}</span>' for s in items)
    return f'<div class="chips">{inner}</div>'


def join_and(items: list[str]) -> str:
    """Join formatted skill names naturally with commas and 'and'."""
    formatted = [pretty_skill(i) for i in items]
    if len(formatted) <= 1:
        return "".join(formatted)
    return ", ".join(formatted[:-1]) + " and " + formatted[-1]


def meter_html(icon: str, label: str, val: float, color: str) -> str:
    """Render a horizontal percentage progress bar."""
    return (
        f'<div class="meter"><div class="meter-h"><span>{icon} {label}</span><b>{val:.0f}%</b></div>'
        f'<div class="track"><div class="fill" style="width:{min(val, 100):.0f}%;background:{color}"></div></div></div>'
    )


def hero_html(r: dict, colors: dict[str, str]) -> str:
    """Render the ATS score donut and top summary stats."""
    col = colors[r["color"]]
    soft = colors[SOFT_MAP[r["color"]]]
    msg = {
        "Strong Match": "Excellent! Your resume matches well with the job description.",
        "Moderate Match": "Good start. Your resume partially matches the job description.",
        "Weak Match": "Your resume needs work to match this job description.",
    }[r["status"]]
    deg = r["ats_score"] * 3.6
    return (
        '<div class="res-hero">'
        f'<div class="donut" style="background:conic-gradient({col} {deg}deg,{colors["TRACK"]} 0)">'
        f'<div class="donut-in"><div class="donut-num">{r["ats_score"]:.0f}<span>/100</span></div>'
        '<div class="donut-lbl">ATS Score</div></div></div>'
        '<div class="hero-body">'
        f'<span class="cat-pill" style="background:{soft};color:{col}">🏆 {r["status"]}</span>'
        f'<div class="hero-msg">{msg}</div>'
        '<div class="mini-stats">'
        f'<div class="mini"><div class="mini-v">{r["keyword_score"]:.0f}%</div><div class="mini-l">Skills Match</div></div>'
        f'<div class="mini"><div class="mini-v">{r["exp_score"]:.0f}%</div><div class="mini-l">Experience Match</div></div>'
        f'<div class="mini"><div class="mini-v">{r["edu_score"]:.0f}%</div><div class="mini-l">Education Match</div></div>'
        "</div></div></div>"
    )


def category_html(r: dict, colors: dict[str, str]) -> str:
    """Render the match category badge and threshold legend."""
    col = colors[r["color"]]
    soft = colors[SOFT_MAP[r["color"]]]
    return (
        '<div class="cat-row"><span class="cat-title">Match Category</span>'
        f'<span class="cat-pill sm" style="background:{soft};color:{col}">{r["status"]}</span></div>'
        '<div class="legend">'
        f'<span><i style="background:{colors["GREEN"]}"></i>Strong Match <small>(70–100%)</small></span>'
        f'<span><i style="background:{colors["YELLOW"]}"></i>Moderate Match <small>(40–69%)</small></span>'
        f'<span><i style="background:{colors["RED"]}"></i>Weak Match <small>(0–39%)</small></span></div>'
    )


def keyskills_html(r: dict) -> str:
    """Render the top skills card."""
    ordered = r["matched"] + [s for s in r["resume_skills"] if s not in r["matched"]]
    return (
        '<div class="sub-card"><div class="sub-head"><span>🧩 Key Skills Found</span>'
        '<span class="sub-pill">Top Skills</span></div>'
        + chips_html(ordered[:12], "green")
        + "</div>"
    )


def candidate_html(r: dict) -> str:
    """Render the extracted candidate contact & background card."""
    info = r["info"]
    exp_txt = f'{r["have_years"]:g} Years' if r["have_years"] else "Not specified"
    rows = [
        ("👤", "Name", info["name"]),
        ("✉️", "Email", info["email"]),
        ("📱", "Mobile", info["phone"]),
        ("💼", "Experience", exp_txt),
        ("🎓", "Education", info["education"]),
        ("📍", "Location", info["location"]),
    ]
    body = "".join(
        f'<div class="info-row"><span>{ic}</span><span class="k">{k}</span><span class="v">{esc(v)}</span></div>'
        for ic, k, v in rows
    )
    return (
        f'<div class="sub-card"><div class="sub-head"><span>🪪 Candidate Information</span>'
        f'<span class="sub-pill">Extracted</span></div>{body}</div>'
    )


def breakdown_html(r: dict, colors: dict[str, str]) -> str:
    """Render the skill prominence bar chart and experience/education meters."""
    head = '<div class="sub-head"><span>📊 Skills Match Breakdown</span></div>'
    legend = (
        f'<div class="bd-legend"><span><i style="background:{colors["PRIMARY"]}"></i>Your Skills</span>'
        f'<span><i style="background:{colors["PURPLE"]}"></i>Required Skills</span></div>'
    )
    if not r["levels"]:
        chart = '<div class="small-note" style="padding:30px 0">No recognised skills were found in the job description.</div>'
    else:
        grid = "".join(f'<div class="bd-grid" style="bottom:{p}%"><span>{p}%</span></div>' for p in range(0, 101, 20))
        groups = ""
        for name, you, req in r["levels"]:
            groups += (
                '<div class="bd-group">'
                f'<div class="bd-bar" style="height:{you}%;background:{colors["PRIMARY"]}"><span>{you}%</span></div>'
                f'<div class="bd-bar" style="height:{req}%;background:{colors["PURPLE"]}"><span>{req}%</span></div>'
                f'<div class="bd-name">{esc(pretty_skill(name))}</div></div>'
            )
        chart = f'<div class="bd-wrap">{grid}<div class="bd-bars">{groups}</div></div>'
    note = '<div class="small-note">Bars show how prominently each skill appears (mentions) in the resume vs. the job description.</div>'
    meters = meter_html("🎯", "Experience Match", r["exp_score"], colors["GREEN"]) + meter_html(
        "🎓", "Education Match", r["edu_score"], colors["PRIMARY"]
    )
    return f'<div class="sub-card">{head}{legend}{chart}{note}{meters}</div>'


def summary_texts(r: dict) -> tuple[str, list[str]]:
    """Build narrative summary and actionable recommendations."""
    total, matched_count = len(r["job_skills"]), len(r["matched"])
    text = f'Your resume demonstrates a {r["status"].lower()} with the job description. '
    if total:
        text += f"You have {matched_count} of {total} required skills"
    else:
        text += "No recognised skills were found in the job description"
    if r["missing"]:
        text += f", but consider adding {join_and(r['missing'][:3])} to improve your chances further."
    else:
        text += ", with no obvious skill gaps."

    recs = []
    if r["missing"]:
        recs.append(
            f"Add {join_and(r['missing'][:4])} to your skills section — only if you genuinely have experience with them."
        )
    recs.append("Highlight your project experience with real-world examples and measurable results.")
    recs.append("Keep your resume concise and focused on relevant skills.")
    if r["formatting_score"] < 60:
        recs.append("Use clear section headings (Summary, Skills, Experience, Education, Projects).")
    return text, recs


def render_results(r: dict, colors: dict[str, str]) -> None:
    """Render the full two-column analysis results dashboard."""
    if r.get("engine_warning"):
        st.info(r["engine_warning"])

    main, side = st.columns([2.05, 1], gap="medium")
    with main:
        with st.container(border=True):
            st.markdown('<div class="res-title">📊 Analysis Results</div>', unsafe_allow_html=True)
            st.markdown(hero_html(r, colors), unsafe_allow_html=True)
            st.markdown(category_html(r, colors), unsafe_allow_html=True)
            k1, k2 = st.columns([1, 1.15], gap="small")
            with k1:
                st.markdown(keyskills_html(r), unsafe_allow_html=True)
                st.markdown(candidate_html(r), unsafe_allow_html=True)
            with k2:
                st.markdown(breakdown_html(r, colors), unsafe_allow_html=True)

    with side:
        with st.container(border=True):
            st.markdown('<div class="res-title">📈 Detailed Analysis</div>', unsafe_allow_html=True)
            t1, t2, t3 = st.tabs(["Skills Analysis", "Experience Analysis", "Education Analysis"])
            total = len(r["job_skills"])
            with t1:
                st.markdown(
                    f'<div class="da-row"><div class="da-ic" style="background:{colors["GREEN"]}">✓</div>'
                    f'<div class="da-t">Matched Skills</div>'
                    f'<div class="da-c" style="color:{colors["GREEN"]}">{len(r["matched"])}/{total}</div></div>'
                    + chips_html(r["matched"], "green")
                    + f'<div class="da-row"><div class="da-ic" style="background:{colors["RED"]}">✕</div>'
                    f'<div class="da-t">Missing Skills</div>'
                    f'<div class="da-c" style="color:{colors["RED"]}">{len(r["missing"])}/{total}</div></div>'
                    + chips_html(r["missing"], "red")
                    + f'<div class="da-row"><div class="da-ic" style="background:{colors["PRIMARY"]}">+</div>'
                    f'<div class="da-t">Additional Skills <small>(Found in Resume)</small></div>'
                    f'<div class="da-c">{len(r["extra"])}</div></div>'
                    + chips_html(r["extra"][:12], "blue"),
                    unsafe_allow_html=True,
                )
            with t2:
                have = f'{r["have_years"]:g} years' if r["have_years"] else "Not specified in resume"
                need = f'{r["need_years"]:g} years' if r["need_years"] else "Not specified in job description"
                st.markdown(
                    f'<div class="insight">💼 Resume experience: <b>{have}</b></div>'
                    f'<div class="insight">📋 Required experience: <b>{need}</b></div>'
                    f'<div class="insight">🎯 Experience match: <b>{r["exp_score"]:.0f}%</b></div>',
                    unsafe_allow_html=True,
                )
            with t3:
                req = LEVEL_NAMES[r["need_lvl"]] if r["need_lvl"] else "Not specified in job description"
                st.markdown(
                    f'<div class="insight">🎓 Resume education: <b>{esc(r["info"]["education"])}</b></div>'
                    f'<div class="insight">📋 Required level: <b>{req}</b></div>'
                    f'<div class="insight">🎯 Education match: <b>{r["edu_score"]:.0f}%</b></div>',
                    unsafe_allow_html=True,
                )

        with st.container(border=True):
            text, recs = summary_texts(r)
            rec_html = "".join(f'<div class="rec-item"><b>✓</b><span>{esc(x)}</span></div>' for x in recs)
            st.markdown(
                f'<div class="sum-title"><span style="font-size:22px">💡</span>Summary</div>'
                f'<div class="sum-text">{esc(text)}</div>'
                f'<div class="rec-box"><div class="rec-title">🎯 Recommendation</div>{rec_html}</div>',
                unsafe_allow_html=True,
            )
