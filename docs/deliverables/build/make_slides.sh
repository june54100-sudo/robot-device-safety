#!/usr/bin/env bash
# 발표자료: PPTX 생성 → PowerPoint로 PDF → 장 PNG·밀착 인화. 사용: bash make_slides.sh <슬라이드 마커 캡처 폴더> <1280px 캡처 폴더>
set -euo pipefail
cd "$(dirname "$0")"
TS=$(date +%Y%m%d_%H%M%S)
OUT="../서비스_발표자료_${TS}.pptx"
node build_slides.cjs "$1" "$2" "$OUT"
pwsh -NoProfile -File office_to_pdf.ps1 "$(cygpath -w "$(realpath "$OUT")")"
uv run --no-project --with pymupdf python pdf_pages.py "../서비스_발표자료_${TS}.pdf" "../review/slides_${TS}" 100 2>/dev/null
uv run --no-project --with pillow python contact.py "../review/slides_${TS}" 4 "../review/slides_${TS}/contact.png"
echo "TS=$TS"
