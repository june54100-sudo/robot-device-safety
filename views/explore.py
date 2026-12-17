"""보고 탐색 페이지 (C21, D-044): 조건으로 좁히기 → 보고 목록 → 한 건의 원문 앞부분과 MAUDE 링크.

data/app/reports_list.parquet(NAY·PHL)와 reports_list_ortho.parquet(OLO·HAW 로봇 보고, C44·D-073)를 읽는다
(1행 = 보고 1건, R1·R4 적용 후). 건수만 보이고 비율·순위 강조는 없다.
"""
import re

import pandas as pd
import streamlit as st

from src.device_cards import show_card as show_device_card

from src.labels_ko import DEVICE_NAME, EVENT_TYPE, PROBLEM, YES_NO, ko, ko_joined
from src.narratives import maude_url
from src import share
from src.reports_list import ALL, filter_reports, problem_options, table_key
from src.ui_common import CODES, HELP_DEVICE_GROUP, LOAD_ERROR, app_dir, show_footer, show_notice
from src.aggregate import CATEGORIES, DEVICE_ORDER
from src.aggregate_ortho import ORDER as PLATFORM_ORDER
from src.robot_platforms import NOT_ROBOT

TITLE = "보고 탐색"
ORTHO = ["OLO", "HAW"]  # D-073: 로봇 플랫폼 이름이 있는 보고만
EXPLORE_CODES = [*CODES, *ORTHO]
ORTHO_NAMES = {"OLO": "OLO — 정형외과 정위 기구 로봇", "HAW": "HAW — 신경외과 정위 기구 로봇"}
GROUP_LABEL = {"NAY": "기기 종류", "OLO": "로봇 플랫폼", "HAW": "로봇 플랫폼"}
ORTHO_NOTE = "로봇 플랫폼 이름이 있는 보고만 보인다. 로봇 아님·미분류 {n:,}건(내비게이션 장비 등)은 목록에 없다"
INTRO = "조건을 골라 보고를 좁히고, 한 건을 골라 보고자가 쓴 원문 앞부분과 FDA MAUDE 원문 링크를 본다."
MAX_ROWS = 1_000  # D-044: 목록은 앞 1,000행까지만 그린다
EMPTY_TYPES = "보고 유형을 하나 이상 고르세요."
NO_MATCH = "조건에 맞는 보고가 없습니다."
RESET_LABEL = "필터 초기화"
SELECT_HINT ="목록에서 행을 하나 고르면 아래에 상세가 보입니다."
TEXT_NOTE = "보고자가 쓴 영어 원문의 앞 300자(번역·요약 없음). 전체는 MAUDE 원문에서 본다"
NO_TEXT_DETAIL = "(원문 없음 — openFDA 데이터에 이 보고의 원문이 없다)"
NO_TEXT_NOTE = ("이 조건의 보고 중 원문이 없는 {n:,}건은 키워드로 찾을 수 없다"
                "(2026-07 말 FDA 보고 시스템(AEMS) 전환 이후 접수분에 많다)")


@st.cache_data(show_spinner=False)
def read_list(path: str, mtime: float) -> pd.DataFrame:
    return pd.read_parquet(path)


def load_list() -> tuple[pd.DataFrame, dict]:
    import json
    base = app_dir()
    frames = [read_list(str(path), path.stat().st_mtime)
              for path in (base / "reports_list.parquet", base / "reports_list_ortho.parquet")]
    meta = json.loads((base / "meta.json").read_text(encoding="utf-8"))
    meta["ortho"] = json.loads((base / "ortho_list_meta.json").read_text(encoding="utf-8"))["codes"]
    return pd.concat(frames, ignore_index=True), meta


def table_view(rows: pd.DataFrame, code: str) -> pd.DataFrame:
    view = pd.DataFrame({
        "date_received": rows["date_received"],
        "brand_name": rows["brand_name"],
        "event_category": [ko(c, EVENT_TYPE) for c in rows["event_category"]],
        "problems": [ko_joined(p, PROBLEM, "; ") for p in rows["problems"]],
        "summary_report_flag": [ko(str(f), YES_NO) for f in rows["summary_report_flag"]],
        "mdr_report_key": rows["mdr_report_key"],
    })
    if code in GROUP_LABEL:
        view.insert(2, "device_group", rows["device_group"].to_numpy())
    return view.reset_index(drop=True)


