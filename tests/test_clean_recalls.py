"""C3 리콜·분류 정제 테스트 — 층 ① 합성 데이터만 (명세 §7 T6, T12 리콜 날짜)."""
from datetime import date

import pytest

from src.clean_recalls import build_devices, build_products, build_recalls


def rr(prn, ren="E1", code="NAY", initiated="2024-03-01", cause="Device Design", reason="r", status="Terminated"):
    return {"product_res_number": prn, "res_event_number": ren, "product_code": code,
            "event_date_initiated": initiated, "root_cause_description": cause,
            "reason_for_recall": reason, "recall_status": status}


# T6 — R5 묶기
def test_t6_three_products_one_event_one_row():
    long_reason = "x" * 250
    prods = build_products([
        rr("Z-3", initiated="2024-03-05", cause="Software design", reason="third", status="Open"),
        rr("Z-1", initiated="2024-03-02", cause=" Device Design ", reason=long_reason),
        rr("Z-2", initiated="2024-03-01", cause="Device Design", reason="second"),
    ], "NAY", {})
    recalls, meta = build_recalls(prods)
    assert len(recalls) == 1
    row = recalls.iloc[0]
    assert row["n_products"] == 3
    assert row["event_date_initiated"] == date(2024, 3, 1)          # 최솟값
    assert row["root_cause_display"] == "Device Design / Software design"  # 사전순, 공백 제거 후 고유
    assert row["reason_for_recall"] == long_reason                   # product_res_number 오름차순 첫 행
    assert row["reason_summary"] == "x" * 200 + "…"
    assert row["recall_status"] == "Terminated"
    assert meta["recall_cause_conflicts"] == {"NAY": 1}
    assert meta["recall_status_conflicts"] == {"NAY": 1}


def test_t6_short_reason_unchanged_and_no_conflict():
    recalls, meta = build_recalls(build_products([rr("A-1", reason="short")], "NAY", {}))
    assert recalls.iloc[0]["reason_summary"] == "short"
    assert meta == {"recall_cause_conflicts": {}, "recall_status_conflicts": {}}


def test_t6_recall_count_is_unique_event_number():
    prods = build_products([rr("A-1", ren="E1"), rr("A-2", ren="E1"), rr("B-1", ren="E2")], "NAY", {})
    recalls, _ = build_recalls(prods)
    assert len(prods) == 3 and len(recalls) == 2
    assert sorted(recalls["res_event_number"]) == ["E1", "E2"]


def test_product_code_mismatch_raises_and_case_ignored():
    assert build_products([rr("A-1", code=" nay ")], "NAY", {}).iloc[0]["product_code"] == "NAY"  # D-019
    with pytest.raises(AssertionError):
        build_products([rr("A-1", code="XYZ")], "NAY", {})


def test_duplicate_product_res_number_raises():
    with pytest.raises(AssertionError):
        build_products([rr("A-1"), rr("A-1")], "NAY", {})


# T12 — 리콜 날짜 형식 (YYYY-MM-DD), 실패 → null + 카운터
def test_t12_recall_date_failure_counted():
    failures = {}
    prods = build_products([rr("A-1", initiated="20240301"), rr("A-2", initiated="2024-03-04")], "NAY", failures)
    assert prods.iloc[0]["event_date_initiated"] is None
    assert failures == {"event_date_initiated": 1}
    recalls, _ = build_recalls(prods)
    assert recalls.iloc[0]["event_date_initiated"] == date(2024, 3, 4)


def test_devices_table():
    df = build_devices([{"product_code": "NAY", "device_name": "System", "device_class": "2",
                         "regulation_number": "876.1500", "summary_malfunction_reporting": "Eligible"}], "NAY")
    assert df.iloc[0].to_dict()["device_class"] == "2" and len(df) == 1
