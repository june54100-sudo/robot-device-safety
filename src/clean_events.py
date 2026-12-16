"""이상사례 정제 L0 → L1 (명세 §3.2 events, §3.3 event_problems).

규칙: R1 중복 제거(S1), R2 연도 = date_received, R3 제조사명 정규화(S11), R4 device 필터(S2, S10), R7 요약 보고 저장.
사용: python -m src.clean_events  → data/processed/events.parquet, event_problems.parquet, clean_meta.json
"""
from __future__ import annotations

import gzip
import json
import re
from pathlib import Path
from typing import Iterable, Iterator

import pandas as pd

from src.parse import parse_date, seq_sort_key, to_bool_yn, to_int

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
CODES = ("NAY", "PHL")  # 범위 코드 (D-001)

EVENT_COLUMNS = ["mdr_report_key", "product_code", "date_received", "year_received", "date_of_event",
                 "event_type", "summary_report_flag", "noe_summarized", "brand_name", "manufacturer_raw",
                 "manufacturer_norm", "n_devices_matched", "date_changed"]
PROBLEM_COLUMNS = ["mdr_report_key", "product_code", "problem"]


# ---------- R3 ----------
def normalize_manufacturer(name: str | None) -> str | None:
    """R3 (표시용): 대문자 → `.` `,` 제거 → 공백 정리 → 끝 접미사 표준형(INC/LTD/LLC)."""
    if name is None:
        return None
    s = re.sub(r"[.,]", "", name.upper())
    s = re.sub(r"\s+", " ", s).strip()
    words = s.split(" ")
    if len(words) >= 3 and words[-3:] == ["L", "L", "C"]:
        words = words[:-3] + ["LLC"]
    elif words[-1] == "INCORPORATED":
        words[-1] = "INC"
    elif words[-1] == "LIMITED":
        words[-1] = "LTD"
    return " ".join(words)


# ---------- R1 ----------
def dedupe_r1(records: Iterable[tuple[int, int, dict]]) -> tuple[list[dict], int]:
    """같은 mdr_report_key 중 date_changed가 가장 늦은 것, 같거나 null이면 수집 순서(page, line) 마지막.

    records: (page, line, rec). 반환: (대표 레코드 목록, 버린 수).
    """
    best: dict[str, tuple[tuple, dict]] = {}
    n = 0
    for page, line, rec in records:
        n += 1
        changed = parse_date(rec.get("date_changed"), "YYYYMMDD")  # 실패 카운트는 build에서 한 번만 센다
        # null은 날짜가 있는 것보다 앞(=덜 선호). 같은 날짜면 수집 순서가 뒤인 것.
        rank = ((changed is not None), changed or pd.Timestamp.min.date(), page, line)
        key = rec["mdr_report_key"]
        if key not in best or rank >= best[key][0]:
            best[key] = (rank, rec)
    kept = [rec for _, rec in best.values()]
    return kept, n - len(kept)


# ---------- R4 + 행 만들기 ----------
def event_rows(rec: dict, codes: Iterable[str], failures: dict) -> list[dict]:
    """보고 1건 → 일치 제품코드마다 1행 (R4, S10). 일치 device가 없으면 빈 목록."""
    rows = []
    devices = rec.get("device") or []
    for code in codes:
        # D-019: 앞뒤 공백 제거 + 대문자로 비교 (원본에 소문자 'nay' 3건, openFDA 검색은 대소문자 무시)
        matched = [d for d in devices if str(d.get("device_report_product_code") or "").strip().upper() == code]
        if not matched:
            continue
        first = min(matched, key=lambda d: seq_sort_key(d.get("device_sequence_number")))  # S2
        received = parse_date(rec.get("date_received"), "YYYYMMDD", required=True, field="date_received")
        rows.append({
            "mdr_report_key": rec["mdr_report_key"],
            "product_code": code,
            "date_received": received,
            "year_received": received.year,  # R2
            "date_of_event": parse_date(rec.get("date_of_event"), "YYYYMMDD", failures=failures,
                                        field="date_of_event"),
            "event_type": rec.get("event_type"),
            "summary_report_flag": to_bool_yn(rec.get("summary_report_flag")),
            "noe_summarized": to_int(rec.get("noe_summarized")),
            "brand_name": first.get("brand_name"),
            "manufacturer_raw": first.get("manufacturer_d_name"),
            "manufacturer_norm": normalize_manufacturer(first.get("manufacturer_d_name")),
            "n_devices_matched": len(matched),
            "date_changed": parse_date(rec.get("date_changed"), "YYYYMMDD", failures=failures,
                                       field="date_changed"),
        })
    return rows