def show_detail(row: pd.Series, code: str) -> None:
    with st.container(border=True, key="card_report_detail"):
        st.markdown(f"**보고 상세 — MDR {row['mdr_report_key']}**")
        items = [("접수일", row["date_received"]), ("제품코드", code), ("브랜드명", row["brand_name"] or "(없음)")]
        if code in GROUP_LABEL:
            items.append((GROUP_LABEL[code], row["device_group"]))
        items += [("보고 유형", f"{ko(row['event_category'], EVENT_TYPE)} ({row['event_category']})"),
                  ("문제 유형", "; ".join(f"{ko(p, PROBLEM)} ({p})" if ko(p, PROBLEM) != p else p
                                         for p in row["problems"].split("; ") if p) or "(없음)"),
                  ("요약 보고", ko(str(row["summary_report_flag"]), YES_NO))]
        st.markdown("\n".join(f"- **{k}:** {v}" for k, v in items))
        st.caption(TEXT_NOTE)
        if row["text_head"]:
            st.text(row["text_head"])  # 원문은 마크다운으로 해석하지 않는다
        else:
            st.text(NO_TEXT_DETAIL)
        st.link_button("MAUDE 원문 보기", maude_url(row["mdr_report_key"], code), icon=":material/open_in_new:")


def reset_button(defaults: dict) -> None:
    """빈 결과일 때만: 이 제품코드의 필터를 처음 값으로 되돌린다(C27). 제품코드는 그대로."""
    def reset() -> None:
        for key, value in defaults.items():
            st.session_state[key] = value
    st.button(RESET_LABEL, on_click=reset, icon=":material/restart_alt:", key="x_reset")


