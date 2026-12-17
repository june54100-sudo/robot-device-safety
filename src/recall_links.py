"""C22 (D-045): 리콜 제품 → 기기 종류 연결 → data/app/recall_products.csv.

원문 product_description에 D-030 정규화를 하고, 기구 단어·da Vinci 모델 토큰을 '모두' 찾는다(다중 연결).
리콜 이벤트의 기기 종류는 제품들의 합집합(화면·테스트에서 계산). NAY만 연결, PHL은 빈 값. 제조사는 넣지 않는다.
사용: python -m src.recall_links  (data/raw 필요)
"""
from __future__ import annotations

import re

import pandas as pd

from src.aggregate import APP, DEVICE_ORDER, INSTRUMENT, UNKNOWN_MODEL, _INSTRUMENT_WORDS, _MODELS
from src.clean_recalls import CODES, norm_code, read_raw
from src.narratives import rep_text

OUT = APP / "recall_products.csv"
NO_LINK = "연결 없음"
COLUMNS = ["res_event_number", "product_res_number", "product_code", "device_groups", "product_description"]


def normalize(text) -> str:
    """D-030과 같은 정규화."""
    if not isinstance(text, str):
        return ""
    return re.sub(r"\s+", " ", text.upper().strip()).replace("DA VINCI", "DAVINCI")


def recall_groups(description) -> list[str]:
    """D-045: 맞는 기기 종류 전부(D-030 표시 순서). 아무것도 없으면 ['연결 없음']."""
    b = normalize(description)
    found = set()
    if any(w in b for w in _INSTRUMENT_WORDS) or re.search(r"NEEDLE ?DRIVER", b):
        found.add(INSTRUMENT)
    if "DAVINCI" in b:
        models = {name for token, name in _MODELS if re.search(rf"\b{token}\b", b)}
        found |= models or {UNKNOWN_MODEL}
    return [g for g in DEVICE_ORDER if g in found] or [NO_LINK]


def event_groups(products: pd.DataFrame) -> dict[str, list[str]]:
    """리콜 이벤트(R5)별 기기 종류 합집합. 한 제품이라도 연결되면 '연결 없음'은 빼고, 모두 없으면 ['연결 없음']."""
    out = {}
    for ev, g in products.groupby("res_event_number"):
        found = {x for v in g["device_groups"] for x in v.split("; ") if x}
        linked = [x for x in DEVICE_ORDER if x in found]
        out[ev] = linked or [NO_LINK]
    return out


def build(records_by_code: dict[str, list[dict]]) -> pd.DataFrame:
    rows = []
    for code, records in records_by_code.items():
        for r in records:
            assert norm_code(r.get("product_code")) == code
            rows.append({
                "res_event_number": r["res_event_number"],
                "product_res_number": r["product_res_number"],
                "product_code": code,
                "device_groups": "; ".join(recall_groups(r.get("product_description"))) if code == "NAY" else "",
                "product_description": rep_text(r["product_description"].strip())
                if isinstance(r.get("product_description"), str) and r["product_description"].strip() else "",
            })
    df = pd.DataFrame(rows, columns=COLUMNS)
    assert df["product_res_number"].is_unique
    return df.sort_values(["product_code", "res_event_number", "product_res_number"], ignore_index=True)


def main() -> None:
    out = build({code: list(read_raw("recall", code)) for code in CODES})
    out.to_csv(OUT, index=False)
    print("written:", OUT.name, f"{len(out):,} rows", f"{OUT.stat().st_size:,} bytes", flush=True)


if __name__ == "__main__":
    main()
