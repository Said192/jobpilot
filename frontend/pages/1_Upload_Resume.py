import streamlit as st

from frontend import api_client as api
from frontend.ui import api_error, page_setup

page_setup("Upload Resume")

uploaded = st.file_uploader("PDF, DOCX or TXT (max 5 MB)", type=["pdf", "docx", "txt"])
if uploaded and st.button("Parse & save", type="primary"):
    try:
        with st.spinner("Parsing…"):
            resume = api.upload_resume(uploaded.name, uploaded.getvalue())
        st.success(f"Saved resume #{resume['id']} — {resume['filename']}")
        st.json(resume["parsed"])
    except Exception as exc:  # noqa: BLE001
        api_error(exc)

st.divider()
st.subheader("Your resumes")
try:
    resumes = api.list_resumes()
    if not resumes:
        st.info("No resumes yet.")
    for r in resumes:
        with st.expander(f"#{r['id']} · {r['filename']} · {r['uploaded_at'][:10]}"):
            st.write("**Skills:**", ", ".join(r["parsed"].get("skills", [])) or "—")
            if st.button("Analyze (ATS check)", key=f"an{r['id']}"):
                a = api.analyze_resume(r["id"])
                st.metric("ATS score (heuristic)", f"{a['ats_score']}/100")
                st.write("**Strengths:**", a["strengths"])
                st.write("**Weaknesses:**", a["weaknesses"])
                if a["notes"]:
                    st.info(a["notes"])
except Exception as exc:  # noqa: BLE001
    api_error(exc)
