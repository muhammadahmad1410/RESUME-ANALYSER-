"""Application configuration, themes, CSS, and NLP keyword definitions."""

import re

USER_NAME = "Muhammad Ahmad"  # Shown in the top-right profile chip

MODEL_OPTIONS = {
    "trained_60": "Trained ATS Model (60 Resumes • Instant & Cloud-Safe)",
    "all-MiniLM-L6-v2": "MiniLM-L6-v2 (Semantic Transformer • Lightweight)",
    "all-mpnet-base-v2": "MPNet-Base-v2 (Semantic Transformer • Higher RAM)",
    "tfidf": "Pairwise TF-IDF Cosine (Zero-Download)",
}
DEFAULT_MODEL = "trained_60"

SOFT_MAP = {"GREEN": "SG", "YELLOW": "SY", "RED": "SR"}

SKILLS = [
    "python", "java", "javascript", "typescript", "c++", "c#", "sql", "mysql", "postgresql",
    "mongodb", "html", "css", "react", "angular", "node.js", "django", "flask", "fastapi",
    "machine learning", "deep learning", "artificial intelligence", "data science",
    "data analysis", "nlp", "natural language processing", "tensorflow", "pytorch", "pandas",
    "numpy", "scikit-learn", "matplotlib", "seaborn", "opencv", "jupyter notebook", "streamlit",
    "aws", "azure", "docker", "kubernetes", "git", "github", "linux", "ci/cd", "rest api",
    "excel", "power bi", "tableau", "communication", "leadership", "problem solving",
    "teamwork", "project management",
]

SKILL_PATTERNS = {
    s: re.compile(r"(?<![a-z0-9+#.])" + re.escape(s) + r"(?![a-z0-9+#])")
    for s in SKILLS
}

PRETTY_SKILLS = {
    "sql": "SQL", "nlp": "NLP", "aws": "AWS", "css": "CSS", "html": "HTML", "mysql": "MySQL",
    "postgresql": "PostgreSQL", "mongodb": "MongoDB", "javascript": "JavaScript",
    "typescript": "TypeScript", "node.js": "Node.js", "fastapi": "FastAPI",
    "tensorflow": "TensorFlow", "pytorch": "PyTorch", "numpy": "NumPy",
    "scikit-learn": "Scikit-learn", "github": "GitHub", "power bi": "Power BI",
    "opencv": "OpenCV", "ci/cd": "CI/CD", "rest api": "REST API",
}

EDU_LEVELS = [
    (4, r"ph\.?d|doctorate"),
    (3, r"m\.?tech|m\.?sc|m\.e\.|mca|mba|master'?s|master of|masters"),
    (2, r"b\.?tech|b\.?sc|b\.e\.|bca|bba|b\.?com|bachelor"),
    (1, r"diploma"),
]
LEVEL_NAMES = {0: "Not found", 1: "Diploma", 2: "Bachelor's", 3: "Master's", 4: "PhD"}


def get_colors(theme: str) -> dict[str, str]:
    """Return the color palette dictionary for the active theme."""
    if theme == "Dark":
        return {
            "BG": "#0b1220", "SIDEBAR": "#0d1830", "CARD": "#111c30",
            "CARD2": "#16243b", "TEXT": "#f7f9ff", "MUTED": "#9ca9bd",
            "BORDER": "#263754", "PRIMARY": "#2f7df6", "PRIMARY2": "#5a8cff",
            "GREEN": "#19b66a", "RED": "#e85a63", "YELLOW": "#f0a23a",
            "PURPLE": "#9b6bff", "TRACK": "#1d3a2f", "HERO": "#10281f",
            "SG": "#12382b", "SR": "#3a1c24", "SB": "#14294a", "SY": "#3b2d14",
        }
    return {
        "BG": "#f5f8fc", "SIDEBAR": "#0b1730", "CARD": "#ffffff",
        "CARD2": "#f8fbff", "TEXT": "#14213d", "MUTED": "#64748b",
        "BORDER": "#dfe7f2", "PRIMARY": "#2675ee", "PRIMARY2": "#4c8dff",
        "GREEN": "#17b66a", "RED": "#e85a63", "YELLOW": "#f2a33b",
        "PURPLE": "#9b6bff", "TRACK": "#d7efe3", "HERO": "#f1fbf6",
        "SG": "#e8f8f0", "SR": "#ffebed", "SB": "#eaf3ff", "SY": "#fff4df",
    }


