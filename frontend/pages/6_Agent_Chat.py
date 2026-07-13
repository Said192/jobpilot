import streamlit as st

from frontend import api_client as api
from frontend.ui import api_error, page_setup

page_setup("Agent")

TASKS = {
    "full_pipeline": "Full pipeline (match + analyze + resume + cover letter)",
    "match": "Match resume ↔ job",
    "analyze": "Analyze resume (ATS)",
    "write_resume": "Write tailored resume",
    "cover_letter": "Write cover letter",
    "company_research": "Company research",
    "interview_coach": "Interview coach",
    "career_advice": "Career advice",
    "search": "Live job search",
}

try:
    resumes = api.list_resumes()
    jobs = api.list_jobs(limit=200)
except Exception as exc:  # noqa: BLE001
    api_error(exc)
    st.stop()

task = st.selectbox("Task", list(TASKS), format_func=TASKS.get)
resume = st.selectbox("Resume (optional)", [None] + resumes,
                      format_func=lambda r: "—" if r is None else f"#{r['id']} {r['filename']}")
job = st.selectbox("Job (optional)", [None] + jobs,
                   format_func=lambda j: "—" if j is None else f"{j['title']} — {j['company_name']}")
query = st.text_input("Query / keywords (for search, research, advice)")

if st.button("Run agent", type="primary"):
    try:
        with st.spinner("Agent running…"):
            out = api.agent_run(task, resume["id"] if resume else None,
                                job["id"] if job else None, query)
        st.caption(f"Engine: `{out['engine']}` · steps: {' → '.join(out['steps'])}")
        if out["errors"]:
            st.warning(out["errors"])
        for key in ("match", "analysis", "company_research"):
            if out.get(key):
                st.subheader(key.replace("_", " ").title())
                st.json(out[key])
        for key in ("generated_resume", "cover_letter", "coaching", "advice"):
            if out.get(key):
                st.subheader(key.replace("_", " ").title())
                st.text_area(key, out[key], height=300, label_visibility="collapsed")
        if out.get("search_results"):
            st.subheader("Search results")
            st.dataframe(out["search_results"])
    except Exception as exc:  # noqa: BLE001
        api_error(exc)
