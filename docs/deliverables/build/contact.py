"""PNG 쪽 이미지를 한 장의 밀착 인화(contact sheet)로 묶는다. 사용: python contact.py <폴더> <열 수> <출력>"""
import glob, math, sys
from PIL import Image, ImageDraw
fs = sorted(glob.glob(f"{sys.argv[1]}/p*.png")); cols = int(sys.argv[2])
ims = [Image.open(f) for f in fs]; w, h = ims[0].size; rows = math.ceil(len(ims) / cols)
sheet = Image.new("RGB", (cols * (w + 8), rows * (h + 8)), (120, 120, 120))
for i, im in enumerate(ims):
    x, y = (i % cols) * (w + 8), (i // cols) * (h + 8)
    sheet.paste(im, (x, y)); ImageDraw.Draw(sheet).text((x + 6, y + 4), str(i + 1), fill=(200, 0, 80))
sheet.save(sys.argv[3]); print(sheet.size)
