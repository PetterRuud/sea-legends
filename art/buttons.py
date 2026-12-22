"""Makes the buttons that are not icons: python art/buttons.py <the sea from sea.py> art/buttons
The arrows are like the original's: black, set into the wood, with light on the lower right edge.
Writes <name>0.png (normal), <name>1.png (pressed) and <name>2.png (not possible now)."""
import pathlib, sys
from PIL import Image, ImageChops, ImageDraw, ImageFilter
from frame import FINAL, SIZE, bevel

UNIT, OVER = SIZE // 25, 2  # pixels for one of the original's 25, and how much finer the arrows are drawn
LIGHT, SHADOW, SOFT = 0.64, 0.45, 0.1  # how far the light and the shadow reach, and how soft they are
SHADE = (20, 8, 2, 118)  # over the wood where the original has dark dots
ARROWS = {  # direction, and where the middle of each arrow is, seen as if they all pointed to the right
    "l1": ("left", [12.0]), "l2": ("left", [8.3, 16.3]), "l3": ("left", [5.9, 12.4, 18.9]),
    "r1": ("right", [12.0]), "r2": ("right", [8.3, 16.3]), "r3": ("right", [5.9, 12.4, 18.9]),
    "arup": ("up", [12.0]), "ardn": ("down", [12.0]), "pgup": ("up", [12.6, 17.0]), "pgdn": ("down", [12.0, 16.4]),
    "left": ("left", [12.0]), "rig": ("right", [12.0]),
}
TURN = {"left": Image.FLIP_LEFT_RIGHT, "up": Image.ROTATE_90, "down": Image.ROTATE_270}


def arrows(direction, centres, pressed):
    k = UNIT * OVER
    mask = Image.new("L", (SIZE * OVER, SIZE * OVER))
    for x in centres:
        points = [(-3.3, -6.3), (-2.1, -6.1), (3.2, 0), (-2.1, 6.1), (-3.3, 6.3), (0, 0)]
        ImageDraw.Draw(mask).polygon([((x + a) * k, (12.2 + b) * k) for a, b in points], fill=255)
    if direction in TURN:  # before the light is added, which always comes from the upper left
        mask = mask.transpose(TURN[direction])
    if pressed:
        mask = ImageChops.offset(mask, k, k)
    out = Image.new("RGBA", mask.size)
    for colour, by, strength in [((255, 234, 222), LIGHT, 1), ((70, 42, 18), -SHADOW, 0.85), ((12, 12, 12), 0, 1)]:
        layer = Image.new("RGBA", mask.size, colour)
        moved = ImageChops.offset(mask, round(by * k), round(by * k)).filter(ImageFilter.GaussianBlur(SOFT * k)) if by else mask
        layer.putalpha(moved.point(lambda v: int(v * strength)))
        out.alpha_composite(layer)
    return out.resize((SIZE, SIZE), Image.LANCZOS)


def sea(picture, pressed):
    out = picture.convert("RGBA").resize((SIZE, SIZE), Image.LANCZOS)
    return ImageChops.offset(out, UNIT, UNIT) if pressed else out  # the edge covers what comes in on the other side


if __name__ == "__main__":
    out = pathlib.Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    for state in range(3):
        bevel(sea(Image.open(sys.argv[1]), state == 1), state == 1).resize((FINAL, FINAL), Image.LANCZOS).save(out / f"sea{state}.png")
        for name, (direction, centres) in ARROWS.items():
            t = arrows(direction, centres, state == 1)
            if state == 2 and name not in ("left", "rig"):  # these two never look different in the original
                t.putalpha(t.getchannel("A").point(lambda v: int(v * 0.75)))
                t = Image.alpha_composite(Image.new("RGBA", t.size, SHADE), t)
            bevel(t, state == 1).resize((FINAL, FINAL), Image.LANCZOS).save(out / f"{name}{state}.png")
