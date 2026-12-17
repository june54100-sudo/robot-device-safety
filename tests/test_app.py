"""C7 화면 AppTest (명세 §7 T10·T11, PRD §5 상태 전이·V1·V2·V4).

기대값은 앱 코드를 거치지 않고 data/app/ 파일을 csv/json으로 직접 읽어 만든다.
"""
import csv
import json
import os
import shutil
from collections import defaultdict
from pathlib import Path

import pyarrow as pa
import pytest
from streamlit.testing.v1 import AppTest

from src.labels_ko import EVENT_TYPE, PROBLEM, RECALL_STATUS, ROOT_CAUSE, YES_NO, ko, ko_joined

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = str(ROOT / "streamlit_app.py")
STATUS_PAGE = "views/status.py"  # C20 (D-042): 기존 화면은 '현황' 페이지. 기본 페이지는 홈
APP_DIR = ROOT / "data" / "app"

FIXED = [
    "안전성 판단 불가 — 이 도구는 FDA에 접수된 보고·리콜 건수만 보여 준다. "
    "보고 수는 발생률이 아니며 보고 관행 변화(예: 2025년 NAY 급증)를 반영할 수 있다.",
    "event_type은 보고자가 분류한 값이며 기기와의 인과관계를 뜻하지 않는다.",
]
FIXED_ASR = "2019년 6월 이전 요약 보고(ASR)는 MAUDE에 없다."
FIXED_PHL = "57건은 통계가 아니다. PHL은 요약 보고(VMSR) 대상 코드라 보고 1건이 여러 사건을 담을 수 있다."
CAUSES_NOTE = "한 리콜이 여러 원인에 들어갈 수 있어 합이 리콜 수보다 클 수 있다"


