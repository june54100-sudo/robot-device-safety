"""C4 집계·원문 대조 테스트 (명세 §7 T1, T1r, T7–T9r, T14–T17)."""
import gzip
import json
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from src.aggregate import (CATEGORIES, DEVICE_ORDER, RECALL_STATUSES, recall_timeline, LAG_BUCKETS, NO_CAUSE, device_group, device_groups, event_lag, phl_cases, problem_year, q1_answer, q2_answer, q3_answer, recall_causes,
                           recalls_table, top_problems, yearly, yearly_totals)
from src.clean_events import build, event_rows, problem_rows

ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT / "tests" / "fixtures"
APP = ROOT / "data" / "app"
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
needs_raw = pytest.mark.skipif(not (RAW / "manifest.json").exists(), reason="data/raw 없음")


def ev(key, year, etype="Malfunction", code="NAY"):
    return {"mdr_report_key": key, "product_code": code, "year_received": year, "event_type": etype}


# ---------- ① 합성 ----------
def test_t7_summary_report_counts_once():
    rec = {"mdr_report_key": "1", "date_received": "20240101", "date_changed": "20240101",
           "event_type": "Malfunction", "summary_report_flag": "Y", "noe_summarized": "50",
           "device": [{"device_report_product_code": "NAY", "device_sequence_number": "1",
                       "brand_name": "B", "manufacturer_d_name": "M"}], "product_problems": ["Break"]}
    events, _, _ = build([(1, 1, rec)], "NAY")
    y = yearly(events, 2024)
    assert yearly_totals(y)[2024] == 1


def test_a1_a2_grid_zero_fill_and_other_unknown():
    df = pd.DataFrame([ev("1", 2020), ev("2", 2020, "Death"), ev("3", 2022, "No answer provided"),
                       ev("4", 2022, None)])
    y = yearly(df, 2023)
    assert sorted(y["year"].unique()) == [2020, 2021, 2022, 2023]
    assert len(y) == 4 * len(CATEGORIES)
    tot = yearly_totals(y)
    assert tot.to_dict() == {2020: 2, 2021: 0, 2022: 2, 2023: 0}
    assert y.query("year == 2022 and event_category == 'Other/Unknown'")["n_reports"].item() == 2
    assert y.loc[y["year"] == 2023, "is_partial_year"].all() and not y.loc[y["year"] < 2023, "is_partial_year"].any()


def test_t14_q1_max_delta_earliest_tie_excludes_partial():
    totals = pd.Series({2018: 5, 2019: 15, 2020: 25, 2021: 20, 2022: 100})  # 2022 = 부분 연도
    assert q1_answer(totals, 2022) == {"year": 2019, "delta": 10, "ratio": 2.0}  # 2019·2020 동점 → 이른 해


def test_t14_q1_zero_filled_year_and_undefined_ratio():
    y = yearly(pd.DataFrame([ev("1", 2019), ev("2", 2021), ev("3", 2021)]), 2022)  # 2020 = 0건
    ans = q1_answer(yearly_totals(y), 2022)
    assert ans == {"year": 2021, "delta": 2, "ratio": "정의 불가"}


def _problems(pairs):
    return pd.DataFrame([{"mdr_report_key": k, "product_code": "NAY", "problem": p} for k, p in pairs])


def test_t15_competition_rank_and_alphabetical_ties():
    pairs = [(str(i), "A") for i in range(5)] + [(str(i), "B") for i in range(4)] + \
            [(str(i), "D") for i in range(3)] + [(str(i), "C") for i in range(3)] + [("1", "E")]
    top = top_problems(_problems(pairs))
    assert top["problem"].tolist() == ["A", "B", "C", "D", "E"]
    assert top["rank"].tolist() == [1, 2, 3, 3, 5]


def test_t15_tenth_place_ties_included():
    pairs = [(str(k), f"P{i:02d}") for i in range(9) for k in range(20 - i)]       # 순위 1–9
    pairs += [("x", "T1"), ("y", "T2"), ("x", "T3")]                                 # 10위 1건씩 3개 동점
    top = top_problems(_problems(pairs))
    assert len(top) == 12 and top["rank"].tolist()[-3:] == [10, 10, 10]


def test_t15_q2_boundary_set():
    top = pd.DataFrame({"rank": [1, 2, 3, 3], "problem": ["A", "B", "C", "D"], "n_reports": [9, 7, 5, 5]})
    assert q2_answer(top) == {"confirmed": ["A", "B"], "boundary": ["C", "D"], "c3": 5}


