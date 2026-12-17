"""C41 (D-067): OLO·HAW 보고의 로봇 플랫폼 판정 — 브랜드명 플랫폼 이름 허용 목록.

device brand_name을 대문자로, ®·™·¿를 지운 뒤 단어 경계로 찾는다. 목록은 결과를 본 뒤 고치지 않는다(바꾸려면 새 D 번호).
"""
import re

PLATFORMS = [  # (플랫폼, 단어들) — D-067 순서 그대로
    ("Mazor", ["MAZOR"]),
    ("Mako", ["MAKO", "RIO"]),
    ("VELYS", ["VELYS"]),
    ("CORI", ["CORI", "REAL INTELLIGENCE"]),
    ("NAVIO", ["NAVIO"]),
    ("ExcelsiusGPS", ["EXCELSIUS"]),
    ("ROSA", ["ROSA"]),
    ("neuromate", ["NEUROMATE"]),
    ("Cirq", ["CIRQ"]),
    ("Stealth Autoguide", ["AUTOGUIDE"]),
    ("TSolution One", ["TSOLUTION"]),
    ("CUVIS", ["CUVIS"]),
    ("Skywalker", ["SKYWALKER"]),
]
OTHER_ROBOT = "기타 로봇(이름만)"
MULTIPLE = "복수 표기"
NOT_ROBOT = "로봇 아님·미분류"
_PATTERNS = [(name, re.compile(r"\b(?:" + "|".join(re.escape(w) for w in words) + r")\b")) for name, words in PLATFORMS]
_ROBOT = re.compile(r"\bROBOT(?:IC)?\b")


def normalize(brand: str | None) -> str:
    return re.sub(r"[®™¿]", "", (brand or "")).upper()


def platform(brands) -> str:
    """보고 한 건의 해당 제품코드 device 브랜드명들 → 플랫폼(또는 기타 로봇·복수 표기·로봇 아님)."""
    if isinstance(brands, str) or brands is None:
        brands = [brands]
    text = " | ".join(normalize(b) for b in brands)
    hits = [name for name, pat in _PATTERNS if pat.search(text)]
    if len(hits) > 1:
        return MULTIPLE
    if hits:
        return hits[0]
    return OTHER_ROBOT if _ROBOT.search(text) else NOT_ROBOT


def is_robot(label: str) -> bool:
    return label != NOT_ROBOT
