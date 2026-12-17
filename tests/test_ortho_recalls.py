"""C42 (D-071): OLO·HAW 리콜 → 로봇 플랫폼 다중 연결 파일과 정형·신경 로봇 페이지 리콜 구역.

기대값은 앱 코드를 거치지 않고 data/app/ortho_recalls.csv(있으면 data/raw 원본)를 직접 읽어 만든다.
"""
import csv
import gzip
import json
import re
from collections import defaultdict
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from src.ortho_recalls import event_platforms, product_platforms

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "data" / "app"
RAW = ROOT / "data" / "raw"
NOT_ROBOT, OTHER = "로봇 아님·미분류", "기타 로봇(이름만)"

with open(APP / "ortho_recalls.csv", encoding="utf-8", newline="") as f:
    ROWS = list(csv.DictReader(f))


# ---------- 규칙 단위 ----------
@pytest.mark.parametrize("text, expected", [
    ("MAKO Total Knee application with ROSA Knee compatibility", ["Mako", "ROSA"]),  # 다중 연결, D-067 순서
    ("Mazor X Stealth Edition®", ["Mazor"]),
    ("rio robotic arm interactive orthopedic system", ["Mako"]),  # 소문자·RIO
    ("Ultra-precise PROSAIC drill guide", [NOT_ROBOT]),  # 단어 경계: PROSAIC ≠ ROSA
    ("Robotic arm drape, sterile", [OTHER]),
    ("StealthStation S8 navigation", [NOT_ROBOT]),
    (None, [NOT_ROBOT]),
    ("CORI™ Surgical System; REAL INTELLIGENCE", ["CORI"]),  # 같은 플랫폼 두 단어 → 1개
])
def test_product_platforms(text, expected):
    assert product_platforms(text) == expected


def test_event_union_drops_not_robot_when_any_linked():
    assert event_platforms([[NOT_ROBOT], ["ROSA"], ["Mako"]]) == ["Mako", "ROSA"]
    assert event_platforms([[NOT_ROBOT], [OTHER]]) == [OTHER]
    assert event_platforms([[NOT_ROBOT], [NOT_ROBOT]]) == [NOT_ROBOT]


# ---------- 파일 불변식 ----------
def test_file_codes_unique_events_and_order():
    assert {r["product_code"] for r in ROWS} == {"OLO", "HAW"}
    keys = [(r["product_code"], r["res_event_number"]) for r in ROWS]
    assert len(keys) == len(set(keys))  # (코드, 이벤트)당 1행 = R5
    codes = [r["product_code"] for r in ROWS]
    assert codes == sorted(codes, key=["OLO", "HAW"].index)
    for code in ("OLO", "HAW"):  # 개시일 내림차순, 결측 맨 뒤
        dates = [r["event_date_initiated"] for r in ROWS if r["product_code"] == code]
        filled = [d for d in dates if d]
        assert filled == sorted(filled, reverse=True)
        assert dates[:len(filled)] == filled


def test_platforms_column_valid():
    allowed = {"Mazor", "Mako", "VELYS", "CORI", "NAVIO", "ExcelsiusGPS", "ROSA", "neuromate", "Cirq",
               "Stealth Autoguide", "TSolution One", "CUVIS", "Skywalker", OTHER}
    for r in ROWS:
        parts = r["platforms"].split("; ")
        assert parts == [NOT_ROBOT] or (set(parts) <= allowed and len(parts) == len(set(parts)))
    assert "recalling_firm" not in ROWS[0] and "product_description" not in ROWS[0]  # 제조사·원문 없음


