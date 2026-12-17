"""C42 (D-071): OLO·HAW 리콜 → 로봇 플랫폼 다중 연결 → data/app/ortho_recalls.csv.

정제는 src.clean_recalls의 build_products·build_recalls 그대로(R5). 연결 텍스트 = 원문 product_description,
정규화·단어 = D-067(src.robot_platforms). 제품 1건에 맞는 플랫폼 전부, 이벤트는 제품들의 합집합.
기존 recall_products·recalls parquet와 data/app 기존 파일은 건드리지 않는다.
사용: python -m src.ortho_recalls  (data/raw 필요)
"""
from __future__ import annotations

import json

import pandas as pd

from src.aggregate import APP, RAW, recalls_table
from src.clean_recalls import build_products, build_recalls, read_raw
from src.robot_platforms import _PATTERNS, _ROBOT, NOT_ROBOT, OTHER_ROBOT, normalize

CODES = ("OLO", "HAW")
OUT = APP / "ortho_recalls.csv"
ORDER = [name for name, _ in _PATTERNS] + [OTHER_ROBOT, NOT_ROBOT]
COLUMNS = ["product_code", "res_event_number", "event_date_initiated", "root_cause_display", "reason_summary",
           "recall_status", "n_products", "platforms"]


def product_platforms(description) -> list[str]:
    """D-071: 맞는 플랫폼 전부(D-067 순서). 없으면 ROBOT(IC) → 기타 로봇, 그것도 없으면 미분류."""
    text = normalize(description if isinstance(description, str) else "")
    hits = [name for name, pat in _PATTERNS if pat.search(text)]
    if hits:
        return hits
    return [OTHER_ROBOT] if _ROBOT.search(text) else [NOT_ROBOT]


def event_platforms(labels: list[list[str]]) -> list[str]:
    """이벤트 = 제품들의 합집합. 하나라도 연결되면 미분류는 뺀다."""
    found = {x for ls in labels for x in ls}
    linked = [x for x in ORDER if x in found and x != NOT_ROBOT]
    return linked or [NOT_ROBOT]


def build(records_by_code: dict[str, list[dict]]) -> pd.DataFrame:
    products, labels, failures = [], {}, {}
    for code, records in records_by_code.items():
        products.append(build_products(records, code, failures))
        for r in records:
            labels[r["product_res_number"]] = product_platforms(r.get("product_description"))
    products = pd.concat(products, ignore_index=True)
    recalls, _ = build_recalls(products)
    by_event = {key: "; ".join(event_platforms([labels[p] for p in g["product_res_number"]]))
                for key, g in products.groupby(["product_code", "res_event_number"])}  # R5 행 = (코드, 이벤트)
    recalls["platforms"] = [by_event[k] for k in zip(recalls["product_code"], recalls["res_event_number"])]
    recalls["event_date_initiated"] = pd.to_datetime(recalls["event_date_initiated"]).dt.date
    table = recalls_table(recalls)
    table = table.merge(recalls[["product_code", "res_event_number", "n_products", "platforms"]],
                        on=["product_code", "res_event_number"], how="left", validate="1:1")
    table["_c"] = table["product_code"].map(CODES.index)
    table = table.sort_values("_c", kind="mergesort").drop(columns="_c").reset_index(drop=True)
    return table[COLUMNS]


def main() -> None:
    manifest = json.loads((RAW / "manifest.json").read_text())
    records = {code: list(read_raw("recall", code)) for code in CODES}
    for code, recs in records.items():
        total = manifest[f"recall/{code}"]["total"]
        if len(recs) != total:  # 원본 행 수 = manifest total
            raise AssertionError(f"{code}: recall {len(recs)} ≠ manifest total {total}")
    out = build(records)
    out.to_csv(OUT, index=False)
    print("written:", OUT.name, f"{len(out):,} rows", f"{OUT.stat().st_size:,} bytes", flush=True)
    for code in CODES:
        t = out[out["product_code"] == code]
        robot = t[t["platforms"] != NOT_ROBOT]
        print(code, "events", len(t), "products", int(t["n_products"].sum()), "robot", len(robot),
              "not_robot", len(t) - len(robot), flush=True)
        print("  ", t["platforms"].str.split("; ").explode().value_counts().to_dict(), flush=True)


if __name__ == "__main__":
    main()
