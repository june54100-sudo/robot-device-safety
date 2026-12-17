"""[리포트 내보내기] 단일 Excel (C17, D-037).

화면과 같은 `data/app` 파일만 읽어 구역별 표를 시트로 묶는다. 값은 파일 그대로(건수만),
한국어 열은 참고 번역(D-031)이며 영어 원문 열을 옆에 남긴다. 차트 이미지·PDF는 만들지 않는다.
시트 이름의 번호는 화면 구역 번호(D-036)와 같다.
"""
from io import BytesIO

import pandas as pd
from openpyxl.worksheet.datavalidation import DataValidation

from src.labels_ko import ATTRIBUTION_KO, EVENT_TYPE, PROBLEM, RECALL_STATUS, ROOT_CAUSE, YES_NO, ko, ko_joined

MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
# C24 (D-047): 건별 행 시트에만 빈 검토 열을 붙인다. 앱은 검토 결과를 저장·판단하지 않는다.
REVIEW_SHEETS = ("NAY 8 리콜 목록", "PHL 1 리콜 목록", "PHL 2 사례 목록")
REVIEW_DECISION, REVIEW_REASON = "검토 결정", "검토 사유"
REVIEW_CHOICES = ("관련 있음", "제외", "추가 확인")
REVIEW_NOTE = (f"리콜 목록·PHL 사례 목록 시트 오른쪽 끝의 '{REVIEW_DECISION}'(목록: {' / '.join(REVIEW_CHOICES)})·"
               f"'{REVIEW_REASON}' 열은 내려받은 사람이 직접 적는 빈 칸이다. 앱은 검토 결과를 저장하거나 판단하지 않는다")
TRANSLATION_NOTE = "한국어 열은 이해를 돕는 참고 번역이며 FDA 공식 번역이 아니다(D-031). 원문 열이 기준이다."

# 화면 구역 순서와 같다(D-036). (시트 이름, 화면 제목에서 "(NAY)"를 뺀 부분)
NAY_SHEETS = [
    ("NAY 1 연도별 보고 추이", "연도별 보고 추이"),
    ("NAY 2 문제 유형 Top 10", "문제 유형 Top 10"),
    ("NAY 3 리콜 원인", "리콜 원인"),
    ("NAY 4 문제 유형×접수 연도", "문제 유형 × 접수 연도"),
    ("NAY 5 발생→접수 기간", "사건 발생 → FDA 접수 기간"),
    ("NAY 6 기기 종류", "기기 종류별 보고 수"),
    ("NAY 7 리콜 개시 연도", "리콜 개시 연도별 이벤트 수"),
    ("NAY 8 리콜 목록", "리콜 목록"),
]
PHL_SHEETS = [("PHL 1 리콜 목록", "리콜 목록"), ("PHL 2 사례 목록", "PHL 사례 목록")]

RULES = [
    ("R1", "mdr_report_key 중복 제거"),
    ("R2", "연도 = 접수일(date_received) 기준. 마지막 해는 부분 연도"),
    ("R3", "제조사명 정규화(표시용)"),
    ("R4", "제품코드가 일치하는 device가 있는 보고만 포함, 보고 단위로 셈"),
    ("R5", "리콜 수 = res_event_number 고유 수"),
    ("R6", "스냅샷 날짜 표기"),
    ("R7", "요약 보고도 1건으로 셈"),
    ("D-029", "발생→접수 기간(일) = date_received − date_of_event(달력 일수). 구간: 음수 · 0–30 · 31–90 · 91–180 · "
              "181–365 · 366–730 · 731일 이상 · 발생일 없음. 입력 오류로 보이는 값도 고치지 않고 센다. "
              "30일은 보고 기한 준수를 뜻하지 않는다(인지일 ≠ 발생일)"),
    ("D-030", "기기 종류 = 브랜드명(brand_name) 글자 규칙으로 묶음(대문자·공백 정리, DA VINCI→DAVINCI). 위에서부터 "
              "처음 맞는 규칙 1개: 브랜드명 없음 → 복수 표기(;) → EndoWrist·기구·부속(ENDOWRIST·INSTRUMENT 등 부분 문자열) "
              "→ da Vinci 모델(XI·SP·SI·X·S·5 단어 경계, 그 밖은 모델 미표기) → 미분류"),
    ("D-031", TRANSLATION_NOTE),
]


def _int(s: pd.Series) -> pd.Series:
    return s.astype(int)


def _yes_no(s: pd.Series) -> pd.Series:
    return s.map(lambda v: ko(v, YES_NO))


def _recall_rows(recalls: pd.DataFrame, code: str) -> pd.DataFrame:
    r = recalls[recalls["product_code"] == code]
    return pd.DataFrame({
        "리콜 이벤트 번호(res_event_number)": r["res_event_number"],
        "개시일(event_date_initiated)": r["event_date_initiated"],
        "원인(참고 번역)": [ko_joined(c, ROOT_CAUSE, " / ") for c in r["root_cause_display"]],
        "원인 원문(root_cause)": r["root_cause_display"],
        "사유 요약 원문(reason_summary)": r["reason_summary"],
        "상태(참고 번역)": [ko(s, RECALL_STATUS) for s in r["recall_status"]],
        "상태 원문(recall_status)": r["recall_status"],
    })


