"""ASGI 진입점 (Vercel Python 런타임이 `app`을 찾는다). 페이지 진입점은 streamlit_app.py, 페이지는 views/*.py.

로컬: `uvicorn app:app --port 8501` 또는 `streamlit run streamlit_app.py`.
C17b (D-043): Excel 리포트는 서버 메모리(/media) 대신 `/report.xlsx` 경로에서 요청마다 만든다.
서버리스에서는 다운로드 요청이 다른 인스턴스로 갈 수 있어, 어느 인스턴스든 같은 파일을 만들 수 있게 한다.
"""
import os
import logging
from pathlib import Path

import streamlit as st
from starlette.responses import PlainTextResponse, Response, StreamingResponse
from starlette.routing import Route
from starlette.concurrency import run_in_threadpool
from urllib.parse import parse_qs

from src import ui_common as ui  # C20: 공통 부분은 src/ (streamlit_app.py는 페이지 라우터)
from src.evidence_summary import SUMMARY_PATH, build_summary, load_inputs, summary_filename, summary_groups
from src.report_xlsx import MIME, build_report
from src import compare as cp
from src.evidence_appendix import APPENDIX_PATH, REVIEW_FIELDS, Scope, build_appendix, normalize_review, load_inputs as load_appendix_inputs

os.environ[ui.REPORT_ROUTE_ENV] = "1"


def report(request) -> Response:
    """동기 함수: Starlette가 스레드풀에서 실행해 생성 중에도 화면 세션이 멈추지 않는다."""
    try:
        data = ui.load_data(ui.app_dir())
        snap = ui.snapshot_date(data["meta"])
        body = build_report(data, ui.REPORT_NOTICES, snap)
    except Exception:  # 파일 없음·깨짐: 화면과 같은 오류 문구 한 줄
        return PlainTextResponse(ui.LOAD_ERROR, status_code=500)
    return Response(body, media_type=MIME, headers={
        "Content-Disposition": f'attachment; filename="{ui.report_filename(snap)}"',
        "Cache-Control": "no-store",
    })


def summary(request) -> Response:
    """C33: 기종 근거 요약 xlsx. 요청마다 만든다(/report.xlsx와 같은 이유). 잘못된 기종은 400."""
    from urllib.parse import quote
    group = request.query_params.get("group")
    try:
        inputs = load_inputs(ui.app_dir())
        if group not in summary_groups(inputs):
            return PlainTextResponse("요약을 만들 수 없는 기종입니다.", status_code=400)
        body = build_summary(inputs, group)
        name = summary_filename(group, ui.snapshot_date(inputs["data"]["meta"]))
    except Exception:
        return PlainTextResponse(ui.LOAD_ERROR, status_code=500)
    return Response(body, media_type=MIME, headers={
        "Content-Disposition": f"attachment; filename*=UTF-8''{quote(name)}",
        "Cache-Control": "no-store",
    })


def compare(request) -> Response:
    """C46: 도입 검토 비교표 xlsx. 요청마다 만든다. 기종 이름·개수(2~3)가 맞지 않으면 400."""
    from urllib.parse import quote
    try:
        inputs = cp.load_inputs(ui.app_dir())
    except Exception:
        return PlainTextResponse(ui.LOAD_ERROR, status_code=500)
    try:
        groups = cp.ordered(inputs, request.query_params.getlist("groups"))
    except ValueError:
        return PlainTextResponse("비교할 기종을 2~3개 고르세요.", status_code=400)
    try:
        body = cp.build_compare(inputs, groups)
        name = cp.compare_filename(groups, ui.snapshot_date(inputs["data"]["meta"]))
    except Exception:
        return PlainTextResponse(ui.LOAD_ERROR, status_code=500)
    return Response(body, media_type=MIME, headers={
        "Content-Disposition": f"attachment; filename*=UTF-8''{quote(name)}",
        "Cache-Control": "no-store",
    })


def appendix(request) -> Response:
    return appendix_response(request.query_params)


def appendix_response(query, review=None) -> Response:
    try:
        scope = Scope(query.get("code", "NAY"), int(query["start"]), int(query["end"]), query.get("group", "전체"))
        body = build_appendix(load_appendix_inputs(ui.app_dir()), scope, review)
    except (ValueError, KeyError):
        return PlainTextResponse("제품코드와 조사 기간을 확인하세요", status_code=400)
    except Exception:
        logging.exception("Evidence appendix generation failed")
        return PlainTextResponse(ui.LOAD_ERROR, status_code=500)
    return StreamingResponse((body[i:i + 65536] for i in range(0, len(body), 65536)), media_type=MIME, headers={
        "Content-Disposition": f'attachment; filename="evidence-appendix_{scope.code}_{scope.start}-{scope.end}.xlsx"',
        "Cache-Control": "no-store",
    })


async def appendix_post(request) -> Response:
    if request.headers.get("content-type", "").split(";")[0] != "application/x-www-form-urlencoded":
        return PlainTextResponse("입력 형식을 확인하세요", status_code=415)
    payload = await request.body()
    if len(payload) > 512_000:
        return PlainTextResponse("검토 의견 입력량을 줄여 주세요", status_code=413)
    try:
        fields = parse_qs(payload.decode("utf-8"), keep_blank_values=True, max_num_fields=20)
        if any(len(values) != 1 for values in fields.values()):
            raise ValueError("duplicate fields")
        query = {key: values[0] for key, values in fields.items()}
        review = normalize_review({key: query.get(key, "") for key, _ in REVIEW_FIELDS})
    except (ValueError, UnicodeDecodeError):
        return PlainTextResponse("검토 의견과 승인 상태를 확인하세요. 항목별 최대 3,000자입니다", status_code=400)
    return await run_in_threadpool(appendix_response, query, review)


app = st.App(str(Path(__file__).resolve().parent / "streamlit_app.py"),
             routes=[Route(ui.REPORT_PATH, report, methods=["GET"]),
                     Route(SUMMARY_PATH, summary, methods=["GET"]),
                     Route(cp.COMPARE_PATH, compare, methods=["GET"]),
                     Route(APPENDIX_PATH, appendix, methods=["GET"]),
                     Route(APPENDIX_PATH, appendix_post, methods=["POST"])])