_BASE_CSS = """
<style>
.stApp { background: __BG__; color: __TEXT__; }
[data-testid="stHeader"] { background: transparent; }
[data-testid="stToolbar"] { visibility:hidden; }
.block-container { padding-top:1rem; padding-left:1.8rem; padding-right:1.8rem; max-width:100%; }
h1,h2,h3,h4,p,span,label,li { color:__TEXT__; }

/* ---------- sidebar ---------- */
section[data-testid="stSidebar"] { background: __SIDEBAR__; border-right:0; min-width:296px; max-width:296px; width:296px !important; }
section[data-testid="stSidebar"] > div { padding-top:1.1rem; }
section[data-testid="stSidebar"] * { color:#eef4ff !important; }
section[data-testid="stSidebar"] .stButton > button {
    background:transparent; color:#d9e5f7 !important; border:1px solid transparent;
    border-radius:10px; height:48px; font-weight:600; margin-bottom:4px;
    justify-content:flex-start; padding-left:16px; box-shadow:none;
}
section[data-testid="stSidebar"] .stButton > button p { text-align:left; font-size:15px; }
section[data-testid="stSidebar"] .stButton > button:hover { background:#14284d; border-color:#1f3a68; }
section[data-testid="stSidebar"] .stButton > button[kind="primary"],
section[data-testid="stSidebar"] button[data-testid="stBaseButton-primary"] {
    background:#1f4fb8 !important; border:1px solid #2a63da !important; color:#fff !important;
}
.brand { display:flex; gap:12px; align-items:center; padding:6px 2px 22px; }
.brand-title { font-size:20px;font-weight:700;line-height:1.2; }
.brand-subtitle { font-size:12px;color:#a9bad3 !important;margin-top:4px; }
.side-foot { color:#a9bad3 !important;font-size:12px;line-height:1.6;padding:14px 4px; }

/* ---------- top bar ---------- */
.user-chip { display:flex; align-items:center; justify-content:flex-end; gap:10px; height:42px; }
.avatar { width:36px;height:36px;border-radius:50%;background:#1e3a8a;color:#fff !important;display:flex;align-items:center;justify-content:center;font-size:12px;font-weight:700; }
.user-name { font-size:13px;font-weight:500; }

/* ---------- page header ---------- */
.ph { display:flex; gap:16px; align-items:center; margin-bottom:16px; }
.ph-icon { width:58px;height:58px;border-radius:16px;background:__SB__;display:flex;align-items:center;justify-content:center; }
.page-title { font-size:30px;font-weight:800;letter-spacing:-.5px;line-height:1.15; }
.page-subtitle { color:__MUTED__;font-size:14px;margin-top:3px; }

/* ---------- bordered containers = cards ---------- */
div[data-testid="stVerticalBlockBorderWrapper"] {
    background:__CARD__; border:1px solid __BORDER__ !important; border-radius:16px;
    box-shadow:0 8px 24px rgba(16,42,76,.05);
}
.sec-title { font-size:15px;font-weight:700;margin-bottom:8px; }
.act-note { color:__MUTED__;font-size:12.5px;line-height:1.6;margin-top:18px; }
.res-title { font-size:16px;font-weight:700;margin-bottom:10px; }

/* ---------- uploader ---------- */
[data-testid="stFileUploaderDropzone"] { background:__CARD2__; border:1.5px dashed #9bbcf0; border-radius:12px; }
[data-testid="stFileUploaderDropzone"] button { background:__PRIMARY__; color:#fff !important; border:none; border-radius:8px; font-weight:700; }
[data-testid="stFileUploaderFile"] { background:__CARD2__; border:1px solid __BORDER__; border-radius:12px; padding:4px 10px; margin-top:6px; }
[data-testid="stTextArea"] textarea { background:__CARD2__ !important;color:__TEXT__ !important;border:1px solid __BORDER__ !important;border-radius:12px !important; }

/* ---------- buttons ---------- */
.stButton > button { border-radius:10px;min-height:42px;font-weight:700;border:1px solid __BORDER__;background:__CARD__;color:__TEXT__; }
.stButton > button:hover { border-color:__PRIMARY__;color:__PRIMARY__; }
.stButton > button[kind="primary"], button[data-testid="stBaseButton-primary"] {
    background:linear-gradient(135deg,__PRIMARY__,__PRIMARY2__);color:white !important;border:none;min-height:50px;font-size:15px;
}

/* ---------- tabs ---------- */
button[data-baseweb="tab"] { font-weight:600; }
button[data-baseweb="tab"][aria-selected="true"] { color:__PRIMARY__ !important; }
div[data-baseweb="tab-highlight"] { background-color:__PRIMARY__ !important; }

/* ---------- result hero ---------- */
.res-hero { display:flex; gap:26px; align-items:center; padding:20px 24px; border-radius:14px; background:__HERO__; border:1px solid __BORDER__; margin-bottom:14px; }
.donut { width:150px;height:150px;border-radius:50%;display:flex;align-items:center;justify-content:center;flex-shrink:0; }
.donut-in { width:116px;height:116px;border-radius:50%;background:__HERO__;display:flex;flex-direction:column;align-items:center;justify-content:center; }
.donut-num { font-size:34px;font-weight:800;line-height:1; }
.donut-num span { font-size:17px;font-weight:600;color:__MUTED__; }
.donut-lbl { font-size:12px;color:__MUTED__;margin-top:6px; }
.hero-body { flex:1; min-width:0; }
.cat-pill { display:inline-block;padding:7px 16px;border-radius:20px;font-size:15px;font-weight:700; }
.cat-pill.sm { padding:4px 12px;font-size:12px; }
.hero-msg { font-size:13px;color:__TEXT__;margin:12px 0 14px; }
.mini-stats { display:flex; gap:12px; }
.mini { flex:1; background:__CARD__; border:1px solid __BORDER__; border-radius:10px; padding:12px 14px; }
.mini-v { font-size:20px;font-weight:700; }
.mini-l { font-size:11.5px;color:__MUTED__;margin-top:2px; }
.cat-row { display:flex; gap:12px; align-items:center; margin:6px 0 8px; }
.cat-title { font-size:15px;font-weight:700; }
.legend { display:flex; gap:34px; font-size:11.5px; margin-bottom:14px; flex-wrap:wrap; }
.legend i { display:inline-block;width:11px;height:11px;border-radius:50%;margin-right:7px;vertical-align:-1px; }
.legend small { color:__MUTED__; }

/* ---------- inner cards ---------- */
.sub-card { background:__CARD__; border:1px solid __BORDER__; border-radius:12px; padding:14px 16px; margin-bottom:12px; }
.sub-head { display:flex; justify-content:space-between; align-items:center; font-size:14px; font-weight:700; margin-bottom:10px; }
.sub-pill { font-size:10.5px;font-weight:600;padding:4px 10px;border-radius:8px;background:__SB__;color:__PRIMARY__ !important; }
.chips { display:flex; flex-wrap:wrap; gap:7px; }
.chip { display:inline-block;padding:5px 12px;border-radius:18px;font-size:11.5px;font-weight:500; }
.chip-green { background:__SG__;color:__GREEN__ !important; }
.chip-red { background:__SR__;color:__RED__ !important; }
.chip-blue { background:__SB__;color:__PRIMARY__ !important; }
.info-row { display:grid; grid-template-columns:24px 84px 1fr; gap:4px; font-size:12px; padding:5px 0; align-items:center; }
.info-row .k { color:__MUTED__; }
.info-row .v { font-weight:500; overflow-wrap:anywhere; }
.small-note { color:__MUTED__;font-size:11px;margin-top:3px; }

/* ---------- skills breakdown chart ---------- */
.bd-legend { display:flex; justify-content:flex-end; gap:16px; font-size:10.5px; margin:-2px 0 6px; }
.bd-legend i { display:inline-block;width:9px;height:9px;border-radius:2px;margin-right:5px; }
.bd-wrap { position:relative; height:190px; margin:10px 4px 44px 40px; }
.bd-grid { position:absolute; left:0; right:0; border-top:1px solid __BORDER__; }
.bd-grid span { position:absolute; left:-40px; top:-7px; font-size:9.5px; color:__MUTED__; width:32px; text-align:right; }
.bd-bars { position:absolute; top:0; bottom:0; left:0; right:0; display:flex; justify-content:space-around; }
.bd-group { position:relative; height:100%; display:flex; align-items:flex-end; gap:3px; }
.bd-bar { width:20px; border-radius:4px 4px 0 0; position:relative; }
.bd-bar span { position:absolute; top:-14px; left:50%; transform:translateX(-50%); font-size:9px; font-weight:700; color:__TEXT__; }
.bd-name { position:absolute; top:100%; left:50%; transform:translateX(-50%); margin-top:6px; font-size:10px; text-align:center; width:78px; color:__TEXT__; }
.meter { margin-top:12px; }
.meter-h { display:flex; justify-content:space-between; font-size:13px; font-weight:700; margin-bottom:6px; }
.track { height:9px; border-radius:6px; background:__BORDER__; overflow:hidden; }
.fill { height:100%; border-radius:6px; }

/* ---------- detailed analysis ---------- */
.da-row { display:flex; align-items:center; gap:10px; margin:14px 0 10px; }
.da-ic { width:26px;height:26px;border-radius:50%;display:flex;align-items:center;justify-content:center;color:#fff !important;font-size:14px;font-weight:700; }
.da-t { font-size:14px; font-weight:700; flex:1; }
.da-t small { font-weight:500; color:__MUTED__; }
.da-c { font-size:13px; font-weight:600; }
.insight { padding:11px 12px;border-radius:11px;background:__CARD2__;border:1px solid __BORDER__;font-size:12.5px;margin-bottom:8px; }
.sum-title { display:flex; gap:10px; align-items:center; font-size:15px; font-weight:700; margin-bottom:8px; }
.sum-text { font-size:13px; line-height:1.65; color:__MUTED__; }
.rec-box { margin-top:14px; padding:14px 16px; border-radius:12px; background:__SB__; border:1px solid __BORDER__; }
.rec-title { font-size:14px; font-weight:700; margin-bottom:8px; }
.rec-item { font-size:12.5px; margin:6px 0; display:flex; gap:8px; }
.rec-item b { color:__GREEN__ !important; }

/* ---------- dashboard ---------- */
.hero { padding:24px 28px;border-radius:20px;background:linear-gradient(135deg,rgba(38,117,238,.12),rgba(91,156,255,.04));border:1px solid __BORDER__;margin-bottom:20px; }
.hero-title { font-size:29px;font-weight:850;letter-spacing:-.5px; }
.hero-subtitle { color:__MUTED__;font-size:14px;line-height:1.6;max-width:780px;margin-top:7px; }
.card { background:__CARD__;border:1px solid __BORDER__;border-radius:16px;padding:18px;margin-bottom:16px;box-shadow:0 8px 24px rgba(16,42,76,.05); }
.card-title { font-size:15px;font-weight:800;margin-bottom:4px; }
.card-subtitle { color:__MUTED__;font-size:12px;margin-bottom:6px; }
.stat-card { background:__CARD__;border:1px solid __BORDER__;border-radius:15px;padding:17px;min-height:118px;box-shadow:0 6px 20px rgba(16,42,76,.04); }
.stat-icon { width:36px;height:36px;border-radius:11px;background:__SB__;display:flex;align-items:center;justify-content:center;font-size:18px;margin-bottom:10px; }
.stat-label { color:__MUTED__;font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:.2px; }
.stat-value { font-size:27px;font-weight:850;margin-top:4px; }
.preview { background:__CARD2__;border:1px solid __BORDER__;border-radius:12px;padding:15px;height:260px;overflow:auto;white-space:pre-wrap;overflow-wrap:anywhere;font-size:12px;line-height:1.6;color:__TEXT__; }
.footer { text-align:center;color:__MUTED__;padding:25px;font-size:11px; }
hr { border-color:__BORDER__; }
@media(max-width:900px){.page-title{font-size:25px}.res-hero{flex-direction:column;align-items:flex-start}}
</style>
"""


def build_css(colors: dict[str, str]) -> str:
    """Inject theme color tokens into the stylesheet."""
    css = _BASE_CSS
    for k, v in colors.items():
        css = css.replace(f"__{k}__", v)
    return css
