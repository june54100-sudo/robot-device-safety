"""기간별 근거 누락·잘못된 기종 연결·Excel 수식 해석을 방지한다."""
import io
import asyncio
from urllib.parse import urlencode
from pathlib import Path
from types import SimpleNamespace

import pytest
from openpyxl import load_workbook
from streamlit.testing.v1 import AppTest

from src.evidence_appendix import Scope, build_appendix, load_inputs, select_records

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def inputs():
    return load_inputs(ROOT / "data" / "app")


def test_period_and_full_evidence_list(inputs):
    scope = Scope("NAY", 2025, 2025)
    reports, recalls = select_records(inputs, scope)
    expected = inputs["reports"].query("product_code == 'NAY' and year_received == 2025")
    assert set(reports.mdr_report_key) == set(expected.mdr_report_key)
    assert recalls.event_date_initiated.str.startswith("2025").all()
    wb = load_workbook(io.BytesIO(build_appendix(inputs, scope)), read_only=True)
    rows = iter(wb["보고 근거 목록"].values)
    next(rows)
    ids = {row[0] for row in rows}
    assert ids == set(expected.mdr_report_key)
    assert len(list(wb["리콜 근거 목록"].values)) == len(recalls) + 1
    assert len(wb.sheetnames) == 5
    wb.close()


def test_group_and_empty_period(inputs):
    from src.recall_links import event_groups
    group = inputs["reports"].query("product_code == 'NAY'")["device_group"].iloc[0]
    selected, rec = select_records(inputs, Scope("NAY", 1900, 2100, group))
    assert not selected.empty and selected.device_group.eq(group).all()
    links = event_groups(inputs["products"].query("product_code == 'NAY'"))
    assert set(rec.res_event_number) == {key for key, groups in links.items() if group in groups}
    scope = Scope("NAY", 1900, 1901, "전체")
    reports, recalls = select_records(inputs, scope)
    assert reports.empty and recalls.empty
    wb = load_workbook(io.BytesIO(build_appendix(inputs, scope)), read_only=True)
    assert list(wb["집계"].values)[1][2] == 0
    wb.close()
    with pytest.raises(ValueError):
        select_records(inputs, Scope("PHL", 2020, 2025, "임의 기종"))
    with pytest.raises(ValueError):
        select_records(inputs, Scope("NAY", 2026, 2020))


def test_source_strings_are_not_excel_formulas(inputs, monkeypatch):
    def no_disk():
        raise AssertionError("appendix must not allocate temporary disk files")
    monkeypatch.setattr("openpyxl.worksheet._writer.create_temporary_file", no_disk)
    reports = inputs["reports"].query("product_code == 'PHL'").head(1).copy()
    reports.loc[:, "brand_name"] = '=HYPERLINK("https://example.com")'
    reports.loc[:, "text_head"] = "원문\x1c제어문자\x1d"
    small = {**inputs, "reports": reports}
    wb = load_workbook(io.BytesIO(build_appendix(small, Scope("PHL", 1900, 2100))))
    cell = wb["보고 근거 목록"]["C2"]
    assert cell.data_type == "s" and cell.value.startswith("=")
    assert wb["보고 근거 목록"]["I2"].value.startswith('=HYPERLINK("https://')
    assert wb["보고 근거 목록"]["H2"].value == "원문�제어문자�"
    assert "미검토" in list(wb["검토 의견"].values)[-1]


def test_appendix_route_and_page(inputs, monkeypatch):
    import app
    monkeypatch.setattr(app, "load_appendix_inputs", lambda _: inputs)
    response = app.appendix(SimpleNamespace(query_params={"code": "PHL", "start": "2020", "end": "2026"}))
    async def consume():
        return b"".join([chunk async for chunk in response.body_iterator])
    assert response.status_code == 200 and asyncio.run(consume()).startswith(b"PK")
    assert "content-length" not in response.headers
    bad = app.appendix(SimpleNamespace(query_params={"start": "nan", "end": "2026"}))
    assert bad.status_code == 400
    monkeypatch.delenv("RDS_REPORT_ROUTE", raising=False)
    at = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=60).run()
    at.switch_page("views/appendix.py").run()
    assert not at.exception
    at.radio(key="a_code").set_value("PHL").run()
    assert not at.exception
    assert any("근거 부록" in item.value for item in at.title)


def test_post_review_is_embedded_and_kept_out_of_url(inputs, monkeypatch):
    import app
    monkeypatch.setattr(app, "load_appendix_inputs", lambda _: inputs)
    review = {"product": "검토 모델 A", "observations": "MDR 123 관련성 확인\n원문 대조 필요",
              "conclusion": '=HYPERLINK("https://example.com")', "status": "검토 중"}
    fields = {"code": "PHL", "start": "2020", "end": "2026", "group": "전체", **review}

    async def body():
        return urlencode(fields).encode("utf-8")

    request = SimpleNamespace(headers={"content-type": "application/x-www-form-urlencoded"}, body=body)
    async def post():
        response = await app.appendix_post(request)
        assert response.status_code == 200
        assert response.headers["cache-control"] == "no-store"
        return b"".join([chunk async for chunk in response.body_iterator])
    wb = load_workbook(io.BytesIO(asyncio.run(post())))
    values = dict(wb["검토 의견"].values)
    assert values["검토 대상 자사 제품과 모델"] == review["product"]
    assert values["자사 제품과 관련된 관찰 내용"] == review["observations"]
    assert values["최종 검토 의견"] == review["conclusion"]
    assert wb["검토 의견"]["B10"].data_type == "s"
    assert values["승인 상태"] == "검토 중"
    assert len(list(wb["보고 근거 목록"].values)) > 1
    wb.close()
    from views.appendix import review_download_form
    html = review_download_form(Scope("NAY", 2020, 2026, '\"><script>alert(1)</script>'))
    assert 'method="post"' in html and '<textarea' in html
    assert html.count('<script>') == 1  # 고정 자동 저장 스크립트만 실행
    assert '&lt;script&gt;alert(1)&lt;/script&gt;' in html


def test_invalid_review_returns_400_before_generation(monkeypatch):
    import app
    def unexpected(_):
        raise AssertionError("invalid review must be rejected before loading data")
    monkeypatch.setattr(app, "load_appendix_inputs", unexpected)
    for review in ({"conclusion": "가" * 3001}, {"status": "invented"}):
        async def body():
            return urlencode({"code": "PHL", "start": 2020, "end": 2026, **review}).encode("utf-8")
        request = SimpleNamespace(headers={"content-type": "application/x-www-form-urlencoded"}, body=body)
        assert asyncio.run(app.appendix_post(request)).status_code == 400
