"""C29 product-code timeline from the three local FDA snapshots."""
import altair as alt
import pandas as pd

CLEARANCE = "510(k) 결정"
RECALL = "리콜 개시"


def annual_counts(data: dict, code: str, clearance: dict) -> pd.DataFrame:
    if code == "NAY":
        yearly = data["yearly"].astype({"year": int, "n_reports": int})
        reports = yearly.groupby("year")["n_reports"].sum()
    else:
        reports = data["phl"]["date_received"].str[:4].astype(int).value_counts()
    recalls = data["recalls"].loc[data["recalls"]["product_code"] == code]
    recalls = recalls[recalls["event_date_initiated"].ne("")]
    events = recalls.groupby(recalls["event_date_initiated"].str[:4].astype(int))["res_event_number"].nunique()
    decisions = pd.Series({int(year): n for year, n in clearance["years"].items()}, dtype=int)
    first = min(reports.index.min(), *events.index, *decisions.index)
    last = max(reports.index.max(), *events.index, *decisions.index)
    counts = pd.DataFrame({
        "reports": reports, RECALL: events, CLEARANCE: decisions,
    }, index=pd.RangeIndex(first, last + 1, name="year")).fillna(0).astype(int).reset_index()
    return counts.assign(partial=counts["year"].eq(int(data["meta"]["y_last"])))


def timeline_chart(counts: pd.DataFrame) -> alt.LayerChart:
    x = alt.X("year:O", title="연도", axis=alt.Axis(labelAngle=0, labelOverlap="greedy"))
    base = alt.Chart(counts).encode(x=x)
    bars = base.mark_bar(color="#257de0").encode(
        y=alt.Y("reports:Q", title="보고 건수(막대)",
                scale=alt.Scale(domain=[0, max(1, int(counts["reports"].max() * 1.3))])),
        opacity=alt.condition(alt.datum.partial, alt.value(0.5), alt.value(1)),
        tooltip=[alt.Tooltip("year:O", title="FDA 접수 연도"),
                 alt.Tooltip("reports:Q", title="보고 건수", format=","), alt.Tooltip("partial:N", title="부분 연도")],
    )
    markers = base.transform_fold([CLEARANCE, RECALL], as_=["kind", "count"]).transform_filter(
        alt.datum.count > 0
    ).mark_point(filled=True, size=65).encode(
        shape=alt.Shape("kind:N", title=None, scale=alt.Scale(domain=[CLEARANCE, RECALL], range=["diamond", "triangle-up"])),
        color=alt.Color("kind:N", title=None, scale=alt.Scale(domain=[CLEARANCE, RECALL], range=["#633bb3", "#b76100"])),
        tooltip=[alt.Tooltip("year:O", title="연도"), alt.Tooltip("kind:N", title="구분"),
                 alt.Tooltip("count:Q", title="건수", format=",")],
    )
    clearances = markers.transform_filter(alt.datum.kind == CLEARANCE).encode(y=alt.value(13))
    recalls = markers.transform_filter(alt.datum.kind == RECALL).encode(y=alt.value(35))
    return alt.layer(bars, clearances, recalls).properties(height=245)
