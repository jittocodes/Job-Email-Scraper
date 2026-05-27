"""
🔍 Job Search Page
Search for jobs → view H/M/L tiers → apply → find HR contacts.
"""
import streamlit as st
import httpx
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import api_client

st.set_page_config(page_title="Job Search — AutoApply", page_icon="🔍", layout="wide")
st.title("🔍 Job Search")

TIER_CONFIG = {
    "HIGH":   {"emoji": "🟢", "label": "High Fit",   "color": "#1a7f37"},
    "MEDIUM": {"emoji": "🟡", "label": "Medium Fit", "color": "#9a6700"},
    "LOW":    {"emoji": "🔴", "label": "Low Fit",    "color": "#cf222e"},
}


def render_job_card(job: dict):
    """Render a single job card with apply + find HR buttons."""
    job_id = job["id"]
    is_applied = job.get("is_applied", False)

    with st.container(border=True):
        col_main, col_actions = st.columns([3, 1])

        with col_main:
            st.markdown(f"### [{job['job_title']}]({job['job_url']})")
            st.markdown(
                f"**{job['company_name']}** &nbsp;·&nbsp; "
                f"{job.get('location') or 'Location N/A'} &nbsp;·&nbsp; "
                f"{'🌐 Remote' if job.get('is_remote') else '🏢 On-site'}"
            )
            if job.get("salary_range"):
                st.caption(f"💰 {job['salary_range']}")
            if job.get("posted_at"):
                st.caption(f"📅 Posted: {job['posted_at'][:10]}")

            # Fit score + reason
            score = job.get("fit_score", 0)
            reason = job.get("fit_reason", "")
            st.progress(int(score) / 100, text=f"Fit Score: {score}/100")
            if reason:
                st.caption(f"_{reason}_")

        with col_actions:
            st.write("")  # spacing
            if is_applied:
                st.success("✅ Applied")
            else:
                if st.button("Applied ✓", key=f"apply_{job_id}", type="primary"):
                    try:
                        api_client.mark_applied(job_id)
                        st.session_state[f"applied_{job_id}"] = True
                        st.rerun()
                    except httpx.HTTPError as e:
                        st.error(f"Error: {e}")

            if st.button("Find HR →", key=f"hr_{job_id}"):
                st.session_state["coldmail_company"] = job["company_name"]
                st.session_state["coldmail_job_result_id"] = job_id
                st.session_state["coldmail_job_title"] = job["job_title"]
                st.switch_page("pages/3_Cold_Mail.py")


# ── Search controls ────────────────────────────────────────────────────────────
profile_exists = False
try:
    p = api_client.get_profile()
    profile_exists = p is not None
except httpx.HTTPError:
    pass

if not profile_exists:
    st.warning("⚠️ Please upload your resume on the **Profile** page before searching.")
    st.stop()

col_btn, col_info = st.columns([1, 3])
with col_btn:
    search_clicked = st.button("🔍 Search New Jobs", type="primary", disabled=not profile_exists)

# ── Load existing results ──────────────────────────────────────────────────────
results_data = None
if search_clicked:
    with st.spinner("Searching jobs and scoring fit (this takes ~30 seconds)..."):
        try:
            results_data = api_client.search_jobs()
            st.session_state["job_results"] = results_data
            st.success(f"✅ Found {results_data.get('total_found', 0)} jobs, showing top 30.")
        except httpx.HTTPStatusError as e:
            detail = e.response.json().get("detail", str(e))
            st.error(f"❌ {detail}")
        except httpx.HTTPError as e:
            st.error(f"❌ Backend error: {str(e)}")
else:
    # Show cached/last results
    if "job_results" not in st.session_state:
        try:
            cached = api_client.get_job_results()
            if cached.get("searched_at"):
                st.session_state["job_results"] = cached
        except httpx.HTTPError:
            pass
    results_data = st.session_state.get("job_results")

if results_data and results_data.get("searched_at"):
    with col_info:
        st.caption(f"Last searched: {results_data['searched_at'][:19].replace('T', ' ')} UTC")

# ── Render results by tier ─────────────────────────────────────────────────────
if not results_data:
    st.info("Click **Search New Jobs** to find the latest matching positions.")
    st.stop()

job_results = results_data.get("results", {})
any_results = any(len(v) > 0 for v in job_results.values())

if not any_results:
    st.info("No matching jobs found in the last 48 hours. Try again later.")
    st.stop()

for tier in ["HIGH", "MEDIUM", "LOW"]:
    cfg = TIER_CONFIG[tier]
    jobs = job_results.get(tier, [])
    count = len(jobs)

    header = f"{cfg['emoji']} {cfg['label']} ({count} jobs)"
    with st.expander(header, expanded=(tier == "HIGH")):
        if not jobs:
            st.write("No jobs in this tier for this search.")
        else:
            for job in jobs:
                render_job_card(job)
