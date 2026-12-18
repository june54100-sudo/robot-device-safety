#!/usr/bin/env bash
# 사용설명서: DOCX 생성 → Word로 목차 갱신·PDF → 쪽 PNG·밀착 인화. 사용: bash make_manual.sh <annotated 폴더> <1000px 캡처 폴더>
set -euo pipefail
cd "$(dirname "$0")"
TS=$(date +%Y%m%d_%H%M%S)
OUT="../사용설명서_${TS}.docx"
node build_manual.cjs "$1" "$2" "$OUT"
pwsh -NoProfile -File office_to_pdf.ps1 "$(cygpath -w "$(realpath "$OUT")")"
uv run --no-project --with pymupdf python pdf_pages.py "../사용설명서_${TS}.pdf" "../review/manual_${TS}" 70 2>/dev/null
uv run --no-project --with pillow python contact.py "../review/manual_${TS}" 8 "../review/manual_${TS}/contact.png"
echo "TS=$TS"
