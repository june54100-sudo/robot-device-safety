"""C36 (D-063): 공식 역할 원문 원본 수집 + 후보 추출. Run python scripts/fetch_official_roles.py.

받는 것: eCFR 21 CFR 876.1500 XML, C30 카드 기종마다 최신 510(k) 1건의 FDA PDF (data/raw/, 커밋 안 함).
출력: 기종별 K 번호와 추출 후보 문단(화면용 확정본은 사람이 PDF와 대조해 data/app/official_roles.csv에 쓴다).
PDF 텍스트 추출에는 pypdf가 필요하다(앱 실행에는 필요 없음).
"""
import gzip
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.official_roles import ECFR_XML_URL, latest_clearances, pdf_url  # noqa: E402

RAW = ROOT / "data" / "raw"
PDF_DIR = RAW / "fda_510k_pdf"
ECFR_FILE = RAW / "ecfr_876_1500.xml"
HEADERS = {"User-Agent": "Mozilla/5.0", "Accept-Encoding": "gzip"}


def get(url: str) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=60) as resp:
        body = resp.read()
        return gzip.decompress(body) if resp.headers.get("Content-Encoding") == "gzip" else body


def ifu_candidate(pdf: Path) -> tuple[int | None, str]:
    from pypdf import PdfReader
    pages = [p.extract_text() or "" for p in PdfReader(pdf).pages]
    for i, text in enumerate(pages, 1):
        m = re.search(r"Indications for Use \(Describe\)(.*?)(Type of Use|Prescription Use)", text, re.S)
        if m:
            return i, re.sub(r"\s+", " ", m.group(1)).strip()
    return None, ""


def main():
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    titles = json.loads(get("https://www.ecfr.gov/api/versioner/v1/titles.json"))["titles"]
    issued = next(t["latest_issue_date"] for t in titles if t["number"] == 21)
    ECFR_FILE.write_bytes(get(ECFR_XML_URL.format(date=issued)))
    print("eCFR", issued, ECFR_FILE.stat().st_size, "bytes")
    for group, row in latest_clearances(ROOT / "data" / "app").items():
        target = PDF_DIR / f"{row.k_number}.pdf"
        if not target.exists():
            target.write_bytes(get(pdf_url(row.k_number)))
            time.sleep(3)
        page, text = ifu_candidate(target)
        print(f"{group}\t{row.k_number}\t{row.decision_date}\tpage={page}\t{text[:200]}")


if __name__ == "__main__":
    main()
