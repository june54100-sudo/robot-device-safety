"""C46 (D-077): 도입 검토 비교표.

기대값은 앱 코드(src/compare·evidence_summary)를 거치지 않고 data/app/ 파일을 직접 읽어 만든다.
리콜 연결은 recall_products.csv의 기종 열(C22 규칙 결과)을 직접 쪼개 센다.
"""
import io
import os
import re
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest
from openpyxl import load_workbook
from starlette.datastructures import QueryParams
from streamlit.testing.v1 import AppTest

from src import compare as cp

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "data" / "app"
SCRIPT = str(ROOT / "streamlit_app.py")
CATS = ["Malfunction", "Injury", "Death", "Other/Unknown"]
GROUPS8 = ["da Vinci Xi", "da Vinci Si", "da Vinci SP", "da Vinci X", "da Vinci S", "da Vinci 5",
           "da Vinci(모델 미표기)", "EndoWrist·기구·부속"]  # D-077 대상·표시 순서
KR_MAP = {"da Vinci Xi": "IS4000", "da Vinci Si": "IS3000", "da Vinci SP": "SP1098", "da Vinci X": "IS4200",
          "da Vinci S": "IS2000", "da Vinci 5": "IS5000"}  # D-077 기종 대응
FORBIDDEN = re.compile(r"추천|우수|권장|최고|적합|안전하|안전한|순위|점수|비율|%")
read = lambda name: pd.read_csv(APP / name, dtype=str, keep_default_na=False)


@pytest.fixture(scope="module")
def inputs():
    return cp.load_inputs(APP)


def test_groups_and_fixed_order(inputs):
    assert cp.compare_groups(inputs) == GROUPS8
    assert cp.ordered(inputs, ["EndoWrist·기구·부속", "da Vinci SP", "da Vinci Xi"]) == [
        "da Vinci Xi", "da Vinci SP", "EndoWrist·기구·부속"]
    for bad in (["da Vinci Xi"], GROUPS8[:4], ["da Vinci Xi", "미분류"], ["da Vinci Xi", "da Vinci Xi"]):
        with pytest.raises(ValueError):
            cp.ordered(inputs, bad)


@pytest.mark.parametrize("group", GROUPS8)
def test_values_equal_independent(inputs, group):
    c = cp.column(inputs, group)
    # 보고 수: 그룹 연도 파일 합
    gy = read("nay_group_yearly.csv")
    gy = gy[gy["device_group"] == group].assign(n=lambda d: d["n_reports"].astype(int))
    assert c["by_type"] == {k: int(gy.loc[gy["event_category"] == k, "n"].sum()) for k in CATS}
    assert c["total"] == int(gy["n"].sum())
    years = sorted(gy.loc[gy["n"] > 0, "year"].astype(int))
    assert c["span"] == f"{years[0]}–{years[-1]}"
    # 문제 유형 상위 5(동점 포함)
    top = read("nay_group_top_problems.csv")
    top = top[(top["device_group"] == group) & (top["rank"].astype(int) <= 5)]
    assert c["top"] == [(p, int(n)) for p, n in zip(top["problem"], top["n_reports"])]
    # 510(k): 기기명 묶음(C30) 결과 = 카드와 같은 함수 대신 D-030 규칙 재적용
    from src.aggregate import device_group as dg
    cl = read("clearances_nay.csv")
    cl = cl[cl["device_name"].map(dg) == group]
    assert c["clearances"] == len(cl)
    assert c["first_clear"] == (cl["decision_date"].min() if len(cl) else None)
    assert c["last_clear"] == (cl["decision_date"].max() if len(cl) else None)
    # 연결 리콜: 제품 행의 기종 열(원문 전체로 만든 값, 설명 열은 앞 300자뿐) → 이벤트 단위
    prods = read("recall_products.csv")
    prods = prods[prods["product_code"] == "NAY"]
    events = {e for e, d in zip(prods["res_event_number"], prods["device_groups"]) if group in d.split("; ")}
    rec = read("recalls_table.csv")
    rec = rec[(rec["product_code"] == "NAY") & rec["res_event_number"].isin(events)]
    assert c["recalls"] == rec["res_event_number"].nunique() == len(events)
    assert c["latest_recall"] == (rec["event_date_initiated"].max() if len(rec) else None)
    # 국내 보유: 모델 코드 대응
    kr = read("kr_robot_holdings.csv")
    if group in KR_MAP:
        k = kr[kr["model_code"] == KR_MAP[group]]
        assert c["kr_devices"] == int(k["n_devices"].astype(int).sum()) > 0
        assert c["kr_institutions"] == k["institution_id"].nunique()
    else:
        assert c["kr_devices"] is None and c["cells"]["국내 보유"] == cp.KR_NA
    # 사용 목적 원문
    roles = read("official_roles.csv").set_index("key")
    if group in roles.index and roles.loc[group, "text_en"]:
        assert c["cells"]["사용 목적 원문"].startswith(roles.loc[group, "text_en"])
        assert roles.loc[group, "k_number"] in c["cells"]["사용 목적 원문"]
    else:
        assert c["cells"]["사용 목적 원문"] == cp.NO_ROLE