def section_tables(data: dict) -> dict[str, pd.DataFrame]:
    """시트 이름 → 표. 순서 = 화면 구역 순서(NAY 1–8, PHL 1–2)."""
    y, top, causes = data["yearly"], data["top"], data["causes"]
    py, lag, dev, tl, phl = (data["problem_year"], data["event_lag"], data["device_groups"],
                             data["recall_timeline"], data["phl"])
    tables = [
        pd.DataFrame({
            "접수 연도(year)": y["year"], "보고 유형(참고 번역)": [ko(c, EVENT_TYPE) for c in y["event_category"]],
            "보고 유형 원문(event_type)": y["event_category"], "보고 수": _int(y["n_reports"]),
            "부분 연도": _yes_no(y["is_partial_year"]),
        }),
        pd.DataFrame({
            "순위": _int(top["rank"]), "문제 유형(참고 번역)": [ko(p, PROBLEM) for p in top["problem"]],
            "문제 유형 원문(product_problems)": top["problem"], "보고 수": _int(top["n_reports"]),
        }),
        pd.DataFrame({
            "원인(참고 번역)": [ko(c, ROOT_CAUSE) for c in causes["root_cause_description"]],
            "원인 원문(root_cause_description)": causes["root_cause_description"],
            "리콜 이벤트 수": _int(causes["n_recall_events"]),
        }),
        pd.DataFrame({
            "순위": _int(py["rank"]), "문제 유형(참고 번역)": [ko(p, PROBLEM) for p in py["problem"]],
            "문제 유형 원문(product_problems)": py["problem"], "접수 연도(year)": py["year"],
            "보고 수": _int(py["n_reports"]), "부분 연도": _yes_no(py["is_partial_year"]),
        }),
        pd.DataFrame({"순서": _int(lag["bucket_order"]), "기간 구간(D-029)": lag["bucket"],
                      "보고 수": _int(lag["n_reports"])}),
        pd.DataFrame({"표시 순서": _int(dev["display_order"]), "기기 종류(D-030)": dev["device_group"],
                      "보고 수": _int(dev["n_reports"]), "원 브랜드명 수": _int(dev["n_raw_brands"])}),
        pd.DataFrame({
            "개시 연도(year)": tl["year"], "상태(참고 번역)": [ko(s, RECALL_STATUS) for s in tl["recall_status"]],
            "상태 원문(recall_status)": tl["recall_status"], "리콜 이벤트 수": _int(tl["n_recall_events"]),
            "부분 연도": _yes_no(tl["is_partial_year"]),
        }),
        _recall_rows(data["recalls"], "NAY"),
        _recall_rows(data["recalls"], "PHL"),
        pd.DataFrame({
            "접수일(date_received)": phl["date_received"], "브랜드(brand_name)": phl["brand_name"],
            "제조사(정규화, R3)": phl["manufacturer_norm"],
            "보고 유형(참고 번역)": [ko(e, EVENT_TYPE) for e in phl["event_type"]],
            "보고 유형 원문(event_type)": phl["event_type"],
            "문제 유형(참고 번역)": [ko_joined(p, PROBLEM, "; ") for p in phl["problems"]],
            "문제 유형 원문(product_problems)": phl["problems"],
            "요약 보고 여부": _yes_no(phl["summary_report_flag"]),
        }),
    ]
    names = [n for n, _ in NAY_SHEETS + PHL_SHEETS]
    return {n: t.reset_index(drop=True) for n, t in zip(names, tables, strict=True)}


def info_table(meta: dict, notices: list[str], snapshot: str) -> pd.DataFrame:
    snap = meta["snapshot"]
    rows = [("제목", "로봇 의료기기 보고·리콜 현황 — 리포트"), ("스냅샷 날짜(R6)", snapshot)]
    for key in sorted(snap):
        rows.append((f"openFDA 갱신일 {key}", snap[key].get("last_updated") or "미상"))
    for code, t in meta["totals"].items():
        rows.append((f"{code} 보고 수(R1 후)", f"{int(t['after_r1']):,}"))
    rows += [(f"고정 문구 {i}", n) for i, n in enumerate(notices, 1)]
    rows += [("참고 번역", TRANSLATION_NOTE),
             ("검토 열", REVIEW_NOTE),
             ("단위", "건수만 담는다. 비율·발생률·위험도 판단은 하지 않는다"),
             ("출처", f"{ATTRIBUTION_KO} · {meta['attribution']}. FDA의 보증을 뜻하지 않는다")]
    return pd.DataFrame(rows, columns=["항목", "내용"])


def _add_review_columns(ws, n_rows: int) -> None:
    """기존 열 오른쪽에 빈 검토 열 2개와 '검토 결정' 드롭다운(D-047)."""
    col = ws.max_column + 1
    ws.cell(row=1, column=col, value=REVIEW_DECISION)
    ws.cell(row=1, column=col + 1, value=REVIEW_REASON)
    if n_rows == 0:
        return
    dv = DataValidation(type="list", formula1='"' + ",".join(REVIEW_CHOICES) + '"', allow_blank=True,
                        showErrorMessage=True, errorTitle=REVIEW_DECISION,
                        error="목록 값(" + " / ".join(REVIEW_CHOICES) + ")만 넣을 수 있다")
    letter = ws.cell(row=1, column=col).column_letter
    dv.add(f"{letter}2:{letter}{n_rows + 1}")
    ws.add_data_validation(dv)


def build_report(data: dict, notices: list[str], snapshot: str) -> bytes:
    """안내 → 규칙 → 구역 시트 순서의 xlsx 바이트."""
    sheets = {"안내": info_table(data["meta"], notices, snapshot),
              "규칙": pd.DataFrame(RULES, columns=["규칙", "내용"]),
              **section_tables(data)}
    buf = BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        for name, df in sheets.items():
            df.to_excel(writer, sheet_name=name, index=False)
            ws = writer.sheets[name]
            ws.freeze_panes = "A2"
            if name in REVIEW_SHEETS:
                _add_review_columns(ws, len(df))
            for col in ws.columns:
                width = max(len(str(c.value)) if c.value is not None else 0 for c in col)
                ws.column_dimensions[col[0].column_letter].width = min(max(width + 2, 8), 70)
    return buf.getvalue()
