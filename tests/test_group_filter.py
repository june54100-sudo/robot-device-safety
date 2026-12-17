"""C19 (D-040) 기기 그룹별 재집계 테스트."""
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from src.aggregate import CATEGORIES, DEVICE_ORDER
from src.group_filter import FILES, build, group_yearly, with_groups

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "data" / "app"
PROCESSED = ROOT / "data" / "processed"
needs_processed = pytest.mark.skipif(not (PROCESSED / "events.parquet").exists(), reason="data/processed 없음")


def app(name):
    return pd.read_csv(APP / name)


@pytest.fixture(scope="module")
def g():
    return {k: app(name) for k, name in FILES.items()}


# ---------- 합성 ----------
def synth():
    ev = pd.DataFrame([
        {"mdr_report_key": "1", "brand_name": "DA VINCI XI", "year_received": 2020, "event_type": "Malfunction",
         "date_received": date(2020, 1, 10), "date_of_event": date(2020, 1, 1)},
        {"mdr_report_key": "2", "brand_name": "ENDOWRIST SCISSORS", "year_received": 2022, "event_type": "Death",
         "date_received": date(2022, 1, 1), "date_of_event": None},
        {"mdr_report_key": "3", "brand_name": "ENDOWRIST", "year_received": 2022, "event_type": None,
         "date_received": date(2022, 1, 1), "date_of_event": date(2021, 1, 1)},
    ])
    pr = pd.DataFrame([{"mdr_report_key": "1", "problem": "A"}, {"mdr_report_key": "2", "problem": "A"},
                       {"mdr_report_key": "2", "problem": "B"}, {"mdr_report_key": "3", "problem": "B"}])
    return ev, pr


def test_group_yearly_uses_full_year_range_and_zero_fill():
    ev, _ = synth()
    sub = with_groups(ev).query("device_group == 'da Vinci Xi'")
    y = group_yearly(sub, 2019, 2023)
    assert sorted(y["year"].unique()) == [2019, 2020, 2021, 2022, 2023]
    assert len(y) == 5 * len(CATEGORIES) and y["n_reports"].sum() == 1
    assert y.loc[y["year"] == 2023, "is_partial_year"].all()
    assert group_yearly(sub.iloc[0:0], 2019, 2023)["n_reports"].sum() == 0


def test_build_groups_partition_reports_and_problems():
    ev, pr = synth()
    out = build(ev, pr, 2023)
    assert list(dict.fromkeys(out["yearly"]["device_group"])) == DEVICE_ORDER
    assert out["yearly"]["n_reports"].sum() == len(ev)
    assert out["event_lag"]["n_reports"].sum() == len(ev)
    inst = out["top"][out["top"]["device_group"] == "EndoWrist·기구·부속"].set_index("problem")["n_reports"]
    assert inst.to_dict() == {"B": 2, "A": 1}
    xi_py = out["problem_year"][out["problem_year"]["device_group"] == "da Vinci Xi"]
    assert xi_py["year"].min() == 2020 and xi_py["n_reports"].sum() == 1  # 연도 범위 = 전체 events


# ---------- 앱 파일 (C19 기준: 그룹별 합 = 전체) ----------
def test_file_yearly_groups_sum_to_overall(g):
    total = app("nay_yearly.csv").set_index(["year", "event_category"])["n_reports"].sort_index()
    s = g["yearly"].groupby(["year", "event_category"])["n_reports"].sum().sort_index()
    assert s.index.equals(total.index) and s.tolist() == total.tolist()
    assert set(g["yearly"].groupby("device_group").size()) == {len(total)}  # 그룹마다 같은 격자


def test_file_event_lag_groups_sum_to_overall(g):
    total = app("nay_event_lag.csv").set_index("bucket")["n_reports"]
    s = g["event_lag"].groupby("bucket")["n_reports"].sum()
    assert s.reindex(total.index).tolist() == total.tolist()


def test_file_group_totals_equal_device_section(g):
    dev = app("nay_device_groups.csv").set_index("device_group")["n_reports"]
    for k in ("yearly", "event_lag"):
        s = g[k].groupby("device_group")["n_reports"].sum()
        assert s.reindex(dev.index).tolist() == dev.tolist(), k


def test_file_group_top_and_cells_consistent(g):
    for grp, top in g["top"].groupby("device_group"):
        assert (top["rank"] <= 10).all()
        assert list(top["n_reports"]) == sorted(top["n_reports"], reverse=True)
        py = g["problem_year"][g["problem_year"]["device_group"] == grp]
        assert set(py["problem"]) == set(top["problem"])
        cell = py.groupby("problem")["n_reports"].sum()
        assert cell.reindex(top["problem"]).tolist() == top["n_reports"].tolist(), grp
    years = app("nay_problem_year.csv")["year"]
    assert g["problem_year"]["year"].min() == years.min() and g["problem_year"]["year"].max() == years.max()


@needs_processed
def test_problem_counts_partition_over_groups():
    """그룹은 보고 단위로 배타적 → 전체 Top 10 문제별 그룹 합 = 전체 보고 수."""
    ev = pd.read_parquet(PROCESSED / "events.parquet").query("product_code == 'NAY'")
    pr = pd.read_parquet(PROCESSED / "event_problems.parquet").query("product_code == 'NAY'")
    grp = with_groups(ev).set_index("mdr_report_key")["device_group"]
    top = app("nay_top_problems.csv")
    p = pr[pr["problem"].isin(top["problem"])].assign(device_group=lambda d: d["mdr_report_key"].map(grp))
    assert p["device_group"].notna().all()
    s = p.groupby(["problem", "device_group"])["mdr_report_key"].nunique().groupby("problem").sum()
    assert s.reindex(top["problem"]).tolist() == top["n_reports"].tolist()
