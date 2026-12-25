# The sheet of paper that the port's own pages are written on (settings, port menu, keys, update, licences), upright and broad.
#   uv run --with numpy,opencv-python-headless,pillow python art/sheet.py
# writes game/data/ui/sheet.webp and sheet_broad.webp: the sheet of the letter (art/papers.py) cut out along its own edges, with its shadow. SheetBox draws them.
import os
import cv2
import numpy as np
from PIL import Image, ImageFilter

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'game', 'data')
LONG, SHORT, PAD = 1450, 1100, 50  # pixels: the sheet, and the room around it for the shadow; SheetBox.PAD is PAD / each

letter = Image.open(os.path.join(DATA, 'papers', 'letter.webp')).convert('RGB').crop((560, 20, 3290, 2150))
v = np.asarray(letter).astype(int)
m = ((v[..., 2] > 118) & (v.sum(-1) > 420)).astype(np.uint8)
m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8))
_, label, stats, _ = cv2.connectedComponentsWithStats(m)
m = (label == 1 + np.argmax(stats[1:, 4])).astype(np.float32)
m = cv2.GaussianBlur(cv2.erode(m, np.ones((5, 5))), (0, 0), 1.5)
paper = letter.convert('RGBA'); paper.putalpha(Image.fromarray((m * 255).astype(np.uint8)))
paper = paper.crop(paper.getchannel('A').getbbox())
for name, sheet, size in (('sheet', paper.rotate(90, expand=True), (SHORT, LONG)), ('sheet_broad', paper, (LONG, SHORT))):
    sheet = sheet.resize(size, Image.LANCZOS)
    out = Image.new('RGBA', (size[0] + 2 * PAD, size[1] + 2 * PAD))
    shadow = Image.new('L', out.size); shadow.paste(sheet.getchannel('A').point(lambda a: a * 170 // 255), (PAD + 7, PAD + 12))
    out.putalpha(shadow.filter(ImageFilter.GaussianBlur(15)))
    out.alpha_composite(sheet, (PAD, PAD))
    out.save(os.path.join(DATA, 'ui', name + '.webp'), quality=90, alpha_quality=95, method=6)
