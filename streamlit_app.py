"""C5 빈 앱 화면: 제목 + 스냅샷 날짜만 보인다. 화면 기능 A–D는 C7에서 채운다.

data/app/ 의 미리 집계한 파일만 읽고, 실행 중 API는 부르지 않는다.
"""
import json
from pathlib import Path

import streamlit as st

APP_DIR = Path(__file__).resolve().parent / "data" / "app"


def load_meta() -> dict:
    return json.loads((APP_DIR / "meta.json").read_text(encoding="utf-8"))


meta = load_meta()
snap = meta["snapshot"]

st.set_page_config(page_title="로봇 의료기기 보고·리콜 현황", layout="wide")
st.title("로봇 의료기기 보고·리콜 현황")

fetched = max(v["fetched_at"] for v in snap.values())[:10]
event_updated = snap["event/NAY"]["last_updated"]
recall_updated = snap["recall/NAY"]["last_updated"]
st.caption(
    f"스냅샷 {fetched} 수집 · openFDA 갱신일: 이상사례 {event_updated}, 리콜 {recall_updated}"
)
