"""홈 페이지 (C20, D-042): 이 앱이 무엇이고 어떤 데이터를 언제 받았는지, 어디로 가면 되는지.

숫자는 데이터 범위(코드별 보고 수·리콜 수)만 보인다. 질문(Q1–Q3)의 답이나 순위를 앞세우지 않는다(D-015).
"""
import pandas as pd
import streamlit as st

from src.labels_ko import DEVICE_NAME, ko
from src.ui_common import CODES, LOAD_ERROR, app_dir, load_data, show_footer, show_notice, snapshot_date

TITLE = "로봇 의료기기 안전정보"
INTRO = ("미국 FDA에 접수된 로봇 의료기기의 이상사례 보고(MAUDE)와 리콜을 한국어로 모아 보는 무료 앱입니다. "
         "규칙을 먼저 정하고 센 건수와, 그 근거가 되는 원문 링크를 함께 보여 줍니다.")
CAN = [
    "수술 로봇(NAY) 보고가 해마다 몇 건 접수됐는지, 어떤 문제 유형이 많이 보고됐는지 보기",
    "리콜이 어떤 원인으로 몇 번 있었는지 보고, 리콜 한 건의 제품 설명과 같은 기기 종류의 보고 수를 나란히 보기",
    "동력 외골격(PHL) 보고 57건을 한 건씩 보기",
    "조건(연도·기기 종류·보고 유형·문제 유형)으로 보고를 좁혀 한 건씩 원문 앞부분과 FDA 원문 링크 보기",
    "화면의 표를 Excel 하나로 내려받기",
]
CANNOT = [
    "기기나 회사가 안전한지 위험한지 판단하기",
    "사고가 일어나는 비율(발생률) 계산하기",
    "제조사끼리 비교하기",
    "오늘 접수된 보고 실시간으로 보기 (스냅샷 날짜까지의 데이터)",
]
SCOPE_COLUMNS = ["code", "device", "n_reports", "n_recalls", "event_updated", "recall_updated"]


def scope_table(data: dict) -> pd.DataFrame:
    """코드별 데이터 범위: 보고 수(R1 후), 리콜 이벤트 수(R5, 리콜 표 행 수), openFDA 갱신일."""
    meta = data["meta"]
    recalls = data["recalls"]
    rows = []
    for code in CODES:
        snap = meta["snapshot"]
        rows.append({
            "code": code,
            "device": ko(meta.get("devices", {}).get(code, {}).get("device_name", ""), DEVICE_NAME),
            "n_reports": int(meta["totals"][code]["after_r1"]),
            "n_recalls": int((recalls["product_code"] == code).sum()),
            "event_updated": (snap.get(f"event/{code}") or {}).get("last_updated") or "미상",
            "recall_updated": (snap.get(f"recall/{code}") or {}).get("last_updated") or "미상",
        })
    return pd.DataFrame(rows, columns=SCOPE_COLUMNS)


def main() -> None:
    st.title(TITLE)
    show_notice()
    try:
        data = load_data(app_dir())
    except Exception:
        st.error(LOAD_ERROR)
        return
    st.markdown(INTRO)

    st.subheader("데이터 범위")
    st.dataframe(
        scope_table(data),
        hide_index=True,
        width="stretch",
        column_config={
            "code": st.column_config.TextColumn("제품코드", width=80),
            "device": st.column_config.TextColumn("기기 종류", width="medium"),
            "n_reports": st.column_config.NumberColumn("이상사례 보고 수", format="localized"),
            "n_recalls": st.column_config.NumberColumn("리콜 이벤트 수", format="localized"),
            "event_updated": st.column_config.TextColumn("보고 openFDA 갱신일"),
            "recall_updated": st.column_config.TextColumn("리콜 openFDA 갱신일"),
        },
    )
    st.caption(f"스냅샷 {snapshot_date(data['meta'])} 수집. 보고 수는 같은 보고의 후속 보고를 1건으로 센 값(R1), "
               "리콜 수는 고유 리콜 이벤트 수(R5)")

    can, cannot = st.columns(2, gap="medium")
    with can:
        st.subheader("할 수 있는 것")
        st.markdown("\n".join(f"- {x}" for x in CAN))
    with cannot:
        st.subheader("할 수 없는 것")
        st.markdown("\n".join(f"- {x}" for x in CANNOT))

    st.subheader("어디로 갈까요")
    st.page_link("views/status.py", label="현황: 차트와 표로 보기", icon=":material/bar_chart:")
    st.page_link("views/explore.py", label="보고 탐색: 조건으로 좁혀 원문 보기", icon=":material/search:")
    st.page_link("views/recalls.py", label="리콜: 한 건씩 상세 보기", icon=":material/assignment_return:")
    st.page_link("views/kr_holdings.py", label="국내 보유 현황: 심평원 신고 기준 로봇수술기", icon=":material/local_hospital:")
    st.page_link("views/guide.py", label="읽는 법·용어집: 숫자를 읽기 전에", icon=":material/menu_book:")
    show_footer(data["meta"])


main()
