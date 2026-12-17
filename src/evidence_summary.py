"""C33 (D-058): 기종 근거 요약 — 기종 하나의 보고 수·주요 문제 유형·510(k)·연결 리콜을 한 시트 xlsx로.

새 수집 없음. 값은 기존 앱 파일 그대로: nay_group_yearly.csv, nay_group_top_problems.csv(그룹 재집계),
clearances_nay.csv(C30 카드와 같은 묶음), recall_products.csv + recalls_table.csv(리콜 페이지와 같은 연결).
화면·파일에 내부 결정 번호를 쓰지 않는다(규칙은 문장으로).
"""
import io
import json
import re
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font

from src.aggregate import CATEGORIES
from src.device_cards import CARD_GROUPS, PMN_URL, group_clearances, load_clearances
from src.labels_ko import PROBLEM, RECALL_STATUS, ROOT_CAUSE, ko, ko_joined
from src.recall_links import event_groups
from src.ui_common import ATTRIBUTION, REPORT_NOTICES, load_data, snapshot_date

SUMMARY_PATH = "/summary.xlsx"
CODE = "NAY"
GROUP_NOTE = "기종은 보고서 브랜드명 글자로 묶은 것이며 제조사 구분이 아니다. 실제 제품 구분과 다를 수 있다"
TOP_NOTE = "한 보고에 여러 문제 유형이 있을 수 있어 합이 보고 수보다 클 수 있다. 한국어는 참고 번역(공식 번역 아님)"
CLEAR_NOTE = ("510(k)는 이미 판매 중인 기기와 실질적으로 동등하다는 FDA 결정이며 안전성 판단이 아니다. "
              "510(k) 기기명 글자로 이 기종에 묶었으므로, 기기명에 모델명이 없는 510(k)는 빠질 수 있다")
RECALL_NOTE = ("리콜은 리콜 제품 설명(원문)의 글자로 기종을 연결했으며 한 리콜이 여러 기종에 걸릴 수 있다. "
               "보고와의 원인·시간 관계를 뜻하지 않는다")
NO_RECALL = "이 기종이 제품 설명에 나온 리콜 없음"
NO_CLEAR = "510(k) 기기명 글자로 이 기종에 연결된 510(k) 없음(510(k)가 없다는 뜻은 아니다)"
SOURCES = [
    ("이상사례 보고", "https://open.fda.gov/apis/device/event/", "event/NAY"),
    ("리콜", "https://open.fda.gov/apis/device/recall/", "recall/NAY"),
]
BOX_TITLE = "기종 근거 요약"


def load_inputs(base: Path) -> dict:
    data = load_data(base)
    clear, cmeta = load_clearances(base)
    products = pd.read_csv(base / "recall_products.csv", dtype=str, keep_default_na=False)
    return {"data": data, "clearances": clear, "clearances_meta": cmeta, "products": products}


def summary_groups(inputs: dict) -> list[str]:
    dev = inputs["data"]["device_groups"]
    present = set(dev.loc[dev["n_reports"].astype(int) > 0, "device_group"])
    return [g for g in CARD_GROUPS if g in present]


def summary_parts(inputs: dict, group: str) -> dict:
    data = inputs["data"]
    gy = data["group_yearly"]
    g = gy[gy["device_group"] == group].assign(n_reports=lambda d: d["n_reports"].astype(int))
    wide = g.pivot_table(index=["year", "is_partial_year"], columns="event_category", values="n_reports",
                         aggfunc="sum", fill_value=0).reindex(columns=CATEGORIES, fill_value=0).reset_index()
    wide["합계"] = wide[CATEGORIES].sum(axis=1)
    nonzero = wide.index[wide["합계"] > 0]
    wide = wide.loc[nonzero.min():] if len(nonzero) else wide.iloc[0:0]
    wide = wide.rename(columns={"Other/Unknown": "Other_Unknown"}).reset_index(drop=True)

    top = data["group_top"]
    top = top[top["device_group"] == group][["rank", "problem", "n_reports"]].reset_index(drop=True)

    prods = inputs["products"][inputs["products"]["product_code"] == CODE]
    linked = {e for e, gs in event_groups(prods).items() if group in gs}
    rec = data["recalls"][data["recalls"]["product_code"] == CODE]
    recalls = rec[rec["res_event_number"].isin(linked)].sort_values(
        ["event_date_initiated", "res_event_number"], ascending=[False, True], ignore_index=True)
    return {"group": group, "yearly": wide, "total": int(wide["합계"].sum()), "top": top,
            "clearances": group_clearances(inputs["clearances"], group), "recalls": recalls,
            "recalls_all": int(rec["res_event_number"].nunique())}


