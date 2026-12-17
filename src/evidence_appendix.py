"""고정 스냅샷에서 조사 범위와 원문을 추적할 수 있는 검토 부록을 만든다."""
from __future__ import annotations

import hashlib
import io
import json
from itertools import islice
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlencode
from zipfile import ZIP_DEFLATED, ZipFile

import pandas as pd
from openpyxl import Workbook
from openpyxl.cell import WriteOnlyCell
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Alignment, Font
from openpyxl.utils import get_column_letter
from openpyxl.writer.excel import ExcelWriter
from openpyxl.worksheet._writer import WorksheetWriter
from openpyxl.drawing.spreadsheet_drawing import SpreadsheetDrawing

from src.aggregate import CATEGORIES
from src.evidence_summary import GROUP_NOTE, RECALL_NOTE
from src.narratives import maude_url
from src.recall_links import event_groups
from src.reports_list import ALL, filter_reports
from src.robot_platforms import NOT_ROBOT
from src.ui_common import ATTRIBUTION, REPORT_NOTICES, snapshot_date

APPENDIX_PATH = "/appendix.xlsx"
SOURCE_FILES = ("reports_list.parquet", "recalls_table.csv", "recall_products.csv", "meta.json")
ORTHO_FILES = ("reports_list_ortho.parquet", "ortho_recalls.csv", "ortho_recall_products.csv", "ortho_list_meta.json")
ORTHO = ("OLO", "HAW")  # C44 (D-073): 로봇 플랫폼 이름이 있는 보고만, '기종' = 로봇 플랫폼
APPENDIX_CODES = ("NAY", "PHL", *ORTHO)
ORTHO_GROUP_NOTE = ("로봇 플랫폼은 보고서 브랜드명에 있는 플랫폼 이름(Mazor·Mako·ROSA 등) 글자로 정했으며 제조사 확인이 아니다. "
                    "두 플랫폼 이름이 함께 있으면 '복수 표기'")
ORTHO_RECALL_NOTE = ("리콜은 리콜 제품 설명(원문)에 있는 플랫폼 이름 글자로 연결했으며 한 리콜이 여러 플랫폼에 걸릴 수 있다. "
                     "제품 설명에 플랫폼 이름이 없는 리콜은 포함하지 않는다. 연결은 원인·시간 관계를 뜻하지 않는다")
REVIEW_FIELDS = (
    ("product", "검토 대상 자사 제품과 모델"),
    ("purpose", "사용목적과 비교 대상 선정 근거"),
    ("author", "작성자와 작성일"),
    ("reviewer", "검토자와 검토일"),
    ("inclusions", "추가 포함 또는 제외한 근거 번호와 사유"),
    ("observations", "자사 제품과 관련된 관찰 내용"),
    ("follow_up", "추가 확인이 필요한 사항과 담당자"),
    ("document", "내부 문서 연결 번호"),
    ("conclusion", "최종 검토 의견"),
    ("status", "승인 상태"),
)
REVIEW_STATUSES = ("미검토", "검토 중", "검토 완료", "승인 완료")
REVIEW_MAX_LENGTH = 3000


def normalize_review(review: dict | None = None) -> dict[str, str]:
    values = {key: (review or {}).get(key, "") for key, _ in REVIEW_FIELDS}
    if any(not isinstance(v, str) or len(v) > REVIEW_MAX_LENGTH for v in values.values()):
        raise ValueError("검토 의견은 항목별 3,000자까지 입력할 수 있습니다")
    values["status"] = values["status"] or REVIEW_STATUSES[0]
    if values["status"] not in REVIEW_STATUSES:
        raise ValueError("승인 상태를 확인하세요")
    return values


