"""Main Streamlit entry point for the AI Resume Matching System."""

import streamlit as st

from src.config import DEFAULT_MODEL, build_css, get_colors
from src.pages import about_page, analyzer_page, dashboard_page, history_page, settings_page
from src.ui import render_sidebar, render_topbar

st.set_page_config(
    page_title="AI Resume Matching System",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded",
)

for key, default in {
    "analysis": None,
    "history": [],
    "page": "Analyzer",
    "theme": "Light",
    "model_name": DEFAULT_MODEL,
}.items():
    if key not in st.session_state:
        st.session_state[key] = default

colors = get_colors(st.session_state.theme)
st.markdown(build_css(colors), unsafe_allow_html=True)

render_sidebar()
render_topbar()

page = st.session_state.page
if page == "Dashboard":
    dashboard_page(colors)
elif page == "Analyzer":
    analyzer_page(colors)
elif page == "History":
    history_page()
elif page == "Settings":
    settings_page()
elif page == "About":
    about_page()

st.markdown(
    '<div class="footer">📄 AI Resume Matching System • Python • NLP • Sentence Transformers • Streamlit</div>',
    unsafe_allow_html=True,
)
