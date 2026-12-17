"""C44 (D-073): OLO·HAW 로봇 보고 목록·리콜 제품 파일 → 보고 탐색·근거 부록용.

사용: python -m src.ortho_lists  (data/raw, data/processed 필요)
→ data/app/reports_list_ortho.parquet, ortho_recall_products.csv, ortho_list_meta.json (새 파일만)
목록 열·원문 방법은 D-044(src.reports_list.build) 그대로, device_group = D-067 플랫폼. 미분류 보고는 넣지 않는다.
"""
from __future__ import annotations

import json

import pandas as pd

from src.aggregate import APP, PROCESSED, RAW
from src.clean_events import dedupe_r1, read_raw as read_events
from src.clean_recalls import norm_code, read_raw as read_recalls
from src.narratives import narrative_frame, rep_text
from src.ortho_recalls import product_platforms
from src.reports_list import MAX_BYTES, build
from src.robot_platforms import NOT_ROBOT

CODES = ("OLO", "HAW")
LIST_OUT = APP / "reports_list_ortho.parquet"
PRODUCTS_OUT = APP / "ortho_recall_products.csv"
META_OUT = APP / "ortho_list_meta.json"
PRODUCT_COLUMNS = ["res_event_number", "product_res_number", "product_code", "platforms", "product_description"]


def build_list(events: pd.DataFrame, problems: pd.DataFrame, texts: pd.DataFrame) -> pd.DataFrame:
    """로봇 보고만(D-073). device_group = 플랫폼."""
    robot = events[events["platform"] != NOT_ROBOT]
    out = build(robot.drop(columns="platform"), problems[problems["mdr_report_key"].isin(robot["mdr_report_key"])],
                texts)
    out["device_group"] = out["mdr_report_key"].map(robot.set_index("mdr_report_key")["platform"])
    assert out["device_group"].notna().all()
    return out


def build_products(records_by_code: dict[str, list[dict]]) -> pd.DataFrame:
    rows = []
    for code, records in records_by_code.items():
        for r in records:
            assert norm_code(r.get("product_code")) == code
            desc = r.get("product_description")
            rows.append({
                "res_event_number": r["res_event_number"],
                "product_res_number": r["product_res_number"],
                "product_code": code,
                "platforms": "; ".join(product_platforms(desc)),
                "product_description": rep_text(desc.strip()) if isinstance(desc, str) and desc.strip() else "",
            })
    df = pd.DataFrame(rows, columns=PRODUCT_COLUMNS)
    assert df["product_res_number"].is_unique
    df["_c"] = df["product_code"].map(CODES.index)
    return df.sort_values(["_c", "res_event_number", "product_res_number"]).drop(columns="_c").reset_index(drop=True)


def main() -> None:
    manifest = json.loads((RAW / "manifest.json").read_text())
    events = pd.read_parquet(PROCESSED / "events_ortho.parquet")
    problems = pd.read_parquet(PROCESSED / "event_problems_ortho.parquet")
    texts = []
    for code in CODES:
        kept, _ = dedupe_r1(read_events(code))
        texts.append(narrative_frame(kept, set(events.loc[events["product_code"] == code, "mdr_report_key"])))
    out = build_list(events, problems, pd.concat(texts, ignore_index=True))
    out.to_parquet(LIST_OUT, compression="zstd", index=False)
    size = LIST_OUT.stat().st_size
    if size > MAX_BYTES:
        LIST_OUT.unlink()
        raise SystemExit(f"{LIST_OUT.name} {size:,} bytes > {MAX_BYTES:,} (D-073 크기 상한). 파일을 지웠다")
    print("written:", LIST_OUT.name, f"{len(out):,} rows", f"{size:,} bytes", flush=True)

    records = {code: list(read_recalls("recall", code)) for code in CODES}
    for code, recs in records.items():
        if len(recs) != manifest[f"recall/{code}"]["total"]:
            raise AssertionError(f"{code}: recall {len(recs)} ≠ manifest total")
    products = build_products(records)
    products.to_csv(PRODUCTS_OUT, index=False)
    print("written:", PRODUCTS_OUT.name, f"{len(products):,} rows", f"{PRODUCTS_OUT.stat().st_size:,} bytes")

    meta = {"codes": {code: {
        "event_last_updated": manifest[f"event/{code}"]["last_updated"],
        "event_fetched_at": manifest[f"event/{code}"]["fetched_at"],
        "recall_last_updated": manifest[f"recall/{code}"]["last_updated"],
        "recall_fetched_at": manifest[f"recall/{code}"]["fetched_at"],
        "robot": int(((events["product_code"] == code) & (events["platform"] != NOT_ROBOT)).sum()),
        "not_robot": int(((events["product_code"] == code) & (events["platform"] == NOT_ROBOT)).sum()),
    } for code in CODES}}
    META_OUT.write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(meta, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