def test_known_values(inputs):
    """D-046 기록값(리콜 연결 수)·D-050 대수와 같다."""
    assert cp.column(inputs, "da Vinci Xi")["recalls"] == 38
    assert cp.column(inputs, "da Vinci SP")["recalls"] == 9
    assert cp.column(inputs, "da Vinci Xi")["kr_devices"] == 110
    assert cp.column(inputs, "da Vinci 5")["cells"]["사용 목적 원문"] == cp.NO_ROLE


def test_no_ranking_or_recommendation_words(inputs):
    df = cp.table(inputs, ["da Vinci Xi", "da Vinci SP", "EndoWrist·기구·부속"])
    cells = "\n".join(df.astype(str).to_numpy().ravel())
    # 사용 목적 원문 칸(FDA 원문 인용)은 제외하고 본다
    own = "\n".join(v for r, *vals in df.itertuples(index=False) if r != "사용 목적 원문" for v in vals)
    assert not FORBIDDEN.search(own), FORBIDDEN.search(own)
    assert "추천·순위가 아니다" in cp.FIXED_NOTE and "분모" in cp.FIXED_NOTE
    assert not FORBIDDEN.search(cp.FIXED_NOTE.replace("추천·순위가 아니다", ""))
    assert cells


def test_xlsx(inputs):
    body = cp.build_compare(inputs, ["da Vinci SP", "da Vinci Xi"])
    ws = load_workbook(io.BytesIO(body)).active
    assert ws.title == "비교표"
    rows = [[c for c in r] for r in ws.iter_rows(values_only=True)]
    flat = "\n".join(str(v) for r in rows for v in r if v is not None)
    assert cp.FIXED_NOTE in flat and "D-0" not in flat
    head = next(r for r in rows if r[0] == "항목")
    assert list(head[:4]) == ["항목", "da Vinci Xi", "da Vinci SP", cp.REVIEW_COLUMN]
    body_rows = [r for r in rows if r[0] in cp.ROWS]
    assert [r[0] for r in body_rows] == list(cp.ROWS)
    assert all(r[3] in (None, "") for r in body_rows)  # 검토 의견 칸은 비어 있음
    for label in cp.REVIEW_FOOTER:
        assert any(r[0] == label for r in rows)
    df = cp.table(inputs, ["da Vinci Xi", "da Vinci SP"])
    for r, xr in zip(df.itertuples(index=False), body_rows):
        assert list(r) == list(xr[:3])
    own = "\n".join(str(v) for r in body_rows if r[0] != "사용 목적 원문" for v in r[1:3])
    assert not FORBIDDEN.search(own)


def test_route_valid_and_invalid():
    import app as asgi  # import 때 RDS_REPORT_ROUTE=1을 설정한다 → 끝나면 지운다
    try:
        ok = asgi.compare(SimpleNamespace(query_params=QueryParams("groups=da+Vinci+SP&groups=da+Vinci+Xi")))
        assert ok.status_code == 200 and ok.body[:2] == b"PK"
        assert "attachment" in ok.headers["content-disposition"]
        for q in ("", "groups=da+Vinci+SP", "groups=da+Vinci+SP&groups=%EB%AF%B8%EB%B6%84%EB%A5%98",
                  "&".join(f"groups={g}" for g in ["da+Vinci+Xi", "da+Vinci+Si", "da+Vinci+SP", "da+Vinci+X"])):
            assert asgi.compare(SimpleNamespace(query_params=QueryParams(q))).status_code == 400, q
    finally:
        os.environ.pop("RDS_REPORT_ROUTE", None)


def open_compare():
    at = AppTest.from_file(SCRIPT, default_timeout=60)
    at.run()
    at.switch_page("views/compare.py")
    at.run()
    assert not at.exception, at.exception
    return at


