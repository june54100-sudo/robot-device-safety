"""C30 (D-054): 기기 그룹 설명 카드 — FDA 510(k) 값 그대로, 모든 문장에 출처 링크, 그룹 선택 시에만."""
import csv
import json
import re
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = str(ROOT / "streamlit_app.py")
APP = ROOT / "data" / "app"
FORBIDDEN = re.compile(r"안전하|안전한|위험하|위험한|우수|혁신|최고|최초|뛰어|권장|추천|믿을|검증된")


def csv_rows():
    with open(APP / "clearances_nay.csv", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def test_file_matches_api_total_and_yearly():
    rows = csv_rows()
    meta = json.loads((APP / "clearances_nay_meta.json").read_text(encoding="utf-8"))
    yearly = json.loads((APP / "clearances_yearly.json").read_text(encoding="utf-8"))["NAY"]
    assert len(rows) == len({r["k_number"] for r in rows}) == meta["api_total"] == yearly["api_total"]
    if meta["last_updated"] == yearly["last_updated"]:
        years = {}
        for r in rows:
            years[r["decision_date"][:4]] = years.get(r["decision_date"][:4], 0) + 1
        assert years == {str(k): v for k, v in yearly["years"].items()}


def expected(group):
    from src.aggregate import device_group
    return sorted((r for r in csv_rows() if device_group(r["device_name"]) == group),
                  key=lambda r: r["decision_date"])


def test_every_sentence_has_source_link_and_no_promo_words():
    from src.device_cards import CARD_GROUPS, DETAIL_NOTE, NOTICE, card_markdown, load_clearances
    df, meta = load_clearances(APP)
    for g in CARD_GROUPS:
        parts = card_markdown(df, meta, g)
        for p in parts:
            for line in p.split("\n"):
                if line.startswith("|---") or line.startswith("| 결정일"):
                    continue
                assert "](https://" in line, (g, line)
        assert not FORBIDDEN.search(" ".join(parts) + NOTICE + DETAIL_NOTE)
        rows = expected(g)
        k_links = re.findall(r"\[(K\d+)\]\(https://www\.accessdata\.fda\.gov/scripts/cdrh/cfdocs/cfpmn/pmn\.cfm\?ID=(K\d+)\)",
                             " ".join(parts))
        assert sorted(a for a, _ in k_links) == sorted(r["k_number"] for r in rows)
        assert all(a == b for a, b in k_links)
        if rows:
            assert f"510(k) {len(rows)}건" in parts[1]
            assert f"첫 결정일 {rows[0]['decision_date']}" in parts[1] and rows[-1]["decision_date"] in parts[1]
        else:
            assert "연결된 510(k) 없음" in parts[1]


def page(path):
    at = AppTest.from_file(SCRIPT, default_timeout=60)
    at.run()
    at.switch_page(path)
    at.run()
    assert not at.exception, at.exception
    return at


def card_labels(at):
    return [e.label for e in at.expander if e.label.startswith("기기 설명")]


def body(at):
    return "\n".join(m.value for m in at.markdown)


def test_status_card_only_when_group_selected():
    at = page("views/status.py")
    assert card_labels(at) == []
    at.selectbox(key="device_group").set_value("da Vinci Xi").run()
    assert card_labels(at) == ["기기 설명 — da Vinci Xi (FDA 510(k) 기록)"]
    assert f"510(k) {len(expected('da Vinci Xi'))}건" in body(at)


def test_explore_card_only_when_group_selected():
    at = page("views/explore.py")
    assert card_labels(at) == []
    at.selectbox(key="x_group").set_value("da Vinci SP").run()
    assert card_labels(at) == ["기기 설명 — da Vinci SP (FDA 510(k) 기록)"]
    assert f"510(k) {len(expected('da Vinci SP'))}건" in body(at)
    assert len(at.dataframe) == 1  # 카드 표는 마크다운이라 보고 목록 표 수는 그대로


def test_non_device_group_has_no_card():
    from src.device_cards import CARD_GROUPS
    assert "미분류" not in CARD_GROUPS and "복수 표기" not in CARD_GROUPS and "브랜드명 없음" not in CARD_GROUPS


def test_card_is_identification_only_no_function_explanation():
    """D-055: 그룹 식별 정보 + 출처 링크만. 기능·작동·장점 같은 해설 문장 없음."""
    from src.device_cards import CARD_GROUPS, DETAIL_NOTE, NOTICE, NONE_TEXT, card_markdown, load_clearances
    df, meta = load_clearances(APP)
    explain = re.compile(r"기능|작동|원리|장점|특징|사용된다|쓰인다|할 수 있")
    text = " ".join(" ".join(card_markdown(df, meta, g)) for g in CARD_GROUPS) + NOTICE + DETAIL_NOTE
    # 원문 기기명·신청자 열(영어)은 FDA 값이라 제외하고 한국어 문장만 본다
    assert not explain.search(re.sub(r"[A-Za-z]", "", text))
    assert "510(k)가 없다는 뜻이 아니다" in NONE_TEXT and "da Vinci(모델 미표기)" in NONE_TEXT