@pytest.mark.skipif(not (RAW / "recall" / "OLO").exists(), reason="data/raw 없음(Git 밖)")
def test_file_matches_raw_independently():
    """원본에서 직접: 제품 수 합 = manifest total, 이벤트 수 = 고유 res_event_number, 플랫폼 = 독립 정규식."""
    manifest = json.loads((RAW / "manifest.json").read_text())
    words = {"Mazor": ["MAZOR"], "Mako": ["MAKO", "RIO"], "VELYS": ["VELYS"], "CORI": ["CORI", "REAL INTELLIGENCE"],
             "NAVIO": ["NAVIO"], "ExcelsiusGPS": ["EXCELSIUS"], "ROSA": ["ROSA"], "neuromate": ["NEUROMATE"],
             "Cirq": ["CIRQ"], "Stealth Autoguide": ["AUTOGUIDE"], "TSolution One": ["TSOLUTION"],
             "CUVIS": ["CUVIS"], "Skywalker": ["SKYWALKER"]}
    for code in ("OLO", "HAW"):
        found = defaultdict(set)
        n = 0
        for p in sorted((RAW / "recall" / code).glob("page_*.jsonl.gz")):
            with gzip.open(p, "rt", encoding="utf-8") as f:
                for line in f:
                    rec = json.loads(line)
                    n += 1
                    text = re.sub(r"[®™¿]", "", rec.get("product_description") or "").upper()
                    hits = {k for k, ws in words.items() if any(re.search(rf"\b{re.escape(w)}\b", text) for w in ws)}
                    if not hits and re.search(r"\bROBOT(IC)?\b", text):
                        hits = {OTHER}
                    found[rec["res_event_number"]] |= hits
        assert n == manifest[f"recall/{code}"]["total"]
        rows = {r["res_event_number"]: r for r in ROWS if r["product_code"] == code}
        assert set(rows) == set(found)
        assert sum(int(r["n_products"]) for r in rows.values()) == n
        for ev, hits in found.items():
            got = set(rows[ev]["platforms"].split("; "))
            assert got == (hits or {NOT_ROBOT}), ev


def test_existing_recall_files_untouched():
    """D-071: 기존 리콜 파일은 NAY·PHL만."""
    with open(APP / "recalls_table.csv", encoding="utf-8", newline="") as f:
        assert {r["product_code"] for r in csv.DictReader(f)} == {"NAY", "PHL"}
    with open(APP / "recall_products.csv", encoding="utf-8", newline="") as f:
        assert {r["product_code"] for r in csv.DictReader(f)} == {"NAY", "PHL"}


# ---------- 페이지 ----------
def expected(code):
    rows = [r for r in ROWS if r["product_code"] == code]
    robot = [r for r in rows if r["platforms"] != NOT_ROBOT]
    counts = defaultdict(int)
    for r in robot:
        for p in r["platforms"].split("; "):
            counts[p] += 1
    return rows, robot, dict(counts)


@pytest.fixture(scope="module")
def page():
    at = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=60)
    at.run()
    at.switch_page("views/ortho.py")
    at.run()
    assert not at.exception, at.exception
    return at


def recall_tables(at):
    """리콜 구역의 표 2개 = 페이지 표 중 마지막 2개(플랫폼별 리콜 수, 로봇 리콜 목록)."""
    return [d.value for d in at.dataframe][-2:]


@pytest.mark.parametrize("code", ["OLO", "HAW"])
def test_page_recall_section(page, code):
    page.radio(key="ortho_code").set_value(code).run()
    assert not page.exception
    rows, robot, counts = expected(code)
    text = "\n".join(e.value for e in page.markdown)
    assert (f"{code} 리콜 {len(rows):,}건 중 제품 설명에 로봇 플랫폼 이름이 있는 리콜 **{len(robot):,}건**, "
            f"로봇 아님·미분류 **{len(rows) - len(robot):,}건**") in text
    assert any(s.value == "4. 리콜" for s in page.subheader)
    counts_df, list_df = recall_tables(page)
    assert dict(zip(counts_df["platform"], counts_df["n_recalls"])) == counts
    assert len(list_df) == len(robot)
    assert list(list_df["platforms"]) == [r["platforms"] for r in robot]  # 파일 순서 그대로
    assert len(page.get("metric")) == 0


def test_page_recall_wording_no_rates(page):
    page.radio(key="ortho_code").set_value("OLO").run()
    text = "\n".join([c.value for c in page.caption] + [m.value for m in page.markdown])
    assert "안전성 비교가 아니며" in text and "원인·시간 관계를 뜻하지 않는다" in text
    assert "플랫폼별 합은 로봇 리콜 수와 다를 수 있다" in text
    assert not re.search(r"리콜\s?(률|율|비율)|리콜이 (많|적)", text)
    assert "D-0" not in text
