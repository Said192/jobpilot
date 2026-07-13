"""JobPilot Streamlit entrypoint — dashboard.

Run: streamlit run frontend/app.py
"""
from __future__ import annotations

import streamlit as st

from frontend import api_client as api
from frontend.ui import api_error, page_setup

page_setup("Dashboard")

try:
    info = api.health()
    st.success(f"API online · matcher: **{info['matcher_backend']}** · "
               f"LLM: **{info['llm_provider']}**")
except Exception as exc:  # noqa: BLE001
    api_error(exc)
    st.stop()

try:
    m = api.metrics()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Jobs in database", m["jobs_total"])
    c2.metric("Resumes", m["resumes"])
    apps = m["applications"]
    c3.metric("Applied", apps.get("applied", 0))
    c4.metric("Interviews", apps.get("interview", 0))

    st.subheader("Application funnel")
    st.bar_chart({k: [v] for k, v in apps.items()})

    if m["top_companies"]:
        st.subheader("Top companies by openings")
        st.table(m["top_companies"])
except Exception as exc:  # noqa: BLE001
    api_error(exc)

st.divider()
st.markdown(
    "**Get started:** 1️⃣ Upload a resume → 2️⃣ Search jobs → 3️⃣ View matches "
    "→ 4️⃣ Generate documents → 5️⃣ Track applications. Use the sidebar pages."
)