def rows(name, base=APP_DIR):
    with open(base / name, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def meta(base=APP_DIR):
    return json.loads((base / "meta.json").read_text(encoding="utf-8"))


def run(app_dir=None, code=None):
    at = AppTest.from_file(SCRIPT, default_timeout=60)
    if app_dir is not None:
        os.environ["RDS_APP_DIR"] = str(app_dir)
    try:
        at.run()
        at.switch_page(STATUS_PAGE)
        at.run()
        if code is not None:
            at.radio(key="code").set_value(code).run()
    finally:
        if app_dir is not None:
            os.environ.pop("RDS_APP_DIR", None)
    assert not at.exception, at.exception
    return at


def texts(at):
    out = []
    for kind in ("markdown", "caption", "error", "subheader", "title"):
        out += [e.value for e in getattr(at, kind)]
    return out


def all_text(at):
    return "\n".join(texts(at))


def frames(at):
    return [d.value for d in at.dataframe]


def frame_with(at, columns):
    found = [f for f in frames(at) if list(f.columns) == columns]
    assert len(found) == 1, [list(f.columns) for f in frames(at)]
    return found[0]


def table_rows(df):
    return [[str(v) for v in r] for r in df.astype(str).itertuples(index=False)]


def chart_datasets(at):
    charts = [e for e in at.main if getattr(e, "type", None) == "vega_lite_chart"]
    out = []
    for c in charts:
        for d in c.proto.datasets:
            out.append(pa.ipc.open_stream(d.data.data).read_all().to_pandas())
    return charts, out


# NAY 화면 전체 차트 수(카드마다 갱신, D-028): A + E(C11) + F(C12) + H(C14). G(C13)는 표
NAY_CHARTS = 4


def chart_data(chart):
    return [pa.ipc.open_stream(d.data.data).read_all().to_pandas() for d in chart.proto.datasets]


def a_chart_datasets(at):
    """A 차트(데이터에 event_category 열이 있는 차트)만. 새 구역 차트는 이 열을 쓰지 않는다(D-028)."""
    charts, _ = chart_datasets(at)
    a = [c for c in charts if any("event_category" in d.columns for d in chart_data(c))]
    return a, [d for c in a for d in chart_data(c)]


@pytest.fixture(scope="module")
def nay():
    return run()


@pytest.fixture(scope="module")
def phl():
    return run(code="PHL")


# ---- T10: 공통 틀 -------------------------------------------------------

def test_t10_default_is_nay(nay):
    assert nay.radio(key="code").value == "NAY"


@pytest.mark.parametrize("which", ["nay", "phl"])
def test_t10_common_frame(which, request):
    at = request.getfixturevalue(which)
    code = "NAY" if which == "nay" else "PHL"
    m = meta()
    text = all_text(at)
    for phrase in FIXED:
        assert phrase in text
    fetched = max(v["fetched_at"] for v in m["snapshot"].values())[:10]
    assert f"스냅샷 {fetched}" in text
    assert f"요약 보고 {m['summary_reports'][code]:,}건" in text
    assert f"보고 {m['totals'][code]['after_r1']:,}건" in text
    assert m["attribution"] in text


def test_t10_no_answer_highlight(nay, phl):
    for at in (nay, phl):
        assert len(at.metric) == 0
        assert len(at.get("badge")) == 0


# ---- T10: NAY 화면 = 파일 ----------------------------------------------

def test_t10_s02_year_totals(nay):
    expected = defaultdict(int)
    for r in rows("nay_yearly.csv"):
        expected[r["year"]] += int(r["n_reports"])
    charts, data = a_chart_datasets(nay)
    assert len(charts) == 1
    assert len(chart_datasets(nay)[0]) == NAY_CHARTS
    totals = [d for d in data if "event_category" not in d.columns]
    assert len(totals) == 1
    got = {str(y): int(n) for y, n in zip(totals[0]["year"], totals[0]["n_reports"])}
    assert got == dict(expected)
    # 막대 위 숫자 층이 이 데이터를 쓴다
    assert '"text"' in charts[0].proto.spec


def test_t10_s02_categories_and_partial_year(nay):
    _, data = a_chart_datasets(nay)
    bars = [d for d in data if "event_category" in d.columns][0]
    assert set(bars["event_category"]) == {"Malfunction", "Injury", "Death", "Other/Unknown"}
    y_last = str(meta()["y_last"])
    partial_labels = set(bars.loc[bars["year"].astype(str) == y_last, "year_label"])
    assert partial_labels == {f"{y_last}*"}
    # "* " 그대로면 마크다운 목록이 되어 * 표시가 사라진다 (C8 배포 화면에서 발견)
    assert f"\\* {y_last}년은 부분 연도" in all_text(nay)
    assert FIXED_ASR in all_text(nay)


TOP_COLS = ["rank", "problem_ko", "problem", "n_reports"]
CAUSE_COLS = ["root_cause_ko", "root_cause_description", "n_recall_events"]


def test_t10_s03_top_problems(nay):
    df = frame_with(nay, TOP_COLS)
    assert table_rows(df) == [[r["rank"], PROBLEM[r["problem"]], r["problem"], r["n_reports"]]
                              for r in rows("nay_top_problems.csv")]


def test_t10_s04_nay_causes(nay):
    df = frame_with(nay, CAUSE_COLS)
    file_rows = [[r["root_cause_description"], r["n_recall_events"]] for r in rows("nay_recall_causes.csv")]
    assert table_rows(df) == [[ROOT_CAUSE[c], c, n] for c, n in file_rows]
    order = sorted(file_rows, key=lambda r: (-int(r[1]), r[0]))
    assert file_rows == order
    assert CAUSES_NOTE in all_text(nay)


RECALL_COLS = ["event_date_initiated", "root_cause_display", "reason_summary", "recall_status"]


@pytest.mark.parametrize("which", ["nay", "phl"])
def test_t10_s04_recall_table(which, request):
    at = request.getfixturevalue(which)
    code = "NAY" if which == "nay" else "PHL"
    expected = [[r["event_date_initiated"], ko_joined(r["root_cause_display"], ROOT_CAUSE, " / "),
                 r["reason_summary"], RECALL_STATUS[r["recall_status"]]]
                for r in rows("recalls_table.csv") if r["product_code"] == code]
    assert expected, "실데이터에서는 두 코드 모두 리콜이 있다"
    assert table_rows(frame_with(at, RECALL_COLS)) == expected


# ---- T10: PHL 화면과 전환 ----------------------------------------------

def test_t10_s05_phl_cases(phl):
    file_rows = rows("phl_cases.csv")
    cols = list(file_rows[0].keys())
    df = frame_with(phl, cols)
    assert len(df) == 57
    tr = {"event_type": lambda v: EVENT_TYPE[v], "problems": lambda v: ko_joined(v, PROBLEM, "; "),
          "summary_report_flag": lambda v: YES_NO[v]}
    assert table_rows(df) == [[tr.get(c, str)(r[c]) for c in cols] for r in file_rows]
    assert FIXED_PHL in all_text(phl)


def test_t10_switch_hides_nay_only_parts(phl, nay):
    _, data = chart_datasets(phl)
    assert data == []  # S-02 없음
    cols = [list(f.columns) for f in frames(phl)]
    assert TOP_COLS not in cols  # S-03 없음
    assert CAUSE_COLS not in cols  # 원인별 표 없음
    assert CAUSES_NOTE not in all_text(phl)
    # NAY에는 PHL 사례 목록과 PHL 문구가 없다
    assert FIXED_PHL not in all_text(nay)
    assert list(rows("phl_cases.csv")[0].keys()) not in [list(f.columns) for f in frames(nay)]


# ---- C10 (D-027): A 차트 event_type 선택 ---------------------------------

def test_c10_default_selects_all_categories(nay):
    assert set(nay.button_group(key="event_types").value) == {"Malfunction", "Injury", "Death", "Other/Unknown"}


@pytest.mark.parametrize("picked", [["Injury", "Death"], ["Death"], ["Malfunction", "Other/Unknown"]])
def test_c10_subset_shows_only_picked_sums(picked):
    at = run()
    at.button_group(key="event_types").set_value(picked).run()
    assert not at.exception
    expected = defaultdict(int)
    for r in rows("nay_yearly.csv"):
        if r["event_category"] in picked:
            expected[r["year"]] += int(r["n_reports"])
    charts, data = a_chart_datasets(at)
    assert len(charts) == 1
    assert len(chart_datasets(at)[0]) == NAY_CHARTS
    bars = [d for d in data if "event_category" in d.columns][0]
    assert set(bars["event_category"]) == set(picked)
    totals = [d for d in data if "event_category" not in d.columns][0]
    assert {str(y): int(n) for y, n in zip(totals["year"], totals["n_reports"])} == dict(expected)
    assert "선택한 event_type" in all_text(at)
    assert FIXED_ASR in all_text(at)
    for phrase in FIXED:  # 고정 문구는 선택과 무관
        assert phrase in all_text(at)


def test_c10_empty_selection_draws_no_chart():
    at = run()
    at.button_group(key="event_types").set_value([]).run()
    assert not at.exception
    assert a_chart_datasets(at)[0] == []
    assert len(chart_datasets(at)[0]) == NAY_CHARTS - 1  # A만 빠지고 새 구역 차트는 남는다
    assert any("하나 이상" in i.value for i in at.info)
    assert FIXED_ASR in all_text(at)


# ---- C11 (D-027): E 문제 유형 × 접수 연도 -----------------------------

E_TITLE = "4. 문제 유형 × 접수 연도 (NAY)"
E_CAPTION = "위 문제 유형 Top 10을 접수 연도(date_received)별로 나눈 보고 수. 칸 색이 진할수록 보고 수가 많다(색은 로그 척도)"


def test_c11_heatmap_matches_file(nay):
    charts, _ = chart_datasets(nay)
    others = [c for c in charts if not any("event_category" in d.columns for d in chart_data(c))]
    assert len(others) == NAY_CHARTS - 1
    heat = [d for c in others for d in chart_data(c) if "problem" in d.columns]
    assert len(heat) == 1
    got = {(r.problem, str(r.year)): int(r.n_reports) for r in heat[0].itertuples()}
    expected = {(r["problem"], r["year"]): int(r["n_reports"]) for r in rows("nay_problem_year.csv")}
    assert got == expected
    assert all("event_category" not in d.columns for c in others for d in chart_data(c))


def test_c11_file_sums_equal_top10():
    per_problem = defaultdict(int)
    for r in rows("nay_problem_year.csv"):
        per_problem[r["problem"]] += int(r["n_reports"])
    assert per_problem == {r["problem"]: int(r["n_reports"]) for r in rows("nay_top_problems.csv")}


def test_c11_wording_fixed_and_absent_on_phl(nay, phl):
    assert E_TITLE in [e.value for e in nay.subheader]
    assert E_CAPTION in [e.value for e in nay.caption]
    assert E_TITLE not in all_text(phl)


# ---- C12 (D-029): F 발생 → 접수 기간 ------------------------------------

F_TITLE = "5. 사건 발생 → FDA 접수 기간 (NAY)"


def test_c12_lag_chart_matches_file(nay):
    charts, _ = chart_datasets(nay)
    lag = [d for c in charts for d in chart_data(c) if "bucket" in d.columns]
    assert lag, "F 차트 없음"
    expected = {r["bucket"]: int(r["n_reports"]) for r in rows("nay_event_lag.csv")}
    for d in lag:
        assert {r.bucket: int(r.n_reports) for r in d.itertuples()} == expected
    missing = rows("nay_event_lag.csv")[-1]
    assert f"발생일 없음 {int(missing['n_reports']):,}건" in all_text(nay)
    assert F_TITLE in [e.value for e in nay.subheader]
    assert F_TITLE not in all_text(run(code="PHL"))
    assert "기한" not in "\n".join(e.value for e in nay.caption)


# ---- C13 (D-030): G 기기 종류 ------------------------------------------

G_TITLE = "6. 기기 종류별 보고 수 (NAY)"


def test_c13_device_table_matches_file(nay, phl):
    df = frame_with(nay, ["device_group", "n_reports", "n_raw_brands"])
    assert table_rows(df) == [[r["device_group"], r["n_reports"], r["n_raw_brands"]]
                              for r in rows("nay_device_groups.csv")]
    unclassified = [r for r in rows("nay_device_groups.csv") if r["device_group"] == "미분류"][0]
    assert f"미분류 {int(unclassified['n_reports']):,}건" in all_text(nay)
    assert G_TITLE in [e.value for e in nay.subheader]
    assert G_TITLE not in all_text(phl)
    assert len(chart_datasets(nay)[0]) == NAY_CHARTS  # 표라서 차트 수 불변


# ---- C14: H 리콜 타임라인 ----------------------------------------------

H_TITLE = "7. 리콜 개시 연도별 이벤트 수 (NAY)"


def test_c14_timeline_matches_file(nay, phl):
    charts, _ = chart_datasets(nay)
    tl = [d for c in charts for d in chart_data(c) if "recall_status" in d.columns]
    assert len(tl) == 1
    got = {(str(r.year), r.recall_status): int(r.n_recall_events) for r in tl[0].itertuples()}
    expected = {(r["year"], r["recall_status"]): int(r["n_recall_events"]) for r in rows("nay_recall_timeline.csv")}
    assert got == expected
    y_last = [r["year"] for r in rows("nay_recall_timeline.csv") if r["is_partial_year"] == "True"][0]
    assert f"\\* {y_last}년은 부분 연도" in all_text(nay)
    assert "개시일 없음 0건" in all_text(nay)
    assert H_TITLE in [e.value for e in nay.subheader]
    assert H_TITLE not in all_text(phl)
    _, phl_data = chart_datasets(phl)
    assert phl_data == []


# ---- C16 (D-036): 구역 번호 = 화면 표시 순서 ---------------------------

NAY_SECTIONS = [
    "1. 연도별 보고 추이 (NAY)",
    "2. 문제 유형 Top 10 (NAY)",
    "3. 리콜 원인 (NAY)",
    E_TITLE,
    F_TITLE,
    G_TITLE,
    H_TITLE,
    "8. 리콜 목록 (NAY)",
]
PHL_SECTIONS = ["1. 리콜 목록 (PHL)", "2. PHL 사례 목록"]


def test_c16_section_numbers_follow_display_order(nay, phl):
    assert [e.value for e in nay.subheader] == NAY_SECTIONS
    assert [e.value for e in phl.subheader] == PHL_SECTIONS


def test_c16_numbering_restarts_after_switch():
    at = run(code="PHL")
    at.radio(key="code").set_value("NAY").run()
    assert [e.value for e in at.subheader] == NAY_SECTIONS


# ---- T11: 빈 결과 -------------------------------------------------------

@pytest.fixture
def empty_phl_dir(tmp_path):
    for p in APP_DIR.iterdir():
        shutil.copy(p, tmp_path / p.name)
    kept = [r for r in rows("recalls_table.csv") if r["product_code"] != "PHL"]
    with open(tmp_path / "recalls_table.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows("recalls_table.csv")[0].keys()))
        w.writeheader()
        w.writerows(kept)
    m = meta()
    m["snapshot"]["recall/PHL"]["last_updated"] = None
    m["snapshot"]["event/PHL"]["last_updated"] = None
    (tmp_path / "meta.json").write_text(json.dumps(m), encoding="utf-8")
    return tmp_path


def test_t11_zero_recalls_and_null_last_updated(empty_phl_dir):
    at = run(empty_phl_dir, code="PHL")
    text = all_text(at)
    assert "해당 없음(리콜 0건)" in text
    assert RECALL_COLS not in [list(f.columns) for f in frames(at)]
    assert "이상사례 미상, 리콜 미상" in text
    assert len(at.dataframe) == 1  # D 사례 목록만


# ---- 상태 전이: 앱 파일 없음 → 오류 한 줄 ---------------------------------

def test_missing_files_show_one_error(tmp_path):
    at = run(tmp_path)
    assert len(at.error) == 1
    assert len(at.dataframe) == 0
    assert chart_datasets(at) == ([], [])
    assert len(at.markdown) == 0 and len(at.caption) == 0


def test_usage_stats_off_for_readonly_home():
    """배포(Vercel)는 홈 폴더가 읽기 전용이다. 사용 통계가 켜지면 new_session이 빠져
    코드 전환 때 이전 요소가 남는다(C8, D-022). ASGI는 환경 변수를 안 읽으므로 설정 파일로 끈다."""
    import subprocess
    import sys

    code = "import app; from streamlit import config; print(config.get_option('browser.gatherUsageStats'))"
    out = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True, check=True)
    assert out.stdout.strip().splitlines()[-1] == "False"


# ---- C15 (D-031): 화면 한국어 라벨 ----------------------------------------

def test_c15_every_displayed_value_has_korean_label():
    """앱 데이터의 영어 범주 값이 모두 사전에 있어야 한다(없으면 화면에 영어가 그대로 남는다)."""
    missing = set()
    missing |= {r["problem"] for f in ("nay_top_problems.csv", "nay_problem_year.csv", "nay_group_top_problems.csv",
                                       "nay_group_problem_year.csv") for r in rows(f)} - set(PROBLEM)
    missing |= {r["root_cause_description"] for r in rows("nay_recall_causes.csv")} - set(ROOT_CAUSE)
    for r in rows("recalls_table.csv"):
        missing |= {c.strip() for c in r["root_cause_display"].split(" / ") if c.strip()} - set(ROOT_CAUSE)
        missing |= {r["recall_status"]} - set(RECALL_STATUS)
    for r in rows("phl_cases.csv"):
        missing |= {p.strip() for p in r["problems"].split(";") if p.strip()} - set(PROBLEM)
        missing |= {r["event_type"]} - set(EVENT_TYPE)
        missing |= {r["summary_report_flag"]} - set(YES_NO)
    missing |= {r["event_category"] for r in rows("nay_yearly.csv")} - set(EVENT_TYPE)
    missing |= {r["recall_status"] for r in rows("nay_recall_timeline.csv")} - set(RECALL_STATUS)
    assert missing == set()


def test_c15_charts_use_korean_labels_and_keep_raw_values(nay):
    charts, data = chart_datasets(nay)
    bars = [d for d in data if "event_category" in d.columns][0]
    assert set(bars["event_label"]) == set(EVENT_TYPE.values())
    heat = [d for d in data if "problem_ko" in d.columns][0]
    assert all(PROBLEM[p] == k for p, k in zip(heat["problem"], heat["problem_ko"]))
    tl = [d for d in data if "status_ko" in d.columns][0]
    assert all(RECALL_STATUS[s] == k for s, k in zip(tl["recall_status"], tl["status_ko"]))


# ---- C17 (D-037): Excel 리포트 묶음 ---------------------------------------

def report_book():
    import pandas as pd
    from openpyxl import load_workbook

    from src.report_xlsx import build_report

    read = lambda n: pd.read_csv(APP_DIR / n, dtype=str, keep_default_na=False)
    data = {"meta": meta(), "yearly": read("nay_yearly.csv"), "top": read("nay_top_problems.csv"),
            "causes": read("nay_recall_causes.csv"), "recalls": read("recalls_table.csv"),
            "phl": read("phl_cases.csv"), "problem_year": read("nay_problem_year.csv"),
            "event_lag": read("nay_event_lag.csv"), "device_groups": read("nay_device_groups.csv"),
            "recall_timeline": read("nay_recall_timeline.csv")}
    raw = build_report(data, FIXED + [FIXED_ASR, FIXED_PHL], "2026-12-16")
    import io
    return load_workbook(io.BytesIO(raw))


@pytest.fixture(scope="module")
def book():
    return report_book()


def sheet_rows(ws):
    values = list(ws.iter_rows(values_only=True))
    header = values[0]
    return [dict(zip(header, v)) for v in values[1:]]


def test_c17_sheet_order_matches_screen_sections(book, nay, phl):
    names = book.sheetnames
    assert names[:2] == ["안내", "규칙"]
    # 시트 "NAY n 제목" ↔ 화면 "n. 제목 (NAY)" (D-036 번호와 같다)
    nay_sheets = [n for n in names if n.startswith("NAY ")]
    phl_sheets = [n for n in names if n.startswith("PHL ")]
    assert len(nay_sheets) == len(nay.subheader) and len(phl_sheets) == len(phl.subheader)
    for sheet, title in zip(nay_sheets, [e.value for e in nay.subheader]):
        assert title.startswith(sheet.split()[1] + ". ")
    for sheet, title in zip(phl_sheets, [e.value for e in phl.subheader]):
        assert title.startswith(sheet.split()[1] + ". ")


def test_c17_counts_equal_app_files(book):
    def col(sheet, name):
        return [r[name] for r in sheet_rows(book[sheet])]

    def ints(file, field):
        return [int(r[field]) for r in rows(file)]

    assert col("NAY 1 연도별 보고 추이", "보고 수") == ints("nay_yearly.csv", "n_reports")
    assert col("NAY 1 연도별 보고 추이", "보고 유형 원문(event_type)") == [r["event_category"] for r in rows("nay_yearly.csv")]
    assert sum(col("NAY 1 연도별 보고 추이", "보고 수")) == meta()["totals"]["NAY"]["after_r1"]
    assert col("NAY 2 문제 유형 Top 10", "보고 수") == ints("nay_top_problems.csv", "n_reports")
    assert col("NAY 2 문제 유형 Top 10", "문제 유형 원문(product_problems)") == [r["problem"] for r in rows("nay_top_problems.csv")]
    assert col("NAY 3 리콜 원인", "리콜 이벤트 수") == ints("nay_recall_causes.csv", "n_recall_events")
    assert col("NAY 4 문제 유형×접수 연도", "보고 수") == ints("nay_problem_year.csv", "n_reports")
    assert col("NAY 5 발생→접수 기간", "보고 수") == ints("nay_event_lag.csv", "n_reports")
    assert col("NAY 6 기기 종류", "보고 수") == ints("nay_device_groups.csv", "n_reports")
    assert col("NAY 7 리콜 개시 연도", "리콜 이벤트 수") == ints("nay_recall_timeline.csv", "n_recall_events")
    for code in ("NAY", "PHL"):
        sheet = f"{code} {8 if code == 'NAY' else 1} 리콜 목록"
        expected = [r["res_event_number"] for r in rows("recalls_table.csv") if r["product_code"] == code]
        assert [str(v) for v in col(sheet, "리콜 이벤트 번호(res_event_number)")] == expected
    assert [str(v) for v in col("PHL 2 사례 목록", "접수일(date_received)")] == [r["date_received"] for r in rows("phl_cases.csv")]


def test_c17_info_has_fixed_notices_source_and_rules(book):
    info = {r["항목"]: r["내용"] for r in sheet_rows(book["안내"])}
    contents = list(info.values())
    for notice in FIXED + [FIXED_ASR, FIXED_PHL]:
        assert notice in contents
    assert info["스냅샷 날짜(R6)"] == "2026-12-16"
    assert any("open.fda.gov" in c for c in contents)
    assert any("공식 번역이 아니다" in c for c in contents)
    rules = [r["규칙"] for r in sheet_rows(book["규칙"])]
    assert {"D-029", "D-030", "D-031"} <= set(rules) and rules[:7] == [f"R{i}" for i in range(1, 8)]


def test_c17_no_images_or_charts(book):
    for ws in book.worksheets:
        assert ws._images == [] and ws._charts == []


def report_data_tables():
    import pandas as pd

    from src.report_xlsx import section_tables

    read = lambda n: pd.read_csv(APP_DIR / n, dtype=str, keep_default_na=False)
    return section_tables({"yearly": read("nay_yearly.csv"), "top": read("nay_top_problems.csv"),
                           "causes": read("nay_recall_causes.csv"), "recalls": read("recalls_table.csv"),
                           "phl": read("phl_cases.csv"), "problem_year": read("nay_problem_year.csv"),
                           "event_lag": read("nay_event_lag.csv"), "device_groups": read("nay_device_groups.csv"),
                           "recall_timeline": read("nay_recall_timeline.csv")})


def test_c24_review_columns_only_on_item_sheets(book):
    from src.report_xlsx import REVIEW_DECISION, REVIEW_REASON, REVIEW_SHEETS

    assert set(REVIEW_SHEETS) == {"NAY 8 리콜 목록", "PHL 1 리콜 목록", "PHL 2 사례 목록"}
    for ws in book.worksheets:
        header = [c.value for c in ws[1]]
        if ws.title in REVIEW_SHEETS:
            assert header[-2:] == [REVIEW_DECISION, REVIEW_REASON]
            assert ws.max_row > 1
            for row in ws.iter_rows(min_row=2, min_col=len(header) - 1, values_only=True):
                assert row == (None, None)  # 빈 칸
        else:
            assert REVIEW_DECISION not in header and REVIEW_REASON not in header
            assert ws.data_validations.dataValidation == []


def test_c24_existing_columns_unchanged(book):
    from src.report_xlsx import REVIEW_SHEETS

    norm = lambda v: "" if v is None else str(v)
    for name, df in report_data_tables().items():
        values = list(book[name].iter_rows(values_only=True))
        width = len(df.columns)
        assert list(values[0][:width]) == list(df.columns)
        assert len(values[0]) == width + (2 if name in REVIEW_SHEETS else 0)
        assert [[norm(v) for v in r[:width]] for r in values[1:]] == \
            [[norm(v) for v in r] for r in df.itertuples(index=False)]


def test_c24_review_decision_dropdown(book):
    from src.report_xlsx import REVIEW_CHOICES, REVIEW_SHEETS

    for name in REVIEW_SHEETS:
        ws = book[name]
        dvs = ws.data_validations.dataValidation
        assert len(dvs) == 1
        dv = dvs[0]
        assert dv.type == "list" and dv.allow_blank and dv.showErrorMessage
        assert dv.formula1 == '"관련 있음,제외,추가 확인"' == '"' + ",".join(REVIEW_CHOICES) + '"'
        letter = ws.cell(row=1, column=ws.max_column - 1).column_letter
        assert str(dv.sqref) == f"{letter}2:{letter}{ws.max_row}"


def test_c24_info_explains_review_columns(book):
    info = {r["항목"]: r["내용"] for r in sheet_rows(book["안내"])}
    assert "관련 있음 / 제외 / 추가 확인" in info["검토 열"]
    assert "저장하거나 판단하지 않는다" in info["검토 열"]


def test_c17_download_button_on_both_codes(nay, phl):
    for at in (nay, phl):
        buttons = at.get("download_button")
        assert len(buttons) == 1
        assert buttons[0].proto.label == "리포트 내보내기 (Excel)"


# ---- C18 (D-038): 원문 묶음 드릴다운 ------------------------------------------

NARR_COLS = ["group", "n_reports", "rep_text", "rep_date_received", "maude"]
MAUDE_PREFIX = "https://www.accessdata.fda.gov/scripts/cdrh/cfdocs/cfmaude/detail.cfm?mdrfoi__id="


def narr_frames(at):
    return [f for f in frames(at) if list(f.columns) == NARR_COLS]


def test_c18_default_shows_no_narratives(nay, phl):
    assert narr_frames(nay) == []
    assert nay.selectbox(key="narr_top").value is None
    assert nay.selectbox(key="narr_py_problem").value is None
    assert nay.selectbox(key="narr_py_year").disabled
    assert not [s for s in phl.selectbox if s.key and s.key.startswith("narr")]


def test_c18_top_problem_drilldown_sums_to_row():
    top = rows("nay_top_problems.csv")
    at = run()
    picked = top[1]["problem"]
    at.selectbox(key="narr_top").set_value(picked).run()
    assert not at.exception
    (df,) = narr_frames(at)
    assert int(df["n_reports"].sum()) == int(top[1]["n_reports"])
    groups = df[df["maude"] != ""]
    assert len(groups) >= 1 and groups["maude"].str.startswith(MAUDE_PREFIX).all()
    assert groups["maude"].str.endswith("&pc=NAY").all()
    assert f"전체 연도 보고 {int(top[1]['n_reports']):,}건" in all_text(at)
    assert "번역·요약 없음" in all_text(at)
    assert f"**2의 원문 묶음 — {ko(picked, PROBLEM)}**" in all_text(at)  # 구역 번호 = 화면 2


def test_c18_cell_drilldown_sums_to_cell_and_hides_zero_years():
    py = rows("nay_problem_year.csv")
    problem = py[0]["problem"]
    cells = {r["year"]: int(r["n_reports"]) for r in py if r["problem"] == problem}
    at = run()
    at.selectbox(key="narr_py_problem").set_value(problem).run()
    year_box = at.selectbox(key="narr_py_year")
    assert list(year_box.options) == [f"{y}*" if r["is_partial_year"] == "True" else y
                                      for r in py if r["problem"] == problem and int(r["n_reports"]) > 0
                                      for y in [r["year"]]]
    year = max(y for y, n in cells.items() if n > 0 and y != max(cells))  # 마지막 완전 연도
    year_box.set_value(year).run()
    assert not at.exception
    (df,) = narr_frames(at)
    assert int(df["n_reports"].sum()) == cells[year]


# ---- C19 (D-040): 기기 종류 필터 ----------------------------------------------

GROUP = "da Vinci Xi"
NOT_FILTERED = "기기 종류 필터와 무관 (전체 기준)"


def group_rows(name, group=GROUP):
    return [{k: v for k, v in r.items() if k != "device_group"} for r in rows(name) if r["device_group"] == group]


@pytest.fixture(scope="module")
def xi():
    at = run()
    at.selectbox(key="device_group").set_value(GROUP).run()
    assert not at.exception, at.exception
    return at


def lag_and_heat(at):
    charts, _ = chart_datasets(at)
    sets = [d for c in charts for d in chart_data(c)]
    return [d for d in sets if "bucket" in d.columns], [d for d in sets if "problem" in d.columns]


def test_c19_default_is_all_and_has_no_group_captions(nay, phl):
    box = nay.selectbox(key="device_group")
    assert box.value == "전체"
    assert list(box.options)[1:] == [r["device_group"] for r in rows("nay_device_groups.csv") if int(r["n_reports"]) > 0]
    assert "기기 종류:" not in all_text(nay) and NOT_FILTERED not in all_text(nay)
    assert not [s for s in phl.selectbox if s.key == "device_group"]


def test_c19_group_sections_use_group_files(xi):
    # 1 연도 합계
    expected = defaultdict(int)
    for r in group_rows("nay_group_yearly.csv"):
        expected[r["year"]] += int(r["n_reports"])
    _, data = a_chart_datasets(xi)
    totals = [d for d in data if "event_category" not in d.columns][0]
    assert {str(y): int(n) for y, n in zip(totals["year"], totals["n_reports"])} == dict(expected)
    # 2 Top 10
    assert table_rows(frame_with(xi, TOP_COLS)) == [[r["rank"], ko(r["problem"], PROBLEM), r["problem"],
                                                     r["n_reports"]] for r in group_rows("nay_group_top_problems.csv")]
    # 4 히트맵, 5 기간
    lag, heat = lag_and_heat(xi)
    assert {(r.problem, str(r.year)): int(r.n_reports) for r in heat[0].itertuples()} == \
        {(r["problem"], r["year"]): int(r["n_reports"]) for r in group_rows("nay_group_problem_year.csv")}
    assert {r.bucket: int(r.n_reports) for r in lag[0].itertuples()} == \
        {r["bucket"]: int(r["n_reports"]) for r in group_rows("nay_group_event_lag.csv")}


def test_c19_captions_sections_and_unfiltered_parts(xi, nay):
    n = int(next(r["n_reports"] for r in rows("nay_device_groups.csv") if r["device_group"] == GROUP))
    caps = [e.value for e in xi.caption]
    assert caps.count(f"기기 종류: **{GROUP}** 보고 {n:,}건만 집계 (기기 종류 필터, D-040)") == 4  # 1·2·4·5
    assert caps.count(NOT_FILTERED) == 4  # 3·6·7·8
    assert [e.value for e in xi.subheader] == NAY_SECTIONS
    # 필터와 무관한 구역의 표는 전체 화면과 같다
    for cols in (CAUSE_COLS, RECALL_COLS):
        assert frame_with(xi, cols).equals(frame_with(nay, cols))
    # 고정 문구 유지, 원문 묶음 선택 상자 없음
    for text in FIXED + [FIXED_ASR]:
        assert text in all_text(xi)
    assert not [s for s in xi.selectbox if s.key and s.key.startswith("narr")]
    assert "원문 묶음은 기기 종류 '전체'에서만" in all_text(xi)


def test_c19_back_to_all_restores_original_values(nay):
    at = run()
    at.selectbox(key="device_group").set_value(GROUP).run()
    at.selectbox(key="device_group").set_value("전체").run()
    assert table_rows(frame_with(at, TOP_COLS)) == table_rows(frame_with(nay, TOP_COLS))
    lag, heat = lag_and_heat(at)
    lag0, heat0 = lag_and_heat(nay)
    assert lag[0].equals(lag0[0]) and heat[0].equals(heat0[0])
    a, a0 = a_chart_datasets(at)[1], a_chart_datasets(nay)[1]
    assert len(a) == len(a0) and all(x.equals(y) for x, y in zip(a, a0))
    assert "기기 종류:" not in all_text(at)