def main() -> None:
    st.title(TITLE)
    show_notice()
    try:
        df_all, meta = load_list()
    except Exception:
        st.error(LOAD_ERROR)
        return
    st.caption(INTRO)
    devices = meta.get("devices", {})
    y_last = int(meta.get("y_last") or df_all["year_received"].max())

    # C23 공유 링크: 링크 값을 위젯 기본값으로(잘못된 값은 기본값). 다른 코드의 링크 값은 쓰지 않는다
    share.init("x_code", share.parse_choice(share.param("code"), EXPLORE_CODES), CODES[0])
    filters = st.container(key="card_explore_filters")
    code = filters.radio(
        "제품코드", EXPLORE_CODES, horizontal=True, key="x_code",
        format_func=lambda c: f"{c} — {ko(devices[c]['device_name'], DEVICE_NAME)}" if c in devices
        else ORTHO_NAMES.get(c, c),
    )
    df = df_all[df_all["product_code"] == code]
    y_min, y_max = int(df["year_received"].min()), int(df["year_received"].max())
    linked = (share.param("code") or CODES[0]) == code
    q = (lambda v: v) if linked else (lambda v: None)
    group_options = [ALL]
    group_key = "x_group" if code == "NAY" else f"x_group_{code}"
    if code in GROUP_LABEL:
        present = set(df["device_group"])
        order = DEVICE_ORDER if code == "NAY" else [p for p in PLATFORM_ORDER if p != NOT_ROBOT]
        group_options += [g for g in order if g in present]
    problems = problem_options(df)
    share.init(f"x_years_{code}", q(share.parse_years(share.param("from"), share.param("to"), y_min, y_max)),
               (y_min, y_max))
    if code in GROUP_LABEL:
        share.init(group_key, q(share.parse_choice(share.param("group"), group_options)), ALL)
    share.init(f"x_types_{code}", q(share.parse_list(share.param("types"), CATEGORIES)), list(CATEGORIES))
    share.init(f"x_problem_{code}", q(share.parse_choice(share.param("problem"), problems)), None)
    keyword_key = f"x_keyword_{code}"
    share.init(keyword_key, q(share.param("q")), "")

    # 모바일에서 결과를 먼저 보이게: 검색창과 결과 건수를 위에, 나머지 조건은 접는 칸에(적용 중이면 펼침)
    state = st.session_state
    active = sum([
        tuple(state[f"x_years_{code}"]) != (y_min, y_max),
        code in GROUP_LABEL and state[group_key] != ALL,
        list(state[f"x_types_{code}"] or []) != list(CATEGORIES),
        state[f"x_problem_{code}"] is not None,
    ])
    with filters:
        keyword = st.text_input(
            "원문 키워드", key=keyword_key, placeholder="예: instrument",
            help="보고자가 쓴 영어 원문의 앞 300자에서 대소문자를 구분하지 않고 입력한 문자열을 찾습니다. "
                 "원문이 없는 보고는 찾지 못합니다.",
        ).strip()
        count_slot = st.container()
        label = f"세부 필터 (접수 연도·{GROUP_LABEL[code]}·보고 유형·문제 유형)" if code in GROUP_LABEL \
            else "세부 필터 (접수 연도·보고 유형·문제 유형)"
        if active:
            label += f" · {active}개 적용 중"
        with st.expander(label, expanded=bool(active), icon=":material/tune:"):
            year_column, group_column = st.columns(2, gap="medium") if code in GROUP_LABEL else (st, None)
            years = year_column.slider("접수 연도(date_received)", y_min, y_max, key=f"x_years_{code}") \
                if y_min < y_max else (y_min, y_max)
            group = ALL
            if group_column is not None:
                group = group_column.selectbox(
                    "기기 종류 (브랜드명으로 묶음, 제조사 아님)" if code == "NAY"
                    else "로봇 플랫폼 (브랜드명의 플랫폼 이름, 제조사 확인 아님)", group_options, key=group_key,
                    help=HELP_DEVICE_GROUP if code == "NAY" else
                    "보고서 브랜드명에 있는 로봇 플랫폼 이름으로 묶었다. 두 플랫폼 이름이 함께 있으면 '복수 표기'")
            types = st.pills("보고 유형(event_type)", CATEGORIES, selection_mode="multi",
                             key=f"x_types_{code}", format_func=lambda c: ko(c, EVENT_TYPE))
            problem = st.selectbox(
                "문제 유형", problems, index=None, key=f"x_problem_{code}",
                placeholder="전체 (하나를 고르면 그 문제 유형이 적힌 보고만)",
                format_func=lambda p: f"{ko(p, PROBLEM)} ({p})" if ko(p, PROBLEM) != p else p,
            )
    years = tuple(int(y) for y in years)
    picked_types = [c for c in CATEGORIES if c in (types or [])]
    if group != ALL and code == "NAY":
        show_device_card(app_dir(), group)  # C30 (D-054)
    share.show_share(share.sync({
        "code": None if code == CODES[0] else code,
        "from": None if years[0] == y_min else years[0],
        "to": None if years[1] == y_max else years[1],
        "group": None if group == ALL else group,
        "types": None if picked_types == CATEGORIES else share.encode_list(picked_types) or share.SEP,
        "problem": problem,
        "q": keyword,
    }))
    defaults = {f"x_years_{code}": (y_min, y_max), f"x_types_{code}": list(CATEGORIES), f"x_problem_{code}": None}
    defaults[keyword_key] = ""
    if code in GROUP_LABEL:
        defaults[group_key] = ALL
    if not types:
        with count_slot:
            st.info(EMPTY_TYPES)
            reset_button(defaults)
        show_footer(meta)
        return

    found = filter_reports(df, years, group, list(types), problem)
    pattern = re.compile(re.escape(keyword), re.IGNORECASE) if keyword else None
    no_text = int((found["text_head"].fillna("") == "").sum()) if pattern else 0
    if pattern:
        found = found[found["text_head"].str.contains(pattern, na=False)]
    n = len(found)
    count_slot.markdown(f"**조건에 맞는 보고 {n:,}건**")
    notes = []
    if code in ORTHO:
        notes.append(ORTHO_NOTE.format(n=meta["ortho"][code]["not_robot"]))
    if years[1] == y_last:
        notes.append(f"{y_last}년은 부분 연도(스냅샷까지)")
    if no_text:
        notes.append(NO_TEXT_NOTE.format(n=no_text))
    if n > MAX_ROWS:
        notes.append(f"목록에는 접수일이 최근인 {MAX_ROWS:,}건만 보인다. 조건을 좁히면 나머지도 볼 수 있다")
    if notes:
        count_slot.caption(" · ".join(notes))
    if n == 0:
        with count_slot:
            st.info(NO_MATCH)
            reset_button(defaults)
        show_footer(meta)
        return

    shown = found.head(MAX_ROWS).reset_index(drop=True)
    table = table_view(shown, code)
    if pattern:
        evidence = []
        for original in shown["text_head"]:
            match = pattern.search(original)
            start, end = match.span()
            evidence.append(f"{original[max(0, start - 30):start]}【{match[0]}】{original[end:end + 30]}")
        table["keyword_match"] = evidence
    event = st.dataframe(
        table, hide_index=True, width="stretch", height=420,
        on_select="rerun", selection_mode="single-row",
        key=table_key(code, years, group, picked_types, problem, keyword),
        column_config={
            "date_received": st.column_config.TextColumn("접수일", width=95),
            "brand_name": st.column_config.TextColumn("브랜드명", width="medium"),
            "device_group": st.column_config.TextColumn("기기 종류", width=130),
            "event_category": st.column_config.TextColumn("보고 유형", width=80),
            "problems": st.column_config.TextColumn("문제 유형", width="medium"),
            "summary_report_flag": st.column_config.TextColumn("요약 보고", width=70),
            "mdr_report_key": st.column_config.TextColumn("MDR 번호", width=95),
            "keyword_match": st.column_config.TextColumn("원문 일치 구절", width="large"),
        },
    )
    picked = event.selection.rows if event is not None and hasattr(event, "selection") else []
    if picked:
        show_detail(shown.iloc[picked[0]], code)
    else:
        st.caption(SELECT_HINT)
    st.caption("문제 유형 한국어는 참고 번역이며 FDA 공식 번역이 아니다. 필터와 상세에는 원문을 함께 보인다")
    show_footer(meta)


main()
