"""제품코드와 기간으로 외부자료 검토 부록을 생성한다."""
from functools import partial
import os
from html import escape
from pathlib import Path

import streamlit as st

from src.evidence_appendix import (APPENDIX_CODES, APPENDIX_PATH, ORTHO, ORTHO_FILES, REVIEW_FIELDS,
                                   REVIEW_MAX_LENGTH, REVIEW_STATUSES, SOURCE_FILES, Scope, build_appendix,
                                   load_inputs, select_records)
from src.aggregate_ortho import ORDER as PLATFORM_ORDER
from src.report_xlsx import MIME
from src.reports_list import ALL
from src.ui_common import CODES, LOAD_ERROR, REPORT_ROUTE_ENV, app_dir, show_footer, show_notice
from src import share


@st.cache_data(show_spinner=False)
def cached_inputs(base: str, version: tuple) -> dict:
    return load_inputs(Path(base))


def review_download_form(scope: Scope) -> str:
    """입력 내용을 URL·공유 세션에 저장하지 않고 브라우저가 POST로 직접 보낸다."""
    hidden = "".join(f'<input type="hidden" name="{key}" value="{escape(str(value), quote=True)}">'
                     for key, value in vars(scope).items())
    fields = []
    for key, label in REVIEW_FIELDS:
        if key == "status":
            control = '<select name="status" id="review_status">' + "".join(
                f'<option>{value}</option>' for value in REVIEW_STATUSES) + '</select>'
        elif key in ("product", "author", "reviewer", "document"):
            control = f'<input id="review_{key}" name="{key}" type="text" maxlength="{REVIEW_MAX_LENGTH}">'
        else:
            control = f'<textarea id="review_{key}" name="{key}" rows="3" maxlength="{REVIEW_MAX_LENGTH}"></textarea>'
        fields.append(f'<div><label for="review_{key}">{label}</label>{control}</div>')
    script = (Path(__file__).resolve().parents[1] / "src" / "review_draft.js").read_text(encoding="utf-8")
    return f'''<style>
    .evidence-review-form {{font-family:inherit;color:inherit}}
    .evidence-review-fields {{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:18px}}
    .evidence-review-form label {{display:block;margin-bottom:6px;font-size:15px}}
    .evidence-review-form input:not([type=hidden]),.evidence-review-form textarea,.evidence-review-form select
      {{box-sizing:border-box;width:100%;padding:10px;border:1px solid #abbcc4;border-radius:6px;
        background:white;color:#142c39;font:inherit}}
    .evidence-review-form button {{margin-top:22px;padding:12px 18px;background:#087f79;color:white;
      border:0;border-radius:6px;font:inherit;cursor:pointer}}
    .evidence-review-form button[type=button] {{background:white;color:#142c39;border:1px solid #abbcc4;margin-left:12px}}
    </style>
    <form id="evidence-review-form" class="evidence-review-form" action="{APPENDIX_PATH}" method="post" target="_blank" accept-charset="UTF-8" autocomplete="off">
      {hidden}<div class="evidence-review-fields">{''.join(fields)}</div>
      <p data-draft-status role="status" aria-live="polite">이 브라우저에 자동 저장됩니다.</p>
      <button type="submit">검토 의견 포함해 부록 내려받기 (Excel)</button>
      <button type="button" data-export-draft>초안 파일 내려받기</button>
      <button type="button" data-open-draft>초안 파일 열기</button>
      <input type="file" data-import-draft accept=".json,application/json" hidden>
      <button type="button" data-clear-draft>저장된 의견 지우기</button>
    </form><script>{script}</script>'''


def show_review_download(inputs: dict, scope: Scope):
    st.subheader("검토 의견 작성")
    st.caption("아래 내용은 부록의 ‘검토 의견’ 시트에 포함됩니다. 근거 번호를 적으면 해당 보고·리콜과 연결해 검토할 수 있습니다. "
               "항목별 최대 3,000자이며 빈 항목도 내려받을 수 있습니다.")
    if os.environ.get(REPORT_ROUTE_ENV) == "1":
        st.caption("기기·기간별로 이 브라우저에 자동 저장합니다. 다른 기기에서 이어서 작성하려면 "
                   "‘초안 파일 내려받기’로 파일을 옮긴 뒤 ‘초안 파일 열기’를 누르세요. 초안 파일에는 입력한 의견이 담깁니다.")
        st.html(review_download_form(scope), unsafe_allow_javascript=True)
    else:
        review = {}
        for key, label in REVIEW_FIELDS:
            if key == "status":
                review[key] = st.selectbox(label, REVIEW_STATUSES, key="a_review_status")
            else:
                review[key] = st.text_area(label, max_chars=REVIEW_MAX_LENGTH, key=f"a_review_{key}")
        st.download_button("검토 의견 포함해 부록 내려받기 (Excel)", data=partial(build_appendix, inputs, scope, review),
                           file_name=f"evidence-appendix_{scope.code}_{scope.start}-{scope.end}.xlsx", mime=MIME,
                           on_click="ignore", icon=":material/download:")


