"""도입 검토 비교 페이지 (C46, D-077): NAY 기종 2~3개의 같은 항목을 나란히. 건수만, 추천·순위 없음.

값은 src/compare.py가 기존 앱 파일에서 그대로 가져온다. 검토 의견은 내려받은 Excel 파일에 직접 적는다.
"""
import os
from functools import partial

import streamlit as st

from src import compare as cp
from src.official_roles import IFU_NOTE, TRANSLATION_LABEL, quote
from src.report_xlsx import MIME
from src.ui_common import LOAD_ERROR, REPORT_ROUTE_ENV, app_dir, show_footer, show_notice, snapshot_date

INTRO = ("NAY 기종 2~3개를 골라 사용 목적 원문·510(k)·보고 수·문제 유형·연결 리콜·국내 보유 대수를 같은 행으로 "
         "나란히 보고, Excel로 내려받아 검토 의견을 적는다.")

st.title(cp.TITLE)
st.caption(INTRO)
show_notice()

try:
    inputs = cp.load_inputs(app_dir())
    options = cp.compare_groups(inputs)
except Exception:
    st.error(LOAD_ERROR)
    st.stop()

st.info(cp.FIXED_NOTE, icon=":material/balance:")
chosen = st.multiselect("비교할 기종", options, max_selections=cp.MAX_GROUPS, key="compare_groups",
                        placeholder="기종을 고르세요", help=cp.GROUP_NOTE)

if len(chosen) < cp.MIN_GROUPS:
    st.caption(cp.COUNT_HINT)
else:
    groups = cp.ordered(inputs, chosen)
    df = cp.table(inputs, groups, screen=True)
    st.table(df.set_index("항목"))
    st.caption(" · ".join([cp.GROUP_NOTE, cp.CLEAR_NOTE, cp.RECALL_NOTE, cp.KR_NOTE]))
    label = "비교표 내려받기 (Excel, 검토 의견 칸 포함)"
    help_ = "같은 표 + 오른쪽 '검토 의견' 열 + 종합 의견·작성자·작성일 칸. 의견은 받은 파일에 직접 적는다"
    if os.environ.get(REPORT_ROUTE_ENV) == "1":
        st.link_button(label, cp.compare_url(groups), icon=":material/download:", key="compare_xlsx", help=help_)
    else:
        snap = snapshot_date(inputs["data"]["meta"])
        st.download_button(label, data=partial(cp.build_compare, inputs, groups),
                           file_name=cp.compare_filename(groups, snap), mime=MIME, on_click="ignore",
                           icon=":material/download:", key="compare_xlsx", help=help_)
    st.subheader(cp.ROLE_SECTION)
    for item in cp.role_texts(inputs, groups):
        r = item["role"]
        with st.expander(item["group"] + (f" — {r['k_number']}" if r else "")):
            if r is None:
                st.markdown(cp.NO_ROLE)
            else:
                st.markdown(quote(r["text_en"]))
                st.markdown(f"{TRANSLATION_LABEL}: {r['text_ko']}")
                st.caption(f"출처: [{r['k_number']} 문서 PDF]({r['url']}) (결정일 {r['decision_date']}) · {IFU_NOTE}")

show_footer(inputs["data"]["meta"])
