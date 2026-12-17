"""C18 (D-038) 원문 문구 묶음 테스트."""
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from src.narratives import (KEY_LEN, REP_LEN, ROW_GROUP, ROW_NONE, ROW_OTHER, TOP_GROUPS, first_description,
                            group_key, maude_url, narrative_frame, narrative_groups, rep_text)

APP = Path(__file__).resolve().parents[1] / "data" / "app"
DESC, ADD = "Description of Event or Problem", "Additional Manufacturer Narrative"


def rec(key, *texts):
    return {"mdr_report_key": key, "mdr_text": [{"text_type_code": t, "text": s} for t, s in texts]}


# ---------- 규칙 단위 ----------
def test_first_description_skips_additional_and_takes_first():
    assert first_description(rec("1", (ADD, "a"), (DESC, "first"), (DESC, "second"))) == "first"
    assert first_description(rec("1", (ADD, "a"))) is None
    assert first_description({"mdr_report_key": "1"}) is None


@pytest.mark.parametrize("text, key", [
    ("It was reported on 12/03/2024, lot 123-45.", "IT WAS REPORTED ON 0 0 0 LOT 0 0"),
    ("  a\n\tb  ", "A B"),
    ("Pt #7: énergie", "PT 0 NERGIE"),
    ("...", ""),
    (None, ""),
    ("", ""),
])
def test_group_key_normalization(text, key):
    assert group_key(text) == key


def test_group_key_prefix_length():
    assert len(group_key("A" * 500)) == KEY_LEN
    assert group_key("X" * KEY_LEN + "tail1") == group_key("X" * KEY_LEN + "different tail")


def test_rep_text_truncation_and_url():
    assert rep_text("a" * REP_LEN) == "a" * REP_LEN
    assert rep_text("a" * (REP_LEN + 1)) == "a" * REP_LEN + "…"
    assert maude_url("123") == ("https://www.accessdata.fda.gov/scripts/cdrh/cfdocs/cfmaude/detail.cfm"
                                "?mdrfoi__id=123&pc=NAY")


# ---------- 단위 집계 (합성) ----------
def synth(n_groups):
    """그룹 g(1..n_groups)는 g건. 원문 없음 2건. 모두 문제 P, 2024·2025 접수."""
    recs, ev, pr = [], [], []
    k = 0
    for g in range(1, n_groups + 1):
        for i in range(g):
            k += 1
            recs.append(rec(str(k), (DESC, f"template {chr(64 + g)} case {k}")))
            ev.append({"mdr_report_key": str(k), "date_received": date(2024 + i % 2, 1, 1),
                       "year_received": 2024 + i % 2})
            pr.append({"mdr_report_key": str(k), "problem": "P"})
    for _ in range(2):
        k += 1
        recs.append(rec(str(k), (ADD, "only additional")))
        ev.append({"mdr_report_key": str(k), "date_received": date(2025, 1, 1), "year_received": 2025})
        pr.append({"mdr_report_key": str(k), "problem": "P"})
    ev, pr = pd.DataFrame(ev), pd.DataFrame(pr)
    texts = narrative_frame(recs, set(ev["mdr_report_key"]))
    top = pd.DataFrame({"rank": [1], "problem": ["P"], "n_reports": [len(ev)]})
    return narrative_groups(texts, pr, ev, top), len(ev)


def test_top_groups_other_and_none_rows_sum_to_unit():
    out, total = synth(TOP_GROUPS + 3)
    allyr = out[out["year"].isna()]
    assert allyr["n_reports"].sum() == total
    groups = allyr[allyr["row_type"] == ROW_GROUP]
    assert list(groups["group_rank"]) == list(range(1, TOP_GROUPS + 1))
    assert list(groups["n_reports"]) == sorted(groups["n_reports"], reverse=True)
    assert groups["n_reports"].iloc[0] == TOP_GROUPS + 3
    other = allyr[allyr["row_type"] == ROW_OTHER].iloc[0]
    assert other["n_groups"] == 3 and other["n_reports"] == 1 + 2 + 3
    assert allyr[allyr["row_type"] == ROW_NONE]["n_reports"].tolist() == [2]
    by_year = out[out["year"].notna()].groupby("year")["n_reports"].sum()
    assert by_year.sum() == total and set(by_year.index) == {2024, 2025}


def test_no_other_row_when_few_groups_and_rep_is_latest_then_largest_key():
    out, _ = synth(3)
    allyr = out[out["year"].isna()]
    assert ROW_OTHER not in set(allyr["row_type"])
    top_group = allyr[allyr["group_rank"] == 1].iloc[0]  # 템플릿 C: 키 4,5,6 → 2025 접수는 5
    assert top_group["rep_mdr_report_key"] == "5"
    assert top_group["rep_text"] == "template C case 5"


def test_missing_raw_record_raises():
    ev = pd.DataFrame([{"mdr_report_key": "9", "date_received": date(2024, 1, 1), "year_received": 2024}])
    pr = pd.DataFrame([{"mdr_report_key": "9", "problem": "P"}])
    texts = narrative_frame([], {"9"})
    top = pd.DataFrame({"rank": [1], "problem": ["P"], "n_reports": [1]})
    with pytest.raises(ValueError):
        narrative_groups(texts, pr, ev, top)


# ---------- 앱 파일 (D-038, C18 기준: 묶음 합 = 해당 칸 보고 수) ----------
@pytest.fixture(scope="module")
def groups():
    return pd.read_csv(APP / "nay_narrative_groups.csv", dtype={"rep_mdr_report_key": str})


def test_file_all_years_sum_equals_top_problem_reports(groups):
    top = pd.read_csv(APP / "nay_top_problems.csv")
    s = groups[groups["year"].isna()].groupby("problem")["n_reports"].sum()
    assert s.reindex(top["problem"]).tolist() == top["n_reports"].tolist()


def test_file_cell_sum_equals_problem_year_cells(groups):
    py = pd.read_csv(APP / "nay_problem_year.csv")
    cells = py[py["n_reports"] > 0].set_index(["problem", "year"])["n_reports"].sort_index()
    s = groups[groups["year"].notna()].assign(year=lambda d: d["year"].astype(int)) \
        .groupby(["problem", "year"])["n_reports"].sum().sort_index()
    assert s.index.equals(cells.index)
    assert s.tolist() == cells.tolist()


def test_file_unit_shape(groups):
    for _, u in groups.groupby(["problem", groups["year"].fillna(0)]):
        g = u[u["row_type"] == ROW_GROUP]
        assert len(g) <= TOP_GROUPS and list(g["group_rank"]) == list(range(1, len(g) + 1))
        assert (u["row_type"] == ROW_OTHER).sum() <= 1 and (u["row_type"] == ROW_NONE).sum() <= 1
        if (u["row_type"] == ROW_OTHER).any():
            assert len(g) == TOP_GROUPS
    g = groups[groups["row_type"] == ROW_GROUP]
    assert g["rep_mdr_report_key"].str.fullmatch(r"\d+").all()
    assert (g["rep_text"].str.len() <= REP_LEN + 1).all()


def test_file_size_budget():
    assert (APP / "nay_narrative_groups.csv").stat().st_size < 1_000_000
