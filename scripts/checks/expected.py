"""C39: 공개 URL 회귀 점검(public_check.cjs)의 기대값을 data/app에서 계산한다.

Run: python scripts/checks/expected.py  → scripts/checks/expected.json
data/app 파일이 바뀌면 다시 실행한다(tests/test_checks_expected.py가 최신 여부를 확인).
"""
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
APP = ROOT / "data" / "app"
OUT = Path(__file__).with_name("expected.json")
KEYWORD = "instrument"
CARD_GROUP = "da Vinci Xi"


def build() -> dict:
    from src.device_structure import PARTS
    from src.device_cards import group_clearances, load_clearances
    from src.official_roles import load_roles
    from src.ui_common import ATTRIBUTION
    from tests.test_app import FIXED, FIXED_PHL

    meta = json.loads((APP / "meta.json").read_text(encoding="utf-8"))
    rep = pd.read_parquet(APP / "reports_list.parquet", columns=["product_code", "text_head"])
    nay = rep[rep["product_code"] == "NAY"]
    text = nay["text_head"].fillna("")
    recalls = pd.read_csv(APP / "recalls_table.csv", dtype=str)
    kr = pd.read_csv(APP / "kr_robot_holdings.csv", dtype=str)
    ortho_rec = pd.read_csv(APP / "ortho_recalls.csv", dtype=str)
    clear, _ = load_clearances(APP)
    roles, _ = load_roles(APP)
    return {
        "fixed": FIXED,
        "fixed_phl": FIXED_PHL,
        "attribution": meta.get("attribution", ATTRIBUTION),
        "totals": {c: meta["totals"][c]["after_r1"] for c in ("NAY", "PHL")},
        "keyword": KEYWORD,
        "keyword_nay": int(text.str.contains(KEYWORD, case=False, regex=False).sum()),
        "no_text_nay": int((text == "").sum()),
        "recalls": {c: int(recalls.loc[recalls["product_code"] == c, "res_event_number"].nunique())
                    for c in ("NAY", "PHL")},
        "kr": {"rows": len(kr), "institutions": int(kr["institution_id"].nunique()),
               "devices": int(kr["n_devices"].astype(int).sum())},
        "ortho_recalls": {c: {"events": int((ortho_rec["product_code"] == c).sum()),
                              "robot": int(((ortho_rec["product_code"] == c)
                                            & (ortho_rec["platforms"] != "로봇 아님·미분류")).sum())}
                          for c in ("OLO", "HAW")},
        "ortho_robot": {c: m["robot"] for c, m in
                        json.loads((APP / "ortho_meta.json").read_text(encoding="utf-8"))["codes"].items()},
        "card_group": CARD_GROUP,
        "card_510k": len(group_clearances(clear, CARD_GROUP)),
        "card_ifu_pdf": roles.loc[CARD_GROUP, "source_url"],
        "structure": {p.key: int(text.str.contains(p.keyword, case=False, regex=False).sum())
                      for p in PARTS},  # C45 (D-075)
    }


def main():
    OUT.write_text(json.dumps(build(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(OUT)


if __name__ == "__main__":
    main()
