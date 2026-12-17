"""C44 (D-073): OLO·HAW 로봇 보고 목록·리콜 제품 파일, 보고 탐색·근거 부록 포함.

기대값은 C41·C42 집계 파일(ortho_platforms·ortho_yearly·ortho_top_problems·ortho_recalls)을 csv로 직접 읽어 만든다.
"""
import csv
import io
import json
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd
import pytest
from openpyxl import load_workbook
from streamlit.testing.v1 import AppTest

from src.evidence_appendix import Scope, build_appendix, load_inputs, select_records

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "data" / "app"
NOT_ROBOT, ALL_ROBOT = "로봇 아님·미분류", "로봇 전체"
COLUMNS = ["mdr_report_key", "product_code", "date_received", "year_received", "event_category", "device_group",
           "brand_name", "problems", "summary_report_flag", "text_head"]


def rows(name):
    with open(APP / name, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


LIST = pd.read_parquet(APP / "reports_list_ortho.parquet")
ORTHO_META = json.loads((APP / "ortho_meta.json").read_text(encoding="utf-8"))["codes"]
LIST_META = json.loads((APP / "ortho_list_meta.json").read_text(encoding="utf-8"))["codes"]
RECALLS, PRODUCTS = rows("ortho_recalls.csv"), rows("ortho_recall_products.csv")


# ---------- 파일 ----------
def test_list_columns_size_and_scope():
    assert list(LIST.columns) == COLUMNS
    assert LIST["mdr_report_key"].is_unique
    assert set(LIST["product_code"]) == {"OLO", "HAW"}
    assert (APP / "reports_list_ortho.parquet").stat().st_size < 10_000_000
    assert NOT_ROBOT not in set(LIST["device_group"])
    for code in ("OLO", "HAW"):
        assert (LIST["product_code"] == code).sum() == ORTHO_META[code]["robot"]
        assert LIST_META[code]["not_robot"] == ORTHO_META[code]["not_robot"]


@pytest.mark.parametrize("code", ["OLO", "HAW"])
def test_list_matches_platform_yearly_and_top(code):
    df = LIST[LIST["product_code"] == code]
    expected = {r["platform"]: int(r["n_reports"]) for r in rows("ortho_platforms.csv")
                if r["product_code"] == code and r["platform"] != NOT_ROBOT}
    assert df["device_group"].value_counts().to_dict() == expected
    yearly = {(int(r["year"]), r["event_category"]): int(r["n_reports"]) for r in rows("ortho_yearly.csv")
              if r["product_code"] == code and r["selection"] == ALL_ROBOT and int(r["n_reports"])}
    got = df.groupby(["year_received", "event_category"]).size()
    assert {(int(y), c): int(n) for (y, c), n in got.items()} == yearly
    counts = Counter(p for v in df["problems"] for p in v.split("; ") if p)
    for r in rows("ortho_top_problems.csv"):
        if r["product_code"] == code:
            assert counts[r["problem"]] == int(r["n_reports"]), r["problem"]


def test_recall_products_match_recall_events():
    by_event = defaultdict(list)
    for p in PRODUCTS:
        by_event[(p["product_code"], p["res_event_number"])].append(p)
    assert len(PRODUCTS) == len({p["product_res_number"] for p in PRODUCTS})
    for r in RECALLS:
        ps = by_event[(r["product_code"], r["res_event_number"])]
        assert len(ps) == int(r["n_products"])
        found = {x for p in ps for x in p["platforms"].split("; ")}
        linked = found - {NOT_ROBOT}
        assert set(r["platforms"].split("; ")) == (linked or {NOT_ROBOT})  # D-071 합집합 규칙
    assert sum(1 for p in PRODUCTS if p["product_code"] == "OLO") == 115
    assert sum(1 for p in PRODUCTS if p["product_code"] == "HAW") == 202
    assert all(len(p["product_description"]) <= 301 for p in PRODUCTS)
    assert "recalling_firm" not in PRODUCTS[0]


def test_existing_list_untouched():
    old = pd.read_parquet(APP / "reports_list.parquet", columns=["product_code"])
    assert set(old["product_code"]) == {"NAY", "PHL"}


# ---------- 근거 부록 ----------
@pytest.fixture(scope="module")
def inputs():
    return load_inputs(APP)


def test_appendix_haw_platform_scope(inputs):
    scope = Scope("HAW", 2015, 2026, "ROSA")
    reports, recalls = select_records(inputs, scope)
    exp = LIST[(LIST["product_code"] == "HAW") & (LIST["device_group"] == "ROSA")
               & LIST["year_received"].between(2015, 2026)]
    assert set(reports["mdr_report_key"]) == set(exp["mdr_report_key"])
    exp_rec = {r["res_event_number"] for r in RECALLS if r["product_code"] == "HAW"
               and "ROSA" in r["platforms"].split("; ") and r["event_date_initiated"]
               and 2015 <= int(r["event_date_initiated"][:4]) <= 2026}
    assert set(recalls["res_event_number"]) == exp_rec and exp_rec
    wb = load_workbook(io.BytesIO(build_appendix(inputs, scope)), read_only=True)
    method = dict((row[0], row[1]) for row in list(wb["조사 범위와 방법"].values)[1:])
    assert method["제품코드"] == "HAW" and method["기종"] == "ROSA"
    assert f"{LIST_META['HAW']['not_robot']:,}건" in method["로봇 아님·미분류 제외"]
    assert method["recall 원천 갱신일"] == LIST_META["HAW"]["recall_last_updated"]
    assert "SHA256 reports_list_ortho.parquet" in method and "SHA256 reports_list.parquet" not in method
    summary = list(wb["집계"].values)
    assert summary[1][2] == len(exp) and summary[2][2] == len(exp_rec)
    assert any(str(r[0]).startswith("문제 유형 순위 1") for r in summary)
    rec_rows = list(wb["리콜 근거 목록"].values)[1:]
    assert len(rec_rows) == len(exp_rec) and all(r[5] for r in rec_rows)  # 제품 설명 발췌 있음
    wb.close()


def test_appendix_olo_all_has_only_robot_recalls(inputs):
    _, recalls = select_records(inputs, Scope("OLO", 1900, 2100))
    exp = {r["res_event_number"] for r in RECALLS if r["product_code"] == "OLO" and r["platforms"] != NOT_ROBOT
           and r["event_date_initiated"]}
    assert set(recalls["res_event_number"]) == exp
    with pytest.raises(ValueError):
        select_records(inputs, Scope("OLO", 2020, 2025, "da Vinci Xi"))


def test_appendix_nay_unchanged_by_ortho_inputs(inputs):
    reports, recalls = select_records(inputs, Scope("NAY", 1900, 2100))
    meta = json.loads((APP / "meta.json").read_text(encoding="utf-8"))
    assert len(reports) == meta["totals"]["NAY"]["after_r1"]
    assert set(recalls["product_code"]) == {"NAY"}


# ---------- 보고 탐색 ----------
@pytest.fixture(scope="module")
def explore():
    at = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=60)
    at.run()
    at.switch_page("views/explore.py")
    at.run()
    assert not at.exception, at.exception
    return at


