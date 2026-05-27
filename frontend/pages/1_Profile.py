"""
📄 Profile Page
Upload resume → extract profile → display skills, titles, summary.
"""
import streamlit as st
import httpx
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import api_client

st.set_page_config(page_title="Profile — AutoApply", page_icon="📄", layout="wide")
st.title("📄 My Profile")


def display_profile(profile: dict):
    col1, col2 = st.columns([2, 1])

    with col1:
        st.subheader("Professional Summary")
        st.write(profile.get("summary", "—"))

        st.subheader("Skills")
        skills = profile.get("skills", [])
        if skills:
            # Render as chips using markdown badges
            chips = " ".join([f"`{s}`" for s in skills])
            st.markdown(chips)
        else:
            st.write("No skills extracted")

    with col2:
        st.subheader("Career Info")
        st.metric("Years of Experience", profile.get("years_experience", 0))
        st.metric("Seniority", profile.get("seniority_level", "—"))

        st.write("**Most Recent Title**")
        st.write(profile.get("most_recent_title", "—"))

        st.write("**Past Titles**")
        for title in profile.get("job_titles", []):
            st.write(f"- {title}")

        st.write("**Target Roles**")
        for title in profile.get("target_titles", []):
            st.write(f"- {title}")


# ── Try loading existing profile ──────────────────────────────────────────────
existing = None
try:
    existing = api_client.get_profile()
except httpx.HTTPError:
    pass

if existing:
    st.success(f"✅ Active resume: **{existing['filename']}** (uploaded {existing['uploaded_at'][:10]})")
    display_profile(existing["profile"])
    st.divider()
    st.write("**Upload a new resume to replace the current one:**")
else:
    st.info("No resume uploaded yet. Upload your PDF or DOCX below to get started.")

# ── File uploader ─────────────────────────────────────────────────────────────
uploaded_file = st.file_uploader(
    "Upload Resume (PDF or DOCX, max 5MB)",
    type=["pdf", "docx"],
    help="Your resume will be parsed by GPT-4o to extract your skills and profile.",
)

if uploaded_file:
    if st.button("🚀 Extract Profile", type="primary"):
        with st.spinner("Parsing resume and extracting profile with GPT-4o..."):
            try:
                result = api_client.upload_resume(uploaded_file.getvalue(), uploaded_file.name)
                st.success("✅ Profile extracted successfully!")
                st.rerun()
            except httpx.HTTPStatusError as e:
                detail = e.response.json().get("detail", str(e))
                st.error(f"❌ {detail}")
            except httpx.HTTPError as e:
                st.error(f"❌ Could not connect to backend: {str(e)}")
