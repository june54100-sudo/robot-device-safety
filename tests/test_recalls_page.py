"""C22 (D-045): 리콜 페이지. 리콜 표 = 현황 리콜 목록, 그룹 차트 값 = nay_group_yearly.csv 4범주 합."""
import csv
import json
import os
from collections import defaultdict
from pathlib import Path

import pyarrow as pa
import pytest
from streamlit.testing.v1 import AppTest

from tests.test_app import FIXED

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = str(ROOT / "streamlit_app.py")
APP_DIR = ROOT / "data" / "app"
NO_LINK = "연결 없음"


def rows(name):
    with open(APP_DIR / name, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def open_recalls(code=None, app_dir=None):
    at = AppTest.from_file(SCRIPT, default_timeout=60)
    if app_dir is not None:
        os.environ["RDS_APP_DIR"] = str(app_dir)
    try:
        at.run()
        at.switch_page("views/recalls.py")
        at.run()
        if code:
            at.radio(key="r_code").set_value(code).run()
    finally:
        os.environ.pop("RDS_APP_DIR", None)
    assert not at.exception, at.exception
    return at


def select(at, code, i):
    at.session_state[f"r_table_{code}"] = {"selection": {"rows": [i], "columns": [], "cells": []}}
    at.run()
    assert not at.exception, at.exception
    return at


def charts(at, *, timeline=False):
    out = []
    for c in [e for e in at.main if getattr(e, "type", None) == "vega_lite_chart"]:
        datasets = [pa.ipc.open_stream(d.data.data).read_all().to_pandas() for d in c.proto.datasets]
        if any("510(k) 결정" in dataset.columns for dataset in datasets) == timeline:
            out.append(datasets)
    return out


def event_groups_from_file(code):
    """앱 코드를 거치지 않은 합집합: 제품 device_groups를 모아 '연결 없음'은 다른 연결이 있으면 뺀다."""
    found = defaultdict(set)
    for r in rows("recall_products.csv"):
        if r["product_code"] == code:
            found[r["res_event_number"]] |= set(r["device_groups"].split("; "))
    return {e: (g - {NO_LINK}) or {NO_LINK} for e, g in found.items()}


def group_totals(group):
    t = defaultdict(int)
    for r in rows("nay_group_yearly.csv"):
        if r["device_group"] == group:
            t[r["year"]] += int(r["n_reports"])
    return dict(t)


@pytest.fixture(scope="module")
def nay():
    return open_recalls()


def test_table_equals_status_recall_list(nay):
    exp = [r for r in rows("recalls_table.csv") if r["product_code"] == "NAY"]
    df = nay.dataframe[0].value
    assert list(df["res_event_number"]) == [r["res_event_number"] for r in exp]  # 같은 행·같은 순서
    assert list(df["event_date_initiated"]) == [r["event_date_initiated"] for r in exp]
    assert any(f"NAY 리콜 {len(exp):,}건" in m.value for m in nay.markdown)


def test_table_groups_and_product_counts(nay):
    df = nay.dataframe[0].value
    groups = event_groups_from_file("NAY")
    counts = defaultdict(int)
    for r in rows("recall_products.csv"):
        counts[r["res_event_number"]] += 1
    for _, r in df.iterrows():
        assert set(r["device_groups"].split("; ")) == groups[r["res_event_number"]]
        assert int(r["n_products"]) == counts[r["res_event_number"]]
    assert df["n_products"].astype(int).sum() == 248


def test_notice_and_hint_without_selection(nay):
    assert all(n in nay.markdown[0].value for n in FIXED)
    assert "리콜 한 건을 고르면" in "\n".join(c.value for c in nay.caption)
    assert charts(nay) == [] and len(nay.get("metric")) == 0


@pytest.mark.parametrize("code", ["NAY", "PHL"])
def test_product_timeline_matches_all_three_snapshots(code, nay):
    at = nay if code == "NAY" else open_recalls(code)
    (datasets,) = charts(at, timeline=True)
    (table,) = datasets
    entry = json.loads((APP_DIR / "clearances_yearly.json").read_text(encoding="utf-8"))[code]
    recalls = defaultdict(set)
    for r in rows("recalls_table.csv"):
        if r["product_code"] == code and r["event_date_initiated"]:
            recalls[int(r["event_date_initiated"][:4])].add(r["res_event_number"])
    reports = defaultdict(int)
    if code == "NAY":
        for r in rows("nay_yearly.csv"):
            reports[int(r["year"])] += int(r["n_reports"])
    else:
        for r in rows("phl_cases.csv"):
            reports[int(r["date_received"][:4])] += 1
    decisions = {int(year): n for year, n in entry["years"].items()}
    assert int(table["510(k) 결정"].sum()) == entry["api_total"]
    assert table.year.tolist() == list(range(min(reports.keys() | recalls.keys() | decisions.keys()),
                                             max(reports.keys() | recalls.keys() | decisions.keys()) + 1))
    for row in table.to_dict("records"):
        year = row["year"]
        assert row["reports"] == reports.get(year, 0)
        assert row["리콜 개시"] == len(recalls.get(year, ()))
        assert row["510(k) 결정"] == decisions.get(year, 0)
    assert any("인과관계를 뜻하지 않는다" in caption.value for caption in at.caption)


def first_index(code, want_link):
    groups = event_groups_from_file(code)
    exp = [r for r in rows("recalls_table.csv") if r["product_code"] == code]
    for i, r in enumerate(exp):
        linked = groups[r["res_event_number"]] != {NO_LINK}
        if linked == want_link and (not want_link or len(groups[r["res_event_number"]]) >= 2):
            return i, r, groups[r["res_event_number"]]
    pytest.skip("해당 리콜 없음")


def test_linked_recall_detail_charts_equal_group_file():
    i, rec, groups = first_index("NAY", True)
    at = select(open_recalls(), "NAY", i)
    assert any(f"리콜 상세 — 이벤트 {rec['res_event_number']}" in m.value for m in at.markdown)
    got = charts(at)
    assert len(got) == len(groups)
    # 차트는 2열에 번갈아 놓여 AppTest가 열 단위로 읽는다 → 순서 없이 비교
    shown = sorted(json.dumps({str(y): int(n) for y, n in zip(b["year"], b["n_reports"])}, sort_keys=True)
                   for b in (max(ds, key=len) for ds in got))
    assert shown == sorted(json.dumps(group_totals(g), sort_keys=True) for g in groups)
    titles = [m.value for m in at.markdown if " — 보고 " in m.value]
    assert sorted(t.split(" — 보고 ")[0] for t in titles) == sorted(groups)
    text = "\n".join(c.value for c in at.caption)
    assert "원인이나 시간 관계를 뜻하지 않는다" in text
    if rec["event_date_initiated"]:
        assert f"리콜 개시 연도({rec['event_date_initiated'][:4]})" in text
    products = at.dataframe[1].value
    assert len(products) == sum(1 for r in rows("recall_products.csv") if r["res_event_number"] == rec["res_event_number"])


def test_unlinked_recall_shows_only_no_link_info():
    i, rec, _ = first_index("NAY", False)
    at = select(open_recalls(), "NAY", i)
    assert charts(at) == []
    assert any("기기 종류를 찾지 못했다" in e.value for e in at.info)


def test_phl_detail_has_no_group_charts():
    at = open_recalls("PHL")
    df = at.dataframe[0].value
    assert len(df) == 3 and "device_groups" not in df.columns
    at = select(at, "PHL", 0)
    assert charts(at) == []
    assert "기기 종류 구분이 없어" in "\n".join(c.value for c in at.caption)


def test_zero_recalls_and_missing_files(tmp_path):
    import shutil
    for p in APP_DIR.iterdir():
        if p.is_file():
            shutil.copy(p, tmp_path / p.name)
    kept = [r for r in rows("recalls_table.csv") if r["product_code"] != "PHL"]
    with open(tmp_path / "recalls_table.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(kept[0].keys()))
        w.writeheader()
        w.writerows(kept)
    at = open_recalls("PHL", tmp_path)
    assert any("해당 없음(리콜 0건)" in m.value for m in at.markdown)
    assert len(at.dataframe) == 1 and list(at.dataframe[0].value.columns)[0] == "year"  # 리콜 표 없음, 타임라인 연도 표만
    (tmp_path / "recall_products.csv").unlink()
    at = open_recalls(app_dir=tmp_path)
    assert len(at.error) == 1 and len(at.dataframe) == 0


def test_timeline_year_table_equals_independent_counts():
    """타임라인 접는 칸의 연도별 표 = 앱 파일에서 직접 센 값(보고·리콜 고유 이벤트·510(k) 결정). 차트를 읽지 않아도 된다."""
    import json
    from collections import Counter
    at = open_recalls("NAY")
    labels = [e.label for e in at.expander]
    assert "연도별 건수 표" in labels
    table = next(d.value for d in at.dataframe if list(d.value.columns)[0] == "year")
    reports = Counter()
    for r in rows("nay_yearly.csv"):
        reports[int(r["year"])] += int(r["n_reports"])
    events = {}
    for r in rows("recalls_table.csv"):
        if r["product_code"] == "NAY" and r["event_date_initiated"]:
            events.setdefault(int(r["event_date_initiated"][:4]), set()).add(r["res_event_number"])
    decisions = json.loads((APP_DIR / "clearances_yearly.json").read_text(encoding="utf-8"))["NAY"]["years"]
    y_last = json.loads((APP_DIR / "meta.json").read_text(encoding="utf-8"))["y_last"]
    for _, row in table.iterrows():
        year = int(row["year"].rstrip("*"))
        assert row["year"].endswith("*") == (year == int(y_last))
        assert row["reports"] == reports.get(year, 0)
        assert row["리콜 개시"] == len(events.get(year, ()))
        assert row["510(k) 결정"] == int(decisions.get(str(year), 0))
    assert table["reports"].sum() == sum(reports.values())
    assert table["510(k) 결정"].sum() == sum(decisions.values())
