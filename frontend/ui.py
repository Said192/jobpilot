"""Shared UI helpers for all Streamlit pages."""
from __future__ import annotations

import pathlib

import streamlit as st

ASSETS = pathlib.Path(__file__).resolve().parent.parent / "assets"
GRADIENT = "linear-gradient(90deg,#6D5EF6,#4F7BF7,#22C1E8)"


def page_setup(title: str) -> None:
    st.set_page_config(page_title=f"{title} · JobPilot",
                       page_icon=str(ASSETS / "logo_icon.svg"), layout="wide")
    icon = ASSETS / "logo_icon.svg"
    if icon.exists():
        st.sidebar.image(str(icon), width=56)
    st.sidebar.markdown("**JobPilot**  \n<small>AI JOB SEARCH AGENT</small>",
                        unsafe_allow_html=True)
    st.markdown(
        f"<h2 style='background:{GRADIENT};-webkit-background-clip:text;"
        f"-webkit-text-fill-color:transparent;display:inline-block'>{title}</h2>",
        unsafe_allow_html=True)


def api_error(exc: Exception) -> None:
    st.error(f"⚠️ {exc}")
    st.caption("Is the API running? Start it with: `uvicorn backend.main:app --reload`")


def score_badge(score: float) -> str:
    color = "#22c55e" if score >= 70 else "#f59e0b" if score >= 40 else "#ef4444"
    return (f"<span style='background:{color};color:#fff;border-radius:12px;"
            f"padding:2px 10px;font-weight:600'>{score:.0f}</span>")
