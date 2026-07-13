import streamlit as st

from frontend import api_client as api
from frontend.ui import api_error, page_setup, score_badge

page_setup("Matches")

try:
    resumes = api.list_resumes()
except Exception as exc:  # noqa: BLE001
    api_error(exc)
    st.stop()

if not resumes:
    st.info("Upload a resume first (page 1).")
    st.stop()

resume = st.selectbox("Resume", resumes,
                      format_func=lambda r: f"#{r['id']} {r['filename']}")
top_k = st.slider("Show top", 5, 50, 20)

if st.button("Score jobs against this resume", type="primary"):
    try:
        with st.spinner("Scoring…"):
            data = api.match(resume["id"], top_k=top_k)
        st.caption(f"Matching backend: `{data['backend']}`")
        if not data["results"]:
            st.info("No jobs stored yet — fetch some on the Search page.")
        for r in data["results"]:
            j = r["job"]
            c1, c2 = st.columns([1, 9])
            c1.markdown(score_badge(r["score"]), unsafe_allow_html=True)
            c2.markdown(f"**{j['title']}** — {j['company_name']} · {j['location']}")
            with c2.expander("Skills breakdown"):
                st.write("✅ Matched:", ", ".join(r["matched_skills"]) or "—")
                st.write("❌ Missing:", ", ".join(r["missing_skills"]) or "—")
                if j["job_url"]:
                    st.write(j["job_url"])
                if st.button("➕ Save to tracker", key=f"trk{j['id']}"):
                    api.create_application(j["id"], "wishlist", resume_id=resume["id"])
                    st.success("Saved to wishlist")
    except Exception as exc:  # noqa: BLE001
        api_error(exc)
