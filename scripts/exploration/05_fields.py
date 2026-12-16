"""data/raw 원본의 필드 구조 확인 (값·분포는 출력하지 않는다).

출력: 엔드포인트·코드별 레코드 수, dev-spec §3에서 쓰는 필드의 존재 수·자료형,
날짜 필드의 형식 패턴(숫자→9, 문자→a), 키 고유 여부.
사용: python -I scripts/exploration/05_fields.py [CODE ...]   (기본 PHL)
"""
import collections
import glob
import gzip
import json
import re
import sys
from pathlib import Path

RAW = Path(__file__).resolve().parents[2] / "data" / "raw"
FIELDS = {
    "event": ["mdr_report_key", "date_received", "date_of_event", "date_changed", "event_type",
              "summary_report_flag", "noe_summarized", "product_problems", "device"],
    "recall": ["res_event_number", "product_res_number", "product_code", "event_date_initiated",
               "root_cause_description", "reason_for_recall", "recall_status"],
    "classification": ["product_code", "device_name", "device_class", "regulation_number",
                       "summary_malfunction_reporting"],
}
DEVICE_FIELDS = ["device_report_product_code", "device_sequence_number", "brand_name", "manufacturer_d_name"]
DATES = {"date_received", "date_of_event", "date_changed", "event_date_initiated"}
KEYS = {"event": "mdr_report_key", "recall": "res_event_number", "classification": "product_code"}


def pattern(s: str) -> str:
    return re.sub(r"[A-Za-z]", "a", re.sub(r"\d", "9", s))


def records(ep, code):
    for f in sorted(glob.glob(str(RAW / ep / code / "page_*.jsonl.gz"))):
        with gzip.open(f, "rt", encoding="utf-8") as fh:
            for line in fh:
                yield json.loads(line)


for code in sys.argv[1:] or ["PHL"]:
    for ep, fields in FIELDS.items():
        recs = list(records(ep, code))
        print(f"== {ep}/{code} n={len(recs)}")
        if not recs:
            continue
        for k in fields:
            present = [r[k] for r in recs if k in r]
            types = sorted({type(v).__name__ for v in present})
            line = f"  {k}: present {len(present)}/{len(recs)} types {types}"
            if k in DATES:
                line += f" patterns {sorted({pattern(v) for v in present if isinstance(v, str)})}"
            print(line)
        if ep == "event":
            devs = [d for r in recs for d in r.get("device", [])]
            for k in DEVICE_FIELDS:
                print(f"  device.{k}: present {sum(k in d for d in devs)}/{len(devs)} "
                      f"types {sorted({type(d[k]).__name__ for d in devs if k in d})}")
            multi = sum(len({d.get('device_report_product_code') for d in r.get('device', [])}) > 1 for r in recs)
            print(f"  reports with >1 distinct device product code: {multi}")
        key = KEYS[ep]
        c = collections.Counter(r.get(key) for r in recs)
        print(f"  {key}: unique {len(c)} / records {len(recs)}")