def test_t15_counts_reports_not_rows():
    # 같은 보고·같은 문제는 C2에서 1행이지만, 집계도 보고 수(nunique)로 센다
    top = top_problems(_problems([("1", "A"), ("1", "A"), ("2", "A"), ("3", "B")]))
    assert top.set_index("problem")["n_reports"].to_dict() == {"A": 2, "B": 1}


def test_c11_problem_year_counts_reports_zero_fill_and_ties():
    events = pd.DataFrame([ev("1", 2020), ev("2", 2022), ev("3", 2022), ev("4", 2021)])
    # 보고 1은 같은 문제 A가 2행이어도 1건, C·D는 동점
    probs = _problems([("1", "A"), ("1", "A"), ("2", "A"), ("3", "B"), ("4", "C"), ("2", "D")])
    top = pd.DataFrame({"rank": [1, 2, 2, 2], "problem": ["A", "B", "C", "D"], "n_reports": [2, 1, 1, 1]})
    out = problem_year(probs, events, top, 2022)
    assert len(out) == 4 * 3  # 4문제 × 2020..2022
    got = {(r.problem, r.year): r.n_reports for r in out.itertuples()}
    assert got[("A", 2020)] == 1 and got[("A", 2021)] == 0 and got[("A", 2022)] == 1
    assert got[("C", 2021)] == 1 and got[("D", 2022)] == 1
    assert out.loc[out["is_partial_year"], "year"].unique().tolist() == [2022]
    assert out.groupby("problem")["n_reports"].sum().to_dict() == {"A": 2, "B": 1, "C": 1, "D": 1}


def test_c11_problem_year_requires_join_completeness():
    events = pd.DataFrame([ev("1", 2020)])
    top = pd.DataFrame({"rank": [1], "problem": ["A"], "n_reports": [2]})
    with pytest.raises(ValueError):
        problem_year(_problems([("1", "A"), ("9", "A")]), events, top, 2020)


def test_c12_lag_bucket_boundaries():
    base = date(2024, 1, 1)
    from datetime import timedelta
    lags = [-349, -1, 0, 30, 31, 90, 91, 180, 181, 365, 366, 730, 731, 24311]
    rows = [{"date_received": base, "date_of_event": base - timedelta(days=d)} for d in lags]
    rows.append({"date_received": base, "date_of_event": None})
    out = event_lag(pd.DataFrame(rows))
    assert out["bucket"].tolist() == LAG_BUCKETS and out["bucket_order"].tolist() == list(range(1, 9))
    # 손으로 센 기대값: 음수 2, 0–30 2, 31–90 2, 91–180 2, 181–365 2, 366–730 2, 731+ 2, 없음 1
    assert out["n_reports"].tolist() == [2, 2, 2, 2, 2, 2, 2, 1]


def test_c12_lag_zero_buckets_kept():
    d = date(2024, 1, 1)
    out = event_lag(pd.DataFrame([{"date_received": d, "date_of_event": d}]))
    assert len(out) == 8 and out["n_reports"].tolist() == [0, 1, 0, 0, 0, 0, 0, 0]


def test_c12_lag_file_sums_to_reports():
    meta = json.loads((APP / "meta.json").read_text(encoding="utf-8"))
    lag = pd.read_csv(APP / "nay_event_lag.csv")
    assert len(lag) == 8 and int(lag["n_reports"].sum()) == meta["totals"]["NAY"]["after_r1"]


@pytest.mark.parametrize("brand,group", [
    ("ENDOWRIST;DAVINCI SI", "복수 표기"), ("ENDOWRIST SP", "EndoWrist·기구·부속"),
    ("DA VINCI SI SURGICAL SYSTEM", "da Vinci Si"), ("DAVINCI XI", "da Vinci Xi"), ("davinci  xi ", "da Vinci Xi"),
    ("DAVINCI 5", "da Vinci 5"), ("DAVINCI ENERGY", "da Vinci(모델 미표기)"), ("DAVINCI", "da Vinci(모델 미표기)"),
    ("LARGE SUTURECUT NEEDLE DRIVERINSTRUMENT", "EndoWrist·기구·부속"),
    ("FENESTRATED BIPOLAR FORCEPS INSTRUMENT", "EndoWrist·기구·부속"),
    ("SUREFORM", "미분류"), ("SINGLE-SITE", "미분류"), ("XIPHOID", "미분류"),
    ("NONE", "브랜드명 없음"), ("", "브랜드명 없음"), (None, "브랜드명 없음"),
])
def test_c13_device_group_rule(brand, group):
    assert device_group(brand) == group


