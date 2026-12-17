"""F2: 2025 NAY 보고 급증 분해 (D-032 사전 등록 그대로).

- 모집단: events.parquet NAY(R1 후), year_received 2024·2025. 보고 1건 = 1(R7).
- report_source_code는 원본(data/raw/event/NAY)에서 R1(dedupe_r1) 적용 후 mdr_report_key로 조인.
  조인 누락·중복이 1건이라도 있으면 중단한다.
- 출력: results/surge_2025.csv (axis, category, n_2024, n_2025, delta, share_of_delta)
  ⑥ 문제 유형은 다중 값이라 합 ≠ 총계이며, Δ 상위 10개·하위 3개만 쓴다.
- 판정 규칙(D-032) 적용 결과를 표준 출력으로 찍는다. 원인·안전성 변화는 주장하지 않는다.

사용: python scripts/surge_decomposition.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.aggregate import (CATEGORIES, DEVICE_ORDER, INSTRUMENT, LAG_BUCKETS, device_group,  # noqa: E402
                           event_category, lag_bucket)
from src.clean_events import dedupe_r1, read_raw  # noqa: E402

PROCESSED = ROOT / "data" / "processed"
OUT = ROOT / "results" / "surge_2025.csv"
Y0, Y1 = 2024, 2025
NO_SOURCE = "(없음)"
NO_EVENT_DATE = "발생일 없음"
EVENT_YEAR_CATS = ["2022 이전", "2023", "2024", "2025", NO_EVENT_DATE]
AXES = ["① event_type", "② 사건 발생 연도", "③ 발생→접수 기간", "④ 기기 종류", "⑤ report_source_code"]
PROBLEM_AXIS = "⑥ 문제 유형"
COLUMNS = ["axis", "category", "n_2024", "n_2025", "delta", "share_of_delta"]


def event_year_cat(d) -> str:
    if d is None or pd.isna(d):
        return NO_EVENT_DATE
    y = pd.Timestamp(d).year
    return "2022 이전" if y <= 2022 else str(y)  # 2025 이후 발생(입력 오류)은 없을 것으로 보나, 있으면 아래 검사에서 중단


def join_source(ev: pd.DataFrame, sources: pd.DataFrame) -> pd.DataFrame:
    """mdr_report_key 1:1 조인. 누락·중복이 있으면 예외."""
    if sources["mdr_report_key"].duplicated().any():
        raise AssertionError("report_source_code 원본 쪽 mdr_report_key 중복")
    out = ev.merge(sources, on="mdr_report_key", how="left", validate="one_to_one", indicator=True)
    if (out["_merge"] != "both").any():
        raise AssertionError(f"조인 누락 {int((out['_merge'] != 'both').sum())}건")
    return out.drop(columns="_merge")


def label_axes(ev: pd.DataFrame) -> pd.DataFrame:
    days = (pd.to_datetime(ev["date_received"]) - pd.to_datetime(ev["date_of_event"], errors="coerce")).dt.days
    src = ev["report_source_code"].map(lambda v: NO_SOURCE if v is None or pd.isna(v) or str(v).strip() == ""
                                       else str(v))
    return pd.DataFrame({
        "mdr_report_key": ev["mdr_report_key"].to_numpy(),
        "year": ev["year_received"].astype(int).to_numpy(),
        AXES[0]: ev["event_type"].map(event_category).to_numpy(),
        AXES[1]: ev["date_of_event"].map(event_year_cat).to_numpy(),
        AXES[2]: days.map(lag_bucket).to_numpy(),
        AXES[3]: ev["brand_name"].map(device_group).to_numpy(),
        AXES[4]: src.to_numpy(),
    })


def axis_table(lab: pd.DataFrame, axis: str, order: list[str] | None, total_delta: int) -> pd.DataFrame:
    ct = pd.crosstab(lab[axis], lab["year"]).reindex(columns=[Y0, Y1], fill_value=0)
    if order is not None:
        extra = set(ct.index) - set(order)
        if extra:
            raise AssertionError(f"{axis}: 고정 범주 밖 값 {sorted(extra)}")
        ct = ct.reindex(order, fill_value=0)
    else:
        ct = ct.sort_index()
    t = pd.DataFrame({"axis": axis, "category": ct.index, "n_2024": ct[Y0].astype(int).to_numpy(),
                      "n_2025": ct[Y1].astype(int).to_numpy()})
    t["delta"] = t["n_2025"] - t["n_2024"]
    t["share_of_delta"] = t["delta"] / total_delta
    return t


def problem_table(problems: pd.DataFrame, lab: pd.DataFrame, total_delta: int) -> tuple[pd.DataFrame, int]:
    p = problems.merge(lab[["mdr_report_key", "year"]], on="mdr_report_key", how="inner")
    if p.duplicated(["mdr_report_key", "problem"]).any():
        raise AssertionError("문제 유형: 한 보고 안 중복")
    ct = pd.crosstab(p["problem"], p["year"]).reindex(columns=[Y0, Y1], fill_value=0)
    t = pd.DataFrame({"axis": PROBLEM_AXIS, "category": ct.index, "n_2024": ct[Y0].astype(int).to_numpy(),
                      "n_2025": ct[Y1].astype(int).to_numpy()})
    t["delta"] = t["n_2025"] - t["n_2024"]
    t["share_of_delta"] = t["delta"] / total_delta
    t = t.sort_values(["delta", "category"], ascending=[False, True]).reset_index(drop=True)
    top = t.head(10)
    bottom = t.sort_values(["delta", "category"], ascending=[True, True]).head(3)
    return pd.concat([top, bottom], ignore_index=True), len(t)


def decompose(ev_nay: pd.DataFrame, sources: pd.DataFrame, problems_nay: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    ev = ev_nay[ev_nay["year_received"].isin([Y0, Y1])]
    ev = join_source(ev, sources)
    lab = label_axes(ev)
    n = lab["year"].value_counts()
    total_delta = int(n.get(Y1, 0) - n.get(Y0, 0))
    orders = [CATEGORIES, EVENT_YEAR_CATS, LAG_BUCKETS, DEVICE_ORDER, None]
    tables = [axis_table(lab, a, o, total_delta) for a, o in zip(AXES, orders)]
    pt, n_problem_values = problem_table(problems_nay, lab, total_delta)
    out = pd.concat(tables + [pt], ignore_index=True)[COLUMNS]
    info = {"n_2024": int(n.get(Y0, 0)), "n_2025": int(n.get(Y1, 0)), "total_delta": total_delta,
            "n_problem_values": n_problem_values}
    return out, info


def judge(df: pd.DataFrame) -> dict:
    """D-032 판정 규칙. 관점별, 서로 배타적이지 않음."""
    res = {}
    for axis in AXES:
        a = df[df["axis"] == axis]
        major = a[a["share_of_delta"] >= 0.5]["category"].tolist()
        res[axis] = (f"{major[0]}이(가) 증가의 과반" if major else "한 범주로 설명되지 않음")
    ey = df[df["axis"] == AXES[1]].set_index("category")["share_of_delta"]
    lag = df[df["axis"] == AXES[2]].set_index("category")["share_of_delta"]
    h1_old_incl = ey["2022 이전"] + ey["2023"] + ey[NO_EVENT_DATE]   # "2023 이전" = 2023 포함
    h1_old_excl = ey["2022 이전"] + ey[NO_EVENT_DATE]                # "2023 이전" = 2023 미포함
    h1_lag = lag["366–730일"] + lag["731일 이상"]
    dev = df[df["axis"] == AXES[3]].set_index("category")["share_of_delta"]
    src = df[df["axis"] == AXES[4]].set_index("category")
    h3 = []
    for cat, r in src[src["share_of_delta"] >= 0.5].iterrows():
        s0 = r["n_2024"] / src["n_2024"].sum()
        s1 = r["n_2025"] / src["n_2025"].sum()
        h3.append({"category": cat, "weight_2024": s0, "weight_2025": s1, "changed": s0 != s1})
    res["H1"] = {"event_year_old_incl_2023": h1_old_incl, "event_year_old_excl_2023": h1_old_excl,
                 "lag_366_plus": h1_lag,
                 "supported_incl": bool(h1_old_incl >= 0.5 or h1_lag >= 0.5),
                 "supported_excl": bool(h1_old_excl >= 0.5 or h1_lag >= 0.5)}
    res["H2"] = {"share": dev[INSTRUMENT], "supported": bool(dev[INSTRUMENT] >= 0.5)}
    res["H3"] = {"candidates": h3, "supported": any(c["changed"] for c in h3)}
    return res


def load_sources() -> pd.DataFrame:
    kept, _ = dedupe_r1(read_raw("NAY"))
    return pd.DataFrame({"mdr_report_key": [r["mdr_report_key"] for r in kept],
                         "report_source_code": [r.get("report_source_code") for r in kept]})


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")  # Windows cp949 콘솔에서 '–'·'①' 출력 오류 방지
    events = pd.read_parquet(PROCESSED / "events.parquet")
    problems = pd.read_parquet(PROCESSED / "event_problems.parquet")
    ev_nay = events[events["product_code"] == "NAY"]
    pr_nay = problems[problems["product_code"] == "NAY"]
    df, info = decompose(ev_nay, load_sources(), pr_nay)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False, encoding="utf-8")
    print(info)
    pd.set_option("display.width", 200, "display.max_rows", 200)
    print(df.assign(share_of_delta=(df["share_of_delta"] * 100).round(1)).to_string(index=False))
    for k, v in judge(df).items():
        print(k, ":", v)


if __name__ == "__main__":
    main()