def main():
    st.title("근거 부록 만들기")
    st.write("검토할 기기와 기간을 골라 보고·리콜 근거 목록과 집계를 Excel로 받으세요. "
             "자사 제품과의 관련성, 검토 의견과 승인 상태를 입력해 함께 담을 수 있습니다.")
    show_notice()
    base = app_dir()
    try:
        version = tuple((base / name).stat().st_mtime_ns for name in (*SOURCE_FILES, *ORTHO_FILES))
        inputs = cached_inputs(str(base), version)
    except Exception:
        st.error(LOAD_ERROR)
        return
    share.init("a_code", share.parse_choice(share.param("code"), list(APPENDIX_CODES)), CODES[0])
    code = st.radio("제품코드", APPENDIX_CODES, horizontal=True, key="a_code",
                    format_func=lambda c: f"{c} (로봇)" if c in ORTHO else c)
    reports = inputs["reports"]
    reports = reports[reports["product_code"] == code]
    group = ALL
    linked = (share.param("code") or CODES[0]) == code
    if code == "NAY":
        groups = [ALL, *sorted(set(reports["device_group"]))]
        share.init("a_group", share.parse_choice(share.param("group"), groups) if linked else None, ALL)
        group = st.selectbox("기종", groups, key="a_group")
    elif code in ORTHO:
        present = set(reports["device_group"])
        groups = [ALL, *[p for p in PLATFORM_ORDER if p in present]]
        share.init(f"a_group_{code}", share.parse_choice(share.param("group"), groups) if linked else None, ALL)
        group = st.selectbox("로봇 플랫폼", groups, key=f"a_group_{code}")
        meta = inputs["ortho_meta"][code]
        st.caption(f"{code}는 보고서 브랜드명에 로봇 플랫폼 이름이 있는 보고 {meta['robot']:,}건만 다룹니다. "
                   f"로봇 아님·미분류 {meta['not_robot']:,}건(내비게이션 장비 등)은 포함하지 않습니다.")
    # 리콜만 있는 연도도 기간으로 선택할 수 있어야 한다.
    rec = inputs["recalls"]
    rec = rec[rec["product_code"] == code]
    years = list(reports["year_received"].astype(int))
    years += [int(date[:4]) for date in rec["event_date_initiated"]]
    low, high = min(years), max(years)
    share.init(f"a_years_{code}", share.parse_years(share.param("from"), share.param("to"), low, high) if linked else None,
               (low, high))
    period = st.slider("조사 연도", low, high, key=f"a_years_{code}") if low < high else (low, high)
    share.sync({"code": code, "group": group if code != "PHL" else None, "from": str(period[0]), "to": str(period[1])})
    scope = Scope(code, *period, group)
    selected_reports, selected_recalls = select_records(inputs, scope)
    st.write(f"보고 {len(selected_reports):,}건 · 리콜 사건 {len(selected_recalls):,}건")
    if len(selected_reports) > 60_000:
        st.caption("전체 목록을 만드는 데 수 분이 걸릴 수 있습니다. 조사에 필요한 연도 범위를 선택하세요.")
    st.caption("보고는 FDA 접수일, 리콜은 개시일로 기간을 적용합니다. "
               "마지막 연도는 스냅샷까지 포함합니다. 기종은 브랜드·제품 설명의 글자로 연결합니다.")
    st.write("파일에는 조사 범위와 방법, 집계, 전체 보고 근거 목록, 리콜 근거 목록, 검토 의견이 들어갑니다. "
             "보고 목록은 60,000건마다 시트를 나눕니다.")
    st.caption("보고 원문은 앞 300자, 리콜 사유는 저장된 요약을 제공합니다.")
    if selected_reports.empty and selected_recalls.empty:
        st.info("선택 기간에 자료가 없습니다. 조사 결과 0건과 검색 범위를 기록한 부록을 만들 수 있습니다.")
    show_review_download(inputs, scope)
    show_footer()


main()
