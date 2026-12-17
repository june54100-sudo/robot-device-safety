"""C41 (D-067): OLO·HAW 이상사례 정제 + 로봇 플랫폼 판정. NAY·PHL 정제(events.parquet)와 분리한다.

사용: python -m src.clean_ortho  → data/processed/events_ortho.parquet, event_problems_ortho.parquet, clean_meta_ortho.json
R1·R4·R7은 src.clean_events.build 그대로. 플랫폼은 그 제품코드 device 전부의 brand_name으로 판정(D-067).
"""
import json

import pandas as pd

from src.clean_events import PROCESSED, RAW, build, dedupe_r1, read_raw
from src.robot_platforms import NOT_ROBOT, platform

CODES = ("OLO", "HAW")


def platforms(records, code: str) -> dict[str, str]:
    """R1 대표 레코드마다 mdr_report_key → 플랫폼."""
    kept, _ = dedupe_r1(list(records))
    out = {}
    for rec in kept:
        brands = [d.get("brand_name") for d in rec.get("device") or []
                  if str(d.get("device_report_product_code") or "").strip().upper() == code]
        if brands:
            out[rec["mdr_report_key"]] = platform(brands)
    return out


def main() -> None:
    manifest = json.loads((RAW / "manifest.json").read_text())
    PROCESSED.mkdir(parents=True, exist_ok=True)
    all_ev, all_pr, meta = [], [], {}
    for code in CODES:
        ev, pr, m = build(read_raw(code), code)
        total = manifest[f"event/{code}"]["total"]
        if m["raw_rows"] != total:  # 원본 행 수 = manifest total (±0)
            raise AssertionError(f"{code}: 원본 {m['raw_rows']} ≠ manifest total {total}")
        plat = platforms(read_raw(code), code)
        ev["platform"] = ev["mdr_report_key"].map(plat)
        if ev["platform"].isna().any():
            raise AssertionError(f"{code}: 플랫폼 판정 누락")
        counts = ev["platform"].value_counts()
        m["platforms"] = {k: int(v) for k, v in counts.items()}
        m["robot"] = int((ev["platform"] != NOT_ROBOT).sum())
        m["not_robot"] = int((ev["platform"] == NOT_ROBOT).sum())
        assert m["robot"] + m["not_robot"] == len(ev)
        all_ev.append(ev)
        all_pr.append(pr)
        meta[code] = m
        print(code, {k: m[k] for k in ("raw_rows", "r1_dropped", "r4_excluded", "events", "robot", "not_robot")},
              flush=True)
    pd.concat(all_ev, ignore_index=True).to_parquet(PROCESSED / "events_ortho.parquet", index=False)
    pd.concat(all_pr, ignore_index=True).to_parquet(PROCESSED / "event_problems_ortho.parquet", index=False)
    (PROCESSED / "clean_meta_ortho.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False),
                                                     encoding="utf-8")


if __name__ == "__main__":
    main()
