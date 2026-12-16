"""ASGI 진입점 (Vercel Python 런타임이 `app`을 찾는다). 화면 코드는 streamlit_app.py.

로컬: `uvicorn app:app --port 8501` 또는 `streamlit run streamlit_app.py`.
"""
from pathlib import Path

import streamlit as st

app = st.App(str(Path(__file__).resolve().parent / "streamlit_app.py"))