class MemoryExcelWriter(ExcelWriter):
    """openpyxl 3.1.5의 write-only 시트를 임시 디스크 없이 ZIP에 넣는다."""

    def write_worksheet(self, ws):
        ws._drawing = SpreadsheetDrawing()
        if not ws.closed:
            ws.close()
        writer = ws._writer
        ws._rels = writer._rels
        self._archive.writestr(ws.path[1:], writer.out.getvalue())
        self.manifest.append(ws)
        writer.out.close()


@dataclass(frozen=True)
class Scope:
    code: str
    start: int
    end: int
    group: str = ALL


def load_inputs(base: Path) -> dict:
    csv = lambda name: pd.read_csv(base / name, dtype=str, keep_default_na=False)
    return {
        "reports": pd.concat([pd.read_parquet(base / "reports_list.parquet"),
                              pd.read_parquet(base / "reports_list_ortho.parquet")], ignore_index=True),
        "recalls": pd.concat([csv("recalls_table.csv"), csv("ortho_recalls.csv")], ignore_index=True).fillna(""),
        "products": pd.concat([csv("recall_products.csv"), csv("ortho_recall_products.csv")],
                              ignore_index=True).fillna(""),
        "meta": json.loads((base / "meta.json").read_text(encoding="utf-8")),
        "ortho_meta": json.loads((base / "ortho_list_meta.json").read_text(encoding="utf-8"))["codes"],
        "hashes": {name: hashlib.sha256((base / name).read_bytes()).hexdigest()
                   for name in (*SOURCE_FILES, *ORTHO_FILES)},
    }


def select_records(inputs: dict, scope: Scope) -> tuple[pd.DataFrame, pd.DataFrame]:
    if scope.code not in APPENDIX_CODES or not 1900 <= scope.start <= scope.end <= 2100:
        raise ValueError("제품코드와 기간을 확인하세요")
    reports = inputs["reports"]
    reports = reports[reports["product_code"] == scope.code]
    groups = set(reports["device_group"]) if scope.code != "PHL" else set()
    if scope.group != ALL and scope.group not in groups:
        raise ValueError("선택할 수 없는 기종입니다")
    reports = filter_reports(reports, (scope.start, scope.end), scope.group, list(CATEGORIES), None)
    recalls = inputs["recalls"]
    recalls = recalls[recalls["product_code"] == scope.code]
    # 보고는 FDA 접수 연도, 리콜은 개시 연도에 각각 기간을 적용한다.
    years = pd.to_datetime(recalls["event_date_initiated"], errors="raise").dt.year
    recalls = recalls[years.between(scope.start, scope.end)]
    if scope.code in ORTHO:  # 로봇 리콜만, 플랫폼을 고르면 그 플랫폼이 연결된 리콜
        platforms = recalls["platforms"].str.split("; ")
        keep = platforms.map(lambda ps: NOT_ROBOT not in ps if scope.group == ALL else scope.group in ps)
        recalls = recalls[keep]
    elif scope.group != ALL:
        products = inputs["products"]
        links = event_groups(products[products["product_code"] == scope.code])
        ids = {key for key, groups in links.items() if scope.group in groups}
        recalls = recalls[recalls["res_event_number"].isin(ids)]
    return reports, recalls.sort_values(["event_date_initiated", "res_event_number"], ascending=[False, True])


def appendix_url(scope: Scope) -> str:
    return APPENDIX_PATH + "?" + urlencode(vars(scope))


