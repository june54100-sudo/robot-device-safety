"""Q1–Q3 기대값(정답)을 원본에서 직접 계산하는 독립 스크립트 (PRD §2, 명세 §5, plan C6).

- `src/`를 import하지 않는다. R1·R2·R4·R5 정의를 여기서 따로 구현한다(순환 검증 방지).
- 입력: data/raw/{event,recall}/NAY/page_*.jsonl.gz, data/raw/manifest.json
- 출력: tests/fixtures/expected_answers.json (기대값 + last_updated + count_check + discrepancies)
- openFDA `count` 쿼리는 교차 확인용이다. 키는 .env 의 OPENFDA_API_KEY (저장 URL에는 남기지 않음).

사용:
  python scripts/expected_answers.py                 # 기대값 계산 + count 교차 확인 + 파일 기록
  python scripts/expected_answers.py --no-network    # count 교차 확인 없이 기대값만 출력(파일 기록 안 함)
  python scripts/expected_answers.py --count-units   # count 단위(R1 미적용 레코드, Q3 제품 레코드)로 계산해 출력만

교차 확인 실패 분기(명세 §5): 기본 답 ≠ count 답이면 count 단위로 다시 계산해
같으면 `unit_difference`, 다르면 `bug`로 적고 종료 코드 1로 끝낸다(C6 중단).
"""
from __future__ import annotations

import argparse
import gzip
import json
import os
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "tests" / "fixtures" / "expected_answers.json"
CODE = "NAY"
BASE = "https://api.fda.gov/device/"
NO_CAUSE = "(원인 없음)"  # 명세 §5 A5


