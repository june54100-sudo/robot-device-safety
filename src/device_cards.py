"""C30 (D-054): 기기 그룹 설명 카드 — FDA 510(k) 기록 값 그대로 + 출처 링크.

510(k) 목록은 data/app/clearances_nay.csv(scripts/fetch_clearance_list.py). 그룹은 D-030 `device_group()`을
510(k) 기기명(device_name)에 그대로 적용한다. 용도·구성 문장은 만들지 않고 K 번호 링크의 FDA 문서로 보낸다.
"""
import json
from pathlib import Path

import pandas as pd

from src.aggregate import INSTRUMENT, UNKNOWN_MODEL, device_group

CARD_GROUPS = ["da Vinci Xi", "da Vinci Si", "da Vinci SP", "da Vinci X", "da Vinci S", "da Vinci 5",
               UNKNOWN_MODEL, INSTRUMENT]
PMN_URL = "https://www.accessdata.fda.gov/scripts/cdrh/cfdocs/cfpmn/pmn.cfm?ID={k}"
CFR_URL = "https://www.ecfr.gov/current/title-21/chapter-I/subchapter-H/part-876/subpart-B/section-876.1500"
CLASS_URL = "https://www.accessdata.fda.gov/scripts/cdrh/cfdocs/cfPCD/classification.cfm?ID=NAY"
OPENFDA_URL = "https://open.fda.gov/apis/device/510k/"
NOTICE = ("510(k)는 이미 판매 중인 기기와 실질적으로 동등하다는 FDA 결정이며, 안전성 판단이나 이 화면의 보고 수와의 "
          "관련을 뜻하지 않는다. 기기명으로 묶었으므로 실제 제품 구분과 다를 수 있다")
NONE_TEXT = ("이 규칙으로 연결된 510(k) 없음. 510(k)가 없다는 뜻이 아니다: 기기명에 모델명이 없는 510(k)는 "
             f"'{UNKNOWN_MODEL}' 카드에 들어간다")
DETAIL_NOTE = "다른 510(k)의 용도·구성은 K 번호 링크의 FDA 510(k) 기록과 요약 문서에서 본다(번역·요약하지 않음)"


def load_clearances(base: Path) -> tuple[pd.DataFrame, dict]:
    df = pd.read_csv(base / "clearances_nay.csv", dtype=str, keep_default_na=False)
    meta = json.loads((base / "clearances_nay_meta.json").read_text(encoding="utf-8"))
    return df.assign(device_group=df["device_name"].map(device_group)), meta


def group_clearances(df: pd.DataFrame, group: str) -> pd.DataFrame:
    rows = df[df["device_group"] == group]
    return rows.sort_values(["decision_date", "k_number"], ascending=[False, True], ignore_index=True)


def md_cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ") or "(없음)"


def card_markdown(df: pd.DataFrame, meta: dict, group: str) -> list[str]:
    """카드 본문(마크다운 문단 목록). 모든 문장에 출처 링크가 붙는다."""
    rows = group_clearances(df, group)
    out = [f"**제품코드 NAY 공통:** FDA 분류명 System, Surgical, Computer Controlled Instrument · 2등급 · "
           f"규정 [21 CFR 876.1500]({CFR_URL}) ([FDA 분류 기록]({CLASS_URL}))"]
    if rows.empty:
        out.append(f"**{group}:** {NONE_TEXT} ([openFDA 510(k)]({OPENFDA_URL}), 갱신 {meta['last_updated']})")
        return out
    out.append(f"**{group}에 연결된 510(k) {len(rows)}건** · 이 규칙으로 연결된 510(k) 중 첫 결정일 "
               f"{rows['decision_date'].min()}, 마지막 결정일 {rows['decision_date'].max()} "
               f"([openFDA 510(k)]({OPENFDA_URL}), 갱신 {meta['last_updated']})")
    table = ["| 결정일 | K 번호 | 기기명(원문) | 신청자(원문) |", "|---|---|---|---|"]
    table += [f"| {r.decision_date} | [{r.k_number}]({PMN_URL.format(k=r.k_number)}) | {md_cell(r.device_name)} "
              f"| {md_cell(r.applicant)} |" for r in rows.itertuples()]
    out.append("\n".join(table))
    return out


def show_roles(base: Path, group: str) -> None:
    """C36 (D-063): 공식 역할 원문(규정 정의 + 기종 최신 510(k) 사용 목적). 파일이 없으면 넘어간다."""
    import streamlit as st
    from src.official_roles import load_roles, roles_markdown
    try:
        roles, meta = load_roles(base)
    except Exception:
        return
    for part in roles_markdown(roles, meta, group):
        st.markdown(part)


def show_card(base: Path, group: str) -> None:
    import streamlit as st
    if group not in CARD_GROUPS:
        return
    try:
        df, meta = load_clearances(base)
    except Exception:
        return
    with st.expander(f"기기 설명 — {group} (FDA 510(k) 기록)", icon=":material/info:"):
        st.caption(NOTICE)
        show_roles(base, group)
        for part in card_markdown(df, meta, group):
            st.markdown(part)
        st.caption(DETAIL_NOTE)
