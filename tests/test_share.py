"""C23 (D-042): 공유 링크. URL 쿼리로 열면 같은 필터·같은 값, 잘못된 값은 기본값.

건수 기대값은 앱 파일(csv/parquet)을 직접 읽어 만든다.
"""
import csv
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from src.share import parse_choice, parse_list, parse_years

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = str(ROOT / "streamlit_app.py")
APP_DIR = ROOT / "data" / "app"
CATS = ["Malfunction", "Injury", "Death", "Other/Unknown"]


def rows(name):
    with open(APP_DIR / name, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def open_with(page, **params):
    at = AppTest.from_file(SCRIPT, default_timeout=60)
    for k, v in params.items():
        at.query_params[k] = v
    at.run()
    at.switch_page(page)
    at.run()
    assert not at.exception, at.exception
    return at


def count(at):
    import re
    found = [int(m.group(1).replace(",", "")) for e in at.markdown
             for m in [re.search(r"조건에 맞는 보고 ([\d,]+)건", e.value)] if m]
    assert len(found) == 1
    return found[0]


# ---- 해석 규칙 단위 -------------------------------------------------------------

def test_parse_choice():
    assert parse_choice("PHL", ["NAY", "PHL"]) == "PHL"
    assert parse_choice("phl", ["NAY", "PHL"]) is None and parse_choice(None, ["NAY"]) is None


@pytest.mark.parametrize("value, expected", [
    ("Death,Injury", ["Injury", "Death"]),          # 순서는 범주 순서로
    (",", []), ("", []),                            # 빈 선택
    ("Injury,Bogus", None),                         # 하나라도 틀리면 전체 버림
    ("Injury,Injury", None),
    (None, None),
])
def test_parse_list(value, expected):
    assert parse_list(value, CATS) == expected


@pytest.mark.parametrize("a, b, expected", [
    ("2023", "2025", (2023, 2025)), ("2023", None, (2023, 2026)), (None, "2001", (2000, 2001)),
    ("2025", "2023", None), ("1990", "2025", None), ("x", "2025", None), (None, None, None),
])
def test_parse_years(a, b, expected):
    assert parse_years(a, b, 2000, 2026) == expected


# ---- 현황 ------------------------------------------------------------------

def test_status_link_restores_group_and_types():
    group = rows("nay_device_groups.csv")[0]["device_group"]
    at = open_with("views/status.py", group=group, types="Injury,Death")
    assert at.radio(key="code").value == "NAY"
    assert at.selectbox(key="device_group").value == group
    assert at.button_group(key="event_types").value == ["Injury", "Death"]
    assert any(f"기기 종류: **{group}**" in c.value for c in at.caption)
    assert dict(at.query_params) == {"group": group, "types": "Injury,Death"}


def test_status_link_phl():
    at = open_with("views/status.py", code="PHL")
    assert at.radio(key="code").value == "PHL"
    assert "2. PHL 사례 목록" in [s.value for s in at.subheader]


def test_status_invalid_values_fall_back_to_defaults():
    at = open_with("views/status.py", code="XYZ", group="없는 그룹", types="Injury,Bogus")
    assert at.radio(key="code").value == "NAY"
    assert at.selectbox(key="device_group").value == "전체"
    assert at.button_group(key="event_types").value == CATS
    assert dict(at.query_params) == {}  # 기본 상태는 쿼리를 비운다
    assert len(at.warning) == 0  # 위젯 기본값 + 세션 값 중복 경고 없음


def test_status_group_ignored_for_other_code():
    at = open_with("views/status.py", code="PHL", group="da Vinci Xi")
    assert at.radio(key="code").value == "PHL"
    assert dict(at.query_params) == {"code": "PHL"}


def test_status_state_change_updates_link():
    at = open_with("views/status.py")
    assert dict(at.query_params) == {}
    at.button_group(key="event_types").set_value(["Death"]).run()
    assert dict(at.query_params) == {"types": "Death"}
    assert any("types=Death" in c.value for c in at.code)
    at.button_group(key="event_types").set_value([]).run()
    assert dict(at.query_params) == {"types": ","}


# ---- 보고 탐색 ---------------------------------------------------------------

def test_explore_link_restores_all_filters_and_count():
    group = rows("nay_device_groups.csv")[0]["device_group"]
    problem = rows("nay_top_problems.csv")[0]["problem"]
    at = open_with("views/explore.py", **{"from": "2023", "to": "2025", "group": group,
                                          "types": "Malfunction,Injury", "problem": problem})
    assert at.slider(key="x_years_NAY").value == (2023, 2025)
    assert at.selectbox(key="x_group").value == group
    assert at.button_group(key="x_types_NAY").value == ["Malfunction", "Injury"]
    assert at.selectbox(key="x_problem_NAY").value == problem
    lst = pd.read_parquet(APP_DIR / "reports_list.parquet")
    m = ((lst["product_code"] == "NAY") & lst["year_received"].between(2023, 2025) & (lst["device_group"] == group)
         & lst["event_category"].isin(["Malfunction", "Injury"])
         & lst["problems"].str.split("; ").map(lambda ps: problem in ps))
    assert count(at) == int(m.sum())
    assert dict(at.query_params) == {"from": "2023", "to": "2025", "group": group,
                                     "types": "Malfunction,Injury", "problem": problem}


def test_explore_invalid_values_fall_back():
    at = open_with("views/explore.py", **{"from": "1990", "to": "2025", "problem": "Not A Problem",
                                          "group": "x", "types": "Bogus"})
    lst = pd.read_parquet(APP_DIR / "reports_list.parquet")
    nay = lst[lst["product_code"] == "NAY"]
    assert at.slider(key="x_years_NAY").value == (int(nay["year_received"].min()), int(nay["year_received"].max()))
    assert at.selectbox(key="x_problem_NAY").value is None
    assert at.selectbox(key="x_group").value == "전체"
    assert count(at) == len(nay)
    assert dict(at.query_params) == {}


def test_explore_phl_link():
    at = open_with("views/explore.py", code="PHL", types="Injury")
    assert at.radio(key="x_code").value == "PHL"
    expected = sum(1 for r in rows("phl_cases.csv") if r["event_type"] == "Injury")
    assert count(at) == expected


# ---- 리콜 ------------------------------------------------------------------

def test_recalls_link_code_and_invalid():
    at = open_with("views/recalls.py", code="PHL")
    assert at.radio(key="r_code").value == "PHL" and len(at.dataframe[0].value) == 3
    at = open_with("views/recalls.py", code="bad")
    assert at.radio(key="r_code").value == "NAY"
    assert dict(at.query_params) == {}

def test_explore_keyword_matches_snapshot_and_shows_evidence():
    keyword = "  InStRuMeNt  "
    at = open_with("views/explore.py", code="NAY", types="Injury", q=keyword)
    reports = pd.read_parquet(APP_DIR / "reports_list.parquet")
    candidates = reports[(reports.product_code == "NAY") & (reports.event_category == "Injury")]
    expected = candidates[candidates.text_head.map(lambda value: "instrument" in value.lower())]
    expected = expected.sort_values(["date_received", "mdr_report_key"], ascending=False)
    assert 0 < len(expected) < len(candidates)
    assert count(at) == len(expected)
    assert dict(at.query_params) == {"types": "Injury", "q": "InStRuMeNt"}
    table = at.dataframe[0].value
    assert table.mdr_report_key.tolist() == expected.head(1000).mdr_report_key.tolist()
    assert table["keyword_match"].str.contains("instrument", case=False, regex=False).all()


def test_explore_blank_keyword_preserves_list_and_reset_clears_query():
    at = open_with("views/explore.py", code="PHL")
    original = at.dataframe[0].value.copy()
    keyword = at.text_input(key="x_keyword_PHL")
    keyword.set_value("   ").run()
    pd.testing.assert_frame_equal(at.dataframe[0].value, original)
    assert dict(at.query_params) == {"code": "PHL"}
    at.text_input(key="x_keyword_PHL").set_value(".*").run()
    reports = pd.read_parquet(APP_DIR / "reports_list.parquet")
    assert count(at) == sum(".*" in value for value in reports.loc[reports.product_code == "PHL", "text_head"])
    next(button for button in at.button if button.key == "x_reset").click().run()
    assert at.text_input(key="x_keyword_PHL").value == ""
    assert dict(at.query_params) == {"code": "PHL"}
    pd.testing.assert_frame_equal(at.dataframe[0].value, original)


# ---- 국내 보유 현황 (C35): 기종·시도 링크 --------------------------------------------

def test_kr_link_restores_model_and_sido_and_survives_reload():
    kr = rows("kr_robot_holdings.csv")
    exp = [r for r in kr if r["model_code"] == "IS2000"]
    at = open_with("views/kr_holdings.py", model="IS2000")
    assert at.selectbox(key="kr_model").value == "IS2000" and at.selectbox(key="kr_sido").value == "전체"
    assert len(at.dataframe[-1].value) == len(exp)
    sido = exp[0]["sido"]
    at.selectbox(key="kr_sido").select(sido).run()
    assert dict(at.query_params) == {"model": "IS2000", "sido": sido}
    again = open_with("views/kr_holdings.py", **dict(at.query_params))  # 새로고침 = 같은 주소로 다시 열기
    assert len(again.dataframe[-1].value) == sum(1 for r in exp if r["sido"] == sido)
    again.button(key="kr_reset").click().run()
    assert again.selectbox(key="kr_model").value == "전체"
    assert again.selectbox(key="kr_sido").value == "전체"
    assert dict(again.query_params) == {}
    assert len(again.dataframe[-1].value) == len(kr)


def test_kr_invalid_values_fall_back_to_all():
    at = open_with("views/kr_holdings.py", model="NOPE", sido="화성")
    assert at.selectbox(key="kr_model").value == "전체" and at.selectbox(key="kr_sido").value == "전체"
    assert len(at.dataframe[-1].value) == 201
    assert dict(at.query_params) == {}
