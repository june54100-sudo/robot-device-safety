"""C21 (D-044): 보고 탐색 페이지.

건수 기대값은 현황 화면이 쓰는 기존 앱 파일(csv/json)에서 만든다. 화면의 '조건에 맞는 보고 N건' = 현황 집계 값.
"""
import csv
import json
import os
import re
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from tests.test_app import FIXED

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = str(ROOT / "streamlit_app.py")
APP_DIR = ROOT / "data" / "app"
META = json.loads((APP_DIR / "meta.json").read_text(encoding="utf-8"))
MAUDE = "https://www.accessdata.fda.gov/scripts/cdrh/cfdocs/cfmaude/detail.cfm?mdrfoi__id={key}&pc={code}"


def rows(name):
    with open(APP_DIR / name, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def open_explore(app_dir=None):
    at = AppTest.from_file(SCRIPT, default_timeout=60)
    if app_dir is not None:
        os.environ["RDS_APP_DIR"] = str(app_dir)
    try:
        at.run()
        at.switch_page("views/explore.py")
        at.run()
    finally:
        os.environ.pop("RDS_APP_DIR", None)
    assert not at.exception, at.exception
    return at


def shown_count(at):
    found = [int(m.group(1).replace(",", "")) for e in at.markdown
             for m in [re.search(r"조건에 맞는 보고 ([\d,]+)건", e.value)] if m]
    assert len(found) == 1, [e.value for e in at.markdown]
    return found[0]


def table(at):
    assert len(at.dataframe) == 1
    return at.dataframe[0].value


def default_table_key(code):
    from src.aggregate import CATEGORIES
    from src.reports_list import ALL, table_key
    years = pd.read_parquet(APP_DIR / "reports_list.parquet", columns=["product_code", "year_received"])
    years = years.loc[years["product_code"] == code, "year_received"]
    return table_key(code, (int(years.min()), int(years.max())), ALL, list(CATEGORIES), None)


@pytest.fixture(scope="module")
def nay():
    return open_explore()


# ---- 기본 상태 ---------------------------------------------------------------

def test_default_is_nay_all_reports(nay):
    assert nay.radio(key="x_code").value == "NAY"
    assert shown_count(nay) == META["totals"]["NAY"]["after_r1"]
    assert len(table(nay)) == 1000  # D-044: 앞 1,000행만
    text = "\n".join(c.value for c in nay.caption)
    assert "1,000건만 보인다" in text and "부분 연도" in text


def test_notice_title_and_no_metric(nay):
    assert [t.value for t in nay.title] == ["보고 탐색"]
    assert all(n in nay.markdown[0].value for n in FIXED)
    assert len(nay.get("metric")) == 0


def test_list_is_newest_first(nay):
    df = table(nay)
    keys = list(zip(df["date_received"], df["mdr_report_key"]))
    assert keys == sorted(keys, reverse=True)
    assert list(df.columns) == ["date_received", "brand_name", "device_group", "event_category", "problems",
                                "summary_report_flag", "mdr_report_key"]


# ---- 필터 건수 = 현황 집계 -----------------------------------------------

def test_year_filter_equals_yearly_total():
    at = open_explore()
    at.slider(key="x_years_NAY").set_value((2025, 2025)).run()
    expected = sum(int(r["n_reports"]) for r in rows("nay_yearly.csv") if r["year"] == "2025")
    assert shown_count(at) == expected


@pytest.mark.parametrize("picked", [["Injury"], ["Death", "Other/Unknown"]])
def test_type_filter_equals_category_totals(picked):
    at = open_explore()
    at.button_group(key="x_types_NAY").set_value(picked).run()
    expected = sum(int(r["n_reports"]) for r in rows("nay_yearly.csv") if r["event_category"] in picked)
    assert shown_count(at) == expected


def test_group_filter_equals_device_table():
    at = open_explore()
    group = rows("nay_device_groups.csv")[0]
    at.selectbox(key="x_group").set_value(group["device_group"]).run()
    assert shown_count(at) == int(group["n_reports"])
    assert set(table(at)["device_group"]) == {group["device_group"]}


@pytest.mark.parametrize("rank", [0, 2])
def test_problem_filter_equals_top10(rank):
    top = rows("nay_top_problems.csv")[rank]
    at = open_explore()
    at.selectbox(key="x_problem_NAY").set_value(top["problem"]).run()
    assert shown_count(at) == int(top["n_reports"])


def test_combined_filters_match_independent_count():
    """연도·기기 종류·보고 유형·문제 유형을 함께: 목록 파일을 토큰 분리로 직접 센 값과 같다."""
    lst = pd.read_parquet(APP_DIR / "reports_list.parquet")
    group = rows("nay_device_groups.csv")[0]["device_group"]
    problem = rows("nay_top_problems.csv")[0]["problem"]
    m = ((lst["product_code"] == "NAY") & lst["year_received"].between(2023, 2025)
         & (lst["device_group"] == group) & lst["event_category"].isin(["Malfunction", "Injury"])
         & lst["problems"].str.split("; ").map(lambda ps: problem in ps))
    at = open_explore()
    at.slider(key="x_years_NAY").set_value((2023, 2025))
    at.selectbox(key="x_group").set_value(group)
    at.button_group(key="x_types_NAY").set_value(["Malfunction", "Injury"])
    at.selectbox(key="x_problem_NAY").set_value(problem).run()
    assert shown_count(at) == int(m.sum())


def test_empty_type_selection_shows_info_and_no_table():
    at = open_explore()
    at.button_group(key="x_types_NAY").set_value([]).run()
    assert len(at.dataframe) == 0 and len(at.info) == 1


# ---- PHL -------------------------------------------------------------------

def test_phl_lists_all_57_without_group_filter():
    at = open_explore()
    at.radio(key="x_code").set_value("PHL").run()
    assert shown_count(at) == 57 == len(rows("phl_cases.csv"))
    df = table(at)
    assert len(df) == 57 and "device_group" not in df.columns
    assert sorted(df["date_received"]) == sorted(r["date_received"] for r in rows("phl_cases.csv"))
    assert all(s.key != "x_group" for s in at.selectbox)


# ---- 상세 ------------------------------------------------------------------

def test_row_selection_shows_detail_text_and_maude_link():
    at = open_explore()
    first = table(at).iloc[0]
    at.session_state[default_table_key("NAY")] = {"selection": {"rows": [0], "columns": [], "cells": []}}
    at.run()
    assert any(f"보고 상세 — MDR {first['mdr_report_key']}" in m.value for m in at.markdown)
    lst = pd.read_parquet(APP_DIR / "reports_list.parquet").set_index("mdr_report_key")
    from views.explore import NO_TEXT_DETAIL
    text = lst.loc[first["mdr_report_key"], "text_head"] or NO_TEXT_DETAIL
    assert [t.value for t in at.text] == [text]
    links = at.get("link_button")
    assert [b.proto.url for b in links] == [MAUDE.format(key=first["mdr_report_key"], code="NAY")]


def test_c27_filter_change_does_not_carry_selection_to_another_report():
    """C27 (D-051): MDR 51483964를 고른 뒤 필터를 바꾸면, 같은 행 위치의 다른 보고 상세가 뜨면 안 된다.

    수정 전: 선택이 행 위치로만 남아 상세가 고르지 않은 보고(51441361, 파손)로 바뀌었다.
    """
    at = open_explore()
    t = table(at)
    k = int(t.index[t["mdr_report_key"] == "51483964"][0])
    at.session_state[default_table_key("NAY")] = {"selection": {"rows": [k], "columns": [], "cells": []}}
    at.run()
    assert any("보고 상세 — MDR 51483964" in m.value for m in at.markdown)
    at.selectbox(key="x_problem_NAY").set_value("Break").run()
    assert not at.exception, at.exception
    details = [m.value for m in at.markdown if "보고 상세 — MDR" in m.value]
    assert details == [], details  # 필터가 바뀌면 선택은 풀리고 안내 문구로 돌아간다
    assert "행을 하나 고르면" in "\n".join(c.value for c in at.caption)


def test_no_selection_shows_hint(nay):
    assert "행을 하나 고르면" in "\n".join(c.value for c in nay.caption)
    assert len(nay.get("link_button")) == 0


# ---- 오류 상태 ---------------------------------------------------------------

def test_missing_list_file_shows_one_error(tmp_path):
    (tmp_path / "meta.json").write_text(json.dumps(META), encoding="utf-8")
    at = open_explore(tmp_path)
    assert len(at.error) == 1 and len(at.dataframe) == 0


# ---- filter_reports 단위 -------------------------------------------------------

def test_problem_match_is_exact_token():
    from src.reports_list import filter_reports
    df = pd.DataFrame({"year_received": [2024] * 4, "event_category": ["Injury"] * 4, "device_group": ["g"] * 4,
                       "problems": ["Break", "Breakage", "Arcing; Break", "Fall (x)"],
                       "date_received": ["2024-01-01"] * 4, "mdr_report_key": ["1", "2", "3", "4"]})
    got = filter_reports(df, (2024, 2024), "전체", ["Injury"], "Break")
    assert sorted(got["mdr_report_key"]) == ["1", "3"]
    assert list(filter_reports(df, (2024, 2024), "전체", ["Injury"], "Fall (x)")["mdr_report_key"]) == ["4"]
    assert filter_reports(df, (2025, 2025), "전체", ["Injury"], None).empty


# ---- C25 (D-048): 문제 유형 참고 번역 보완 -------------------------------------

def _all_problems():
    df = pd.read_parquet(APP_DIR / "reports_list.parquet", columns=["problems"])
    return {p for v in df["problems"] for p in str(v).split("; ") if p}


def test_c25_every_problem_in_app_data_has_korean_label():
    from src.labels_ko import PROBLEM

    problems = _all_problems()
    assert len(problems) == 390
    assert sorted(problems - set(PROBLEM)) == []


def test_c25_korean_problem_labels_are_unique_and_translated():
    from src.labels_ko import PROBLEM

    labels = list(PROBLEM.values())
    assert len(labels) == len(set(labels))  # 목록 열은 한국어만 보이므로 서로 다른 원문이 같은 글자로 보이면 안 된다
    assert all(re.search(r"[가-힣]", v) for v in labels)


def test_c25_filter_options_and_list_show_korean(nay):
    from src.labels_ko import PROBLEM

    from src.reports_list import problem_options

    df = pd.read_parquet(APP_DIR / "reports_list.parquet")
    expected = [f"{PROBLEM[p]} ({p})" for p in problem_options(df[df["product_code"] == "NAY"])]
    box = [s for s in nay.selectbox if s.label == "문제 유형"][0]
    assert len(expected) == 389 and list(box.options) == expected
    korean = set(PROBLEM.values())
    for cell in table(nay)["problems"]:
        assert all(tok in korean for tok in str(cell).split("; ") if tok), cell