# ---------- 원본 읽기 ----------
def read_raw(endpoint: str, code: str = CODE):
    files = sorted((RAW / endpoint / code).glob("page_*.jsonl.gz"))
    if not files:
        sys.exit(f"원본 없음: data/raw/{endpoint}/{code} (C1 수집 먼저)")
    for p in files:
        with gzip.open(p, "rt", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    yield json.loads(line)


def code_match(v) -> bool:
    """R4 비교: 앞뒤 공백 제거 + 대문자 (D-019)."""
    return isinstance(v, str) and v.strip().upper() == CODE


def norm(s: str) -> str:
    """명세 §6 정규화: casefold → 앞뒤 공백 제거 → 연속 공백 하나로."""
    return " ".join(unicodedata.normalize("NFKC", s).casefold().split())


# ---------- 이벤트 (Q1, Q2) ----------
def load_reports(dedup: bool):
    """R4: device 중 제품코드가 NAY인 것이 있는 보고만. R1(dedup): mdr_report_key 첫 레코드만."""
    seen, out, raw_n, r4_out, dup = set(), [], 0, 0, 0
    for r in read_raw("event"):
        raw_n += 1
        if not any(code_match(d.get("device_report_product_code")) for d in (r.get("device") or [])):
            r4_out += 1
            continue
        key = r.get("mdr_report_key")
        if dedup:
            if key in seen:
                dup += 1
                continue
            seen.add(key)
        out.append(r)
    return out, {"raw_records": raw_n, "r4_excluded": r4_out, "r1_removed": dup, "reports": len(out)}


def year_of(r) -> int | None:
    """R2: 연도 = date_received(YYYYMMDD)의 앞 4자리."""
    d = (r.get("date_received") or "").strip()
    return int(d[:4]) if len(d) >= 4 and d[:4].isdigit() else None


def q1(reports, y_last: int) -> dict:
    n = Counter(y for y in map(year_of, reports) if y is not None)
    y_min = min(n)
    series = {y: n.get(y, 0) for y in range(y_min, y_last + 1)}
    best = None
    for y in range(y_min + 1, y_last):  # 완전한 연도만 (마지막 해 제외)
        delta = series[y] - series[y - 1]
        if best is None or delta > best[1]:  # 동점이면 이른 해 (S4)
            best = (y, delta)
    y, delta = best
    prev = series[y - 1]
    return {
        "year": y,
        "delta": delta,
        "ratio": round(delta / prev, 4) if prev else "정의 불가",
        "n_prev": prev,
        "n_year": series[y],
        "y_last_partial": y_last,
        "missing_year": sum(1 for r in reports if year_of(r) is None),
        "by_year": {str(k): v for k, v in series.items()},
    }


def top3(counts: dict) -> dict:
    """A3-Q2: 경쟁 순위 기준 상위 3과 경계 동점."""
    order = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    c3 = order[2][1]
    confirmed = sorted(p for p, c in order if c > c3)
    boundary = sorted(p for p, c in order if c == c3)
    return {
        "c3": c3,
        "confirmed": confirmed,
        "boundary": boundary,
        "tie_at_boundary": len(confirmed) + len(boundary) > 3,
        "top": [{"problem": p, "reports": c} for p, c in order[:10]],
    }


def q2(reports) -> dict:
    """보고 단위: 한 보고 안의 같은 값은 1번. 빈 문자열은 세지 않는다(명세 §3.3)."""
    c = Counter()
    for r in reports:
        vals = {v.strip() for v in (r.get("product_problems") or []) if isinstance(v, str) and v.strip()}
        c.update(vals)
    return top3(c)


# ---------- 리콜 (Q3) ----------
def q3(product_units: bool) -> dict:
    """R5: root_cause_description별 res_event_number 고유 수(제품 단위 표에서).
    product_units=True 면 count 단위(제품 레코드 수)."""
    ev = defaultdict(set)
    recs = Counter()
    n = 0
    for r in read_raw("recall"):
        if not code_match(r.get("product_code")):
            continue
        n += 1
        cause = (r.get("root_cause_description") or "").strip() or NO_CAUSE
        ev[cause].add(r.get("res_event_number"))
        recs[cause] += 1
    k = recs if product_units else Counter({c: len(s) for c, s in ev.items()})
    m = max(k.values())
    return {
        "causes": sorted(c for c, v in k.items() if v == m),
        "k": m,
        "product_records": n,
        "table": dict(sorted(k.items(), key=lambda kv: (-kv[1], kv[0]))),
    }


def compute(count_units: bool) -> dict:
    manifest = json.loads((RAW / "manifest.json").read_text(encoding="utf-8"))
    lu_event = manifest[f"event/{CODE}"]["last_updated"]
    reports, stats = load_reports(dedup=not count_units)
    return {
        "Q1": q1(reports, int(lu_event[:4])),
        "Q2": q2(reports),
        "Q3": q3(product_units=count_units),
        "event_stats": stats,
        "last_updated": {
            f"event/{CODE}": lu_event,
            f"recall/{CODE}": manifest[f"recall/{CODE}"]["last_updated"],
        },
        "manifest_total": {
            f"event/{CODE}": manifest[f"event/{CODE}"]["total"],
            f"recall/{CODE}": manifest[f"recall/{CODE}"]["total"],
        },
    }


# ---------- openFDA count 교차 확인 ----------
def api_key() -> str | None:
    if os.environ.get("OPENFDA_API_KEY"):
        return os.environ["OPENFDA_API_KEY"]
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            if line.startswith("OPENFDA_API_KEY="):
                return line.split("=", 1)[1].strip() or None
    return None


def count_query(endpoint: str, field: str, count: str, key: str | None):
    q = {"search": f'{field}:"{CODE}"', "count": count, "limit": 1000}
    url = f"{BASE}{endpoint}.json?" + urllib.parse.urlencode(q, safe=':"')
    full = url + (f"&api_key={key}" if key else "")
    for attempt in range(5):
        try:
            with urllib.request.urlopen(full, timeout=120) as r:
                data = json.load(r)
            time.sleep(0.3)
            return url, data["meta"].get("last_updated"), data["results"]
        except (urllib.error.URLError, TimeoutError) as e:
            if attempt == 4:
                raise
            time.sleep(2 ** attempt)


def count_check(exp: dict) -> dict:
    key = api_key()
    lu = exp["last_updated"]
    out = {}

    url, l, rows = count_query("event", "device.device_report_product_code", "date_received", key)
    by_year = Counter()
    for row in rows:
        by_year[int(row["time"][:4])] += row["count"]
    y_last = int(lu[f"event/{CODE}"][:4])
    ys = range(min(by_year), y_last + 1)
    s = {y: by_year.get(y, 0) for y in ys}
    best = max(((y, s[y] - s[y - 1]) for y in range(min(by_year) + 1, y_last)), key=lambda t: (t[1], -t[0]))
    out["Q1"] = {"url": url, "last_updated": l, "year": best[0], "delta": best[1],
                 "by_year": {str(k): v for k, v in s.items()}}

    url, l, rows = count_query("event", "device.device_report_product_code", "product_problems.exact", key)
    t = top3({row["term"]: row["count"] for row in rows if row["term"].strip()})
    out["Q2"] = {"url": url, "last_updated": l, "confirmed": t["confirmed"], "boundary": t["boundary"],
                 "top": t["top"][:5]}

    url, l, rows = count_query("recall", "product_code", "root_cause_description.exact", key)
    m = max(row["count"] for row in rows)
    out["Q3"] = {"url": url, "last_updated": l, "causes": sorted(r["term"] for r in rows if r["count"] == m),
                 "k": m, "unit": "제품 레코드 수"}

    for q, ep in (("Q1", "event"), ("Q2", "event"), ("Q3", "recall")):
        out[q]["last_updated_matches_manifest"] = out[q]["last_updated"] == lu[f"{ep}/{CODE}"]
    return out


def same_answer(q: str, a: dict, c: dict) -> bool:
    """PRD §2 일치 기준: Q1 같은 해, Q2 같은 3개 집합(경계 동점 허용), Q3 같은 원인(동점이면 하나)."""
    if q == "Q1":
        return a["year"] == c["year"]
    if q == "Q2":
        conf = {norm(x) for x in a["confirmed"]}
        bnd = {norm(x) for x in a["boundary"]}
        other = {norm(x) for x in c["confirmed"]} | {norm(x) for x in c["boundary"]}
        top_c = {norm(x) for x in c["confirmed"]}
        # count 쪽 상위 집합(확정 ∪ 경계)과 독립 스크립트 집합이 서로 경계 동점 범위 안에서 겹치는지
        return conf <= other and top_c <= conf | bnd
    return bool({norm(x) for x in a["causes"]} & {norm(x) for x in c["causes"]})


def answers(exp: dict) -> dict:
    return {"Q1": exp["Q1"], "Q2": exp["Q2"], "Q3": exp["Q3"]}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--count-units", action="store_true", help="R1 미적용 레코드, Q3 제품 레코드 단위로 계산(출력만)")
    ap.add_argument("--no-network", action="store_true", help="count 교차 확인 없이 계산만(출력만)")
    a = ap.parse_args()

    exp = compute(count_units=a.count_units)
    if a.count_units or a.no_network:
        print(json.dumps({k: exp[k] for k in ("Q1", "Q2", "Q3", "event_stats")}, ensure_ascii=False, indent=1))
        return 0

    cc = count_check(exp)
    alt = None
    discrepancies = []
    status = 0
    for q in ("Q1", "Q2", "Q3"):
        if same_answer(q, exp[q], cc[q]):
            continue
        alt = alt or compute(count_units=True)
        kind = "unit_difference" if same_answer(q, alt[q], cc[q]) else "bug"
        discrepancies.append({"question": q, "kind": kind})
        if kind == "bug":
            status = 1
    if not all(cc[q]["last_updated_matches_manifest"] for q in cc):
        discrepancies.append({"question": "*", "kind": "last_updated_mismatch"})
        status = 1

    doc = {
        "generated_by": "scripts/expected_answers.py (src/ 미사용)",
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "code": CODE,
        "definitions": "PRD §2, 명세 §5 A1-Q1·A3-Q2·A5",
        "last_updated": exp["last_updated"],
        "manifest_total": exp["manifest_total"],
        "event_stats": exp["event_stats"],
        **answers(exp),
        "count_check": cc,
        "discrepancies": discrepancies,
    }
    if status:
        print(json.dumps(doc, ensure_ascii=False, indent=1))
        print("교차 확인 실패(bug 또는 last_updated 불일치): 파일을 기록하지 않고 C6을 멈춥니다.", file=sys.stderr)
        return status
    OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"기록: {OUT.relative_to(ROOT)}  discrepancies={discrepancies}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
