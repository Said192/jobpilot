import streamlit as st

from frontend import api_client as api
from frontend.ui import api_error, page_setup

page_setup("Search Jobs")

try:
    src = api.sources()
except Exception as exc:  # noqa: BLE001
    api_error(exc)
    st.stop()

with st.form("search"):
    keywords = st.text_input("Keywords", placeholder="python, react, data…")
    col1, col2, col3 = st.columns(3)
    chosen = col1.multiselect("Sources", src["enabled"], default=src["enabled"])
    limit = col2.slider("Per source", 5, 100, 30)
    col3.caption("Disabled (need API key): " +
                 (", ".join(sorted(set(src["all"]) - set(src["enabled"]))) or "none"))
    go = st.form_submit_button("Fetch fresh jobs", type="primary")

if go:
    try:
        with st.spinner("Fetching from legal job sources…"):
            res = api.ingest({"keywords": keywords, "sources": chosen,
                              "limit_per_source": limit})
        st.success(f"Fetched {res['fetched']} · inserted {res['inserted']} new · "
                   f"skipped {res['duplicates']} duplicates")
        st.json(res["per_source"])
        if res["errors"]:
            st.warning(res["errors"])
    except Exception as exc:  # noqa: BLE001
        api_error(exc)

st.divider()
st.subheader("Browse stored jobs")
fcol1, fcol2, fcol3 = st.columns(3)
kw = fcol1.text_input("Filter title/description")
loc = fcol2.text_input("Location contains")
remote = fcol3.selectbox("Remote", ["Any", "Remote only", "On-site only"])
try:
    jobs = api.list_jobs(keywords=kw, location=loc,
                         remote=(True if remote == "Remote only"
                                 else False if remote == "On-site only" else None),
                         limit=100)
    st.caption(f"{len(jobs)} jobs")
    for j in jobs:
        title = f"**{j['title']}** — {j['company_name']} · {j['location']} · `{j['source']}`"
        st.markdown(title)
        if j["job_url"]:
            st.caption(j["job_url"])
except Exception as exc:  # noqa: BLE001
    api_error(exc)
