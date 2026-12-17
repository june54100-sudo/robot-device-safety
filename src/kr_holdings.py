"""C26 (D-049·D-050): 심평원 '의료장비 상세 현황'에서 로봇수술기(D219)만 골라 앱 파일로 만든다.

원본: data/raw/hira/equipment_20251231.csv (cp949, 커밋하지 않음). 미국 MAUDE 데이터와 연결하지 않는다.
모델명 묶음은 D-050 규칙(처음 맞는 것): ① IS####·SP#### 첫 일치 ② 'REAL INTELLIGENCE CORI' ③ 미분류(추측 없음).
사용: python -m src.kr_holdings
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_FILE = ROOT / "data" / "raw" / "hira" / "equipment_20251231.csv"
APP = ROOT / "data" / "app"
OUT = APP / "kr_robot_holdings.csv"
OUT_META = APP / "kr_robot_holdings_meta.json"

CLASS_CODE = "D219"  # 장비대분류코드 = 로봇수술기 (D-049)
BASE_DATE = "2025-12-31"
SOURCE = "건강보험심사평가원_의료장비 상세 현황_20251231 (공공데이터포털 15051055, 공공누리 제1유형)"
SOURCE_URL = "https://www.data.go.kr/data/15051055/fileData.do"
UNCLASSIFIED = "미분류"

RAW_COLUMNS = {
    "암호화된 요양기호": "institution_id", "요양기관명": "institution_name", "요양종별": "institution_type",
    "시도명": "sido", "시군구명": "sigungu", "장비대분류코드": "class_code", "모델명": "model_raw",
    "장비허가번호": "permit_no", "장비수": "n_devices",
}
COLUMNS = ["institution_id", "institution_name", "institution_type", "sido", "sigungu",
           "model_raw", "model_code", "model_label", "permit_no", "n_devices"]

# D-050 표시 라벨(참고, 공식 분류 아님). 표시 순서도 이 순서.
MODEL_LABEL = {
    "IS2000": "da Vinci S", "IS3000": "da Vinci Si", "IS4000": "da Vinci Xi", "IS4200": "da Vinci X",
    "IS5000": "da Vinci 5", "SP1098": "da Vinci SP", "CORI": "Smith+Nephew CORI", UNCLASSIFIED: "미분류(모델 번호 없음)",
}
MODEL_ORDER = list(MODEL_LABEL)
_TOKEN = re.compile(r"\b(IS\d{4}|SP\d{4})\b")


def model_code(model_raw) -> str:
    """D-050 규칙. 입력은 원문 모델명."""
    text = str(model_raw or "").upper()
    m = _TOKEN.search(text)
    if m:
        return m.group(1)
    if text.strip() == "REAL INTELLIGENCE CORI":
        return "CORI"
    return UNCLASSIFIED


def model_label(code: str) -> str:
    return MODEL_LABEL.get(code, code)


def read_raw(path: Path = RAW_FILE, encoding: str = "cp949") -> pd.DataFrame:
    return pd.read_csv(path, encoding=encoding, dtype=str, keep_default_na=False)


def build(raw: pd.DataFrame) -> pd.DataFrame:
    """D219 행만 남겨 앱 열로 바꾼다. 행 수는 원본 D219 행 수와 같다(합치지 않음)."""
    df = raw.rename(columns=RAW_COLUMNS)
    df = df[df["class_code"] == CLASS_CODE].copy()
    df["n_devices"] = df["n_devices"].astype(int)
    df["model_code"] = df["model_raw"].map(model_code)
    df["model_label"] = df["model_code"].map(model_label)
    df["_order"] = df["model_code"].map(MODEL_ORDER.index)
    df = df.sort_values(["_order", "sido", "institution_name", "model_raw"], ignore_index=True)
    return df[COLUMNS]


def summary(df: pd.DataFrame) -> dict:
    return {"rows": int(len(df)), "institutions": int(df["institution_id"].nunique()),
            "devices": int(df["n_devices"].sum())}


def main() -> None:
    df = build(read_raw())
    APP.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False, encoding="utf-8")
    meta = {"source": SOURCE, "source_url": SOURCE_URL, "base_date": BASE_DATE, "class_code": CLASS_CODE, **summary(df)}
    OUT_META.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("written:", OUT.name, f"{len(df):,} rows", f"{OUT.stat().st_size:,} bytes", meta, flush=True)


if __name__ == "__main__":
    main()
