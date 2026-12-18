"""C46 (D-077): 도입 검토 비교표 — 기종 2~3개의 같은 항목을 나란히(건수만, 추천·순위 없음).

새 계산 규칙 없음. 값은 기존 앱 파일 그대로: 기종 근거 요약(C33 summary_parts)·공식 역할 원문(C36)·
국내 보유 현황(C26, D-050 라벨 = 기종 이름일 때만). 화면·파일에 내부 결정 번호를 쓰지 않는다.
"""
import io
import json
import re
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font

from src.aggregate import CATEGORIES
from src.device_cards import CARD_GROUPS
from src.evidence_summary import CLEAR_NOTE, GROUP_NOTE, NO_CLEAR, RECALL_NOTE, summary_groups, summary_parts
from src.evidence_summary import load_inputs as load_summary_inputs
from src.labels_ko import EVENT_TYPE, PROBLEM, ko
from src.official_roles import IFU_NOTE, TRANSLATION_LABEL, load_roles
from src.ui_common import ATTRIBUTION, snapshot_date

COMPARE_PATH = "/compare.xlsx"
MIN_GROUPS, MAX_GROUPS = 2, 3
TOP_N = 5
TITLE = "도입 검토 비교"
FIXED_NOTE = ("이 표는 같은 기준의 건수를 나란히 둔 것이며 추천·순위가 아니다. 보고 수와 리콜 수는 설치·사용 대수(분모)를 "
              "모르는 건수라 기종 간 많고 적음으로 안전성을 비교할 수 없다. 국내 보유 대수는 국내 신고 대수이며 "
              "미국 보고의 분모가 아니다.")
COUNT_HINT = f"기종을 {MIN_GROUPS}~{MAX_GROUPS}개 고르면 표가 나온다."
NO_ROLE = "옮긴 원문 없음(이 기종으로 묶인 510(k)가 없거나 원문을 옮기지 않음)"
KR_NA = "해당 없음(국내 신고는 시스템 모델 번호로 묶음)"
KR_NOTE = "국내 보유는 건강보험심사평가원 의료장비 현황의 모델 번호 묶음 이름이 기종 이름과 같을 때만 적는다"
REVIEW_COLUMN = "검토 의견"
REVIEW_FOOTER = ("종합 의견", "작성자", "작성일")
ROLE_ROW = "사용 목적 원문"
ROWS = ("510(k)", "보고 수", "문제 유형 상위", "연결 리콜", "국내 보유", ROLE_ROW)  # 원문 행은 맨 아래
ROLE_SECTION = "사용 목적 원문"
ROLE_SCREEN = "{k}(결정일 {d}) · 전문은 표 아래"


def load_inputs(base: Path) -> dict:
    inputs = load_summary_inputs(base)
    inputs["roles"], inputs["roles_meta"] = load_roles(base)
    inputs["kr"] = pd.read_csv(base / "kr_robot_holdings.csv", dtype=str, keep_default_na=False)
    inputs["kr_meta"] = json.loads((base / "kr_robot_holdings_meta.json").read_text(encoding="utf-8"))
    return inputs


def compare_groups(inputs: dict) -> list[str]:
    return summary_groups(inputs)


def ordered(inputs: dict, groups) -> list[str]:
    """고른 기종을 고정 표시 순서로. 개수·이름이 맞지 않으면 ValueError."""
    chosen = set(groups)
    valid = compare_groups(inputs)
    if len(chosen) != len(list(groups)) or not chosen <= set(valid) or not MIN_GROUPS <= len(chosen) <= MAX_GROUPS:
        raise ValueError("invalid groups")
    return [g for g in CARD_GROUPS if g in chosen]


