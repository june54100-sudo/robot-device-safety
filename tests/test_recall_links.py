"""C22 (D-045): 리콜 제품 → 기기 종류 연결 규칙과 앱 파일 data/app/recall_products.csv."""
import csv
from collections import Counter
from pathlib import Path

import pandas as pd
import pytest

from src.recall_links import COLUMNS, NO_LINK, build, event_groups, recall_groups

ROOT = Path(__file__).resolve().parents[1]
APP_DIR = ROOT / "data" / "app"
INSTR, UNKNOWN = "EndoWrist·기구·부속", "da Vinci(모델 미표기)"


def rows(name):
    with open(APP_DIR / name, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


# ---- 규칙 단위 (합성 문자열, 기대값은 D-045 문장에서) ---------------------

@pytest.mark.parametrize("text, expected", [
    ("da Vinci Xi Surgical System, Model IS4000", ["da Vinci Xi"]),
    ("DA  VINCI   SI and da Vinci Xi systems", ["da Vinci Xi", "da Vinci Si"]),           # 다중 연결, 표시 순서
    ("EndoWrist Stapler 45 for the da Vinci X", ["da Vinci X", INSTR]),                  # 기구 + 모델 함께
    ("da Vinci Surgical System", [UNKNOWN]),                                            # 모델 토큰 없음
    ("Large Needle Driver", [INSTR]),                                                   # NEEDLE ?DRIVER
    ("Xi patient cart", [NO_LINK]),                                                     # DAVINCI 없이 모델 토큰만
    ("", [NO_LINK]),
    (None, [NO_LINK]),
    ("da Vinci SP; da Vinci 5", ["da Vinci SP", "da Vinci 5"]),                          # ';'여도 '복수 표기' 아님
    ("da Vinci Xis", [UNKNOWN]),                                                        # 단어 경계
])
def test_recall_groups_rule(text, expected):
    assert recall_groups(text) == expected


def test_event_groups_union_drops_no_link_when_any_product_links():
    p = pd.DataFrame({"res_event_number": ["1", "1", "2"],
                      "device_groups": [f"da Vinci Si; {INSTR}", NO_LINK, NO_LINK]})
    assert event_groups(p) == {"1": ["da Vinci Si", INSTR], "2": [NO_LINK]}


def test_build_phl_has_no_groups_and_truncates():
    recs = {"NAY": [{"product_code": "NAY", "res_event_number": "9", "product_res_number": "Z-1",
                     "product_description": "da Vinci Xi " + "y" * 400}],
            "PHL": [{"product_code": "phl ", "res_event_number": "8", "product_res_number": "Z-2",
                     "product_description": "da Vinci Xi"}]}
    df = build(recs).set_index("product_res_number")
    assert df.loc["Z-1", "device_groups"] == "da Vinci Xi" and df.loc["Z-2", "device_groups"] == ""
    assert df.loc["Z-1", "product_description"].endswith("…") and len(df.loc["Z-1", "product_description"]) == 301


# ---- 앱 파일 -------------------------------------------------------------------

@pytest.fixture(scope="module")
def products():
    return pd.read_csv(APP_DIR / "recall_products.csv", dtype=str, keep_default_na=False)


def test_columns_and_no_firm(products):
    assert list(products.columns) == COLUMNS
    assert "recalling_firm" not in products.columns


def test_one_row_per_product_and_events_equal_recall_table(products):
    """제품 수 = PRD §4(NAY 248·PHL 3), 이벤트 집합 = 현황 리콜 목록(R5)."""
    assert products["product_res_number"].is_unique
    assert Counter(products["product_code"]) == {"NAY": 248, "PHL": 3}
    table = rows("recalls_table.csv")
    for code in ("NAY", "PHL"):
        assert set(products.loc[products["product_code"] == code, "res_event_number"]) == \
            {r["res_event_number"] for r in table if r["product_code"] == code}


def test_groups_only_known_values(products):
    allowed = {"da Vinci Xi", "da Vinci Si", "da Vinci SP", "da Vinci X", "da Vinci S", "da Vinci 5", UNKNOWN, INSTR,
               NO_LINK}
    nay = products[products["product_code"] == "NAY"]
    assert {g for v in nay["device_groups"] for g in v.split("; ")} <= allowed
    assert (products.loc[products["product_code"] == "PHL", "device_groups"] == "").all()
