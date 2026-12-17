"""C33 (D-058): 기종 근거 요약 — 항목·순서·형식·화면 위치. 숫자는 보고 목록 파일에서 독립 재계산해 대조한다."""
import io
import os
import re
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest
from openpyxl import load_workbook
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "data" / "app"
SCRIPT = str(ROOT / "streamlit_app.py")
CATS = ["Malfunction", "Injury", "Death", "Other/Unknown"]
FORBIDDEN = re.compile(r"안전하|안전한|위험하|위험한|우수|혁신|최고|뛰어|권장|추천|믿을|위험도|발생률이 높")


@pytest.fixture(scope="module")
def reports():
    df = pd.read_parquet(APP / "reports_list.parquet")
    return df[df["product_code"] == "NAY"]


@pytest.fixture(scope="module")
def inputs():
    from src.evidence_summary import load_inputs
    return load_inputs(APP)


def independent_yearly(reports, group):
    g = reports[reports["device_group"] == group]
    return {(int(y), c): n for (y, c), n in g.groupby(["year_received", "event_category"]).size().items()}


def independent_top(reports, group):
    g = reports[reports["device_group"] == group]
    c = Counter(p for s in g["problems"] for p in set(x for x in s.split("; ") if x))
    ranked = sorted(c.items(), key=lambda kv: (-kv[1], kv[0]))
    cut = ranked[9][1] if len(ranked) >= 10 else 0
    return {p: n for p, n in ranked if n >= cut}


def test_summary_groups(inputs):
    from src.evidence_summary import summary_groups
    groups = summary_groups(inputs)
    assert "미분류" not in groups and "복수 표기" not in groups and "브랜드명 없음" not in groups
    assert "da Vinci Xi" in groups and "EndoWrist·기구·부속" in groups


@pytest.mark.parametrize("group", ["da Vinci Xi", "da Vinci SP", "EndoWrist·기구·부속"])
def test_numbers_match_independent_recount(inputs, reports, group):
    from src.evidence_summary import summary_parts
    s = summary_parts(inputs, group)
    yearly = {(int(r.year), c): int(getattr(r, c.replace("/", "_"))) for r in s["yearly"].itertuples() for c in CATS}
    assert {k: v for k, v in yearly.items() if v} == independent_yearly(reports, group)
    assert s["total"] == int((reports["device_group"] == group).sum()) == int(s["yearly"]["합계"].sum())
    assert dict(zip(s["top"]["problem"], s["top"]["n_reports"].astype(int))) == independent_top(reports, group)


def test_clearances_and_recalls_match_existing_rules(inputs):
    from src.device_cards import group_clearances, load_clearances
    from src.recall_links import event_groups
    from src.evidence_summary import summary_parts
    s = summary_parts(inputs, "da Vinci Xi")
    cl, _ = load_clearances(APP)
    assert list(s["clearances"]["k_number"]) == list(group_clearances(cl, "da Vinci Xi")["k_number"])
    prod = pd.read_csv(APP / "recall_products.csv", dtype=str, keep_default_na=False)
    linked = {e for e, gs in event_groups(prod[prod["product_code"] == "NAY"]).items() if "da Vinci Xi" in gs}
    assert set(s["recalls"]["res_event_number"]) == linked
    rec = pd.read_csv(APP / "recalls_table.csv", dtype=str)
    assert s["recalls_all"] == rec.loc[rec["product_code"] == "NAY", "res_event_number"].nunique()


@pytest.fixture(scope="module")
def xi_book(inputs):
    from src.evidence_summary import build_summary
    return load_workbook(io.BytesIO(build_summary(inputs, "da Vinci Xi")))


def cells(ws):
    return [str(v) for row in ws.iter_rows(values_only=True) for v in row if v is not None]


def test_xlsx_one_sheet_sections_in_order(xi_book):
    assert xi_book.sheetnames == ["요약"]
    text = cells(xi_book["요약"])
    heads = ["기종 근거 요약 — da Vinci Xi", "1. 보고 수", "2. 주요 문제 유형", "3. 510(k)", "4. 리콜", "5. 출처"]
    pos = [next(i for i, t in enumerate(text) if t.startswith(h)) for h in heads]
    assert pos == sorted(pos)
    joined = "\n".join(text)
    for must in ["안전성 판단 불가", "제조사 구분이 아니다", "부분 연도", "한 리콜이 여러 기종에 걸릴 수 있다",
                 "open.fda.gov", "openFDA 갱신일"]:
        assert must in joined, must
    assert not FORBIDDEN.search(joined)
    assert not re.search(r"D-0\d\d", joined)


def test_xlsx_numbers_are_numeric_and_no_images(xi_book):
    ws = xi_book["요약"]
    assert ws._images == [] and ws._charts == []
    nums = [v for row in ws.iter_rows(values_only=True) for v in row if isinstance(v, int)]
    assert nums  # 숫자 셀이 숫자형


def test_filename_safe():
    from src.evidence_summary import summary_filename
    name = summary_filename("EndoWrist·기구·부속", "2026-12-16")
    assert name.endswith("_2026-12-16.xlsx") and not re.search(r'[\\/:*?"<>|]', name)
    assert summary_filename("da Vinci(모델 미표기)", "2026-12-16").startswith("robot-device-safety_")


def test_route_handler_valid_and_invalid():
    import app as asgi
    try:
        ok = asgi.summary(SimpleNamespace(query_params={"group": "da Vinci SP"}))
        assert ok.status_code == 200 and ok.body[:2] == b"PK"
        assert "attachment" in ok.headers["content-disposition"]
        bad = asgi.summary(SimpleNamespace(query_params={"group": "미분류"}))
        assert bad.status_code == 400
        assert asgi.summary(SimpleNamespace(query_params={})).status_code == 400
    finally:
        os.environ.pop("RDS_REPORT_ROUTE", None)


def page():
    at = AppTest.from_file(SCRIPT, default_timeout=60)
    at.run()
    at.switch_page("views/status.py")
    at.run()
    assert not at.exception, at.exception
    return at


def box_text(at):
    return [m.value for m in at.markdown if "기종 근거 요약" in m.value]


def test_status_box_only_when_group_selected():
    at = page()
    assert box_text(at) == []
    at.selectbox(key="device_group").set_value("da Vinci Xi").run()
    assert not at.exception, at.exception
    lines = box_text(at)
    assert len(lines) == 1
    from src.evidence_summary import load_inputs, summary_parts
    s = summary_parts(load_inputs(APP), "da Vinci Xi")
    assert f"보고 {s['total']:,}건" in lines[0] and f"510(k) {len(s['clearances'])}건" in lines[0]
    assert f"연결 리콜 {len(s['recalls'])}건" in lines[0]
    assert len(at.get("download_button")) == 2  # 기존 리포트 + 요약
    assert len(at.metric) == 0


def test_status_box_hidden_for_non_device_group():
    at = page()
    at.selectbox(key="device_group").set_value("미분류").run()
    assert box_text(at) == []


def test_asgi_mode_summary_is_route_link():
    os.environ["RDS_REPORT_ROUTE"] = "1"
    try:
        at = page()
        at.selectbox(key="device_group").set_value("da Vinci Xi").run()
    finally:
        os.environ.pop("RDS_REPORT_ROUTE", None)
    assert not at.exception
    urls = [b.proto.url for b in at.get("link_button")]
    assert urls == ["/report.xlsx", "/summary.xlsx?group=da%20Vinci%20Xi"]
    assert len(at.get("download_button")) == 0
