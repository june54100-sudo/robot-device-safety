"""집계 L1 → L2 (명세 §4 파일, §5 A1–A7).

사용: python -m src.aggregate → data/app/*.csv, meta.json (커밋 대상)
비율은 만들지 않는다(§4). Q1–Q3 답 함수(q1_answer, q2_answer, q3_answer)는 테스트·C6 비교용이며 파일로 쓰지 않는다.
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
APP = ROOT / "data" / "app"

CATEGORIES = ["Malfunction", "Injury", "Death", "Other/Unknown"]  # A2, S3 (D-017)
NO_CAUSE = "(원인 없음)"  # A5
ATTRIBUTION = "Data provided by the U.S. Food and Drug Administration (https://open.fda.gov)"  # PRD §9
TOP_N = 10


# ---------- A1·A2 ----------
def event_category(value) -> str:
    return value if value in ("Malfunction", "Injury", "Death") else "Other/Unknown"


def yearly(events_nay: pd.DataFrame, y_last: int) -> pd.DataFrame:
    """(연도, 범주)별 보고 수. y_min..Y_last 전체 연도 × 4범주, 없는 칸은 0. 요약 보고도 1건(R7)."""
    y_min = int(events_nay["year_received"].min())
    cat = events_nay["event_type"].map(event_category)
    counts = events_nay.groupby([events_nay["year_received"], cat]).size()
    grid = pd.MultiIndex.from_product([range(y_min, y_last + 1), CATEGORIES], names=["year", "event_category"])
    out = counts.reindex(grid, fill_value=0).rename("n_reports").reset_index()
    out["n_reports"] = out["n_reports"].astype(int)
    out["is_partial_year"] = out["year"] == y_last
    return out


def yearly_totals(yearly_df: pd.DataFrame) -> pd.Series:
    return yearly_df.groupby("year")["n_reports"].sum()


def q1_answer(totals: pd.Series, y_last: int) -> dict:
    """A1-Q1: 완전한 연도 [y_min+1, Y_last-1]에서 Δ 최대 해, 동점이면 이른 해 (S4)."""
    y_min = int(totals.index.min())
    best = None
    for y in range(y_min + 1, y_last):
        delta = int(totals.get(y, 0) - totals.get(y - 1, 0))
        if best is None or delta > best[1]:
            best = (y, delta)
    if best is None:
        raise ValueError("완전한 연도 쌍이 없음")
    y, delta = best
    prev = int(totals.get(y - 1, 0))
    return {"year": y, "delta": delta, "ratio": (delta / prev) if prev else "정의 불가"}


# ---------- A3 ----------
def top_problems(problems_nay: pd.DataFrame, top_n: int = TOP_N) -> pd.DataFrame:
    """문제 유형별 보고 수, 경쟁 순위(1,2,3,3,5), rank ≤ top_n 전부(동점 포함)."""
    c = problems_nay.groupby("problem")["mdr_report_key"].nunique().rename("n_reports").reset_index()
    c = c.sort_values(["n_reports", "problem"], ascending=[False, True], kind="mergesort").reset_index(drop=True)
    c["rank"] = c["n_reports"].rank(method="min", ascending=False).astype(int)
    return c.loc[c["rank"] <= top_n, ["rank", "problem", "n_reports"]].reset_index(drop=True)


def q2_answer(top: pd.DataFrame) -> dict:
    """A3-Q2: c₃ = 3번째 값의 c. 확정 = c > c₃, 경계 = c = c₃."""
    c3 = int(top["n_reports"].iloc[2])
    return {"confirmed": sorted(top.loc[top["n_reports"] > c3, "problem"]),
            "boundary": sorted(top.loc[top["n_reports"] == c3, "problem"]), "c3": c3}


# ---------- C11 (D-027): 문제 유형 Top 10 × 접수 연도 ----------
def problem_year(problems_nay: pd.DataFrame, events_nay: pd.DataFrame, top: pd.DataFrame,
                 y_last: int) -> pd.DataFrame:
    """top(rank ≤ 10, 동점 포함) 문제별 접수 연도 보고 수. 연도 y_min..y_last 전체, 빈 칸 0.

    문제 행의 mdr_report_key가 events에 없으면 예외(결합 완전성).
    """
    years = events_nay.set_index("mdr_report_key")["year_received"]
    p = problems_nay[problems_nay["problem"].isin(top["problem"])]
    missing = ~p["mdr_report_key"].isin(years.index)
    if missing.any():
        raise ValueError(f"events에 없는 mdr_report_key {int(missing.sum())}건")
    p = p.assign(year=p["mdr_report_key"].map(years).astype(int))
    counts = p.groupby(["problem", "year"])["mdr_report_key"].nunique()
    y_min = int(events_nay["year_received"].min())
    grid = pd.MultiIndex.from_product([list(top["problem"]), range(y_min, y_last + 1)], names=["problem", "year"])
    out = counts.reindex(grid, fill_value=0).rename("n_reports").reset_index()
    out = out.merge(top[["rank", "problem"]], on="problem", how="left")
    out["n_reports"] = out["n_reports"].astype(int)
    out["is_partial_year"] = out["year"] == y_last
    return out[["rank", "problem", "year", "n_reports", "is_partial_year"]]


# ---------- C12 (D-029): 사건 발생일 → FDA 접수일 기간 ----------
LAG_BUCKETS = ["음수(발생일이 접수일보다 뒤)", "0–30일", "31–90일", "91–180일", "181–365일", "366–730일",
               "731일 이상", "발생일 없음"]
LAG_MISSING = LAG_BUCKETS[-1]


def lag_bucket(days) -> str:
    """D-029 구간. days가 None/NaN이면 발생일 없음."""
    if days is None or pd.isna(days):
        return LAG_MISSING
    d = int(days)
    if d < 0:
        return LAG_BUCKETS[0]
    for upper, name in [(30, 1), (90, 2), (180, 3), (365, 4), (730, 5)]:
        if d <= upper:
            return LAG_BUCKETS[name]
    return LAG_BUCKETS[6]


def event_lag(events_nay: pd.DataFrame) -> pd.DataFrame:
    """구간별 보고 수. 8행 고정 순서, 0건 포함. 보고 1건 = 1."""
    received = pd.to_datetime(events_nay["date_received"], errors="coerce")
    occurred = pd.to_datetime(events_nay["date_of_event"], errors="coerce")
    if received.isna().any():
        raise ValueError("date_received 결측")
    days = (received - occurred).dt.days
    counts = days.map(lag_bucket).value_counts().reindex(LAG_BUCKETS, fill_value=0)
    return pd.DataFrame({"bucket_order": range(1, len(LAG_BUCKETS) + 1), "bucket": LAG_BUCKETS,
                         "n_reports": counts.astype(int).to_numpy()})


# ---------- C13 (D-030): 기기 종류 ----------
NO_BRAND, MULTI, INSTRUMENT, UNKNOWN_MODEL, UNCLASSIFIED = (
    "브랜드명 없음", "복수 표기", "EndoWrist·기구·부속", "da Vinci(모델 미표기)", "미분류")
_MODELS = [("XI", "da Vinci Xi"), ("SP", "da Vinci SP"), ("SI", "da Vinci Si"), ("X", "da Vinci X"),
           ("S", "da Vinci S"), ("5", "da Vinci 5")]
# 표시 순서(D-030, 규칙 적용 순서와 별개)
DEVICE_ORDER = ["da Vinci Xi", "da Vinci Si", "da Vinci SP", "da Vinci X", "da Vinci S", "da Vinci 5",
                UNKNOWN_MODEL, INSTRUMENT, MULTI, NO_BRAND, UNCLASSIFIED]
_INSTRUMENT_WORDS = ["ENDOWRIST", "INSTRUMENT", "FORCEPS", "SCISSORS", "GRASPER", "CLIP APPLIER", "STAPLER",
                     "SEALER", "RETRACTOR", "CANNULA", "TROCAR"]


def device_group(brand) -> str:
    """D-030 규칙: 정규화 후 위에서부터 처음 맞는 규칙 1개."""
    import re
    if brand is None or (not isinstance(brand, str) and pd.isna(brand)):
        return NO_BRAND
    b = re.sub(r"\s+", " ", str(brand).upper().strip()).replace("DA VINCI", "DAVINCI")
    if b in ("", "NONE", "N/A", "UNKNOWN"):
        return NO_BRAND
    if ";" in b:
        return MULTI
    if any(w in b for w in _INSTRUMENT_WORDS) or re.search(r"NEEDLE ?DRIVER", b):
        return INSTRUMENT
    if "DAVINCI" in b:
        for token, name in _MODELS:
            if re.search(rf"\b{token}\b", b):
                return name
        return UNKNOWN_MODEL
    return UNCLASSIFIED


def device_groups(events_nay: pd.DataFrame) -> pd.DataFrame:
    """기기 종류별 보고 수와 원 브랜드명 종류 수. 11행 표시 순서 고정, 0건 포함."""
    g = events_nay.assign(device_group=events_nay["brand_name"].map(device_group))
    agg = g.groupby("device_group").agg(n_reports=("mdr_report_key", "size"),
                                        n_raw_brands=("brand_name", "nunique"))
    agg = agg.reindex(DEVICE_ORDER, fill_value=0)
    return pd.DataFrame({"display_order": range(1, len(DEVICE_ORDER) + 1), "device_group": DEVICE_ORDER,
                         "n_reports": agg["n_reports"].astype(int).to_numpy(),
                         "n_raw_brands": agg["n_raw_brands"].astype(int).to_numpy()})


# ---------- C14 (D-027): 리콜 개시 연도 × 상태 ----------
RECALL_STATUSES = ["Open, Classified", "Terminated", "Completed"]


def recall_timeline(recalls_nay: pd.DataFrame, y_last_recall: int) -> pd.DataFrame:
    """개시 연도 × 상태별 고유 res_event_number 수(R5). 연도 min..y_last_recall 0 채움, 상태 3값 고정.

    개시일 결측은 행에 넣지 않는다(화면 캡션에서 리콜 표로 센다). 모르는 상태 값이면 예외.
    """
    unknown = set(recalls_nay["recall_status"].dropna()) - set(RECALL_STATUSES)
    if unknown or recalls_nay["recall_status"].isna().any():
        raise ValueError(f"정의되지 않은 리콜 상태: {sorted(map(str, unknown)) or ['(결측)']}")
    year = pd.to_datetime(recalls_nay["event_date_initiated"], errors="coerce").dt.year
    df = recalls_nay.assign(year=year)[year.notna()]
    counts = df.groupby([df["year"].astype(int), "recall_status"])["res_event_number"].nunique()
    y_min = int(df["year"].min()) if len(df) else y_last_recall
    grid = pd.MultiIndex.from_product([range(y_min, y_last_recall + 1), RECALL_STATUSES],
                                      names=["year", "recall_status"])
    out = counts.reindex(grid, fill_value=0).rename("n_recall_events").reset_index()
    out["n_recall_events"] = out["n_recall_events"].astype(int)
    out["is_partial_year"] = out["year"] == y_last_recall
    return out


# ---------- A5 ----------
def recall_causes(recall_products_nay: pd.DataFrame) -> pd.DataFrame:
    """원인별 고유 res_event_number 수 (묶기 전 제품 단위 표). null·빈 값 → "(원인 없음)"."""
    cause = recall_products_nay["root_cause_description"].map(
        lambda v: v.strip() if isinstance(v, str) and v.strip() else NO_CAUSE)
    k = recall_products_nay.assign(cause=cause).groupby("cause")["res_event_number"].nunique()
    out = k.rename("n_recall_events").rename_axis("root_cause_description").reset_index()
    return out.sort_values(["n_recall_events", "root_cause_description"], ascending=[False, True],
                           kind="mergesort").reset_index(drop=True)


def q3_answer(causes: pd.DataFrame) -> dict:
    k = int(causes["n_recall_events"].max())
    return {"causes": sorted(causes.loc[causes["n_recall_events"] == k, "root_cause_description"]), "k": k}


# ---------- A4·A6 ----------
def recalls_table(recalls: pd.DataFrame) -> pd.DataFrame:
    """event_date_initiated 내림차순(결측은 맨 뒤) → res_event_number 오름차순."""
    cols = ["product_code", "res_event_number", "event_date_initiated", "root_cause_display", "reason_summary",
            "recall_status"]
    df = recalls[cols].sort_values("res_event_number", kind="mergesort")
    return df.sort_values("event_date_initiated", ascending=False, na_position="last",
                          kind="mergesort").reset_index(drop=True)


def phl_cases(events_phl: pd.DataFrame, problems_phl: pd.DataFrame) -> pd.DataFrame:
    """PHL 전체, date_received 내림차순 → mdr_report_key 오름차순. problems = 사전순 '; ' 연결."""
    probs = problems_phl.groupby("mdr_report_key")["problem"].apply(lambda s: "; ".join(sorted(s)))
    df = events_phl.assign(problems=events_phl["mdr_report_key"].map(probs).fillna(""))
    df = df.sort_values("mdr_report_key", kind="mergesort")
    df = df.sort_values("date_received", ascending=False, kind="mergesort").reset_index(drop=True)
    return df[["date_received", "brand_name", "manufacturer_norm", "event_type", "problems", "summary_report_flag"]]


# ---------- A7 ----------
def build_meta(manifest: dict, events: pd.DataFrame, clean_meta: dict, recall_meta: dict,
               devices: pd.DataFrame, y_last: int, codes=("NAY", "PHL")) -> dict:
    snapshot = {k: {"last_updated": v.get("last_updated"), "fetched_at": v.get("fetched_at")}
                for k, v in manifest.items() if k.split("/")[1] in codes}
    failures: dict[str, int] = {}
    for m in [clean_meta[c] for c in codes] + [recall_meta]:
        for f, n in m.get("date_parse_failures", {}).items():
            failures[f] = failures.get(f, 0) + n
    return {
        "snapshot": snapshot,
        "y_last": y_last,
        "totals": {c: {"raw": clean_meta[c]["raw_rows"], "after_r1": clean_meta[c]["raw_rows"]
                       - clean_meta[c]["r1_dropped"]} for c in codes},
        "summary_reports": {c: int(events.loc[events["product_code"] == c, "summary_report_flag"]
                                   .fillna(False).astype(bool).sum()) for c in codes},
        "r1_dropped": {c: clean_meta[c]["r1_dropped"] for c in codes},
        "problems_missing": {c: clean_meta[c]["problems_missing"] for c in codes},
        "date_parse_failures": failures,
        "recall_cause_conflicts": {c: recall_meta["recall_cause_conflicts"].get(c, 0) for c in codes},
        "recall_status_conflicts": {c: recall_meta["recall_status_conflicts"].get(c, 0) for c in codes},
        "attribution": ATTRIBUTION,
        "devices": {r["product_code"]: {"device_name": r["device_name"], "device_class": r["device_class"]}
                    for _, r in devices.iterrows()},
    }


def main() -> None:
    manifest = json.loads((RAW / "manifest.json").read_text())
    events = pd.read_parquet(PROCESSED / "events.parquet")
    problems = pd.read_parquet(PROCESSED / "event_problems.parquet")
    rp = pd.read_parquet(PROCESSED / "recall_products.parquet")
    recalls = pd.read_parquet(PROCESSED / "recalls.parquet")
    devices = pd.read_parquet(PROCESSED / "devices.parquet")
    clean_meta = json.loads((PROCESSED / "clean_meta.json").read_text(encoding="utf-8"))
    recall_meta = json.loads((PROCESSED / "recall_meta.json").read_text(encoding="utf-8"))
    y_last = int(manifest["event/NAY"]["last_updated"][:4])  # S12

    APP.mkdir(parents=True, exist_ok=True)
    ev_nay = events[events["product_code"] == "NAY"]
    yearly(ev_nay, y_last).to_csv(APP / "nay_yearly.csv", index=False)
    pr_nay = problems[problems["product_code"] == "NAY"]
    top = top_problems(pr_nay)
    top.to_csv(APP / "nay_top_problems.csv", index=False)
    problem_year(pr_nay, ev_nay, top, y_last).to_csv(APP / "nay_problem_year.csv", index=False)
    event_lag(ev_nay).to_csv(APP / "nay_event_lag.csv", index=False)
    device_groups(ev_nay).to_csv(APP / "nay_device_groups.csv", index=False)
    y_last_recall = int(manifest["recall/NAY"]["last_updated"][:4])
    recall_timeline(recalls[recalls["product_code"] == "NAY"], y_last_recall).to_csv(
        APP / "nay_recall_timeline.csv", index=False)
    recall_causes(rp[rp["product_code"] == "NAY"]).to_csv(APP / "nay_recall_causes.csv", index=False)
    recalls_table(recalls).to_csv(APP / "recalls_table.csv", index=False)
    phl_cases(events[events["product_code"] == "PHL"], problems[problems["product_code"] == "PHL"]).to_csv(
        APP / "phl_cases.csv", index=False)
    meta = build_meta(manifest, events, clean_meta, recall_meta, devices, y_last)
    (APP / "meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
    print("written:", sorted(p.name for p in APP.iterdir()), flush=True)


if __name__ == "__main__":
    main()
