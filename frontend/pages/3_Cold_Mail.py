"""
📧 Cold Mail Page
Find HR contacts at a company → generate personalized email drafts → mark sent.
"""
import streamlit as st
import httpx
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import api_client

st.set_page_config(page_title="Cold Mail — AutoApply", page_icon="📧", layout="wide")
st.title("📧 Cold Mail")

# ── Pre-fill from Job Search page (via session state) ─────────────────────────
default_company = st.session_state.get("coldmail_company", "")
linked_job_result_id = st.session_state.get("coldmail_job_result_id")
linked_job_title = st.session_state.get("coldmail_job_title", "")

if linked_job_title:
    st.info(f"📌 Linked job: **{linked_job_title}** — email drafts will reference this role.")

# ── Company search input ───────────────────────────────────────────────────────
col_input, col_btn = st.columns([3, 1])
with col_input:
    company_name = st.text_input(
        "Company Name",
        value=default_company,
        placeholder="e.g. Stripe, Databricks, Notion",
    )
with col_btn:
    st.write("")
    find_clicked = st.button("🔍 Find Contacts", type="primary", disabled=not company_name)

# ── Contact discovery ──────────────────────────────────────────────────────────
if find_clicked and company_name:
    with st.spinner(f"Searching Apollo.io for HR contacts at {company_name}..."):
        try:
            result = api_client.discover_contacts(company_name, linked_job_result_id)
            st.session_state["contacts_result"] = result
            # Clear pre-fill after use
            st.session_state.pop("coldmail_company", None)
            st.session_state.pop("coldmail_job_result_id", None)
            st.session_state.pop("coldmail_job_title", None)
        except httpx.HTTPStatusError as e:
            detail = e.response.json().get("detail", str(e))
            st.error(f"❌ {detail}")
        except httpx.HTTPError as e:
            st.error(f"❌ Backend error: {str(e)}")

contacts_result = st.session_state.get("contacts_result")

if not contacts_result:
    st.info("Enter a company name and click **Find Contacts** to discover HR contacts.")
    st.stop()

contacts = contacts_result.get("contacts", [])
display_company = contacts_result.get("company_name", company_name)
job_result_id = contacts_result.get("job_result_id")

if not contacts:
    st.warning(f"No HR contacts found for **{display_company}**. Try a different company name or check spelling.")
    st.stop()

st.success(f"Found **{len(contacts)}** contacts at **{display_company}**")

# ── Render contact cards ───────────────────────────────────────────────────────
for contact in contacts:
    contact_id = contact["id"]
    draft_key = f"draft_{contact_id}"

    with st.container(border=True):
        col_info, col_btns = st.columns([3, 1])

        with col_info:
            st.markdown(f"**{contact['contact_name']}**")
            st.caption(f"{contact.get('contact_title', '—')} · {contact['email']}")
            if contact.get("linkedin_url"):
                st.markdown(f"[LinkedIn]({contact['linkedin_url']})")

        with col_btns:
            if st.button("✉️ Draft Email", key=f"draft_btn_{contact_id}"):
                with st.spinner("Generating email draft with GPT-4o..."):
                    try:
                        draft = api_client.generate_draft(contact_id, job_result_id)
                        st.session_state[draft_key] = draft
                    except httpx.HTTPStatusError as e:
                        detail = e.response.json().get("detail", str(e))
                        st.error(f"❌ {detail}")
                    except httpx.HTTPError as e:
                        st.error(f"❌ {str(e)}")

            sent_key = f"sent_{contact_id}"
            if st.session_state.get(sent_key):
                st.success("✅ Sent")
            else:
                if st.button("✅ Mark Sent", key=f"sent_btn_{contact_id}"):
                    draft_data = st.session_state.get(draft_key)
                    draft_id = draft_data.get("draft_id") if draft_data else None
                    try:
                        api_client.mark_sent(contact_id, draft_id)
                        st.session_state[sent_key] = True
                        st.rerun()
                    except httpx.HTTPError as e:
                        st.error(f"❌ {str(e)}")

        # ── Draft display ──────────────────────────────────────────────────
        if draft_key in st.session_state:
            draft = st.session_state[draft_key]
            st.divider()

            if draft.get("note"):
                st.caption(f"ℹ️ {draft['note']}")

            subject = st.text_input(
                "Subject",
                value=draft.get("subject", ""),
                key=f"subject_{contact_id}",
            )
            body = st.text_area(
                "Email Body",
                value=draft.get("body", ""),
                height=200,
                key=f"body_{contact_id}",
            )

            # Copy to clipboard via code block
            full_email = f"Subject: {subject}\n\n{body}"
            st.code(full_email, language=None)
            st.caption("👆 Click the copy icon in the top-right of the code block to copy the full email.")
