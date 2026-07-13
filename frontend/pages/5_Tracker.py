import streamlit as st

from frontend import api_client as api
from frontend.ui import api_error, page_setup

page_setup("Application Tracker")

STATUSES = ["wishlist", "applied", "interview", "offer", "rejected"]

try:
    apps = api.applications()
except Exception as exc:  # noqa: BLE001
    api_error(exc)
    st.stop()

if not apps:
    st.info("Nothing tracked yet — save jobs from the Matches page.")
    st.stop()

cols = st.columns(len(STATUSES))
for col, status in zip(cols, STATUSES):
    col.markdown(f"### {status.title()}")
    for app in [a for a in apps if a["status"] == status]:
        with col.container(border=True):
            st.markdown(f"**{app['job_title']}**")
            st.caption(app["company_name"])
            new = st.selectbox("Move to", STATUSES, index=STATUSES.index(status),
                               key=f"mv{app['id']}", label_visibility="collapsed")
            if new != status:
                try:
                    api.update_application(app["id"], app["job_id"], new, app["notes"])
                    st.rerun()
                except Exception as exc:  # noqa: BLE001
                    api_error(exc)
