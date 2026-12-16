"""T13: L2(data/app)에서 계산한 Q1·Q2·Q3 답 = 독립 스크립트 기대값 (명세 §5, §7 T13, PRD §2).

기대값 파일 `tests/fixtures/expected_answers.json`은 `scripts/expected_answers.py`(src/ 미사용)가 만든다.
네트워크·data/raw 없이 돈다(커밋된 L2와 기대값 파일만 읽음).
"""
import json
from pathlib import Path

import pandas as pd

from src.aggregate import q1_answer, q2_answer, q3_answer

ROOT = Path(__file__).resolve().parents[1]
EXP = json.loads((ROOT / "tests" / "fixtures" / "expected_answers.json").read_text(encoding="utf-8"))
APP = ROOT / "data" / "app"
META = json.loads((APP / "meta.json").read_text(encoding="utf-8"))


def test_t13_expected_file_is_consistent():
    # 교차 확인에서 bug·last_updated 불일치가 없을 때만 기대값을 쓴다 (명세 §5)
    assert all(d["kind"] == "unit_difference" for d in EXP["discrepancies"])
    for q in ("Q1", "Q2", "Q3"):
        assert EXP["count_check"][q]["last_updated_matches_manifest"]


def test_t13_q1_matches_expected():
    y = pd.read_csv(APP / "nay_yearly.csv")
    totals = y.groupby("year")["n_reports"].sum()
    y_last = int(y.loc[y["is_partial_year"], "year"].max())
    assert y_last == EXP["Q1"]["y_last_partial"]
    a = q1_answer(totals, y_last)
    assert (a["year"], a["delta"]) == (EXP["Q1"]["year"], EXP["Q1"]["delta"])
    assert {str(k): int(v) for k, v in totals.items()} == EXP["Q1"]["by_year"]


def test_t13_q2_matches_expected():
    a = q2_answer(pd.read_csv(APP / "nay_top_problems.csv"))
    assert a["confirmed"] == EXP["Q2"]["confirmed"]
    assert a["boundary"] == EXP["Q2"]["boundary"]
    assert a["c3"] == EXP["Q2"]["c3"]


def test_t13_q3_matches_expected():
    a = q3_answer(pd.read_csv(APP / "nay_recall_causes.csv"))
    assert a["causes"] == EXP["Q3"]["causes"]
    assert a["k"] == EXP["Q3"]["k"]
