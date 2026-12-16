"""C2 이상사례 정제 테스트 — 층 ① 합성 데이터만 (명세 §7 T2–T5b, T12)."""
from datetime import date

import pytest

from src.clean_events import build, dedupe_r1, event_rows, normalize_manufacturer, problem_rows
from src.parse import parse_date


def rec(key="1", received="20240115", changed="20240115", devices=None, problems=None, **kw):
    r = {"mdr_report_key": key, "date_received": received, "date_changed": changed,
         "date_of_event": "20240110", "event_type": "Malfunction", "summary_report_flag": "N",
         "noe_summarized": "1",
         "device": devices if devices is not None else [dev("NAY")],
         "product_problems": problems if problems is not None else ["Break"]}
    r.update(kw)
    return r


def dev(code, seq="1", brand="B", mfr="Acme Inc"):
    return {"device_report_product_code": code, "device_sequence_number": seq,
            "brand_name": brand, "manufacturer_d_name": mfr}


# T2 — R1
def test_t2_r1_keeps_latest_date_changed():
    old = rec(key="9", changed="20240101", event_type="Injury")
    new = rec(key="9", changed="20240301", event_type="Death")
    kept, dropped = dedupe_r1([(1, 1, new), (1, 2, old)])
    assert dropped == 1 and len(kept) == 1
    assert kept[0]["event_type"] == "Death"


def test_t2_r1_tie_keeps_last_in_collection_order():
    a = rec(key="9", changed="20240101", event_type="Injury")
    b = rec(key="9", changed="20240101", event_type="Death")
    kept, _ = dedupe_r1([(2, 1, b), (1, 5, a)])  # 입력 순서와 무관하게 (page, line)이 큰 것
    assert kept[0]["event_type"] == "Death"
    kept, _ = dedupe_r1([(1, 1, a), (1, 2, b)])
    assert kept[0]["event_type"] == "Death"


def test_t2_r1_null_date_changed_tie_uses_collection_order():
    a = rec(key="9", changed="", event_type="Injury")
    b = rec(key="9", changed="", event_type="Death")
    kept, dropped = dedupe_r1([(1, 1, a), (1, 2, b)])
    assert dropped == 1 and kept[0]["event_type"] == "Death"


def test_t2_build_counts_r1_dropped():
    ev, _, meta = build([(1, 1, rec(key="1")), (1, 2, rec(key="1")), (1, 3, rec(key="2"))], "NAY")
    assert len(ev) == 2 and meta["r1_dropped"] == 1 and meta["raw_rows"] == 3


# T3 — R2
def test_t3_year_is_date_received_year():
    ev, _, _ = build([(1, 1, rec(received="20231231", date_of_event="20220101"))], "NAY")
    assert ev.loc[0, "year_received"] == 2023
    assert ev.loc[0, "date_received"] == date(2023, 12, 31)


@pytest.mark.parametrize("bad", ["2023-12-31", "20231340", "", None])
def test_t3_date_received_failure_raises(bad):
    with pytest.raises(ValueError):
        build([(1, 1, rec(received=bad))], "NAY")


# T4 — R3
def test_t4_r3_normalization():
    assert normalize_manufacturer("Acme Robotics, Inc.") == normalize_manufacturer("ACME ROBOTICS INCORPORATED")
    assert normalize_manufacturer("Acme Robotics, Inc.") == "ACME ROBOTICS INC"
    for v in ["Foo, L.L.C.", "Foo L. L. C.", "FOO LLC"]:
        assert normalize_manufacturer(v) == "FOO LLC", v
    assert normalize_manufacturer("Bar Limited") == "BAR LTD"
    assert normalize_manufacturer("  Intuitive   Surgical,Inc. ") == "INTUITIVE SURGICALINC"  # 공백 없는 접미사는 건드리지 않음


# T5 — R4
def test_t5_one_of_two_devices_matching_is_included():
    r = rec(devices=[dev("XYZ", seq="1", brand="Other"), dev("NAY", seq="2", brand="Robot")])
    rows = event_rows(r, ["NAY"], {})
    assert len(rows) == 1 and rows[0]["n_devices_matched"] == 1 and rows[0]["brand_name"] == "Robot"


def test_t5_no_matching_device_is_excluded():
    assert event_rows(rec(devices=[dev("XYZ")]), ["NAY"], {}) == []
    ev, _, meta = build([(1, 1, rec(devices=[dev("XYZ")]))], "NAY")
    assert len(ev) == 0 and meta["r4_excluded"] == 1


def test_t5_code_match_ignores_case_and_spaces():  # D-019
    rows = event_rows(rec(devices=[dev("nay"), dev(" Nay ")]), ["NAY"], {})
    assert len(rows) == 1 and rows[0]["product_code"] == "NAY" and rows[0]["n_devices_matched"] == 2


def test_t5_nay_and_phl_gives_two_rows():
    rows = event_rows(rec(devices=[dev("NAY"), dev("PHL")]), ["NAY", "PHL"], {})
    assert sorted(r["product_code"] for r in rows) == ["NAY", "PHL"]


def test_s2_multiple_matches_use_smallest_numeric_sequence():
    r = rec(devices=[dev("NAY", seq="10", brand="Ten"), dev("NAY", seq="2", brand="Two"),
                     dev("NAY", seq="x", brand="NaN")])
    row = event_rows(r, ["NAY"], {})[0]
    assert row["brand_name"] == "Two" and row["n_devices_matched"] == 3


# T5b — event_problems
def test_t5b_duplicate_problem_in_one_report_is_one_row():
    rows = problem_rows(rec(problems=["Break", " Break ", "Arcing"]), "NAY")
    assert [r["problem"] for r in rows] == ["Break", "Arcing"]


def test_problems_missing_counted():
    _, pr, meta = build([(1, 1, rec(key="1", problems=[])), (1, 2, rec(key="2", problems=["  "])),
                         (1, 3, rec(key="3"))], "NAY")
    assert meta["problems_missing"] == 2 and len(pr) == 1


# T12 — 날짜 형식별 파싱 (§3.0)
def test_t12_formats():
    assert parse_date("20240229", "YYYYMMDD") == date(2024, 2, 29)
    assert parse_date("2024-02-29", "YYYY-MM-DD") == date(2024, 2, 29)


def test_t12_optional_failure_is_null_and_counted():
    failures = {}
    assert parse_date("2024-02-29", "YYYYMMDD", failures=failures, field="date_of_event") is None
    assert parse_date("bad", "YYYY-MM-DD", failures=failures, field="event_date_initiated") is None
    assert failures == {"date_of_event": 1, "event_date_initiated": 1}
    assert parse_date("", "YYYYMMDD", failures=failures, field="date_of_event") is None  # 결측은 실패 아님
    assert failures["date_of_event"] == 1


def test_t12_optional_failure_in_build_goes_to_meta():
    ev, _, meta = build([(1, 1, rec(date_of_event="2024-01-10"))], "NAY")
    assert ev.loc[0, "date_of_event"] is None or str(ev.loc[0, "date_of_event"]) in ("NaT", "None")
    assert meta["date_parse_failures"] == {"date_of_event": 1}


def test_type_conversions():
    ev, _, _ = build([(1, 1, rec(summary_report_flag="Y", noe_summarized="12")),
                      (1, 2, rec(key="2", summary_report_flag="?", noe_summarized=""))], "NAY")
    assert ev["summary_report_flag"].tolist()[0] is True
    assert ev["summary_report_flag"].isna().tolist() == [False, True]
    assert ev["noe_summarized"].tolist()[0] == 12 and ev["noe_summarized"].isna().tolist()[1]
