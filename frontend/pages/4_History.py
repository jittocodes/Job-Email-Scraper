"""
📊 History Page
Applied jobs and sent cold mails — all tracked permanently.
"""
import streamlit as st
import httpx
import sys
import os
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import api_client

st.set_page_config(page_title="History — AutoApply", page_icon="📊", layout="wide")
st.title("📊 History")

tab_applied, tab_sent = st.tabs(["📋 Applied Jobs", "📨 Sent Emails"])

# ── Applied Jobs ──────────────────────────────────────────────────────────────
with tab_applied:
    st.subheader("Jobs You've Applied To")
    try:
        applied = api_client.get_applied_jobs()
    except httpx.HTTPError as e:
        st.error(f"Could not load applied jobs: {e}")
        applied = []

    if not applied:
        st.info("No applications tracked yet. Apply to jobs from the **Job Search** page.")
    else:
        st.caption(f"{len(applied)} application(s) tracked")
        rows = []
        for job in applied:
            rows.append({
                "Job Title": job["job_title"],
                "Company": job["company_name"],
                "Tier": job.get("fit_tier", "—"),
                "Applied": job.get("applied_at", "")[:10] if job.get("applied_at") else "—",
                "Location": job.get("location", "—"),
                "Link": job["job_url"],
            })

        df = pd.DataFrame(rows)

        # Show table with clickable links using st.dataframe
        st.dataframe(
            df,
            column_config={
                "Link": st.column_config.LinkColumn("Job Link", display_text="Open →"),
                "Tier": st.column_config.TextColumn(
                    "Fit Tier",
                    help="HIGH / MEDIUM / LOW",
                ),
            },
            use_container_width=True,
            hide_index=True,
        )

# ── Sent Emails ───────────────────────────────────────────────────────────────
with tab_sent:
    st.subheader("Cold Emails Sent")
    try:
        sent = api_client.get_sent_mails()
    except httpx.HTTPError as e:
        st.error(f"Could not load sent emails: {e}")
        sent = []

    if not sent:
        st.info("No emails tracked yet. Draft and send emails from the **Cold Mail** page.")
    else:
        st.caption(f"{len(sent)} email(s) sent")
        rows = []
        for mail in sent:
            rows.append({
                "Contact": mail.get("contact_name", "—"),
                "Title": mail.get("contact_title", "—"),
                "Company": mail.get("company_name", "—"),
                "Email": mail.get("email", "—"),
                "Subject": mail.get("draft_subject", "—"),
                "Sent": mail.get("sent_at", "")[:10] if mail.get("sent_at") else "—",
            })

        df = pd.DataFrame(rows)
        st.dataframe(df, use_container_width=True, hide_index=True)