def page_text(at):
    return "\n".join([*(e.value for e in at.markdown), *(e.value for e in at.caption), *(e.value for e in at.info)])


def test_page_empty_then_table(inputs):
    at = open_compare()
    assert at.title[0].value == cp.TITLE
    assert cp.FIXED_NOTE in page_text(at) and cp.COUNT_HINT in page_text(at)
    assert len(at.table) == 0 and len(at.metric) == 0
    at.multiselect(key="compare_groups").set_value(["da Vinci SP"]).run()
    assert len(at.table) == 0
    at.multiselect(key="compare_groups").set_value(["da Vinci SP", "da Vinci Xi"]).run()
    assert not at.exception, at.exception
    shown = at.table[0].value
    assert list(shown.columns) == ["da Vinci Xi", "da Vinci SP"]
    expected = cp.table(inputs, ["da Vinci Xi", "da Vinci SP"], screen=True).set_index("항목")
    assert shown.equals(expected)
    assert len(at.get("download_button")) == 1 and len(at.metric) == 0


def test_page_asgi_link():
    os.environ["RDS_REPORT_ROUTE"] = "1"
    try:
        at = open_compare()
        at.multiselect(key="compare_groups").set_value(["da Vinci X", "da Vinci Si"]).run()
    finally:
        os.environ.pop("RDS_REPORT_ROUTE", None)
    assert not at.exception
    assert [b.proto.url for b in at.get("link_button")] == [
        "/compare.xlsx?groups=da+Vinci+Si&groups=da+Vinci+X"]
    assert len(at.get("download_button")) == 0


# --- C47 (D-078): 사용 목적 원문 행 배치 ---
ROW_ORDER = ["510(k)", "보고 수", "문제 유형 상위", "연결 리콜", "국내 보유", "사용 목적 원문"]  # D-078 그대로


def test_d078_row_order_screen_and_xlsx(inputs):
    assert list(cp.table(inputs, ["da Vinci Xi", "da Vinci SP"])["항목"]) == ROW_ORDER
    assert list(cp.table(inputs, ["da Vinci Xi", "da Vinci SP"], screen=True)["항목"]) == ROW_ORDER
    ws = load_workbook(io.BytesIO(cp.build_compare(inputs, ["da Vinci Xi", "da Vinci SP"]))).active
    assert [r[0] for r in ws.iter_rows(values_only=True) if r[0] in ROW_ORDER] == ROW_ORDER


def test_d078_screen_cell_has_no_quote_but_xlsx_has_full(inputs):
    roles = read("official_roles.csv").set_index("key")
    groups = ["da Vinci Xi", "da Vinci SP", "da Vinci 5"]
    screen = cp.table(inputs, groups, screen=True).set_index("항목").loc["사용 목적 원문"]
    full = cp.table(inputs, groups).set_index("항목").loc["사용 목적 원문"]
    for g in ["da Vinci Xi", "da Vinci SP"]:
        r = roles.loc[g]
        assert screen[g] == f"{r.k_number}(결정일 {r.decision_date}) · 전문은 표 아래"
        assert r.text_en not in screen[g] and r.text_en[:40] not in screen[g]
        assert full[g].startswith(r.text_en) and r.text_ko in full[g]
    assert screen["da Vinci 5"] == full["da Vinci 5"] == cp.NO_ROLE


def test_d078_page_expanders_hold_full_text(inputs):
    roles = read("official_roles.csv").set_index("key")
    at = open_compare()
    at.multiselect(key="compare_groups").set_value(["da Vinci 5", "da Vinci SP", "da Vinci Xi"]).run()
    assert not at.exception, at.exception
    labels = [e.label for e in at.expander]
    assert labels == [f"da Vinci Xi — {roles.loc['da Vinci Xi', 'k_number']}",
                      f"da Vinci SP — {roles.loc['da Vinci SP', 'k_number']}", "da Vinci 5"]
    for exp, g in zip(at.expander[:2], ["da Vinci Xi", "da Vinci SP"]):
        md = "\n".join(m.value for m in exp.markdown)
        quoted = "\n".join(line[2:] if line.startswith("> ") else line.lstrip(">") for line in md.split("\n"))
        assert roles.loc[g, "text_en"] in quoted and roles.loc[g, "text_ko"] in md
    assert at.expander[2].markdown[0].value == cp.NO_ROLE
    table_text = "\n".join(at.table[0].value.to_numpy().ravel())
    assert roles.loc["da Vinci Xi", "text_en"][:40] not in table_text