def one_line(s: dict) -> str:
    years = s["yearly"]["year"]
    span = f"{years.iloc[0]}–{years.iloc[-1]}" if len(years) else "-"
    top3 = ", ".join(f"{ko(p, PROBLEM)}({p})" for p in s["top"]["problem"].head(3))
    return (f"**{BOX_TITLE} — {s['group']}:** 보고 {s['total']:,}건(접수 {span}) · 주요 문제 유형 {top3} · "
            f"510(k) {len(s['clearances'])}건 · 연결 리콜 {len(s['recalls'])}건(제품코드 {CODE} 전체 {s['recalls_all']}건 중)")


def summary_filename(group: str, snapshot: str) -> str:
    safe = re.sub(r'[\\/:*?"<>|()\s·]+', "_", group).strip("_")
    return f"robot-device-safety_{safe}_{snapshot}.xlsx"


def build_summary(inputs: dict, group: str) -> bytes:
    s = summary_parts(inputs, group)
    meta = inputs["data"]["meta"]
    snap = snapshot_date(meta)
    wb = Workbook()
    ws = wb.active
    ws.title = "요약"
    bold, wrap = Font(bold=True), Alignment(wrap_text=True, vertical="top")

    def line(*values, head=False):
        ws.append(list(values))
        if head:
            for c in ws[ws.max_row]:
                c.font = bold

    def title(text):
        ws.append([])
        line(text, head=True)

    line(f"기종 근거 요약 — {group}", head=True)
    ws["A1"].font = Font(bold=True, size=14)
    updated = meta["snapshot"]
    line("제품코드", CODE)
    line("스냅샷(수집일)", snap)
    line("openFDA 갱신일", f"보고 {updated['event/NAY']['last_updated']} · 리콜 {updated['recall/NAY']['last_updated']} · "
                         f"510(k) {inputs['clearances_meta']['last_updated']}")
    for n in [*REPORT_NOTICES, GROUP_NOTE]:
        line(n)

    title(f"1. 보고 수 — 총 {s['total']:,}건")
    line("접수 연도", *CATEGORIES, "합계", "부분 연도", head=True)
    for r in s["yearly"].itertuples():
        line(int(r.year), int(r.Malfunction), int(r.Injury), int(r.Death), int(r.Other_Unknown), int(r.합계),
             "부분 연도(스냅샷까지)" if str(r.is_partial_year) == "True" else "")
    line("연도 = FDA 접수일(date_received). 보고 수는 발생률이 아니다")

    title("2. 주요 문제 유형 (Top 10, 10위 동점 포함)")
    line("순위", "문제 유형(원문)", "참고 번역", "보고 수", head=True)
    for r in s["top"].itertuples():
        line(int(r.rank), r.problem, ko(r.problem, PROBLEM), int(r.n_reports))
    line(TOP_NOTE)

    cl = s["clearances"]
    title(f"3. 510(k) — {len(cl)}건")
    if cl.empty:
        line(NO_CLEAR)
    else:
        line("이 묶음의 첫 결정일", cl["decision_date"].min())
        line("마지막 결정일", cl["decision_date"].max())
        line("결정일", "K 번호", "기기명(원문)", "신청자(원문)", "FDA 510(k) 기록", head=True)
        for r in cl.itertuples():
            line(r.decision_date, r.k_number, r.device_name, r.applicant, PMN_URL.format(k=r.k_number))
    line(CLEAR_NOTE)

    rc = s["recalls"]
    title(f"4. 리콜 — 제품코드 {CODE} 전체 {s['recalls_all']}건 중 이 기종 연결 {len(rc)}건")
    if rc.empty:
        line(NO_RECALL)
    else:
        line("개시일", "원인(참고 번역)", "원인(원문)", "상태", "이벤트 번호", "사유 요약(원문)", head=True)
        for r in rc.itertuples():
            line(r.event_date_initiated, ko_joined(r.root_cause_display, ROOT_CAUSE, " / "), r.root_cause_display,
                 ko(r.recall_status, RECALL_STATUS), r.res_event_number, r.reason_summary)
    line(RECALL_NOTE)

    title("5. 출처")
    for name, url, key in SOURCES:
        line(name, url, f"openFDA 갱신일 {updated[key]['last_updated']}")
    line("510(k)", "https://open.fda.gov/apis/device/510k/", f"openFDA 갱신일 {inputs['clearances_meta']['last_updated']}")
    line("원문 확인", "MAUDE(보고)·cfRES(리콜)·510(k) 데이터베이스는 FDA 사이트에서 번호로 찾는다")
    line(ATTRIBUTION)

    for col, width in zip("ABCDEFG", (22, 40, 30, 30, 16, 60, 18)):
        ws.column_dimensions[col].width = width
    for row in ws.iter_rows():
        for c in row:
            if isinstance(c.value, str) and len(c.value) > 40:
                c.alignment = wrap
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def summary_url(group: str) -> str:
    from urllib.parse import quote
    return f"{SUMMARY_PATH}?group={quote(group)}"
