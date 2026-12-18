"""기기 구조 페이지 (C45, D-075): NAY 수술로봇 일반 구성 5부위 개념도 + 역할(FDA 원문) + 부위 키워드 → 보고 탐색.

건수는 보고 탐색 키워드 검색과 같은 조건으로 data/app/reports_list.parquet에서 센다.
"""
import pandas as pd
import streamlit as st

from src import device_structure as ds
from src import share
from src.ui_common import LOAD_ERROR, app_dir, show_footer, show_notice

TITLE = "기기 구조"
INTRO = ("수술로봇(NAY)의 일반적인 구성을 개념도로 보고, 부위를 눌러 FDA 문서의 역할 설명과 "
         "그 부위가 원문에 나온 보고로 이어 간다.")


@st.cache_data(show_spinner=False)
def read_list(path: str, mtime: float) -> pd.DataFrame:
    return pd.read_parquet(path, columns=["product_code", "problems", "text_head"])


@st.cache_data(show_spinner=False)
def stats_for(path: str, mtime: float, base: str) -> list[dict]:
    return ds.part_stats(read_list(path, mtime), base)


def explore_base() -> str:
    """보고 탐색 주소. 브라우저 주소를 알면 같은 사이트의 /explore, 모르면(테스트 등) 상대 경로."""
    url = st.context.url or ""
    if "://" in url:
        scheme, rest = url.split("://", 1)
        return f"{scheme}://{rest.split('/', 1)[0]}/explore"
    return "explore"


st.title(TITLE)
st.caption(INTRO)
show_notice()

path = app_dir() / "reports_list.parquet"
try:
    stats = stats_for(str(path), path.stat().st_mtime, explore_base())
except (OSError, ValueError, KeyError):
    st.error(LOAD_ERROR)
    st.stop()

part = share.parse_choice(share.param("part"), ds.KEYS) or ds.KEYS[0]
st.info(ds.NOT_REAL_SHAPE, icon=":material/view_in_ar:")
st.iframe(ds.scene_html(stats, part), height="content")

st.subheader("부위별 보고 연결")
st.caption(ds.NOT_CAUSE)
table = pd.DataFrame([{"part": s["name"], "keyword": s["keyword"], "count": s["count"],
                       "top": " · ".join(f"{t['ko']} {t['n']:,}" for t in s["top"][:3]), "link": s["href"]}
                      for s in stats])
st.dataframe(table, hide_index=True, width="stretch", column_config={
    "part": st.column_config.TextColumn("부위"),
    "keyword": st.column_config.TextColumn("원문 키워드"),
    "count": st.column_config.NumberColumn("보고 수", format="localized"),
    "top": st.column_config.TextColumn("자주 보고된 문제 유형(상위 3)", width="large"),
    "link": st.column_config.LinkColumn("보고 탐색", display_text="열기"),
})
st.caption(ds.KEYWORD_LIMIT)
st.caption(f"역할 설명 출처: [{ds.SOURCE_LABEL}]({ds.SOURCE_URL}) · {ds.TRANSLATION_NOTE}")
show_footer()
