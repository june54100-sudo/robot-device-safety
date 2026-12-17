"""C41 (D-067): OLO·HAW 정제 결과 불변식 (data/processed 없으면 건너뜀)."""
import json
from pathlib import Path

import pandas as pd
import pytest

from src.robot_platforms import NOT_ROBOT, platform

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "data" / "processed"
pytestmark = pytest.mark.skipif(not (P / "events_ortho.parquet").exists(), reason="data/processed 없음(Git 밖)")


def test_counts_match_manifest_and_split_is_complete():
    ev = pd.read_parquet(P / "events_ortho.parquet")
    manifest = json.loads((ROOT / "data" / "raw" / "manifest.json").read_text())
    meta = json.loads((P / "clean_meta_ortho.json").read_text(encoding="utf-8"))
    for code in ("OLO", "HAW"):
        sub = ev[ev["product_code"] == code]
        assert meta[code]["raw_rows"] == manifest[f"event/{code}"]["total"]
        assert len(sub) == meta[code]["events"] == meta[code]["robot"] + meta[code]["not_robot"]
        assert not sub["mdr_report_key"].duplicated().any()
        assert sub["platform"].notna().all()
        assert int((sub["platform"] != NOT_ROBOT).sum()) == meta[code]["robot"]


def test_first_brand_platform_is_consistent():
    """대표 brand_name 하나로 판정해도 로봇이면 보고 판정도 로봇(여러 device 중 하나라도 맞으면 로봇)."""
    ev = pd.read_parquet(P / "events_ortho.parquet", columns=["brand_name", "platform"])
    first_robot = ev["brand_name"].map(lambda b: platform(b) != NOT_ROBOT)
    assert (ev.loc[first_robot, "platform"] != NOT_ROBOT).all()
