"""모든 페이지와 app.py(ASGI)가 함께 쓰는 것 (C20, D-042).

앱 파일 읽기, 고정 문구(PRD §5 원문), 스냅샷 날짜, Excel 리포트 경로·이름, 공통 스타일·출처 표기.
data/app/ 의 미리 집계한 파일만 읽고, 실행 중 API는 부르지 않는다.
테스트는 환경 변수 RDS_APP_DIR 로 다른 앱 파일 폴더를 줄 수 있다.
"""
import json
import os
from pathlib import Path

import pandas as pd
import streamlit as st

from src.labels_ko import ATTRIBUTION_KO

DEFAULT_APP_DIR = Path(__file__).resolve().parents[1] / "data" / "app"
CODES = ["NAY", "PHL"]

# 고정 문구 원문 (PRD §5)
NOTICE_SAFETY = (
    "안전성 판단 불가 — 이 도구는 FDA에 접수된 보고·리콜 건수만 보여 준다. "
    "보고 수는 발생률이 아니며 보고 관행 변화(예: 2025년 NAY 급증)를 반영할 수 있다."
)
NOTICE_EVENT_TYPE = "event_type은 보고자가 분류한 값이며 기기와의 인과관계를 뜻하지 않는다."
NOTICE_ASR = "2019년 6월 이전 요약 보고(ASR)는 MAUDE에 없다."
NOTICE_PHL = (
    "57건은 통계가 아니다. PHL은 요약 보고(VMSR) 대상 코드라 "
    "보고 1건이 여러 사건을 담을 수 있다."
)
REPORT_NOTICES = [NOTICE_SAFETY, NOTICE_EVENT_TYPE, NOTICE_ASR, NOTICE_PHL]  # 리포트 안내 시트 (D-037)
LOAD_ERROR = "앱 데이터 파일을 읽지 못해 화면을 그리지 않습니다."
ATTRIBUTION = "Data provided by the U.S. Food and Drug Administration (https://open.fda.gov)"  # PRD §9
TRANSLATION_NOTE = "문제 유형·리콜 원인·상태 등의 한국어는 이해를 돕는 참고 번역이며 FDA 공식 번역이 아니다"

# C27 (D-051): 화면에는 내부 결정 번호를 쓰지 않는다. 규칙 설명은 툴팁(help)과 '읽는 법·용어집'으로.
HELP_DEVICE_GROUP = ("보고서의 브랜드명(brand_name) 글자를 정해 둔 규칙으로 묶은 기기 종류. 제조사 구분이 아니다. "
                     "묶음 결과를 본 뒤 규칙을 고치지 않았다. 자세한 설명은 '읽는 법·용어집'")
HELP_RECALL_GROUP = ("리콜 제품 설명(원문)의 글자에서 찾은 기기 종류. 한 리콜이 여러 기기 종류에 걸릴 수 있고, "
                     "찾지 못하면 '연결 없음'. 자세한 설명은 '읽는 법·용어집'")

# C17b (D-043): ASGI 배포에서는 Excel을 서버 메모리(/media) 대신 app.py의 이 경로로 받는다.
REPORT_ROUTE_ENV = "RDS_REPORT_ROUTE"  # app.py(ASGI)가 1로 설정
REPORT_PATH = "/report.xlsx"
REPORT_HELP = "NAY·PHL 전 구역 표 + 규칙 + 고정 문구·출처. 한국어 열은 참고 번역, 원문 열 포함"

