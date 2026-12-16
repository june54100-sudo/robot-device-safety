"""T9 fixture 만들기: 원문 무작위 10건과 그 기대 L1 행, manifest 사본 (명세 §8.1).

기대 행은 src/를 import하지 않고 원문 필드에서 직접 옮겨 적는다(순환 검증 방지).
- raw_sample_10.jsonl: §3에 쓰는 필드만 (mdr_text·연락처 제외)
- expected_l1_10.json: events 행 + problems 목록
- manifest_snapshot.json: data/raw/manifest.json 사본
사용: python -I scripts/make_fixtures.py
"""
from __future__ import annotations

import gzip
import json
import random
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
FIX = ROOT / "tests" / "fixtures"
SEED = 20261216
SAMPLE = {"NAY": 8, "PHL": 2}
TOP_FIELDS = ["mdr_report_key", "date_received", "date_of_event", "date_changed", "event_type",
              "summary_report_flag", "noe_summarized", "product_problems"]
DEVICE_FIELDS = ["device_report_product_code", "device_sequence_number", "brand_name", "manufacturer_d_name"]


def iso(yyyymmdd: str | None) -> str | None:
    if not yyyymmdd or len(yyyymmdd) != 8 or not yyyymmdd.isdigit():
        return None
    return f"{yyyymmdd[:4]}-{yyyymmdd[4:6]}-{yyyymmdd[6:]}"


def expected_row(rec: dict, code: str) -> dict:
    """원문 → 기대 L1 행. 규칙을 문장 그대로 손으로 옮긴 독립 구현."""
    matched = [d for d in rec["device"] if d["device_report_product_code"].strip().upper() == code]
    seqs = [int(d["device_sequence_number"]) if d["device_sequence_number"].strip().isdigit() else 10**9
            for d in matched]
    first = matched[seqs.index(min(seqs))]
    probs = []
    for p in rec.get("product_problems") or []:
        if p.strip() and p.strip() not in probs:
            probs.append(p.strip())
    noe = rec.get("noe_summarized", "").strip()
    return {
        "mdr_report_key": rec["mdr_report_key"],
        "product_code": code,
        "date_received": iso(rec["date_received"]),
        "year_received": int(rec["date_received"][:4]),
        "date_of_event": iso(rec.get("date_of_event")),
        "event_type": rec.get("event_type"),
        "summary_report_flag": {"Y": True, "N": False}.get(rec.get("summary_report_flag")),
        "noe_summarized": int(noe) if noe.isdigit() else None,
        "brand_name": first["brand_name"],
        "manufacturer_raw": first["manufacturer_d_name"],
        "n_devices_matched": len(matched),
        "date_changed": iso(rec.get("date_changed")),
        "problems": sorted(probs),
    }


def main() -> None:
    FIX.mkdir(parents=True, exist_ok=True)
    rng = random.Random(SEED)
    samples, expected = [], []
    for code, n in SAMPLE.items():
        recs = []
        for p in sorted((RAW / "event" / code).glob("page_*.jsonl.gz")):
            with gzip.open(p, "rt", encoding="utf-8") as f:
                recs.extend(json.loads(line) for line in f)
        for rec in rng.sample(recs, n):
            slim = {k: rec.get(k) for k in TOP_FIELDS if k in rec}
            slim["device"] = [{k: d.get(k) for k in DEVICE_FIELDS} for d in rec.get("device", [])]
            samples.append({"code": code, "record": slim})
            expected.append(expected_row(slim, code))
    with open(FIX / "raw_sample_10.jsonl", "w", encoding="utf-8", newline="\n") as f:
        for s in samples:
            f.write(json.dumps(s, ensure_ascii=False) + "\n")
    (FIX / "expected_l1_10.json").write_text(json.dumps(expected, indent=1, ensure_ascii=False), encoding="utf-8")
    shutil.copyfile(RAW / "manifest.json", FIX / "manifest_snapshot.json")
    print(f"fixtures: {len(samples)} samples", flush=True)


if __name__ == "__main__":
    main()
