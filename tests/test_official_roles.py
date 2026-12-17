"""C36 (D-063): 기종 카드 공식 역할 원문 — 출처 링크, 참고 번역 표시, 해설·수명·안전성 문장 없음."""
import re
from collections import Counter
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from src.official_roles import (CFR_KEY, CFR_NOTE, IFU_NOTE, MISSING_TEXT, TRANSLATION_LABEL, latest_clearances,
                                load_roles, pdf_url, roles_markdown)

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "data" / "app"
RAW = ROOT / "data" / "raw"
# 앱이 직접 쓴 문장(원문 인용·참고 번역 제외)에 나오면 안 되는 표현: 수명·특징·장단점·안전성 판단(D-062)
AUTHORED_FORBIDDEN = re.compile(r"수명|사용 횟수|특징|장점|단점|작동 방식|원리|안전하|안전한|위험하|위험한|우수|권장|추천|"
                                r"믿을|검증된|혁신|최고")


NO_TEXT_LAYER = {"K171294"}


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def test_file_has_cfr_and_latest_510k_per_card_group():
    roles, meta = load_roles(APP)
    latest = latest_clearances(APP)
    assert list(roles.index) == [CFR_KEY, *latest]
    assert roles.loc[CFR_KEY, "source_url"].startswith("https://www.ecfr.gov/current/title-21/")
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", meta["ecfr_date"])
    for group, row in latest.items():
        r = roles.loc[group]
        assert (r.k_number, r.decision_date) == (row.k_number, row.decision_date)
        assert r.source_url == pdf_url(row.k_number)
        assert r.method in ("text", "image") and r.page.isdigit()
    assert (roles["text_en"] != "").all() and (roles["text_ko"] != "").all()
    assert "da Vinci 5" not in roles.index  # 연결된 510(k) 0건 → 원문 없음


def test_pdf_url_folder():
    assert pdf_url("K231224") == "https://www.accessdata.fda.gov/cdrh_docs/pdf23/K231224.pdf"
    assert pdf_url("K071234") == "https://www.accessdata.fda.gov/cdrh_docs/pdf7/K071234.pdf"
    assert pdf_url("K990144") == "https://www.accessdata.fda.gov/cdrh_docs/pdf/K990144.pdf"


@pytest.mark.skipif(not (RAW / "ecfr_876_1500.xml").exists(), reason="data/raw 원본 없음(Git 밖)")
def test_cfr_text_equals_ecfr_identification_paragraph():
    xml = (RAW / "ecfr_876_1500.xml").read_text(encoding="utf-8")
    plain = norm(re.sub(r"<[^>]+>", " ", xml))
    m = re.search(r"\(a\) Identification\. (.*?) \(b\) Classification", plain)
    roles, _ = load_roles(APP)
    assert norm(roles.loc[CFR_KEY, "text_en"]) == m.group(1)


@pytest.mark.skipif(not (RAW / "fda_510k_pdf").exists(), reason="data/raw 원본 없음(Git 밖)")
def test_510k_text_matches_pdf_page():
    """text: PDF 추출 텍스트에 그대로 있음. image: 판독본 단어의 93% 이상이 문서 텍스트 층(OCR)에 있음.
    빠진 단어는 OCR 오류여야 한다(예: 'do Vinci'). 스캔본 K171294는 텍스트 층이 없어 페이지 이미지 판독만."""
    pypdf = pytest.importorskip("pypdf")
    words = lambda s: Counter(re.findall(r"[a-z0-9]+", s.lower()))  # noqa: E731
    roles, _ = load_roles(APP)
    for group, r in roles.drop(index=CFR_KEY).iterrows():
        pages = [p.extract_text() or "" for p in pypdf.PdfReader(RAW / "fda_510k_pdf" / f"{r.k_number}.pdf").pages]
        page = pages[int(r.page) - 1]
        if r.method == "text":
            assert norm(r.text_en) in re.sub(r"(\w)- (\w)", r"\1-\2", norm(page)), group
            continue
        if r.k_number in NO_TEXT_LAYER:
            assert len(norm(page)) < 50
            continue
        mine, ocr = words(r.text_en), words(page if len(page) > 200 else "\n".join(pages))
        assert sum((mine & ocr).values()) / sum(mine.values()) >= 0.93, group


def split_authored(parts):
    """앱이 쓴 문장만 남긴다: 인용(>)·참고 번역 줄은 원문·번역이라 뺀다."""
    authored, quotes, translations = [], [], []
    for p in parts:
        if p.startswith(">"):
            quotes.append(p)
        elif p.startswith(TRANSLATION_LABEL):
            translations.append(p)
        else:
            authored.append(p)
    return authored, quotes, translations


def test_markdown_every_quote_has_source_link_and_label():
    roles, meta = load_roles(APP)
    for group in [*latest_clearances(APP), "da Vinci 5"]:
        parts = roles_markdown(roles, meta, group)
        authored, quotes, translations = split_authored(parts)
        assert len(quotes) == len(translations) == (2 if group in roles.index else 1)
        for i, p in enumerate(parts):
            if p.startswith(">"):
                assert "](https://" in parts[i - 1], (group, parts[i - 1])  # 인용 바로 위 머리에 출처 링크
                assert parts[i + 1].startswith(TRANSLATION_LABEL + ": ")
        assert all("](https://" in a for a in authored)
        text = " ".join(authored) + CFR_NOTE + IFU_NOTE + MISSING_TEXT
        assert not AUTHORED_FORBIDDEN.search(text), group
        assert "D-0" not in " ".join(parts)
        if group in roles.index:
            assert IFU_NOTE in authored[-1] and roles.loc[group, "k_number"] in authored[-1]


def test_missing_text_shows_pdf_link_only():
    roles, meta = load_roles(APP)
    roles = roles.copy()
    roles.loc["da Vinci X", "text_en"] = ""
    parts = roles_markdown(roles, meta, "da Vinci X")
    assert parts[-1] == MISSING_TEXT and "K171294 문서 PDF" in parts[-2] and len(split_authored(parts)[1]) == 1


def test_status_card_shows_official_text():
    at = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=60)
    at.run()
    at.switch_page("views/status.py")
    at.run()
    at.selectbox(key="device_group").set_value("da Vinci Xi").run()
    assert not at.exception
    body = "\n".join(m.value for m in at.markdown)
    assert "공식 역할 원문" in body and f"{TRANSLATION_LABEL}: " in body
    assert "https://www.accessdata.fda.gov/cdrh_docs/pdf23/K231224.pdf" in body
    assert "> The Intuitive Surgical Endoscopic Instrument Control System (da Vinci Surgical System, Models: IS4000" in body
    assert body.index("공식 역할 원문") < body.index("| 결정일 | K 번호 |")  # 510(k) 표 위
