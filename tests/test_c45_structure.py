"""C45 (D-075): 기기 구조 페이지.

기대 건수는 앱 코드(src/device_structure)를 거치지 않고 parquet을 직접 읽어 대문자 포함 검사로 센다.
"""
import os
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from src import device_structure as ds

ROOT = Path(__file__).resolve().parents[1]
LIST = ROOT / "data" / "app" / "reports_list.parquet"
PDF = ROOT / "data" / "raw" / "fda_510k_pdf" / f"{ds.SOURCE_K}.pdf"
RULE = {"console": "CONSOLE", "patient_cart": "PATIENT SIDE CART", "vision_cart": "VISION SIDE CART",
        "endoscope": "ENDOSCOPE", "instrument": "INSTRUMENT"}  # D-075 그대로


@pytest.fixture(scope="module")
def reports():
    return pd.read_parquet(LIST)


def independent_count(df, keyword):
    nay = df[df["product_code"] == "NAY"]
    return int(nay["text_head"].fillna("").str.upper().str.contains(keyword, regex=False).sum())


def test_parts_follow_rule():
    assert {p.key: p.keyword for p in ds.PARTS} == RULE


def test_counts_equal_independent(reports):
    stats = {s["key"]: s for s in ds.part_stats(reports)}
    for key, kw in RULE.items():
        assert stats[key]["count"] == independent_count(reports, kw), key
        assert stats[key]["count"] > 0


def test_counts_equal_explore_filter(reports):
    """보고 탐색과 같은 경로: filter_reports(전체 조건) 뒤 키워드 정규식."""
    import re
    from src.aggregate import CATEGORIES
    from src.reports_list import ALL, filter_reports
    nay = reports[reports["product_code"] == "NAY"]
    years = (int(nay["year_received"].min()), int(nay["year_received"].max()))
    found = filter_reports(nay, years, ALL, list(CATEGORIES), None)
    for p in ds.PARTS:
        pat = re.compile(re.escape(p.keyword), re.IGNORECASE)
        assert ds.matches(reports, p.keyword).shape[0] == int(found["text_head"].str.contains(pat, na=False).sum())


def test_top_problems_independent(reports):
    rows = ds.matches(reports, "CONSOLE")
    counts = {}
    for cell in rows["problems"].fillna(""):
        for v in {x for x in cell.split("; ") if x}:
            counts[v] = counts.get(v, 0) + 1
    expected = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:5]
    assert ds.top_problems(rows) == expected


def test_explore_href():
    assert ds.explore_href("PATIENT SIDE CART") == "explore?code=NAY&q=PATIENT+SIDE+CART"


@pytest.mark.skipif(not PDF.exists(), reason="원본 510(k) PDF(data/raw, 커밋 안 함) 없음")
def test_quotes_are_verbatim_in_source():
    from pypdf import PdfReader
    text = " ".join(" ".join((pg.extract_text() or "").split()) for pg in PdfReader(PDF).pages)
    for p in ds.PARTS:
        for sentence in p.quote_en.split(". "):
            assert " ".join(sentence.split()).rstrip(".") in text, (p.key, sentence)


def test_scene_html_safe_and_complete(reports):
    html = ds.scene_html(ds.part_stats(reports), "bogus")
    assert "실제 제품 형상 아님" in html
    assert '"console"' in html and "let selected = \"console\";" in html  # 잘못된 값 → 첫 부위
    assert "<script src" not in html and "http://" not in html.replace("https://", "")  # 외부 스크립트 없음
    assert html.count("</script>") == 1
    # C51(D-082): WebGL 렌더러 + canvas 2D 대체 경로 + '동작 보기'(기본 끔) + 움직임 표기
    assert "getContext('webgl2'" in html and "getContext('2d')" in html
    assert 'id="motion" aria-pressed="false"' in html and ds.MOTION_NOTE in html


def test_page_renders():
    at = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=60)
    at.run()
    at.switch_page("views/structure.py")
    at.run()
    assert not at.exception, at.exception
    assert at.title[0].value == "기기 구조"
    text = "\n".join([e.value for e in at.caption] + [e.value for e in at.info])
    assert ds.NOT_REAL_SHAPE in text and ds.NOT_CAUSE in text and ds.SOURCE_URL in text
    assert "D-0" not in "\n".join(e.value for e in [*at.markdown, *at.caption])
    table = at.dataframe[0].value
    assert list(table["keyword"]) == list(RULE.values())
    assert list(table["link"])[0] == "explore?code=NAY&q=CONSOLE"