def column(inputs: dict, group: str) -> dict:
    """기종 1개 열의 값. 숫자는 그대로, 'cells'는 표에 넣을 글자."""
    s = summary_parts(inputs, group)
    y = s["yearly"]
    by_type = {c: int(y[c.replace("/", "_")].sum()) for c in CATEGORIES}
    years = y.loc[y["합계"] > 0, "year"]  # 보고가 있는 해만(기종 근거 요약 표는 끝쪽 0건 해도 남긴다)
    span = f"{years.iloc[0]}–{years.iloc[-1]}" if len(years) else "-"
    top = s["top"].assign(rank=lambda d: d["rank"].astype(int), n_reports=lambda d: d["n_reports"].astype(int))
    top = top[top["rank"] <= TOP_N]
    cl, rc = s["clearances"], s["recalls"]
    kr = inputs["kr"][inputs["kr"]["model_label"] == group]
    roles = inputs["roles"]
    role = roles.loc[group] if group in roles.index else None

    if role is None or not role.text_en:
        role_cell = role_screen = NO_ROLE
    else:
        role_screen = ROLE_SCREEN.format(k=role.k_number, d=role.decision_date)
        role_cell = (f"{role.text_en}\n\n{TRANSLATION_LABEL}: {role.text_ko}\n\n"
                     f"출처: {role.k_number}(결정일 {role.decision_date}) {role.source_url} · {IFU_NOTE}")
    clear_cell = (NO_CLEAR if cl.empty else
                  f"{len(cl)}건 · 첫 결정일 {cl['decision_date'].min()} · 마지막 결정일 {cl['decision_date'].max()}")
    report_cell = (f"{s['total']:,}건(접수 {span})\n" +
                   " · ".join(f"{ko(c, EVENT_TYPE)} {by_type[c]:,}" for c in CATEGORIES))
    top_cell = "\n".join(f"{r.rank}. {ko(r.problem, PROBLEM)}({r.problem}) {r.n_reports:,}" for r in top.itertuples())
    latest = rc["event_date_initiated"].max() if len(rc) else ""
    recall_cell = f"{len(rc)}건" + (f" · 가장 최근 개시일 {latest}" if latest else "")
    if kr.empty:
        kr_devices = kr_inst = None
        kr_cell = KR_NA
    else:
        kr_devices, kr_inst = int(kr["n_devices"].astype(int).sum()), int(kr["institution_id"].nunique())
        kr_cell = f"{kr_devices:,}대 · {kr_inst:,}개 기관(기준일 {inputs['kr_meta']['base_date']})"
    return {
        "group": group, "total": s["total"], "by_type": by_type, "span": span,
        "top": list(zip(top["problem"], top["n_reports"])), "clearances": len(cl),
        "first_clear": cl["decision_date"].min() if len(cl) else None,
        "last_clear": cl["decision_date"].max() if len(cl) else None,
        "recalls": len(rc), "latest_recall": latest or None, "kr_devices": kr_devices, "kr_institutions": kr_inst,
        "role_k": None if role is None else role.k_number,
        "cells": dict(zip(ROWS, (clear_cell, report_cell, top_cell, recall_cell, kr_cell, role_cell))),
        "role_screen": role_screen,
        "role": None if role is None or not role.text_en else {
            "k_number": role.k_number, "decision_date": role.decision_date, "url": role.source_url,
            "text_en": role.text_en, "text_ko": role.text_ko},
    }


def table(inputs: dict, groups, screen: bool = False) -> pd.DataFrame:
    """행 = 항목, 열 = 기종(고정 표시 순서). screen=True면 사용 목적 칸은 K 번호·결정일 한 줄(전문은 표 아래)."""
    cols = [column(inputs, g) for g in ordered(inputs, groups)]
    cell = lambda c, r: c["role_screen"] if screen and r == ROLE_ROW else c["cells"][r]
    return pd.DataFrame({"항목": list(ROWS), **{c["group"]: [cell(c, r) for r in ROWS] for c in cols}})


def role_texts(inputs: dict, groups) -> list[dict]:
    """표 아래 접는 칸용: 고른 기종(열 순서)마다 사용 목적 원문 전체. 없으면 role=None."""
    return [{"group": c["group"], "role": c["role"]} for c in (column(inputs, g) for g in ordered(inputs, groups))]


def compare_filename(groups: list[str], snapshot: str) -> str:
    safe = "_vs_".join(re.sub(r'[\\/:*?"<>|()\s·]+', "_", g).strip("_") for g in groups)
    return f"adoption-review_{safe}_{snapshot}.xlsx"


def compare_url(groups: list[str]) -> str:
    from urllib.parse import urlencode
    return f"{COMPARE_PATH}?{urlencode([('groups', g) for g in groups])}"


def notes(inputs: dict) -> list[str]:
    return [FIXED_NOTE, GROUP_NOTE, CLEAR_NOTE, RECALL_NOTE, KR_NOTE]


def build_compare(inputs: dict, groups) -> bytes:
    df = table(inputs, groups)
    names = list(df.columns[1:])
    meta = inputs["data"]["meta"]
    updated = meta["snapshot"]
    wb = Workbook()
    ws = wb.active
    ws.title = "비교표"
    bold, wrap = Font(bold=True), Alignment(wrap_text=True, vertical="top")

    ws.append([f"{TITLE} — {' · '.join(names)}"])
    ws["A1"].font = Font(bold=True, size=14)
    ws.append(["스냅샷(수집일)", snapshot_date(meta)])
    ws.append(["openFDA 갱신일", f"보고 {updated['event/NAY']['last_updated']} · 리콜 {updated['recall/NAY']['last_updated']} · "
                                 f"510(k) {inputs['clearances_meta']['last_updated']}"])
    ws.append(["국내 보유 기준일", inputs["kr_meta"]["base_date"]])
    for n in notes(inputs):
        ws.append([n])
    ws.append([])
    ws.append(["항목", *names, REVIEW_COLUMN])
    for c in ws[ws.max_row]:
        c.font = bold
    for r in df.itertuples(index=False):
        ws.append([*r, ""])
    ws.append([])
    for label in REVIEW_FOOTER:
        ws.append([label, ""])
        ws.cell(ws.max_row, 1).font = bold
    ws.append([])
    ws.append(["출처", "openFDA 이상사례 보고·리콜·510(k) (https://open.fda.gov/apis/device/) · "
                     f"사용 목적 원문: FDA 510(k) 요약 PDF · 국내 보유: {inputs['kr_meta']['source']}"])
    ws.append([ATTRIBUTION])

    widths = [16, *([48] * len(names)), 40]
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[ws.cell(1, i).column_letter].width = w
    for row in ws.iter_rows():
        for c in row:
            if isinstance(c.value, str) and (len(c.value) > 40 or "\n" in c.value):
                c.alignment = wrap
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