CSS = """
<style>
.stApp {
  --rds-ink: #142637;
  --rds-muted: #465c6d;
  --rds-accent: #08766d;
  --rds-edge: #d6e0e6;
  --rds-paper: #fff;
}
.block-container {max-width: 1240px; padding: 5.25rem clamp(1rem, 4vw, 3rem) 3rem;}
[data-testid="stHeader"] {
  background: var(--rds-paper);
  border-bottom: 1px solid var(--rds-edge);
}
[data-testid="stTopNavLink"] {border-radius: 8px; font-weight: 620; color: var(--rds-muted);}
[data-testid="stTopNavLink"][aria-current="page"] {background: #e3f2ef; color: #065f55;}
[data-testid="stTopNavLink"][aria-current="page"] [data-testid="stIconMaterial"] {color: #065f55;}
[data-testid="stTopNavLink"]:focus-visible,
[data-testid="stPageLink-NavLink"]:focus-visible {outline: 2px solid var(--rds-accent); outline-offset: -2px;}

.block-container h1 {
  font-size: clamp(2rem, 3.8vw, 3.15rem);
  font-weight: 760;
  letter-spacing: -0.042em;
  line-height: 1.17;
}
.block-container h2, .block-container h3 {font-weight: 720; letter-spacing: -0.028em;}
.block-container h3 {font-size: 1.22rem;}

.st-key-home_intro {
  background: linear-gradient(115deg, #102537 15%, #13384a 66%, #104c50);
  border-radius: 18px;
  padding: clamp(1.25rem, 4.5vw, 3.25rem);
}
.st-key-home_intro h1 {color: #f7fcff; max-width: 19ch; margin: 0; padding: 0;}
.st-key-home_intro [data-testid="stCaptionContainer"] {opacity: 1;}
.st-key-home_intro [data-testid="stCaptionContainer"] p {
  color: #edf8fc;
  font-size: clamp(0.95rem, 1.7vw, 1.08rem);
  line-height: 1.65;
  max-width: 62ch;
  margin: 0;
}
.st-key-home_intro h1, .st-key-home_intro p {word-break: keep-all; overflow-wrap: anywhere;}
.st-key-home_intro + [data-testid="stMarkdown"] {margin-bottom: 0.75rem;}

[class*="st-key-card_"] {
  background: var(--rds-paper);
  border: 1px solid var(--rds-edge);
  border-radius: 13px;
  padding: clamp(1rem, 2.1vw, 1.5rem);
  box-shadow: 0 2px 4px #14263706;
}
[class*="st-key-card_"] h3 {padding-top: 0;}
[class*="st-key-home_action_"] {
  background: var(--rds-paper);
  border: 1px solid var(--rds-edge);
  border-radius: 13px;
  padding: 0.7rem 0.85rem 0.85rem;
}
[class*="st-key-home_action_"]:focus-within,
[class*="st-key-home_action_"]:hover {border-color: #80bcb2;}
[class*="st-key-home_action_"] [data-testid="stPageLink-NavLink"] {
  color: var(--rds-ink);
  padding: 0.45rem 0.5rem;
}
[class*="st-key-home_action_"] [data-testid="stPageLink-NavLink"] p {
  font-size: 1.04rem;
  font-weight: 700;
}
[class*="st-key-home_action_"] [data-testid="stIconMaterial"] {color: var(--rds-accent);}
[class*="st-key-home_action_"] [data-testid="stCaptionContainer"] {padding: 0 0.5rem;}

.rds-notice {
  border: 1px solid #ecdbb5;
  border-left: 4px solid #b78017;
  background: #fff9ed;
  border-radius: 9px;
  padding: 0.85rem 1rem;
  margin: 0.4rem 0 0.75rem;
  line-height: 1.6;
  color: #352910;
}
.rds-notice strong {display: block; margin-bottom: 0.25rem;}
.rds-notice .rds-sub {font-size: 0.92rem; color: #594623;}
.rds-meta {color: var(--rds-muted); font-size: 0.88rem; line-height: 1.7; margin-bottom: 0.6rem;}
.rds-phl {
  border-left: 4px solid #6954af;
  background: #f1eef9;
  border-radius: 9px;
  padding: 0.7rem 1rem;
  margin-bottom: 0.6rem;
  line-height: 1.6;
}
[data-testid="stDataFrame"] {border-radius: 9px;}

@media (max-width: 640px) {
  .block-container {padding-top: 4.65rem;}
  .st-key-home_intro {border-radius: 14px;}
  .block-container [data-testid="stHorizontalBlock"]:has([class*="st-key-home_action_"]) {
    flex-direction: column;
  }
  .block-container [data-testid="stHorizontalBlock"]:has([class*="st-key-home_action_"]) > [data-testid="stColumn"] {
    width: 100% !important;
    flex: 1 1 auto !important;
  }
}
</style>
"""


def app_dir() -> Path:
    return Path(os.environ.get("RDS_APP_DIR", DEFAULT_APP_DIR))


def load_data(base: Path) -> dict:
    """앱 파일을 모두 읽는다. 하나라도 없거나 깨지면 예외."""
    read = lambda name: pd.read_csv(base / name, dtype=str, keep_default_na=False)
    return {
        "meta": json.loads((base / "meta.json").read_text(encoding="utf-8")),
        "yearly": read("nay_yearly.csv"),
        "top": read("nay_top_problems.csv"),
        "causes": read("nay_recall_causes.csv"),
        "recalls": read("recalls_table.csv"),
        "phl": read("phl_cases.csv"),
        "problem_year": read("nay_problem_year.csv"),
        "event_lag": read("nay_event_lag.csv"),
        "device_groups": read("nay_device_groups.csv"),
        "recall_timeline": read("nay_recall_timeline.csv"),
        "narratives": read("nay_narrative_groups.csv"),
        "group_yearly": read("nay_group_yearly.csv"),
        "group_top": read("nay_group_top_problems.csv"),
        "group_problem_year": read("nay_group_problem_year.csv"),
        "group_event_lag": read("nay_group_event_lag.csv"),
    }


def snapshot_date(meta: dict) -> str:
    return max(v["fetched_at"] for v in meta["snapshot"].values() if v.get("fetched_at"))[:10]


def recall_scope(rows, code: str, meta: dict) -> str:
    """리콜 목록이 무엇을 담고 있는지 한 줄로(C27). rows = 그 제품코드의 리콜 표 행."""
    dates = sorted(d for d in rows["event_date_initiated"] if d)
    span = f"개시일 {dates[0]} – {dates[-1]}" if dates else "개시일 없음"
    updated = meta.get("snapshot", {}).get(f"recall/{code}", {}).get("last_updated", "?")
    return (f"범위: openFDA 리콜 중 제품코드 {code}가 붙은 리콜 전부, 상태 무관(진행 중·완료·종료 포함) · "
            f"{span} · 고유 리콜 이벤트 {rows['res_event_number'].nunique():,}건 · 리콜 갱신일 {updated}. "
            "다른 제품코드로 등록된 리콜은 들어 있지 않다")


def report_filename(snapshot: str) -> str:
    return f"robot-device-safety_{snapshot}.xlsx"


def show_notice() -> None:
    """안전성 고지(노란 경고 박스). 모든 페이지 맨 위에 같은 문구로 보인다(D-042)."""
    st.markdown(
        f'<div class="rds-notice"><strong>⚠ {NOTICE_SAFETY}</strong>'
        f'<span class="rds-sub">{NOTICE_EVENT_TYPE}</span></div>',
        unsafe_allow_html=True,
    )


def show_footer(meta: dict | None = None) -> None:
    """출처 표기. 앱 파일의 문구(meta)가 있으면 그것을, 없으면 같은 원문 상수를 쓴다."""
    st.divider()
    st.caption(f"{ATTRIBUTION_KO} · {(meta or {}).get('attribution', ATTRIBUTION)}")
    st.caption(TRANSLATION_NOTE)
