"""C19 (D-040): 기기 종류(D-030 그룹)별 재집계 → data/app/nay_group_*.csv.

'전체'는 기존 data/app 파일을 그대로 쓰므로 여기서 만들지 않는다. 각 파일은 기존 파일 열 앞에 device_group.
사용: python -m src.group_filter  (data/processed, data/raw/manifest.json 필요)
"""
from __future__ import annotations

import json

import pandas as pd

from src.aggregate import (APP, CATEGORIES, DEVICE_ORDER, PROCESSED, RAW, device_group, event_lag, problem_year,
                           top_problems, yearly)

FILES = {"yearly": "nay_group_yearly.csv", "top": "nay_group_top_problems.csv",
         "problem_year": "nay_group_problem_year.csv", "event_lag": "nay_group_event_lag.csv"}


def with_groups(events_nay: pd.DataFrame) -> pd.DataFrame:
    return events_nay.assign(device_group=events_nay["brand_name"].map(device_group))


def group_yearly(sub: pd.DataFrame, y_min: int, y_last: int) -> pd.DataFrame:
    """그룹의 연도×범주 보고 수. 연도 범위는 전체와 같은 y_min..y_last, 빈 칸 0."""
    grid = pd.MultiIndex.from_product([range(y_min, y_last + 1), CATEGORIES], names=["year", "event_category"])
    if len(sub):
        counts = yearly(sub, y_last).set_index(["year", "event_category"])["n_reports"]
    else:
        counts = pd.Series(dtype=int)
    out = counts.reindex(grid, fill_value=0).rename("n_reports").reset_index()
    out["n_reports"] = out["n_reports"].astype(int)
    out["is_partial_year"] = out["year"] == y_last
    return out


def build(events_nay: pd.DataFrame, problems_nay: pd.DataFrame, y_last: int) -> dict[str, pd.DataFrame]:
    ev = with_groups(events_nay)
    y_min = int(ev["year_received"].min())
    parts: dict[str, list[pd.DataFrame]] = {k: [] for k in FILES}
    for g in DEVICE_ORDER:
        sub = ev[ev["device_group"] == g]
        pr = problems_nay[problems_nay["mdr_report_key"].isin(sub["mdr_report_key"])]
        top = top_problems(pr)
        frames = {"yearly": group_yearly(sub, y_min, y_last),
                  "top": top,
                  # 연도 범위·연도 대응은 전체 events로 (D-040: 전체와 같은 연도 범위)
                  "problem_year": problem_year(pr, events_nay, top, y_last),
                  "event_lag": event_lag(sub)}
        for k, df in frames.items():
            parts[k].append(df.assign(device_group=g)[["device_group", *df.columns]])
    return {k: pd.concat(v, ignore_index=True) for k, v in parts.items()}


def main() -> None:
    manifest = json.loads((RAW / "manifest.json").read_text())
    y_last = int(manifest["event/NAY"]["last_updated"][:4])  # S12, aggregate.main과 같은 값
    events = pd.read_parquet(PROCESSED / "events.parquet")
    problems = pd.read_parquet(PROCESSED / "event_problems.parquet")
    out = build(events[events["product_code"] == "NAY"], problems[problems["product_code"] == "NAY"], y_last)
    for k, name in FILES.items():
        out[k].to_csv(APP / name, index=False)
        print(name, len(out[k]), (APP / name).stat().st_size, "bytes", flush=True)


if __name__ == "__main__":
    main()
