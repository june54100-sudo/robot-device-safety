"""C38 (D-065): 키워드 검색 시 원문 없는 보고 수 안내, 상세의 원문 없음 문구."""
import re

import pandas as pd

from tests.test_explore import APP_DIR, open_explore, shown_count

NOTE = re.compile(r"원문이 없는 ([\d,]+)건은 키워드로 찾을 수 없다")


def captions(at):
    return "\n".join(c.value for c in at.caption)


def reports():
    return pd.read_parquet(APP_DIR / "reports_list.parquet", columns=["product_code", "event_category",
                                                                      "text_head", "mdr_report_key"])


def test_no_keyword_no_notice():
    at = open_explore()
    assert not NOTE.search(captions(at))


def test_keyword_notice_counts_empty_text_before_keyword():
    df = reports()
    nay = df[df["product_code"] == "NAY"]
    expected = int((nay["text_head"].fillna("") == "").sum())
    assert expected > 0  # D-064: AEMS 전환 뒤 원문 없는 보고가 있다
    at = open_explore()
    at.text_input(key="x_keyword_NAY").set_value("instrument").run()
    assert not at.exception
    m = NOTE.search(captions(at))
    assert m and int(m.group(1).replace(",", "")) == expected
    assert "AEMS" in captions(at)
    found = nay["text_head"].fillna("").str.contains("instrument", case=False, regex=False).sum()
    assert shown_count(at) == found  # 키워드 결과 건수는 그대로


def test_keyword_notice_follows_type_filter():
    df = reports()
    inj = df[(df["product_code"] == "NAY") & (df["event_category"] == "Injury")]
    expected = int((inj["text_head"].fillna("") == "").sum())
    at = open_explore()
    at.pills(key="x_types_NAY").set_value(["Injury"]).run()
    at.text_input(key="x_keyword_NAY").set_value("instrument").run()
    m = NOTE.search(captions(at))
    assert (m is None) if expected == 0 else int(m.group(1).replace(",", "")) == expected


def test_phl_all_have_text_no_notice():
    df = reports()
    assert (df.loc[df["product_code"] == "PHL", "text_head"].fillna("") != "").all()
    at = open_explore()
    at.radio[0].set_value("PHL").run()
    at.text_input(key="x_keyword_PHL").set_value("the").run()
    assert not NOTE.search(captions(at))


def test_detail_no_text_message():
    from views.explore import NO_TEXT_DETAIL
    assert "openFDA" in NO_TEXT_DETAIL and "D-0" not in NO_TEXT_DETAIL
