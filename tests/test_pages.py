"""C20 (D-042): 여러 페이지 구조 — 홈(기본)·현황·읽는 법·용어집.

현황 페이지의 값·구역 번호는 tests/test_app.py가 그대로 확인한다(그 파일은 현황 페이지로 옮겨 가서 실행).
기대값은 앱 코드를 거치지 않고 data/app/ 파일을 csv/json으로 직접 읽어 만든다.
"""
import csv
import json
import os
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from tests.test_app import FIXED, FIXED_ASR, FIXED_PHL

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = str(ROOT / "streamlit_app.py")
APP_DIR = ROOT / "data" / "app"
PAGES = {"home": None, "status": "views/status.py", "explore": "views/explore.py", "recalls": "views/recalls.py", "compare": "views/compare.py", "ortho": "views/ortho.py", "kr": "views/kr_holdings.py", "guide": "views/guide.py"}
ATTRIBUTION = "Data provided by the U.S. Food and Drug Administration (https://open.fda.gov)"


def open_page(page, app_dir=None):
    at = AppTest.from_file(SCRIPT, default_timeout=60)
    if app_dir is not None:
        os.environ["RDS_APP_DIR"] = str(app_dir)
    try:
        at.run()
        if PAGES[page]:
            at.switch_page(PAGES[page])
            at.run()
    finally:
        os.environ.pop("RDS_APP_DIR", None)
    assert not at.exception, at.exception
    return at


def markdown_text(at):
    return "\n".join(e.value for e in at.markdown)


def all_text(at):
    out = []
    for kind in ("markdown", "caption", "error", "subheader", "title"):
        out += [e.value for e in getattr(at, kind)]
    return "\n".join(out)


@pytest.fixture(scope="module")
def pages():
    return {name: open_page(name) for name in PAGES}


def test_default_page_is_home(pages):
    home = pages["home"]
    assert [t.value for t in home.title] == ["로봇 의료기기 안전정보"]
    assert len(home.get("radio")) == 0  # 제품코드 선택은 현황 페이지에만


def test_status_page_keeps_mvp_title_and_code_choice(pages):
    status = pages["status"]
    assert [t.value for t in status.title] == ["로봇 의료기기 보고·리콜 현황"]
    assert status.radio(key="code").value == "NAY"


@pytest.mark.parametrize("name", list(PAGES))
def test_every_page_shows_safety_notice_and_source(pages, name):
    """D-042: 고정 경고 문구는 모든 페이지 맨 위에, 출처 표기는 맨 아래에."""
    at = pages[name]
    text = markdown_text(at)
    for notice in FIXED:
        assert notice in text, name
    assert FIXED[0] in at.markdown[0].value, name  # 페이지의 첫 본문 = 경고 박스
    assert ATTRIBUTION in "\n".join(c.value for c in at.caption), name


@pytest.mark.parametrize("name", list(PAGES))
def test_no_metric_cards_on_any_page(pages, name):
    assert len(pages[name].get("metric")) == 0  # D-015: 요약 수치 카드 금지


def test_home_scope_table_equals_app_files(pages):
    meta = json.loads((APP_DIR / "meta.json").read_text(encoding="utf-8"))
    with open(APP_DIR / "recalls_table.csv", encoding="utf-8", newline="") as f:
        recalls = list(csv.DictReader(f))
    df = pages["home"].dataframe[0].value
    assert list(df["code"]) == ["NAY", "PHL"]
    for _, row in df.iterrows():
        code = row["code"]
        assert int(row["n_reports"]) == meta["totals"][code]["after_r1"]
        assert int(row["n_recalls"]) == len({r["res_event_number"] for r in recalls if r["product_code"] == code})
        assert row["event_updated"] == meta["snapshot"][f"event/{code}"]["last_updated"]
        assert row["recall_updated"] == meta["snapshot"][f"recall/{code}"]["last_updated"]
    snap = max(v["fetched_at"] for v in meta["snapshot"].values() if v.get("fetched_at"))[:10]
    assert f"스냅샷 {snap} 수집" in all_text(pages["home"])


def test_home_links_to_status_and_guide(pages):
    links = [e.proto.page for e in pages["home"].get("page_link")]
    assert links == ["status", "explore", "recalls", "appendix", "kr-holdings", "guide"]  # page_link proto에는 url_path가 담긴다


def test_home_intro_cards_and_limits(pages):
    """C34 (D-059): 소개 문장, 이동 카드마다 설명 1줄. '할 수 있는 것/없는 것' 목록은 두지 않는다(사용자 결정)."""
    from views.home import INTRO, PRIMARY_LINKS, SECONDARY_LINKS

    home = pages["home"]
    captions = [c.value for c in home.caption]
    assert INTRO in captions
    for _, _, _, description in [*PRIMARY_LINKS, *SECONDARY_LINKS]:
        assert description in captions
    assert len(home.expander) == 0
    assert "할 수 있는 것" not in all_text(home) and "할 수 없는 것" not in all_text(home)
    assert "데이터 범위" in [s.value for s in home.subheader]  # 범위 표는 접지 않는다


def test_guide_has_all_fixed_notices_rules_and_glossary(pages):
    guide = pages["guide"]
    text = markdown_text(guide)
    for notice in [*FIXED, FIXED_ASR, FIXED_PHL]:
        assert notice in text
    for i in range(1, 8):  # 규칙·용어집은 마크다운(표 셀은 마크다운을 그리지 않고 긴 문장이 잘림)
        assert f"- **R{i}** " in text
    for term in ["MAUDE", "제품코드", "부분 연도", "스냅샷", "참고 번역"]:
        assert f"| {term} |" in text
    assert "발생률" in text  # FDA 안내: 보고만으로 발생률·비교를 하지 않는다


def test_guide_uses_no_rate_or_risk_numbers(pages):
    """읽는 법은 정적 설명이다. 앱 숫자(보고 수)를 쓰지 않는다(57건 고정 문구 제외)."""
    text = all_text(pages["guide"]).replace(FIXED_PHL, "")
    assert "%" not in text and "149,905" not in text


def test_home_missing_files_shows_one_error_and_no_numbers(tmp_path):
    at = open_page("home", tmp_path)
    assert len(at.error) == 1
    assert len(at.dataframe) == 0


def test_guide_renders_without_app_files(tmp_path):
    at = open_page("guide", tmp_path)
    assert len(at.error) == 0 and "| MAUDE |" in markdown_text(at)
