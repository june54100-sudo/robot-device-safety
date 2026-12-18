"""PDF 쪽마다 PNG로 렌더링하고, 포함된 글꼴 목록과 쪽 수를 출력한다(렌더링 검수용).

사용: uv run --no-project --with pymupdf python pdf_pages.py <pdf> <출력 폴더> [dpi=80] [쪽 범위 예: 1-5]
"""
import sys
from pathlib import Path

import fitz

pdf, out = Path(sys.argv[1]), Path(sys.argv[2])
dpi = int(sys.argv[3]) if len(sys.argv) > 3 else 80
out.mkdir(parents=True, exist_ok=True)
doc = fitz.open(pdf)
pages = range(doc.page_count)
if len(sys.argv) > 4:
    a, b_ = sys.argv[4].split("-")
    pages = range(int(a) - 1, min(int(b_), doc.page_count))
fonts = set()
for i in range(doc.page_count):
    for f in doc.get_page_fonts(i):
        fonts.add((f[3], f[1]))  # (이름, 형식)
for i in pages:
    doc[i].get_pixmap(dpi=dpi).save(out / f"p{i + 1:02d}.png")
print("pages", doc.page_count, "| toc entries", len(doc.get_toc()))
print("fonts", sorted(fonts))
