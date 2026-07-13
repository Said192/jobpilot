import streamlit as st

from frontend import api_client as api
from frontend.ui import api_error, page_setup

page_setup("Generate Documents")

try:
    resumes = api.list_resumes()
    jobs = api.list_jobs(limit=200)
except Exception as exc:  # noqa: BLE001
    api_error(exc)
    st.stop()

if not resumes or not jobs:
    st.info("You need at least one resume and some stored jobs first.")
    st.stop()

resume = st.selectbox("Resume", resumes, format_func=lambda r: f"#{r['id']} {r['filename']}")
job = st.selectbox("Job", jobs,
                   format_func=lambda j: f"{j['title']} — {j['company_name']} ({j['source']})")
kind = st.radio("Document", ["cover_letter", "resume"], horizontal=True,
                format_func=lambda k: "Cover letter" if k == "cover_letter" else "Tailored resume")
tone = st.selectbox("Tone", ["professional", "enthusiastic", "concise"])

if st.button("Generate", type="primary"):
    try:
        with st.spinner("Generating…"):
            res = api.generate(resume["id"], job["id"], kind, tone)
        if res.get("note"):
            st.info(res["note"])
        st.subheader(res["title"])
        st.text_area("Output", res["text"], height=400)
        cols = st.columns(2)
        if res["docx_path"]:
            cols[0].success(f"DOCX saved: `{res['docx_path']}`")
        if res["pdf_path"]:
            cols[1].success(f"PDF saved: `{res['pdf_path']}`")
        for err in res.get("export_errors", []):
            st.warning(err)
    except Exception as exc:  # noqa: BLE001
        api_error(exc)
