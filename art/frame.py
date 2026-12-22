"""Puts the pictures from icons.py in a bevelled frame: python art/frame.py <pictures> <finished icons>
Writes <name>0.png (normal) and <name>1.png (pressed)."""
import pathlib, sys
from PIL import Image, ImageChops, ImageDraw, ImageEnhance

SIZE, EDGE = 400, 22


def tile(pressed):
    """A recess with light in the middle."""
    glow = Image.radial_gradient("L").resize((SIZE * 5 // 4,) * 2).crop((SIZE // 8, SIZE // 8, SIZE // 8 + SIZE, SIZE // 8 + SIZE))
    t = Image.composite(Image.new("RGB", (SIZE,) * 2, (22, 26, 30)), Image.new("RGB", (SIZE,) * 2, (104, 112, 108)), glow)
    d = ImageDraw.Draw(t)
    light, dark = ((226, 178, 128), (62, 32, 16))
    if pressed:
        light, dark = dark, light
    n, e = SIZE - 1, EDGE
    d.polygon([(0, 0), (n, 0), (n - e, e), (e, e), (e, n - e), (0, n)], light)
    d.polygon([(n, n), (0, n), (e, n - e), (n - e, n - e), (n - e, e), (n, 0)], dark)
    d.rectangle((e, e, n - e, n - e), outline=(18, 10, 6), width=4)
    return t


def framed(picture, pressed):
    t = tile(pressed)
    solid = picture.getchannel("A").point(lambda a: 255 if a > 200 else 0)  # not the shadow
    x0, y0, x1, y1 = solid.getbbox()
    room = SIZE - 2 * EDGE - 24
    k = room / max(x1 - x0, y1 - y0)
    p = picture.resize((round(picture.width * k), round(picture.height * k)), Image.LANCZOS)
    p = Image.merge("RGBA", (*ImageEnhance.Brightness(p.convert("RGB")).enhance(0.8 if pressed else 1.2).split(), p.getchannel("A")))
    shift = 8 if pressed else 0
    at = (round(SIZE / 2 - (x0 + x1) / 2 * k) + shift, round(SIZE / 2 - (y0 + y1) / 2 * k) + shift)
    layer = Image.new("RGBA", (SIZE,) * 2)
    layer.paste(p, at)
    inside = Image.new("L", (SIZE,) * 2)
    ImageDraw.Draw(inside).rectangle((EDGE + 4, EDGE + 4, SIZE - EDGE - 5, SIZE - EDGE - 5), fill=255)
    t.paste(layer, (0, 0), ImageChops.multiply(layer.getchannel("A"), inside))
    return t


if __name__ == "__main__":
    out = pathlib.Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    for f in sorted(pathlib.Path(sys.argv[1]).glob("*.png")):
        for state in (0, 1):
            framed(Image.open(f).convert("RGBA"), state == 1).resize((200, 200), Image.LANCZOS).save(out / f"{f.stem}{state}.png")
