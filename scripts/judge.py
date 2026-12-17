"""C31 (D-055): 가설 판정 계산. 사용: python scripts/judge.py

results/judgment.csv에서 사람이 적은 열(seconds·answer·no_answer·timed_out·run_at·count_note)을 읽고,
명세 §6 일치 규칙과 판정식으로 match·answer_key·outcome·reason을 계산해 같은 파일에 다시 쓴다.
기대값은 tests/fixtures/expected_answers.json(C6에서 고정). 정의는 PRD §2에만 있고 여기서 바꾸지 않는다.
"""
import csv
import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSV_PATH = ROOT / "results" / "judgment.csv"
EXPECTED_PATH = ROOT / "tests" / "fixtures" / "expected_answers.json"
COLUMNS = ["question", "path", "match", "no_answer", "path_ref", "order", "seconds", "timed_out", "answer",
           "answer_key", "count_note", "run_at", "outcome", "reason"]
QUESTIONS = ("Q1", "Q2", "Q3")
LIMIT = 600
Q2_SEP = ";"  # 문제 유형 이름에 쉼표가 있어(예: Material Split, Cut or Torn) 세미콜론으로 나눈다


def norm(s: str) -> str:
    """명세 §6: casefold → 앞뒤 공백 제거 → 연속 공백 하나로. 동의어·번역 대응 없음."""
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", s).casefold().strip())


def truthy(v) -> bool:
    return str(v).strip().lower() in ("true", "1", "y", "yes", "예")


def key_of(q: str, answer: str):
    if q == "Q1":
        years = re.findall(r"(?<!\d)(\d{4})(?!\d)", answer or "")
        return int(years[0]) if len(years) == 1 else None
    if q == "Q2":
        items = [norm(x) for x in (answer or "").split(Q2_SEP) if norm(x)]
        return frozenset(items) if len(items) == 3 and len(set(items)) == 3 else None
    return norm(answer or "") or None


def match(q: str, answer: str, expected: dict) -> bool:
    k = key_of(q, answer)
    if k is None:
        return False
    e = expected[q]
    if q == "Q1":
        return k == int(e["year"])
    if q == "Q2":
        confirmed = {norm(x) for x in e["confirmed"]}
        boundary = {norm(x) for x in e["boundary"]}
        if e.get("tie_at_boundary"):
            return confirmed <= k <= confirmed | boundary
        return k == confirmed | boundary
    return k in {norm(c) for c in e["causes"]}


def score(r: dict, expected: dict) -> dict:
    """한 행: 상한 처리, answer_key, match. 측정 전 행(seconds 빈 값)은 그대로."""
    out = dict(r)
    if not str(r.get("seconds", "")).strip():
        return out
    seconds = float(r["seconds"])
    timed_out = truthy(r.get("timed_out")) or seconds > LIMIT
    no_answer = truthy(r.get("no_answer"))
    out["seconds"] = str(LIMIT) if timed_out else r["seconds"].strip()
    out["timed_out"] = str(timed_out).lower()
    out["no_answer"] = str(no_answer).lower()
    k = None if (timed_out or no_answer) else key_of(r["question"], r.get("answer", ""))
    out["answer_key"] = "" if k is None else ("|".join(sorted(k)) if isinstance(k, frozenset) else str(k))
    out["match"] = str(k is not None and match(r["question"], r.get("answer", ""), expected)).lower()
    return out


def verdict(rows: list[dict], expected: dict) -> dict:
    scored = {(r["question"], r["path"]): score(r, expected) for r in rows}
    missing = [f"{q}/{p}" for q in QUESTIONS for p in ("baseline", "dashboard")
               if not str(scored.get((q, p), {}).get("seconds", "")).strip()]
    if missing:
        return {"verdict": None, "missing": missing, "outcomes": {}, "rows": scored}
    outcomes = {}
    for q in QUESTIONS:
        d, b = scored[(q, "dashboard")], scored[(q, "baseline")]
        if d["match"] != "true":
            outcomes[q] = ("fail", "dashboard_mismatch")
        elif float(d["seconds"]) >= float(b["seconds"]):
            outcomes[q] = ("fail", "not_faster")
        elif b["match"] == "true":
            outcomes[q] = ("pass", "")
        elif b["no_answer"] == "true" or b["timed_out"] == "true":
            outcomes[q] = ("baseline_no_answer", "")
        else:
            outcomes[q] = ("fail", "baseline_different_answer")
    kinds = [o for o, _ in outcomes.values()]
    if all(o == "pass" for o in kinds):
        v = "지지"
    elif "fail" not in kinds and "baseline_no_answer" in kinds:
        v = "기존 경로 미응답"
    else:
        v = "기각"
    return {"verdict": v, "missing": [], "outcomes": outcomes, "rows": scored}


def main() -> int:
    expected = json.loads(EXPECTED_PATH.read_text(encoding="utf-8"))
    with open(CSV_PATH, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    res = verdict(rows, expected)
    out = []
    for r in rows:
        s = res["rows"][(r["question"], r["path"])]
        if r["path"] == "dashboard" and r["question"] in res["outcomes"]:
            s["outcome"], s["reason"] = res["outcomes"][r["question"]]
        out.append({c: s.get(c, "") for c in COLUMNS})
    with open(CSV_PATH, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(out)
    for r in out:
        if r["seconds"]:
            print(f"{r['question']} {r['path']:9} {r['seconds']:>6}s match={r['match']:5} key={r['answer_key']}")
    if res["verdict"] is None:
        print("측정이 끝나지 않은 행:", ", ".join(res["missing"]))
        return 1
    for q, (o, why) in res["outcomes"].items():
        print(f"{q}: {o}{' (' + why + ')' if why else ''}")
    print("판정:", res["verdict"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
