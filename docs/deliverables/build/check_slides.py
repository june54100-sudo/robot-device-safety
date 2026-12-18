"""발표자료 검수: 노트 형식·시간 합계 + 25% 축소 밀착 인화. 사용: python check_slides.py <pptx> <장 PNG 폴더>"""
import re, sys
from pathlib import Path
from pptx import Presentation
from PIL import Image

pptx, pages = sys.argv[1], Path(sys.argv[2])
prs = Presentation(pptx)
total, problems = 0, []
for i, s in enumerate(prs.slides, 1):
    n = s.notes_slide.notes_text_frame.text if s.has_notes_slide else ''
    m = re.match(r'\[(\d+)장 · (\d+)초\]', n)
    if m:
        total += int(m.group(2))
    elif not n.startswith('[백업'):
        problems.append(f'{i}장: 시간 머리말 없음')
    for key in ('[대본]', '[기억할 한 문장]'):
        if key not in n:
            problems.append(f'{i}장: {key} 없음')
    if i == 1 and '[시간 배분표]' not in n:
        problems.append('1장: 시간 배분표 없음')
    if '시연' in (s.shapes.title.text if s.shapes.title else '') and i <= 10:
        for key in ('[클릭 순서', '성공:', 'B1', 'B2', 'B3'):
            if key not in n:
                problems.append(f'{i}장(시연): {key} 없음')
print(f'장 수 {len(prs.slides)} · 본편 노트 시간 합계 {total}초 (기준 540초 이하: {"통과" if total <= 540 else "초과"})')
print('노트 문제:', problems or '없음')

# 25% 축소: 장 PNG를 원래(1333px 폭 기준)의 25%로 줄여 4열로 붙인다
imgs = sorted(pages.glob('p*.png'))
small = [Image.open(p).convert('RGB') for p in imgs]
w = int(1333 * 0.25); small = [im.resize((w, int(im.height * w / im.width)), Image.LANCZOS) for im in small]
cols, h = 4, small[0].height
sheet = Image.new('RGB', (cols * (w + 8), ((len(small) + cols - 1) // cols) * (h + 8)), 'white')
for k, im in enumerate(small):
    sheet.paste(im, ((k % cols) * (w + 8), (k // cols) * (h + 8)))
out = pages / 'shrink25.png'; sheet.save(out); print('25% 축소 시트', out)
