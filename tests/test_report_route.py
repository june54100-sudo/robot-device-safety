"""C17b (D-043): ASGI 경로 /report.xlsx와 배포용 링크 버튼."""
import asyncio
import io
import os
from pathlib import Path
from types import SimpleNamespace

import pytest
from openpyxl import load_workbook
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]


def asgi_get(app, path):
    """의존성 없이 ASGI 앱에 GET 1회(lifespan 시작 → 요청 → 종료)."""
    async def run():
        sent, status, headers = [], None, {}
        lq = asyncio.Queue()
        await lq.put({"type": "lifespan.startup"})
        lifespan_out = asyncio.Queue()
        life = asyncio.create_task(app({"type": "lifespan", "asgi": {"version": "3.0"}, "state": {}},
                                       lq.get, lifespan_out.put))
        assert (await lifespan_out.get())["type"] == "lifespan.startup.complete"
        done = False

        async def receive():
            nonlocal done
            if done:
                await asyncio.sleep(3600)
            done = True
            return {"type": "http.request", "body": b"", "more_body": False}

        async def send(msg):
            nonlocal status, headers
            if msg["type"] == "http.response.start":
                status = msg["status"]
                headers = {k.decode().lower(): v.decode() for k, v in msg["headers"]}
            elif msg["type"] == "http.response.body":
                sent.append(msg.get("body", b""))

        scope = {"type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1", "method": "GET",
                 "scheme": "http", "path": path, "raw_path": path.encode(), "root_path": "", "query_string": b"",
                 "headers": [(b"host", b"testserver")], "client": ("127.0.0.1", 1), "server": ("testserver", 80)}
        await app(scope, receive, send)
        await lq.put({"type": "lifespan.shutdown"})
        await asyncio.wait_for(life, 30)
        return SimpleNamespace(status_code=status, headers=headers, content=b"".join(sent))
    return asyncio.run(run())


@pytest.fixture(scope="module")
def route_response():
    import app as asgi  # RDS_REPORT_ROUTE=1을 설정한다
    try:
        yield asgi_get(asgi.app, "/report.xlsx")
    finally:
        os.environ.pop("RDS_REPORT_ROUTE", None)


def test_route_returns_xlsx_attachment(route_response):
    from src import ui_common as ui
    from src.report_xlsx import MIME
    r = route_response
    assert r.status_code == 200
    assert r.headers["content-type"].startswith(MIME)
    snap = ui.snapshot_date(ui.load_data(ui.app_dir())["meta"])
    assert r.headers["content-disposition"] == f'attachment; filename="robot-device-safety_{snap}.xlsx"'
    assert r.content[:2] == b"PK"


def test_route_book_equals_c17_report(route_response):
    """경로가 내려 주는 파일 = 화면 download_button과 같은 build_report 결과(시트·값)."""
    from src import ui_common as ui
    from src.report_xlsx import build_report
    data = ui.load_data(ui.app_dir())
    expected = load_workbook(io.BytesIO(build_report(data, ui.REPORT_NOTICES, ui.snapshot_date(data["meta"]))))
    got = load_workbook(io.BytesIO(route_response.content))
    assert got.sheetnames == expected.sheetnames
    for name in expected.sheetnames:
        assert list(got[name].iter_rows(values_only=True)) == list(expected[name].iter_rows(values_only=True)), name


def test_report_notices_are_the_fixed_four():
    from src import ui_common as ui
    assert ui.REPORT_NOTICES == [ui.NOTICE_SAFETY, ui.NOTICE_EVENT_TYPE, ui.NOTICE_ASR, ui.NOTICE_PHL]


@pytest.mark.parametrize("code", ["NAY", "PHL"])
def test_asgi_mode_shows_link_button_not_download(code):
    os.environ["RDS_REPORT_ROUTE"] = "1"
    try:
        at = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=60)
        at.run()
        at.switch_page("views/status.py")  # C20: 리포트 버튼은 '현황' 페이지
        at.run()
        if code == "PHL":
            at.radio(key="code").set_value("PHL").run()
    finally:
        os.environ.pop("RDS_REPORT_ROUTE", None)
    assert not at.exception
    assert len(at.get("download_button")) == 0
    links = at.get("link_button")
    assert len(links) == 1
    assert links[0].proto.label == "리포트 내보내기 (Excel)" and links[0].proto.url == "/report.xlsx"


def test_route_missing_files_returns_error_line(tmp_path):
    import app as asgi
    from src import ui_common as ui
    # st.App lifespan은 한 프로세스에서 두 번 시작하면 멈추므로 경로 함수를 직접 부른다(라우팅은 위 fixture가 확인)
    os.environ["RDS_APP_DIR"] = str(tmp_path)
    try:
        r = asgi.report(None)
    finally:
        os.environ.pop("RDS_APP_DIR", None)
        os.environ.pop("RDS_REPORT_ROUTE", None)
    assert r.status_code == 500 and r.body.decode() == ui.LOAD_ERROR