def build_appendix(inputs: dict, scope: Scope, review: dict | None = None) -> bytes:
    review = normalize_review(review)
    reports, recalls = select_records(inputs, scope)
    snap = snapshot_date(inputs["meta"])
    wb = Workbook(write_only=True)
    wrap = Alignment(wrap_text=True, vertical="top")
    bold = Font(bold=True)
    link_font = Font(color="0563C1", underline="single")

    def sheet(name, headers, rows, widths):
        ws = wb.create_sheet(name)
        # 서버리스 /tmp는 의존성 파일과 공유되므로 큰 원문 XML을 디스크에 쓰지 않는다.
        ws._writer = WorksheetWriter(ws, out=io.BytesIO())
        ws.freeze_panes = "A2"
        for i, width in enumerate(widths, 1):
            ws.column_dimensions[get_column_letter(i)].width = width
        ws._writer.write_top()
        cells = []
        for value in headers:
            cell = WriteOnlyCell(ws, value=value)
            cell.font = bold
            cells.append(cell)
        ws.append(cells)
        for row in rows:
            cells = []
            for value in row:
                if isinstance(value, str):
                    value = ILLEGAL_CHARACTERS_RE.sub("�", value)
                cell = WriteOnlyCell(ws, value=value)
                if isinstance(value, str):
                    cell.data_type = "s"  # 원문·사용자 기입란의 Excel 수식 실행 방지
                    cell.alignment = wrap
                    if value.startswith("https://") and "\n" not in value:
                        # 고정 URL 문자열만 인자로 넣어 대량 하이퍼링크 관계 생성 비용을 피한다.
                        target = value.replace('"', '""')
                        cell.value = f'=HYPERLINK("{target}","{target}")'
                        cell.font = link_font
                cells.append(cell)
            ws.append(cells)
        return ws

    scope_rows = [
        ("문서", "로봇 의료기기 외부 공개 데이터 검토 부록"),
        ("작성 상태", f"담당자 입력 상태 — {review['status']}. 검토 의견 시트에 입력 내용을 기록함"),
        ("제품코드", scope.code), ("기종", scope.group),
        ("조사 기간", f"{scope.start}-01-01 ~ {scope.end}-12-31"),
        ("스냅샷 수집일", snap),
        ("기간 적용", "보고는 FDA 접수일(date_received), 리콜은 개시일(event_date_initiated) 기준"),
        ("부분 연도", f"{inputs['meta']['y_last']}년 자료는 스냅샷까지의 부분 연도"),
        ("포함 기준", "선택 제품코드·기종·연도에 해당하는 보고와 리콜. 보고 유형은 전체 포함"),
        ("중복 제거", "보고는 mdr_report_key, 리콜은 res_event_number 기준. 요약 보고도 보고 1건으로 집계"),
        ("보고 수", len(reports)), ("리콜 사건 수", len(recalls)),
        ("원문 없는 보고 수", int(reports["text_head"].eq("").sum())),
        ("원문 범위", "보고 원문은 앞 300자, 리콜 사유는 저장된 요약. 전체 내용은 FDA 원문에서 확인"),
        ("파일 문자 처리", "Excel에 저장할 수 없는 원문의 제어문자는 �로 표시. 원문 확인은 FDA 링크 사용"),
        ("문제 유형", "한 보고의 문제 유형을 값별로 집계하므로 합계가 보고 수보다 클 수 있음"),
        *([("로봇 플랫폼 연결", ORTHO_GROUP_NOTE), ("리콜 연결", ORTHO_RECALL_NOTE),
           ("로봇 아님·미분류 제외", f"플랫폼 이름이 없는 {scope.code} 보고 "
                                f"{inputs['ortho_meta'][scope.code]['not_robot']:,}건(내비게이션 장비 등)은 포함하지 않음")]
          if scope.code in ORTHO else [("기종 연결", GROUP_NOTE), ("리콜 연결", RECALL_NOTE)]),
        ("관련성 검토", "같은 제품코드·기종 묶음의 자료가 자사 제품에 적용되는지는 담당자가 확인"),
        ("PHL 해석", "PHL 소표본은 사례 목록으로 검토. 순위와 통계적 추론을 제공하지 않음"),
        *[("해석상 한계", n) for n in REPORT_NOTICES],
        ("공식 API 설명", "https://open.fda.gov/apis/device/event/"),
        ("리콜 API 설명", "https://open.fda.gov/apis/device/recall/"),
        ("출처", ATTRIBUTION),
    ]
    for kind in ("event", "recall"):
        updated = (inputs["ortho_meta"][scope.code][f"{kind}_last_updated"] if scope.code in ORTHO
                   else inputs["meta"]["snapshot"][f"{kind}/{scope.code}"]["last_updated"])
        scope_rows.append((f"{kind} 원천 갱신일", updated))
        field = "device.device_report_product_code" if kind == "event" else "product_code"
        scope_rows.append((f"{kind} 수집 조건", f"{field}:{scope.code}"))
    files = ORTHO_FILES if scope.code in ORTHO else SOURCE_FILES
    scope_rows += [(f"SHA256 {name}", inputs["hashes"][name]) for name in files]
    sheet("조사 범위와 방법", ("항목", "내용"), scope_rows, (30, 110))

    summary = [("보고 합계", "", len(reports)), ("리콜 사건 합계", "", len(recalls))]
    if scope.code != "PHL":
        yearly = reports.groupby(["year_received", "event_category"]).size()
        summary += [("접수 연도별 보고", f"{year} / {category}", int(n)) for (year, category), n in yearly.items()]
        problems = reports["problems"].str.split("; ").explode()
        counts = problems[problems.ne("")].value_counts()
        # 원문 값 그대로, 10위 동점까지. 보고별 문제는 목록 파일에서 이미 중복 제거됨.
        ranks = counts.rank(method="min", ascending=False)
        summary += [(f"문제 유형 순위 {int(ranks[p])}", p, int(n)) for p, n in counts.items() if ranks[p] <= 10]
    sheet("집계", ("구분", "값", "건수"), summary, (28, 65, 18))

    def report_rows():
        for r in reports.itertuples(index=False):
            yield (r.mdr_report_key, r.date_received, r.brand_name, r.device_group, r.event_category,
                   r.problems, str(r.summary_report_flag), r.text_head, maude_url(r.mdr_report_key, scope.code), "미검토", "")

    rows = report_rows()
    # 큰 목록도 시트 단위로 살펴볼 수 있게 전체 목록을 60,000행씩 나눈다.
    for page in range(max(1, (len(reports) + 59_999) // 60_000)):
        name = "보고 근거 목록" if page == 0 else f"보고 근거 목록 {page + 1}"
        sheet(name, ("MDR 번호", "FDA 접수일", "브랜드 원문", "기종", "보고 유형 원문", "문제 유형 원문",
              "요약 보고", "원문 앞 300자", "FDA 원문 URL", "자사 제품 관련성", "담당자 검토 의견"),
              islice(rows, 60_000), (20, 16, 28, 24, 22, 50, 14, 70, 55, 24, 55))

    def recall_rows():
        products = inputs["products"]
        products = products[products["product_code"] == scope.code]
        descriptions = products.groupby("res_event_number")["product_description"].agg(
            lambda values: "\n".join(dict.fromkeys(values)))
        for r in recalls.itertuples(index=False):
            url = "https://api.fda.gov/device/recall.json?" + urlencode({"search": f"res_event_number:{r.res_event_number}", "limit": 1000})
            yield (r.res_event_number, r.event_date_initiated, r.root_cause_display, r.reason_summary,
                   r.recall_status, descriptions.get(r.res_event_number, ""), url, "미검토", "")

    sheet("리콜 근거 목록", ("사건 번호", "리콜 개시일", "원인 원문", "사유 요약 원문", "상태 원문", "대상 제품 설명 발췌",
          "FDA 사건 레코드 URL", "자사 제품 관련성", "담당자 검토 의견"), recall_rows(), (18, 18, 35, 80, 25, 70, 60, 24, 55))
    sheet("검토 의견", ("검토 항목", "담당자 작성"),
          [(label, review[key]) for key, label in REVIEW_FIELDS], (45, 110))
    out = io.BytesIO()
    with ZipFile(out, "w", ZIP_DEFLATED, allowZip64=True) as archive:
        MemoryExcelWriter(wb, archive).save()
    return out.getvalue()
