"""Puts the pictures from icons.py in a bevelled edge: python art/frame.py <finished icons> <pictures>...
Writes <name>0.png (normal) and <name>1.png (pressed). They are see-through, like the
original's icons: the wood of the menu is what is seen behind the object.
python art/frame.py --sheet game/data/icons.png art/icons art/buttons puts them all in the picture the game uses."""
import pathlib, sys
from PIL import Image, ImageChops, ImageDraw

SIZE, EDGE, ROOM, FINAL = 400, 16, 17, 200
LIGHT, DARK = (255, 226, 200, 217), (72, 36, 10, 217)


def framed(picture, pressed):
    solid = picture.getchannel("A").point(lambda a: 255 if a > 200 else 0)  # not the shadow
    x0, y0, x1, y1 = solid.getbbox()
    k = (SIZE - 2 * EDGE - 2 * ROOM) / max(x1 - x0, y1 - y0)
    p = picture.resize((round(picture.width * k), round(picture.height * k)), Image.LANCZOS)
    shift = SIZE // 25 if pressed else 0  # one of the original's pixels, down and to the right
    t = Image.new("RGBA", (SIZE, SIZE))
    t.paste(p, (round(SIZE / 2 - (x0 + x1) / 2 * k) + shift, round(SIZE / 2 - (y0 + y1) / 2 * k) + shift))
    inside = Image.new("L", (SIZE, SIZE))
    ImageDraw.Draw(inside).rectangle((EDGE, EDGE, SIZE - EDGE - 1, SIZE - EDGE - 1), fill=255)
    t.putalpha(ImageChops.multiply(t.getchannel("A"), inside))
    return bevel(t, pressed).resize((FINAL, FINAL), Image.LANCZOS)


def bevel(t, pressed):
    d, n, e = ImageDraw.Draw(t), SIZE - 1, EDGE
    top, bottom = (DARK, LIGHT) if pressed else (LIGHT, DARK)
    d.polygon([(0, 0), (n, 0), (n - e, e), (e, e), (e, n - e), (0, n)], top)
    d.polygon([(n, n), (0, n), (e, n - e), (n - e, n - e), (n - e, e), (n, 0)], bottom)
    return t


def sheet(folders):
    """In the order of the names, one folder after the other, 12 in a row. game/src/new_icons.gd has the same names."""
    files, cell = [f for folder in folders for f in sorted(folder.glob("*.png"), key=lambda f: f.stem)], 144
    s = Image.new("RGBA", (12 * cell, -(-len(files) // 12) * cell))
    for i, f in enumerate(files):
        s.paste(Image.open(f).resize((cell, cell), Image.LANCZOS), (i % 12 * cell, i // 12 * cell))
    return s


if __name__ == "__main__":
    if sys.argv[1] == "--sheet":
        sheet([pathlib.Path(f) for f in sys.argv[3:]]).save(sys.argv[2], optimize=True)
        sys.exit()
    out = pathlib.Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for f in map(pathlib.Path, sys.argv[2:]):
        for state in (0, 1):
            framed(Image.open(f).convert("RGBA"), state == 1).save(out / f"{f.stem}{state}.png")
