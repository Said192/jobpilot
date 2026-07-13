import streamlit as st

from frontend import api_client as api
from frontend.ui import api_error, page_setup

page_setup("Documents Q&A (RAG)")

st.caption("Upload resumes, certificates or project docs, then ask questions about them.")

uploaded = st.file_uploader("Add a document", type=["pdf", "docx", "txt"])
if uploaded and st.button("Index document", type="primary"):
    try:
        res = api.rag_upload(uploaded.name, uploaded.getvalue())
        st.success(f"Indexed {res['chunks']} chunks (backend: {res['backend']})")
    except Exception as exc:  # noqa: BLE001
        api_error(exc)

st.divider()
question = st.text_input("Ask about your documents")
if question and st.button("Ask"):
    try:
        with st.spinner("Searching…"):
            res = api.rag_ask(question)
        st.markdown(res["answer"])
        if res["sources"]:
            st.caption("Sources: " + ", ".join(f"{s['name']} ({s['score']})"
                                               for s in res["sources"]))
    except Exception as exc:  # noqa: BLE001
        api_error(exc)
