"""F2: 2025 NAY 보고 급증 분해(D-032) 검증.

- 커밋된 `results/surge_2025.csv`: 축 ①–⑤ 범주 합 = 연도 총계(= data/app 연도 합계), 전체 Δ = 36,434(Q1 기대값).
- 합성 데이터: 조인 누락·중복이면 중단, 고정 범주 밖 값이면 중단, 판정 규칙(50%) 경계.
네트워크·data/raw 없이 돈다.
"""
import importlib.util
import json
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("surge", ROOT / "scripts" / "surge_decomposition.py")
surge = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(surge)

RES = pd.read_csv(ROOT / "results" / "surge_2025.csv")
EXP = json.loads((ROOT / "tests" / "fixtures" / "expected_answers.json").read_text(encoding="utf-8"))
YEARLY = pd.read_csv(ROOT / "data" / "app" / "nay_yearly.csv").groupby("year")["n_reports"].sum()
TOTAL_DELTA = 36_434


def test_columns_and_axes():
    assert list(RES.columns) == surge.COLUMNS
    assert set(RES["axis"]) == set(surge.AXES) | {surge.PROBLEM_AXIS}


def test_total_delta_matches_q1_expected():
    assert EXP["Q1"]["delta"] == TOTAL_DELTA
    assert (EXP["Q1"]["n_prev"], EXP["Q1"]["n_year"]) == (int(YEARLY[2024]), int(YEARLY[2025]))


@pytest.mark.parametrize("axis", surge.AXES)
def test_axis_sums_equal_year_totals(axis):
    a = RES[RES["axis"] == axis]
    assert int(a["n_2024"].sum()) == int(YEARLY[2024])
    assert int(a["n_2025"].sum()) == int(YEARLY[2025])
    assert int(a["delta"].sum()) == TOTAL_DELTA
    assert a["share_of_delta"].sum() == pytest.approx(1.0)
    assert (a["delta"] == a["n_2025"] - a["n_2024"]).all()


def test_fixed_category_order():
    orders = [surge.CATEGORIES, surge.EVENT_YEAR_CATS, surge.LAG_BUCKETS, surge.DEVICE_ORDER]
    for axis, order in zip(surge.AXES, orders):
        assert RES.loc[RES["axis"] == axis, "category"].tolist() == order


def test_problem_axis_top10_bottom3():
    p = RES[RES["axis"] == surge.PROBLEM_AXIS]
    assert len(p) == 13
    top, bottom = p.head(10), p.tail(3)
    assert top["delta"].is_monotonic_decreasing
    assert bottom["delta"].is_monotonic_increasing
    assert top["delta"].min() >= bottom["delta"].max()


# ---- 합성 데이터 ----

def _events(rows):
    return pd.DataFrame(rows, columns=["mdr_report_key", "year_received", "event_type", "date_received",
                                       "date_of_event", "brand_name"])


def _synthetic():
    ev = _events([
        ("1", 2024, "Malfunction", "2024-03-01", "2024-02-20", "EndoWrist Stapler"),
        ("2", 2025, "Malfunction", "2025-03-01", "2025-02-25", "EndoWrist Stapler"),
        ("3", 2025, "Malfunction", "2025-05-01", "2025-04-30", "EndoWrist Scissors"),
        ("4", 2025, "Injury", "2025-06-01", None, "da Vinci Xi"),
        ("5", 2023, "Death", "2023-01-01", "2022-12-01", "da Vinci Xi"),  # 모집단 밖
    ])
    src = pd.DataFrame({"mdr_report_key": ["1", "2", "3", "4", "5"],
                        "report_source_code": ["Manufacturer report", "Manufacturer report", None,
                                               "Manufacturer report", "Voluntary report"]})
    prob = pd.DataFrame({"mdr_report_key": ["1", "2", "3", "3"],
                         "problem": ["Break", "Break", "Break", "Material Frayed"]})
    return ev, src, prob


def test_synthetic_decompose_sums_and_population():
    ev, src, prob = _synthetic()
    out, info = surge.decompose(ev, src, prob)
    assert (info["n_2024"], info["n_2025"], info["total_delta"]) == (1, 3, 2)
    for axis in surge.AXES:
        a = out[out["axis"] == axis]
        assert (a["n_2024"].sum(), a["n_2025"].sum()) == (1, 3)
    s = out[out["axis"] == surge.AXES[4]].set_index("category")
    assert s.loc[surge.NO_SOURCE, "n_2025"] == 1  # 결측 → (없음)
    ey = out[out["axis"] == surge.AXES[1]].set_index("category")
    assert ey.loc[surge.NO_EVENT_DATE, "n_2025"] == 1


def test_join_missing_key_stops():
    ev, src, prob = _synthetic()
    with pytest.raises(AssertionError, match="누락"):
        surge.decompose(ev, src[src["mdr_report_key"] != "2"], prob)


def test_join_duplicate_key_stops():
    ev, src, prob = _synthetic()
    with pytest.raises(AssertionError, match="중복"):
        surge.decompose(ev, pd.concat([src, src.head(1)]), prob)


def test_unknown_category_stops():
    ev, src, prob = _synthetic()
    ev.loc[1, "date_of_event"] = "2026-01-01"  # 고정 범주 밖 발생 연도
    with pytest.raises(AssertionError, match="고정 범주 밖"):
        surge.decompose(ev, src, prob)


def _judge_input(share_fn):
    rows = []
    for axis, order in zip(surge.AXES, [surge.CATEGORIES, surge.EVENT_YEAR_CATS, surge.LAG_BUCKETS,
                                        surge.DEVICE_ORDER, ["Manufacturer report", "Voluntary report"]]):
        for c in order:
            rows.append({"axis": axis, "category": c, "n_2024": 10, "n_2025": 10, "delta": 0,
                         "share_of_delta": share_fn(axis, c)})
    return pd.DataFrame(rows)


def test_judge_threshold_is_inclusive_50pct():
    res = surge.judge(_judge_input(lambda a, c: 0.5 if c == surge.INSTRUMENT else 0.0))
    assert res["H2"]["supported"] is True
    assert res[surge.AXES[3]].startswith(surge.INSTRUMENT)
    assert res[surge.AXES[0]] == "한 범주로 설명되지 않음"


def test_judge_just_below_50pct_is_not_majority():
    res = surge.judge(_judge_input(lambda a, c: 0.4999 if c == surge.INSTRUMENT else 0.0))
    assert res["H2"]["supported"] is False
    assert res[surge.AXES[3]] == "한 범주로 설명되지 않음"