def test_c13_device_groups_order_and_zero_rows():
    events = pd.DataFrame([{"mdr_report_key": "1", "brand_name": "DAVINCI XI"},
                           {"mdr_report_key": "2", "brand_name": "davinci xi"},
                           {"mdr_report_key": "3", "brand_name": None}])
    out = device_groups(events)
    assert out["device_group"].tolist() == DEVICE_ORDER and len(out) == 11
    got = out.set_index("device_group")
    assert got.loc["da Vinci Xi", "n_reports"] == 2 and got.loc["da Vinci Xi", "n_raw_brands"] == 2
    assert got.loc["브랜드명 없음", "n_reports"] == 1 and got.loc["미분류", "n_reports"] == 0


def test_c13_device_file_sums_to_reports():
    meta = json.loads((APP / "meta.json").read_text(encoding="utf-8"))
    dev = pd.read_csv(APP / "nay_device_groups.csv")
    assert dev["device_group"].tolist() == ["da Vinci Xi", "da Vinci Si", "da Vinci SP", "da Vinci X", "da Vinci S",
                                            "da Vinci 5", "da Vinci(모델 미표기)", "EndoWrist·기구·부속", "복수 표기",
                                            "브랜드명 없음", "미분류"]
    assert int(dev["n_reports"].sum()) == meta["totals"]["NAY"]["after_r1"]


def _recall(num, day, status="Terminated"):
    return {"res_event_number": num, "product_code": "NAY", "event_date_initiated": day, "recall_status": status}


def test_c14_timeline_unique_events_zero_fill_and_partial_year():
    rec = pd.DataFrame([_recall("1", date(2020, 5, 1)), _recall("1", date(2020, 5, 1)),
                        _recall("2", date(2022, 1, 3), "Open, Classified"), _recall("3", None)])
    out = recall_timeline(rec, 2023)
    assert out["year"].unique().tolist() == [2020, 2021, 2022, 2023]
    assert out["recall_status"].unique().tolist() == RECALL_STATUSES
    got = {(r.year, r.recall_status): r.n_recall_events for r in out.itertuples()}
    assert got[(2020, "Terminated")] == 1  # 같은 번호 2행 → 1
    assert got[(2022, "Open, Classified")] == 1 and got[(2021, "Terminated")] == 0
    assert int(out["n_recall_events"].sum()) == 2  # 개시일 없음은 행에 넣지 않음
    assert out.loc[out["is_partial_year"], "year"].unique().tolist() == [2023]  # 그해 0건이어도 * 행


def test_c14_unknown_status_raises():
    with pytest.raises(ValueError):
        recall_timeline(pd.DataFrame([_recall("1", date(2020, 1, 1), "Ongoing")]), 2020)


def test_c14_timeline_file_sums_to_unique_recalls():
    t = pd.read_csv(APP / "nay_recall_timeline.csv")
    r = pd.read_csv(APP / "recalls_table.csv", dtype=str, keep_default_na=False)
    nay = r[(r["product_code"] == "NAY") & (r["event_date_initiated"] != "")]
    assert int(t["n_recall_events"].sum()) == nay["res_event_number"].nunique()


def test_t16_two_cause_event_counts_in_each_and_null_category():
    rp = pd.DataFrame([
        {"res_event_number": "E1", "root_cause_description": "Design"},
        {"res_event_number": "E1", "root_cause_description": "Software"},
        {"res_event_number": "E2", "root_cause_description": "Design"},
        {"res_event_number": "E3", "root_cause_description": "Software"},
        {"res_event_number": "E4", "root_cause_description": None},
        {"res_event_number": "E5", "root_cause_description": "  "},
    ])
    c = recall_causes(rp)
    assert c.set_index("root_cause_description")["n_recall_events"].to_dict() == {
        "Design": 2, "Software": 2, NO_CAUSE: 2}
    assert q3_answer(c) == {"causes": sorted(["Design", "Software", NO_CAUSE]), "k": 2}


def test_t17_recalls_table_order():
    r = pd.DataFrame([
        {"product_code": "NAY", "res_event_number": "B", "event_date_initiated": date(2024, 1, 1)},
        {"product_code": "NAY", "res_event_number": "A", "event_date_initiated": date(2024, 1, 1)},
        {"product_code": "NAY", "res_event_number": "C", "event_date_initiated": date(2025, 1, 1)},
        {"product_code": "NAY", "res_event_number": "D", "event_date_initiated": None},
    ]).assign(root_cause_display=None, reason_summary=None, recall_status=None)
    assert recalls_table(r)["res_event_number"].tolist() == ["C", "A", "B", "D"]


