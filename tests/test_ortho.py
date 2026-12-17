"""C41 (D-069): OLO·HAW 집계 파일 불변식과 정형·신경 로봇 페이지.

기대값은 앱 코드를 거치지 않고 data/app/ortho_* 파일(그리고 있으면 data/processed)을 직접 읽어 만든다.
"""
import csv
import json
from collections import defaultdict
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "data" / "app"
PROC = ROOT / "data" / "processed"
NOT_ROBOT, MULTIPLE, ALL_ROBOT = "로봇 아님·미분류", "복수 표기", "로봇 전체"


def rows(name):
    with open(APP / name, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


META = json.loads((APP / "ortho_meta.json").read_text(encoding="utf-8"))
PLATFORMS, YEARLY, TOP = rows("ortho_platforms.csv"), rows("ortho_yearly.csv"), rows("ortho_top_problems.csv")


@pytest.mark.parametrize("code", ["OLO", "HAW"])
def test_platform_rows_sum_to_code_total_and_split(code):
    m = META["codes"][code]
    p = {r["platform"]: int(r["n_reports"]) for r in PLATFORMS if r["product_code"] == code}
    assert sum(p.values()) == m["events"]
    assert p.get(NOT_ROBOT, 0) == m["not_robot"]
    assert m["robot"] + m["not_robot"] == m["events"]
    assert p.get(MULTIPLE, 0) == m["multiple"]
    assert all(v > 0 for v in p.values())  # 0건 행은 쓰지 않는다


@pytest.mark.parametrize("code", ["OLO", "HAW"])
def test_yearly_matches_platform_counts(code):
    sums = defaultdict(int)
    years = defaultdict(set)
    for r in YEARLY:
        if r["product_code"] == code:
            sums[r["selection"]] += int(r["n_reports"])
            years[r["selection"]].add(int(r["year"]))
    assert sums[ALL_ROBOT] == META["codes"][code]["robot"]
    p = {r["platform"]: int(r["n_reports"]) for r in PLATFORMS if r["product_code"] == code}
    named = {k: v for k, v in p.items() if k not in (NOT_ROBOT, MULTIPLE)}
    assert {k: v for k, v in sums.items() if k != ALL_ROBOT} == named  # 복수 표기·미분류는 플랫폼별 추이에 없음
    full = years[ALL_ROBOT]
    assert max(full) == META["y_last"] and full == set(range(min(full), max(full) + 1))
    assert all(y == full for y in years.values())  # 빈 칸 0으로 같은 연도 범위


def test_partial_year_flag_only_on_last_year():
    for r in YEARLY:
        assert (r["is_partial_year"] == "True") == (int(r["year"]) == META["y_last"])


@pytest.mark.parametrize("code", ["OLO", "HAW"])
def test_top_problems_rank_and_ties(code):
    t = [(int(r["rank"]), int(r["n_reports"])) for r in TOP if r["product_code"] == code]
    assert t and all(rank <= 10 for rank, _ in t)
    counts = [n for _, n in t]
    assert counts == sorted(counts, reverse=True)
    for rank, n in t:  # 경쟁 순위: rank = 1 + 자기보다 많은 행 수
        assert rank == 1 + sum(c > n for c in counts)


@pytest.mark.skipif(not (PROC / "events_ortho.parquet").exists(), reason="data/processed 없음(Git 밖)")
def test_files_match_processed_events():
    import pandas as pd
    ev = pd.read_parquet(PROC / "events_ortho.parquet", columns=["product_code", "platform", "mdr_report_key"])
    pr = pd.read_parquet(PROC / "event_problems_ortho.parquet")
    for code in ("OLO", "HAW"):
        e = ev[ev["product_code"] == code]
        expected = e["platform"].value_counts().to_dict()
        got = {r["platform"]: int(r["n_reports"]) for r in PLATFORMS if r["product_code"] == code}
        assert got == expected
        robot = set(e.loc[e["platform"] != NOT_ROBOT, "mdr_report_key"])
        p = pr[(pr["product_code"] == code) & pr["mdr_report_key"].isin(robot)]
        first = p.groupby("problem")["mdr_report_key"].nunique().sort_values(ascending=False)
        top1 = [r for r in TOP if r["product_code"] == code and r["rank"] == "1"]
        assert int(top1[0]["n_reports"]) == int(first.iloc[0])


def test_existing_app_files_untouched_by_ortho_aggregate():
    """D-069: ortho 집계는 새 파일만 쓴다. meta.json의 코드는 NAY·PHL 그대로."""
    meta = json.loads((APP / "meta.json").read_text(encoding="utf-8"))
    assert set(meta["totals"]) == {"NAY", "PHL"}


@pytest.fixture(scope="module")
def page():
    at = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=60)
    at.run()
    at.switch_page("views/ortho.py")
    at.run()
    assert not at.exception, at.exception
    return at


def test_page_shows_summary_with_not_robot_count(page):
    text = "\n".join(e.value for e in page.markdown)
    m = META["codes"]["OLO"]
    assert page.radio(key="ortho_code").value == "OLO"
    assert f"로봇 플랫폼 이름이 있는 보고 **{m['robot']:,}건**" in text
    assert f"로봇 아님·미분류 **{m['not_robot']:,}건**" in text
    assert len(page.get("metric")) == 0


def test_page_switch_to_haw_and_platform(page):
    page.radio(key="ortho_code").set_value("HAW").run()
    assert not page.exception
    m = META["codes"]["HAW"]
    assert f"**{m['robot']:,}건**" in "\n".join(e.value for e in page.markdown)
    sel = page.selectbox(key="ortho_platform_HAW")
    assert sel.value == ALL_ROBOT and "ROSA" in sel.options
    sel.set_value("ROSA").run()
    assert not page.exception
    assert any("선택: ROSA" in c.value for c in page.caption)
