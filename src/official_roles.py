"""C36 (D-063): 기종 카드의 공식 역할 원문 — 21 CFR 876.1500 정의 + 기종별 최신 510(k) 사용 목적.

원문은 data/app/official_roles.csv(scripts/fetch_official_roles.py로 받은 원본을 PDF와 대조해 옮김).
영어 원문을 먼저, 한국어는 참고 번역으로만 보인다. 해설·요약 문장은 만들지 않는다(D-054·D-062).
"""
import json
from pathlib import Path

import pandas as pd

from src.device_cards import CARD_GROUPS, group_clearances, load_clearances

ECFR_XML_URL = ("https://www.ecfr.gov/api/versioner/v1/full/{date}/title-21.xml?part=876&section=876.1500")
CFR_KEY = "21 CFR 876.1500"
TRANSLATION_LABEL = "참고 번역(공식 아님)"
CFR_NOTE = ("제품코드 NAY가 이 규정에 분류되어 있다. 규정의 정의 문장은 내시경과 부속품 일반에 대한 것이며 "
            "로봇을 따로 적지 않는다")
IFU_NOTE = "이 510(k) 1건의 사용 목적이며, 같은 기종의 다른 510(k)와 다를 수 있다"
MISSING_TEXT = "원문을 옮기지 못함(문서에서 판독 불가). PDF 링크에서 직접 본다"
COLUMNS = ["key", "k_number", "decision_date", "source_url", "page", "method", "text_en", "text_ko"]


def pdf_url(k_number: str) -> str:
    yy = k_number[1:3]
    folder = "pdf" if yy in ("96", "97", "98", "99", "00", "01") else f"pdf{int(yy)}"
    return f"https://www.accessdata.fda.gov/cdrh_docs/{folder}/{k_number}.pdf"


def latest_clearances(base: Path) -> dict:
    """C30 카드 기종마다 결정일이 가장 늦은 510(k) 1행(같으면 K 번호 오름차순 첫 건, D-063)."""
    df, _ = load_clearances(base)
    out = {}
    for group in CARD_GROUPS:
        rows = group_clearances(df, group)
        if not rows.empty:
            out[group] = rows.iloc[0]
    return out


def load_roles(base: Path) -> tuple[pd.DataFrame, dict]:
    df = pd.read_csv(base / "official_roles.csv", dtype=str, keep_default_na=False)
    meta = json.loads((base / "official_roles_meta.json").read_text(encoding="utf-8"))
    return df.set_index("key"), meta


def quote(text: str) -> str:
    """원문 인용 블록. 원문의 줄·문단 나눔을 그대로 둔다."""
    return "\n".join(f"> {line}" if line else ">" for line in text.split("\n"))


def roles_markdown(roles: pd.DataFrame, meta: dict, group: str) -> list[str]:
    """카드 안 '공식 역할 원문' 문단 목록. 모든 원문에 출처 링크, 번역에는 참고 번역 표시."""
    cfr = roles.loc[CFR_KEY]
    out = [f"**공식 역할 원문 — [{CFR_KEY}]({cfr.source_url}) (a) Identification** "
           f"(eCFR {meta['ecfr_date']} 기준) · {CFR_NOTE}",
           quote(cfr.text_en), f"{TRANSLATION_LABEL}: {cfr.text_ko}"]
    if group not in roles.index:
        return out
    r = roles.loc[group]
    head = (f"**{group} 최신 510(k) 사용 목적 원문 — [{r.k_number} 문서 PDF]({r.source_url})** "
            f"(결정일 {r.decision_date}")
    if not r.text_en:
        return out + [head + ")", MISSING_TEXT]
    head += f", {r.page}쪽 'Indications for Use') · {IFU_NOTE}"
    return out + [head, quote(r.text_en), f"{TRANSLATION_LABEL}: {r.text_ko}"]