def problem_rows(rec: dict, code: str) -> list[dict]:
    """product_problems → (보고, 코드, 문제) 행. 공백만 제거, 한 보고 안 중복은 1행 (T5b)."""
    seen = []
    for p in rec.get("product_problems") or []:
        p = str(p).strip()
        if p and p not in seen:
            seen.append(p)
    return [{"mdr_report_key": rec["mdr_report_key"], "product_code": code, "problem": p} for p in seen]


def build(records: Iterable[tuple[int, int, dict]], code: str) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """한 코드 폴더의 원본 레코드 → (events, event_problems, meta). R1 → R4 순서."""
    records = list(records)
    kept, dropped = dedupe_r1(records)
    failures: dict[str, int] = {}
    events, problems, missing = [], [], 0
    for rec in kept:
        rows = event_rows(rec, [code], failures)
        if not rows:
            continue
        events.extend(rows)
        p = problem_rows(rec, code)
        if not p:
            missing += 1
        problems.extend(p)
    ev = pd.DataFrame(events, columns=EVENT_COLUMNS)
    pr = pd.DataFrame(problems, columns=PROBLEM_COLUMNS)
    for col in ("date_received", "date_of_event", "date_changed"):
        ev[col] = pd.to_datetime(ev[col]).dt.date if len(ev) else ev[col]
    ev["noe_summarized"] = ev["noe_summarized"].astype("Int64")
    ev["summary_report_flag"] = ev["summary_report_flag"].astype("boolean")
    meta = {"raw_rows": len(records), "r1_dropped": dropped, "r4_excluded": len(kept) - len(ev),
            "events": len(ev), "problems_missing": missing, "date_parse_failures": failures}
    check_invariants(ev, code)
    return ev, pr, meta


def check_invariants(ev: pd.DataFrame, code: str) -> None:
    """명세 §3.2 불변식. 어기면 예외로 멈춘다."""
    if ev.duplicated(["mdr_report_key", "product_code"]).any():
        raise AssertionError(f"{code}: (mdr_report_key, product_code) 중복")
    if not ev["product_code"].isin(CODES).all():
        raise AssertionError(f"{code}: 범위 밖 product_code")
    if (ev["n_devices_matched"] < 1).any():
        raise AssertionError(f"{code}: n_devices_matched < 1")
    if ev["date_received"].isna().any():
        raise AssertionError(f"{code}: date_received 결측")


# ---------- 입출력 ----------
def read_raw(code: str) -> Iterator[tuple[int, int, dict]]:
    for p in sorted((RAW / "event" / code).glob("page_*.jsonl.gz")):
        page = int(p.stem.split("_")[1].split(".")[0])
        with gzip.open(p, "rt", encoding="utf-8") as f:
            for i, line in enumerate(f, 1):
                yield page, i, json.loads(line)


def main() -> None:
    manifest = json.loads((RAW / "manifest.json").read_text())
    PROCESSED.mkdir(parents=True, exist_ok=True)
    all_ev, all_pr, meta = [], [], {}
    for code in CODES:
        ev, pr, m = build(read_raw(code), code)
        total = manifest[f"event/{code}"]["total"]
        if m["raw_rows"] != total:  # 불변식: 원본 행 수 = manifest total (±0)
            raise AssertionError(f"{code}: 원본 {m['raw_rows']} ≠ manifest total {total}")
        all_ev.append(ev)
        all_pr.append(pr)
        meta[code] = m
        print(code, m, flush=True)
    pd.concat(all_ev, ignore_index=True).to_parquet(PROCESSED / "events.parquet", index=False)
    pd.concat(all_pr, ignore_index=True).to_parquet(PROCESSED / "event_problems.parquet", index=False)
    (PROCESSED / "clean_meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