def test_t17_phl_cases_order_and_problem_join():
    e = pd.DataFrame([
        {"mdr_report_key": "2", "date_received": date(2024, 1, 1)},
        {"mdr_report_key": "1", "date_received": date(2024, 1, 1)},
        {"mdr_report_key": "3", "date_received": date(2025, 1, 1)},
    ]).assign(brand_name="b", manufacturer_norm="m", event_type="Injury", summary_report_flag=False)
    p = pd.DataFrame([{"mdr_report_key": "1", "problem": "Zeta"}, {"mdr_report_key": "1", "problem": "Alpha"}])
    out = phl_cases(e, p)
    assert out["date_received"].tolist() == [date(2025, 1, 1), date(2024, 1, 1), date(2024, 1, 1)]
    assert out["problems"].tolist() == ["", "Alpha; Zeta", ""]


# ---------- ② 커밋된 fixture·L2 ----------
def test_t1_manifest_total_equals_meta_raw():
    snap = json.loads((FIX / "manifest_snapshot.json").read_text())
    meta = json.loads((APP / "meta.json").read_text(encoding="utf-8"))
    for code in ("NAY", "PHL"):
        assert meta["totals"][code]["raw"] == snap[f"event/{code}"]["total"]


def test_t8_category_sum_equals_reports_after_r1():
    y = pd.read_csv(APP / "nay_yearly.csv")
    meta = json.loads((APP / "meta.json").read_text(encoding="utf-8"))
    assert set(y["event_category"]) == set(CATEGORIES)
    assert y.groupby("year").size().eq(len(CATEGORIES)).all()
    assert int(y["n_reports"].sum()) == meta["totals"]["NAY"]["after_r1"]
    assert y.loc[y["is_partial_year"], "year"].tolist() == [meta["y_last"]] * len(CATEGORIES)


def test_l2_files_shape():
    meta = json.loads((APP / "meta.json").read_text(encoding="utf-8"))
    assert len(pd.read_csv(APP / "phl_cases.csv")) == meta["totals"]["PHL"]["after_r1"]
    assert pd.read_csv(APP / "nay_top_problems.csv")["rank"].max() <= 10
    assert meta["attribution"].startswith("Data provided by the U.S. Food and Drug Administration")


def _fixture_pairs():
    samples = [json.loads(l) for l in (FIX / "raw_sample_10.jsonl").read_text(encoding="utf-8").splitlines()]
    expected = json.loads((FIX / "expected_l1_10.json").read_text(encoding="utf-8"))
    return list(zip(samples, expected))


def _as_comparable(row: dict, problems: list) -> dict:
    out = {k: (v.isoformat() if isinstance(v, date) else v) for k, v in row.items()
           if k != "manufacturer_norm"}
    out["problems"] = sorted(problems)
    return out


def test_t9_raw_sample_10_matches_expected_l1():
    pairs = _fixture_pairs()
    assert len(pairs) == 10
    for s, exp in pairs:
        rows = event_rows(s["record"], [s["code"]], {})
        assert len(rows) == 1
        got = _as_comparable(rows[0], [p["problem"] for p in problem_rows(s["record"], s["code"])])
        assert got == exp, s["record"]["mdr_report_key"]


# ---------- ③ 원본 필요 ----------
@pytest.mark.raw
@needs_raw
def test_t1r_raw_rows_equal_manifest_total():
    manifest = json.loads((RAW / "manifest.json").read_text())
    for code in ("NAY", "PHL"):
        n = sum(1 for p in (RAW / "event" / code).glob("page_*.jsonl.gz")
                for _ in gzip.open(p, "rt", encoding="utf-8"))
        assert n == manifest[f"event/{code}"]["total"]


@pytest.mark.raw
@pytest.mark.skipif(not (PROCESSED / "events.parquet").exists(), reason="data/processed 없음")
def test_t9r_actual_l1_rows_match_expected():
    events = pd.read_parquet(PROCESSED / "events.parquet")
    problems = pd.read_parquet(PROCESSED / "event_problems.parquet")
    for s, exp in _fixture_pairs():
        key, code = exp["mdr_report_key"], exp["product_code"]
        row = events[(events["mdr_report_key"] == key) & (events["product_code"] == code)]
        assert len(row) == 1
        r = {k: (None if pd.isna(v) else v) for k, v in row.iloc[0].to_dict().items()}
        r = {k: (int(v) if k in ("year_received", "noe_summarized", "n_devices_matched") and v is not None
                 else bool(v) if k == "summary_report_flag" and v is not None else v) for k, v in r.items()}
        probs = problems[(problems["mdr_report_key"] == key) & (problems["product_code"] == code)]["problem"]
        assert _as_comparable(r, list(probs)) == exp, key
