"""C21 (D-044): 보고 탐색 목록 파일 data/app/reports_list.parquet.

기대값은 현황 화면이 쓰는 기존 앱 파일(csv/json)을 직접 읽어 만든다. 목록 파일을 다시 세어 같아야 한다.
"""
import csv
import json
from collections import Counter
from pathlib import Path

import pandas as pd
import pytest

from src.reports_list import COLUMNS, MAX_BYTES, build

ROOT = Path(__file__).resolve().parents[1]
APP_DIR = ROOT / "data" / "app"
LIST = APP_DIR / "reports_list.parquet"


def rows(name):
    with open(APP_DIR / name, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


@pytest.fixture(scope="module")
def lst():
    return pd.read_parquet(LIST)


# ---- 파일 규칙 -------------------------------------------------------------

def test_columns_exactly_as_registered(lst):
    assert list(lst.columns) == COLUMNS
    assert not {"manufacturer_norm", "manufacturer_raw", "date_of_event"} & set(lst.columns)


def test_size_under_limit():
    assert LIST.stat().st_size <= MAX_BYTES == 10_000_000


def test_one_row_per_report_and_totals(lst):
    meta = json.loads((APP_DIR / "meta.json").read_text(encoding="utf-8"))
    assert lst["mdr_report_key"].is_unique
    assert Counter(lst["product_code"]) == {c: v["after_r1"] for c, v in meta["totals"].items()}


def test_text_head_length_and_group_only_for_nay(lst):
    assert lst["text_head"].str.len().max() <= 301  # 300자 + '…'
    assert (lst.loc[lst["product_code"] == "PHL", "device_group"] == "").all()
    assert (lst.loc[lst["product_code"] == "NAY", "device_group"] != "").all()


# ---- 현황 집계와 일치 -----------------------------------------------------

def test_year_category_counts_equal_nay_yearly(lst):
    nay = lst[lst["product_code"] == "NAY"]
    got = Counter(zip(nay["year_received"].astype(str), nay["event_category"]))
    for r in rows("nay_yearly.csv"):
        assert got.get((r["year"], r["event_category"]), 0) == int(r["n_reports"]), r


def test_device_group_counts_equal_status_table(lst):
    got = Counter(lst.loc[lst["product_code"] == "NAY", "device_group"])
    for r in rows("nay_device_groups.csv"):
        assert got.get(r["device_group"], 0) == int(r["n_reports"]), r


def test_problem_counts_equal_top10(lst):
    nay = lst[lst["product_code"] == "NAY"]
    tokens = nay["problems"].str.split("; ")
    for r in rows("nay_top_problems.csv"):
        assert int(tokens.map(lambda ps: r["problem"] in ps).sum()) == int(r["n_reports"]), r


def test_phl_rows_equal_case_table(lst):
    phl = lst[lst["product_code"] == "PHL"]
    cases = rows("phl_cases.csv")
    key = lambda d, b, p, s: (d, b, p, s)
    got = sorted(key(r.date_received, r.brand_name, r.problems, str(r.summary_report_flag)) for r in phl.itertuples())
    exp = sorted(key(r["date_received"], r["brand_name"], r["problems"], r["summary_report_flag"]) for r in cases)
    assert got == exp


# ---- build 단위 (합성 데이터) ---------------------------------------------

def test_build_joins_sorts_and_truncates():
    events = pd.DataFrame({
        "mdr_report_key": ["1", "2", "3"], "product_code": ["NAY", "NAY", "PHL"],
        "date_received": pd.to_datetime(["2024-01-02", "2025-12-31", "2026-03-04"]).date,
        "year_received": [2024, 2025, 2026], "event_type": ["Injury", "No answer provided", "Death"],
        "brand_name": ["DA VINCI XI", None, "ReWalk"], "summary_report_flag": [False, True, False],
    })
    problems = pd.DataFrame({"mdr_report_key": ["1", "1", "1", "3"], "problem": ["Break", "Arcing", "Break", "Fall"]})
    texts = pd.DataFrame({"mdr_report_key": ["1", "2"], "text": ["x" * 400, None]})
    out = build(events, problems, texts).set_index("mdr_report_key")
    assert out.loc["1", "problems"] == "Arcing; Break"           # 중복 제거·사전순
    assert out.loc["2", "problems"] == "" and out.loc["2", "text_head"] == ""
    assert out.loc["1", "text_head"] == "x" * 300 + "…"
    assert out.loc["2", "event_category"] == "Other/Unknown"
    assert out.loc["1", "device_group"] == "da Vinci Xi" and out.loc["3", "device_group"] == ""
    assert out.loc["2", "date_received"] == "2025-12-31"
