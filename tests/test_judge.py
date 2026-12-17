"""C31 (D-055): 가설 판정 계산(scripts/judge.py) — 명세 §6 일치 규칙·판정식, PRD §2.

기대값은 tests/fixtures/expected_answers.json. 측정 행은 합성 값(실제 측정은 사용자가 results/judgment.csv에 기록).
"""
import csv
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("judge", ROOT / "scripts" / "judge.py")
judge = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(judge)
EXPECTED = json.loads((ROOT / "tests" / "fixtures" / "expected_answers.json").read_text(encoding="utf-8"))

Q2_OK = "Material Split, Cut or Torn; Break; Material Frayed"


def row(q, path, seconds, answer="", no_answer=False, timed_out=False):
    return {"question": q, "path": path, "seconds": str(seconds), "answer": answer,
            "no_answer": str(no_answer).lower(), "timed_out": str(timed_out).lower()}


def good_dashboard():
    return [row("Q1", "dashboard", 30, "2025"), row("Q2", "dashboard", 20, Q2_OK),
            row("Q3", "dashboard", 15, "Device Design")]


# ── 일치 규칙 ──
@pytest.mark.parametrize("answer,ok", [("2025", True), (" 2025년 ", True), ("2024", False), ("", False),
                                       ("2024 또는 2025", False)])
def test_q1_match(answer, ok):
    assert judge.match("Q1", answer, EXPECTED) is ok


@pytest.mark.parametrize("answer,ok", [
    (Q2_OK, True),
    ("break;  MATERIAL   FRAYED ; material split, cut or torn", True),  # casefold·공백 정리, 순서 무관
    ("Material Split, Cut or Torn; Break", False),                       # 2개
    ("Material Split, Cut or Torn; Break; Material Fragmentation", False),
    ("Material Split, Cut or Torn; Break; Material Frayed; Output Problem", False),
    ("재료 갈라짐; 파손; 재료 해어짐", False),                             # 번역 대응 안 함
])
def test_q2_match(answer, ok):
    assert judge.match("Q2", answer, EXPECTED) is ok


def test_q2_boundary_tie_rule():
    exp = {"Q2": {"confirmed": ["A", "B"], "boundary": ["C", "D"], "tie_at_boundary": True}}
    assert judge.match("Q2", "A; B; C", exp) is True
    assert judge.match("Q2", "A; B; D", exp) is True
    assert judge.match("Q2", "A; C; D", exp) is False


@pytest.mark.parametrize("answer,ok", [("Device Design", True), ("  device   design ", True),
                                       ("Software design", False), ("설계", False)])
def test_q3_match(answer, ok):
    assert judge.match("Q3", answer, EXPECTED) is ok


def test_q3_tie_any_of_tied_causes():
    exp = {"Q3": {"causes": ["X", "Y"]}}
    assert judge.match("Q3", "y", exp) is True


def test_no_answer_or_timeout_never_matches():
    r = judge.score(row("Q1", "baseline", 600, "2025", timed_out=True), EXPECTED)
    assert r["match"] == "false" and r["seconds"] == "600"
    r = judge.score(row("Q1", "baseline", 900, "", timed_out=True), EXPECTED)
    assert r["seconds"] == "600"  # 상한값으로 기록
    r = judge.score(row("Q3", "baseline", 200, "Device Design", no_answer=True), EXPECTED)
    assert r["match"] == "false"


def test_answer_key():
    assert judge.score(row("Q1", "dashboard", 1, "2025년"), EXPECTED)["answer_key"] == "2025"
    assert judge.score(row("Q2", "dashboard", 1, Q2_OK), EXPECTED)["answer_key"] == \
        "break|material frayed|material split, cut or torn"


# ── 판정식 ──
def test_all_pass_is_support():
    rows = good_dashboard() + [row("Q1", "baseline", 300, "2025"), row("Q2", "baseline", 300, Q2_OK),
                               row("Q3", "baseline", 300, "Device Design")]
    res = judge.verdict(rows, EXPECTED)
    assert res["outcomes"] == {"Q1": ("pass", ""), "Q2": ("pass", ""), "Q3": ("pass", "")}
    assert res["verdict"] == "지지"


def test_baseline_no_answer_without_fail():
    rows = good_dashboard() + [row("Q1", "baseline", 600, timed_out=True), row("Q2", "baseline", 250, no_answer=True),
                               row("Q3", "baseline", 300, "Device Design")]
    res = judge.verdict(rows, EXPECTED)
    assert [res["outcomes"][q][0] for q in ("Q1", "Q2", "Q3")] == ["baseline_no_answer", "baseline_no_answer", "pass"]
    assert res["verdict"] == "기존 경로 미응답"


@pytest.mark.parametrize("dash,base,reason", [
    (row("Q1", "dashboard", 30, "2024"), row("Q1", "baseline", 300, "2025"), "dashboard_mismatch"),
    (row("Q1", "dashboard", 300, "2025"), row("Q1", "baseline", 300, "2025"), "not_faster"),  # 같으면 더 빠르지 않음
    (row("Q1", "dashboard", 30, "2025"), row("Q1", "baseline", 300, "2023"), "baseline_different_answer"),
])
def test_fail_reasons_make_rejection(dash, base, reason):
    rows = [dash, base, row("Q2", "dashboard", 20, Q2_OK), row("Q2", "baseline", 300, Q2_OK),
            row("Q3", "dashboard", 15, "Device Design"), row("Q3", "baseline", 300, "Device Design")]
    res = judge.verdict(rows, EXPECTED)
    assert res["outcomes"]["Q1"] == ("fail", reason)
    assert res["verdict"] == "기각"


def test_incomplete_measurement_gives_no_verdict():
    res = judge.verdict(good_dashboard(), EXPECTED)  # baseline 행 시간 없음
    assert res["verdict"] is None and res["missing"]


def test_template_file_has_six_rows_baseline_first():
    with open(ROOT / "results" / "judgment.csv", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert [(r["question"], r["path"], r["order"]) for r in rows] == [
        (q, p, o) for q in ("Q1", "Q2", "Q3") for p, o in (("baseline", "1"), ("dashboard", "2"))]
    assert all(r["path_ref"] == "D-021" for r in rows)
    assert list(rows[0].keys()) == judge.COLUMNS
