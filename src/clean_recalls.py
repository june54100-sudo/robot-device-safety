"""리콜·분류 정제 L0 → L1 (명세 §3.4 recall_products·recalls, §3.5 devices).

R5: 리콜 연결 = recall product_code 일치, 리콜 수 = res_event_number 고유 수, 리콜 표는 이벤트당 1행.
사용: python -m src.clean_recalls → data/processed/recall_products.parquet, recalls.parquet, devices.parquet,
      recall_meta.json
"""
from __future__ import annotations

import gzip
import json
from pathlib import Path
from typing import Iterable, Iterator

import pandas as pd

from src.parse import parse_date

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
CODES = ("NAY", "PHL")
SUMMARY_LEN = 200

PRODUCT_COLUMNS = ["product_res_number", "res_event_number", "product_code", "event_date_initiated",
                   "root_cause_description", "reason_for_recall", "recall_status"]
RECALL_COLUMNS = ["res_event_number", "product_code", "event_date_initiated", "root_cause_display",
                  "reason_for_recall", "reason_summary", "recall_status", "n_products"]
DEVICE_COLUMNS = ["product_code", "device_name", "device_class", "regulation_number",
                  "summary_malfunction_reporting"]


def norm_code(value) -> str:
    """D-019와 같은 제품코드 비교 기준."""
    return str(value or "").strip().upper()


def strip_or_none(value) -> str | None:
    return value.strip() if isinstance(value, str) else value


def summarize(text: str | None) -> str | None:
    if text is None or len(text) <= SUMMARY_LEN:
        return text
    return text[:SUMMARY_LEN] + "…"


def build_products(records: Iterable[dict], code: str, failures: dict) -> pd.DataFrame:
    """원본 recall 레코드 → recall_products (1행 = 원본 1건). 코드 불일치 레코드는 예외."""
    rows = []
    for r in records:
        if norm_code(r.get("product_code")) != code:
            raise AssertionError(f"{code}: product_code 불일치 레코드 {r.get('product_res_number')!r}")
        rows.append({
            "product_res_number": r["product_res_number"],
            "res_event_number": r["res_event_number"],
            "product_code": code,
            "event_date_initiated": parse_date(r.get("event_date_initiated"), "YYYY-MM-DD", failures=failures,
                                               field="event_date_initiated"),
            "root_cause_description": strip_or_none(r.get("root_cause_description")),
            "reason_for_recall": r.get("reason_for_recall"),
            "recall_status": r.get("recall_status"),
        })
    df = pd.DataFrame(rows, columns=PRODUCT_COLUMNS)
    if df["product_res_number"].duplicated().any():
        raise AssertionError(f"{code}: product_res_number 중복")
    return df


def build_recalls(products: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """recall_products → recalls (1행 = (res_event_number, product_code)). 묶기 규칙은 명세 §3.4."""
    rows, cause_conflicts, status_conflicts = [], {}, {}
    for (event, code), g in products.groupby(["res_event_number", "product_code"], sort=True):
        g = g.sort_values("product_res_number")
        causes = sorted({c for c in g["root_cause_description"] if isinstance(c, str) and c})
        statuses = {s for s in g["recall_status"] if s is not None and s == s}
        if len(causes) >= 2:
            cause_conflicts[code] = cause_conflicts.get(code, 0) + 1
        if len(statuses) >= 2:
            status_conflicts[code] = status_conflicts.get(code, 0) + 1
        dates = [d for d in g["event_date_initiated"] if d is not None and d == d]
        reason = g["reason_for_recall"].iloc[0]
        reason = reason if isinstance(reason, str) else None
        rows.append({
            "res_event_number": event,
            "product_code": code,
            "event_date_initiated": min(dates) if dates else None,
            "root_cause_display": " / ".join(causes) if causes else None,
            "reason_for_recall": reason,
            "reason_summary": summarize(reason),
            "recall_status": g["recall_status"].iloc[0],
            "n_products": len(g),
        })
    df = pd.DataFrame(rows, columns=RECALL_COLUMNS)
    for code, n in products.groupby("product_code")["res_event_number"].nunique().items():
        if (df["product_code"] == code).sum() != n:  # 불변식: 행 수 = 고유 res_event_number 수
            raise AssertionError(f"{code}: recalls 행 수 ≠ 고유 res_event_number")
    return df, {"recall_cause_conflicts": cause_conflicts, "recall_status_conflicts": status_conflicts}


def build_devices(records: Iterable[dict], code: str) -> pd.DataFrame:
    rows = [{c: (code if c == "product_code" else r.get(c)) for c in DEVICE_COLUMNS}
            for r in records if norm_code(r.get("product_code")) == code]
    return pd.DataFrame(rows, columns=DEVICE_COLUMNS)


def read_raw(endpoint: str, code: str) -> Iterator[dict]:
    for p in sorted((RAW / endpoint / code).glob("page_*.jsonl.gz")):
        with gzip.open(p, "rt", encoding="utf-8") as f:
            for line in f:
                yield json.loads(line)


def main() -> None:
    manifest = json.loads((RAW / "manifest.json").read_text())
    PROCESSED.mkdir(parents=True, exist_ok=True)
    products, devices, failures = [], [], {}
    for code in CODES:
        p = build_products(read_raw("recall", code), code, failures)
        total = manifest[f"recall/{code}"]["total"]
        if len(p) != total:  # 불변식: 행 수 = manifest total
            raise AssertionError(f"{code}: recall_products {len(p)} ≠ manifest total {total}")
        products.append(p)
        devices.append(build_devices(read_raw("classification", code), code))
    products = pd.concat(products, ignore_index=True)
    recalls, meta = build_recalls(products)
    meta["date_parse_failures"] = failures
    meta["recall_products"] = products.groupby("product_code").size().to_dict()
    meta["recall_events"] = recalls.groupby("product_code").size().to_dict()
    products["event_date_initiated"] = pd.to_datetime(products["event_date_initiated"]).dt.date
    recalls["event_date_initiated"] = pd.to_datetime(recalls["event_date_initiated"]).dt.date
    products.to_parquet(PROCESSED / "recall_products.parquet", index=False)
    recalls.to_parquet(PROCESSED / "recalls.parquet", index=False)
    pd.concat(devices, ignore_index=True).to_parquet(PROCESSED / "devices.parquet", index=False)
    (PROCESSED / "recall_meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
    print(meta, flush=True)


if __name__ == "__main__":
    main()