def count_text(at):
    return "\n".join(m.value for m in at.markdown)


@pytest.mark.parametrize("code", ["OLO", "HAW"])
def test_explore_ortho_code_counts(explore, code):
    explore.radio(key="x_code").set_value(code).run()
    assert not explore.exception, explore.exception
    assert f"조건에 맞는 보고 {ORTHO_META[code]['robot']:,}건" in count_text(explore)
    assert any(f"로봇 아님·미분류 {LIST_META[code]['not_robot']:,}건" in c.value for c in explore.caption)


def test_explore_haw_platform_filter(explore):
    explore.radio(key="x_code").set_value("HAW").run()
    sel = explore.selectbox(key="x_group_HAW")
    assert sel.options[0] == "전체" and "ROSA" in sel.options
    sel.set_value("ROSA").run()
    assert not explore.exception
    n = next(int(r["n_reports"]) for r in rows("ortho_platforms.csv")
             if r["product_code"] == "HAW" and r["platform"] == "ROSA")
    assert f"조건에 맞는 보고 {n:,}건" in count_text(explore)
    table = explore.dataframe[0].value
    assert set(table["device_group"]) == {"ROSA"}
    explore.radio(key="x_code").set_value("NAY").run()  # NAY 기본 화면은 그대로
    assert not explore.exception
    meta = json.loads((APP / "meta.json").read_text(encoding="utf-8"))
    assert f"조건에 맞는 보고 {meta['totals']['NAY']['after_r1']:,}건" in count_text(explore)


def test_appendix_page_ortho_counts(monkeypatch):
    monkeypatch.delenv("RDS_REPORT_ROUTE", raising=False)
    at = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=60).run()
    at.switch_page("views/appendix.py").run()
    for code in ("OLO", "HAW"):
        at.radio(key="a_code").set_value(code).run()
        assert not at.exception, at.exception
        n_rec = sum(1 for r in RECALLS if r["product_code"] == code and r["platforms"] != NOT_ROBOT)
        assert f"보고 {ORTHO_META[code]['robot']:,}건 · 리콜 사건 {n_rec:,}건" in count_text(at)
    at.selectbox(key="a_group_HAW").set_value("ROSA").run()
    n = len(LIST[(LIST["product_code"] == "HAW") & (LIST["device_group"] == "ROSA")])
    n_rec = sum(1 for r in RECALLS if r["product_code"] == "HAW" and "ROSA" in r["platforms"].split("; "))
    assert f"보고 {n:,}건 · 리콜 사건 {n_rec:,}건" in count_text(at)
