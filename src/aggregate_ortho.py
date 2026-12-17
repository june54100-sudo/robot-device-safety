"""C41 (D-069): OLO·HAW 로봇 보고 집계. 기존 data/app 파일은 건드리지 않고 ortho_* 파일만 쓴다.

사용: python -m src.aggregate_ortho → data/app/ortho_platforms.csv, ortho_yearly.csv, ortho_top_problems.csv,
ortho_meta.json. 모집단 = events_ortho.parquet(R1·R4·R7, D-067 플랫폼).
"""
from __future__ import annotations

import json

import pandas as pd

from src.aggregate import APP, CATEGORIES, PROCESSED, RAW, event_category, top_problems
from src.robot_platforms import MULTIPLE, NOT_ROBOT, OTHER_ROBOT, PLATFORMS

CODES = ("OLO", "HAW")
ALL_ROBOT = "로봇 전체"
ORDER = [name for name, _ in PLATFORMS] + [OTHER_ROBOT, MULTIPLE, NOT_ROBOT]  # D-069 표시 순서


def _order(values: pd.Series) -> pd.Series:
    unknown = set(values) - set(ORDER)
    if unknown:
        raise ValueError(f"알 수 없는 플랫폼: {sorted(unknown)}")
    return values.map(ORDER.index)


def platforms_table(events: pd.DataFrame) -> pd.DataFrame:
    """코드×플랫폼 보고 수(0건 행 없음). 코드별 합 = 그 코드 보고 전체."""
    c = events.groupby(["product_code", "platform"]).size().rename("n_reports").reset_index()
    c["_c"] = c["product_code"].map(CODES.index)
    c["_p"] = _order(c["platform"])
    c = c.sort_values(["_c", "_p"]).drop(columns=["_c", "_p"]).reset_index(drop=True)
    c["n_reports"] = c["n_reports"].astype(int)
    return c


def _yearly_one(ev: pd.DataFrame, years: range) -> pd.DataFrame:
    cat = ev["event_type"].map(event_category)
    counts = ev.groupby([ev["year_received"], cat]).size()
    grid = pd.MultiIndex.from_product([years, CATEGORIES], names=["year", "event_category"])
    return counts.reindex(grid, fill_value=0).rename("n_reports").reset_index()


def yearly_table(events: pd.DataFrame, y_last: int) -> pd.DataFrame:
    """코드×선택(로봇 전체 + 플랫폼, 복수 표기 제외)×연도×4범주. 연도 = 그 코드 로봇 보고 최소..y_last."""
    parts = []
    for code in CODES:
        robot = events[(events["product_code"] == code) & (events["platform"] != NOT_ROBOT)]
        if robot.empty:
            continue
        years = range(int(robot["year_received"].min()), y_last + 1)
        selections = [(ALL_ROBOT, robot)]
        present = robot["platform"].unique()
        selections += [(p, robot[robot["platform"] == p]) for p in ORDER if p in present and p != MULTIPLE]
        for name, ev in selections:
            t = _yearly_one(ev, years)
            t.insert(0, "selection", name)
            t.insert(0, "product_code", code)
            parts.append(t)
    out = pd.concat(parts, ignore_index=True)
    out["n_reports"] = out["n_reports"].astype(int)
    out["is_partial_year"] = out["year"] == y_last
    return out


def top_problems_table(events: pd.DataFrame, problems: pd.DataFrame) -> pd.DataFrame:
    """코드별 로봇 보고의 문제 유형 Top 10(A3 같은 함수, 동점 포함)."""
    robot_keys = set(events.loc[events["platform"] != NOT_ROBOT, "mdr_report_key"])
    parts = []
    for code in CODES:
        p = problems[(problems["product_code"] == code) & problems["mdr_report_key"].isin(robot_keys)]
        t = top_problems(p)
        t.insert(0, "product_code", code)
        parts.append(t)
    return pd.concat(parts, ignore_index=True)


def build_meta(events: pd.DataFrame, problems: pd.DataFrame, manifest: dict) -> dict:
    out = {"codes": {}}
    for code in CODES:
        ev = events[events["product_code"] == code]
        robot = ev[ev["platform"] != NOT_ROBOT]
        with_problem = set(problems.loc[problems["product_code"] == code, "mdr_report_key"])
        m = manifest[f"event/{code}"]
        out["codes"][code] = {
            "events": int(len(ev)),
            "robot": int(len(robot)),
            "not_robot": int((ev["platform"] == NOT_ROBOT).sum()),
            "multiple": int((ev["platform"] == MULTIPLE).sum()),
            "robot_no_problem": int((~robot["mdr_report_key"].isin(with_problem)).sum()),
            "last_updated": m["last_updated"],
            "fetched_at": m["fetched_at"],
        }
    return out


def main() -> None:
    manifest = json.loads((RAW / "manifest.json").read_text())
    events = pd.read_parquet(PROCESSED / "events_ortho.parquet")
    problems = pd.read_parquet(PROCESSED / "event_problems_ortho.parquet")
    y_last = max(int(manifest[f"event/{c}"]["last_updated"][:4]) for c in CODES)  # S12
    APP.mkdir(parents=True, exist_ok=True)
    platforms_table(events).to_csv(APP / "ortho_platforms.csv", index=False)
    yearly_table(events, y_last).to_csv(APP / "ortho_yearly.csv", index=False)
    top_problems_table(events, problems).to_csv(APP / "ortho_top_problems.csv", index=False)
    meta = build_meta(events, problems, manifest)
    meta["y_last"] = y_last
    (APP / "ortho_meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(meta, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
