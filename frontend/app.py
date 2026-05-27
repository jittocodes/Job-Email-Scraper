import streamlit as st

st.set_page_config(
    page_title="AutoApply Jobs",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.title("🎯 AutoApply Jobs")
st.markdown(
    """
    **Your AI-powered job search and cold outreach tool.**

    Use the sidebar to navigate:
    - 📄 **Profile** — Upload your resume and review your extracted skills
    - 🔍 **Job Search** — Find High/Medium/Low fit jobs from the last 48 hours
    - 📧 **Cold Mail** — Discover HR contacts and generate personalized emails
    - 📊 **History** — Track applied jobs and sent emails
    """
)
