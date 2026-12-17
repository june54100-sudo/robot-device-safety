"""제품코드와 기간으로 외부자료 검토 부록을 생성한다."""
from functools import partial
import os
from pathlib import Path

import streamlit as st

from src.evidence_appendix import SOURCE_FILES, Scope, appendix_url, build_appendix, load_inputs, select_records
from src.report_xlsx import MIME
from src.reports_list import ALL
from src.ui_common import CODES, LOAD_ERROR, REPORT_ROUTE_ENV, app_dir, show_footer, show_notice


@st.cache_data(show_spinner=False)
def cached_inputs(base: str, version: tuple) -> dict:
    return load_inputs(Path(base))


def main():
    st.title("근거 부록 만들기")
    st.write("검토할 기기와 기간을 골라 보고·리콜 근거 목록과 집계를 Excel로 받으세요. "
             "파일에서 자사 제품과의 관련성, 검토 의견과 승인 상태를 작성할 수 있습니다.")
    show_notice()
    base = app_dir()
    try:
        version = tuple((base / name).stat().st_mtime_ns for name in SOURCE_FILES)
        inputs = cached_inputs(str(base), version)
    except Exception:
        st.error(LOAD_ERROR)
        return
    code = st.radio("제품코드", CODES, horizontal=True, key="a_code")
    reports = inputs["reports"]
    reports = reports[reports["product_code"] == code]
    group = ALL
    if code == "NAY":
        group = st.selectbox("기종", [ALL, *sorted(set(reports["device_group"]))], key="a_group")
    # 리콜만 있는 연도도 기간으로 선택할 수 있어야 한다.
    rec = inputs["recalls"]
    rec = rec[rec["product_code"] == code]
    years = list(reports["year_received"].astype(int))
    years += [int(date[:4]) for date in rec["event_date_initiated"]]
    low, high = min(years), max(years)
    period = st.slider("조사 연도", low, high, (low, high), key=f"a_years_{code}") if low < high else (low, high)
    scope = Scope(code, *period, group)
    selected_reports, selected_recalls = select_records(inputs, scope)
    st.write(f"보고 {len(selected_reports):,}건 · 리콜 사건 {len(selected_recalls):,}건")
    if len(selected_reports) > 60_000:
        st.caption("전체 목록을 만드는 데 수 분이 걸릴 수 있습니다. 조사에 필요한 연도 범위를 선택하세요.")
    st.caption("보고는 FDA 접수일, 리콜은 개시일로 기간을 적용합니다. "
               "마지막 연도는 스냅샷까지 포함합니다. 기종은 브랜드·제품 설명의 글자로 연결합니다.")
    st.write("파일에는 조사 범위와 방법, 집계, 전체 보고 근거 목록, 리콜 근거 목록, 검토 의견이 들어갑니다. "
             "보고 목록은 60,000건마다 시트를 나눕니다.")
    st.caption("검토 의견은 내려받은 Excel에 작성하세요. 원문 링크와 근거 번호를 함께 보관할 수 있습니다. "
               "보고 원문은 앞 300자, 리콜 사유는 저장된 요약을 제공합니다.")
    if selected_reports.empty and selected_recalls.empty:
        st.info("선택 기간에 자료가 없습니다. 조사 결과 0건과 검색 범위를 기록한 부록을 만들 수 있습니다.")
    if os.environ.get(REPORT_ROUTE_ENV) == "1":
        st.link_button("근거 부록 내려받기 (Excel)", appendix_url(scope), icon=":material/download:")
    else:
        st.download_button("근거 부록 내려받기 (Excel)", data=partial(build_appendix, inputs, scope),
                           file_name=f"evidence-appendix_{code}_{period[0]}-{period[1]}.xlsx", mime=MIME,
                           on_click="ignore", icon=":material/download:")
    show_footer()


main()
