import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import streamlit as st
from pathlib import Path
from components.navbar import render_navbar
from views.recommender import render_recommender
from views.overview import render_overview
from views.explorer import render_explorer
from views.sentiment import render_sentiment
from views.compare import render_compare
from views.assistant import render_assistant


st.set_page_config(
    page_title="TELESCOPE | ذكاء سوق الاتصالات المصري",
    page_icon="📡",
    layout="wide",
    initial_sidebar_state="collapsed",
)

css_path = Path("assets/style.css")
if css_path.exists():
    st.markdown(f"<style>{css_path.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)

current_page = render_navbar()

if current_page == "AI Assistant":
    render_assistant()
elif current_page == "Market Overview":
    render_overview()
elif current_page == "Smart Recommendations":
    render_recommender()
elif current_page == "Offer Explorer":
    render_explorer()
elif current_page == "Customer Insights":
    render_sentiment()
elif current_page == "Provider Comparison":
    render_compare()