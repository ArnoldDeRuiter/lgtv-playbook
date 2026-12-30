#!/usr/bin/env python3
"""Draw the launcher icons of the Jazz games and Four Swords, from Captain's own copies, and the splash screens of Four Swords.

Usage: icons.py [OUTPUT_FOLDER]   (default: this folder; writes icons/ and splash/ in it)

The pictures belong to the makers of the games: keep them in this private repository.
"""
import io
import random
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

HOME = Path(__file__).resolve().parents[2]
JAZZ = HOME / "openjazz"
SAVE = HOME / "4swd-nx-android/Four-Swords-Adventures-Reunited/private/saves/fsa-save.gci"
SPLASH = Path(__file__).resolve().parent / "splash"
SIZE = 130


def program_icon(path):
    """The 64x64 icon with 256 colours that Windows shows for a program (its first icon group)."""
    data = path.read_bytes()
    # A 64x64 8-bit icon image: header size 40, width 64, height twice 64, 1 plane, 8 bits.
    start = data.index(struct.pack("<IiiHH", 40, 64, 128, 1, 8))
    image = data[start:start + 40 + 1024 + 64 * 64 + 8 * 64]
    head = struct.pack("<HHHBBBBHHII", 0, 1, 1, 64, 64, 0, 0, 1, 8, len(image), 22)
    return Image.open(io.BytesIO(head + image)).convert("RGBA")


def backdrop(inner, outer):
    """A square that is lighter in the middle. Its whole edge is the outer colour, which the TV continues around it (iconColor)."""
    image = Image.new("RGBA", (SIZE, SIZE))
    for y in range(SIZE):
        for x in range(SIZE):
            far = min(1, ((x - SIZE / 2) ** 2 + (y - SIZE / 2) ** 2) ** .5 / (SIZE / 2 - 2))
            image.putpixel((x, y), tuple(round(a + (b - a) * far) for a, b in zip(inner, outer)) + (255,))
    return image


def on(image, picture, scale=None):
    if scale:
        picture = picture.resize((picture.width * scale, picture.height * scale), Image.NEAREST)
    image.alpha_composite(picture, ((SIZE - picture.width) // 2, (SIZE - picture.height) // 2))
    return image


def jazz1():
    picture = Image.open(JAZZ / "game/goggame-1808582759.ico").convert("RGBA")
    return on(backdrop((150, 90, 190), (45, 15, 75)), picture.resize((126, 126), Image.LANCZOS))


def jazz2():
    return on(backdrop((90, 130, 220), (15, 25, 80)), program_icon(JAZZ / "games/jj2/Jazz2_NonPlus.exe"), 2)


def christmas():
    image = backdrop((190, 40, 50), (80, 5, 20))
    draw, dice = ImageDraw.Draw(image), random.Random(1999)
    for _ in range(60):
        x, y, r = dice.randrange(4, SIZE - 8), dice.randrange(4, SIZE - 8), dice.choice((2, 2, 4))
        draw.rectangle((x, y, x + r - 1, y + r - 1), fill="white")
    return on(image, program_icon(JAZZ / "games/jj2-christmas/Jazz2.exe"), 2)


def battery():
    return on(backdrop((70, 150, 170), (10, 40, 65)), program_icon(JAZZ / "games/battery-check/Battery.exe"), 2)


def jazz3():
    """The logo that came with the game, without the line of text under it."""
    logo = Image.open(JAZZ / "games/jj3/Help/logo.bmp").convert("RGB")
    image = Image.new("RGBA", (SIZE, SIZE), "white")
    title, ship = logo.crop((90, 4, 484, 219)), logo.crop((3, 160, 199, 250))
    ImageDraw.Draw(title).rectangle((0, 156, 105, 215), fill="white")       # the ship's top, drawn below instead
    for box in ((80, 0, 196, 8), (125, 0, 196, 19), (192, 0, 196, 90)):       # and the title's underside
        ImageDraw.Draw(ship).rectangle(box, fill="white")
    title.thumbnail((SIZE - 2, SIZE), Image.LANCZOS)
    ship.thumbnail((104, SIZE), Image.LANCZOS)
    image.paste(title, (1, 5))
    image.paste(ship, (13, SIZE - ship.height - 3))
    return image


def advance():
    """The game has no icon: Jazz from its main menu, played here without a window."""
    with tempfile.TemporaryDirectory() as folder:
        script = Path(folder, "script.txt")
        script.write_text("0 -\n")
        subprocess.run([HOME / "jjgba-recomp/build/ubuntu/jjgba", "--script", script, "--frames", "1301", "--pictures", folder, "--every", "1300",
                        JAZZ / "jazzpack/Jazz Jackrabbit (USA, Europe).gba"], check=True, stdout=subprocess.DEVNULL)
        picture = Image.open(Path(folder, "001300.ppm")).convert("RGBA")
    # Only the white disc is lit; around it the menu is darkened.
    side, blue = 94, picture.getpixel((2, 2))
    picture = picture.crop((115, 9, 115 + side, 9 + side)).resize((side * 4, side * 4), Image.NEAREST)
    disc = Image.new("L", picture.size)
    ImageDraw.Draw(disc).ellipse((4, 4, side * 4 - 5, side * 4 - 5), fill=255)
    picture.putalpha(disc)
    return on(Image.new("RGBA", (SIZE, SIZE), blue), picture.resize((SIZE - 6, SIZE - 6), Image.LANCZOS))


def card_picture(start, width, height):
    """A picture in the GameCube save file: 8 bits a pixel in tiles of 8x4, then 256 colours."""
    data = SAVE.read_bytes()[start:]
    colours = []
    for (value,) in struct.iter_unpack(">H", data[width * height:width * height + 512]):
        if value & 0x8000:
            colours.append(tuple((value >> shift & 31) * 255 // 31 for shift in (10, 5, 0)) + (255,))
        else:
            colours.append(tuple((value >> shift & 15) * 17 for shift in (8, 4, 0)) + ((value >> 12) * 255 // 7,))
    image = Image.new("RGBA", (width, height))
    for i in range(width * height):
        tile, inside = divmod(i, 32)
        row, column = divmod(tile, width // 8)
        image.putpixel((column * 8 + inside % 8, row * 4 + inside // 8), colours[data[i]])
    return image


def four_swords():
    """The icon the GameCube shows for the save: after the 64 bytes of the entry and the banner (96x32, 256 colours)."""
    return on(backdrop((95, 150, 90), (15, 50, 35)), card_picture(64 + 96 * 32 + 512, 32, 32), 4)


def four_swords_splash():
    """Captain's green wallpaper (5:4) made as wide as the TV, without the lines of text at the bottom.

    Its rays go on past the sides: a new pixel takes the colour where its ray leaves the picture, a bit darker further out, plus the grain of the cloth.
    """
    picture = Image.open(SPLASH / "fourswords-source.jpg").convert("RGB")
    wide, high = picture.size
    colour, smooth, smoother = (i.load() for i in (picture, picture.filter(ImageFilter.GaussianBlur(2)), picture.filter(ImageFilter.GaussianBlur(7))))
    middle_x, middle_y, top, bottom = 700, 640, 4, 1412             # where the rays start, and the rows that are kept
    inset, blend, grain = 10, 30, 55
    full = round((bottom - top) * 16 / 9)
    left = round((full - wide) / 2)
    image = Image.new("RGB", (full, bottom - top))
    image.paste(picture.crop((0, top, wide, bottom)), (left, 0))
    pixels = image.load()
    for x in [*range(-left, blend), *range(wide - blend, full - left)]:
        out = max(0, -x, x - wide + 1)
        light = 1 - .35 * min(1, out / 330)
        own = max(0, min(1, min(x, wide - 1 - x) / blend))         # the picture itself, near its edge
        scale = min(1, ((wide - 1 - inset - middle_x) if x > middle_x else (middle_x - inset)) / abs(x - middle_x))
        edge_x = int(middle_x + (x - middle_x) * scale)
        cloth_x = min(max(x, 0), wide - 1) if not out else -out % grain if x < 0 else wide - 1 - -out % grain
        for y in range(top, bottom):
            ray = smoother[edge_x, int(min(max(middle_y + (y - middle_y) * scale, inset), high - 1 - inset))]
            new = [r * light + c - s for r, c, s in zip(ray, colour[cloth_x, y], smooth[cloth_x, y])]
            if own:
                new = [c * own + n * (1 - own) for c, n in zip(colour[x, y], new)]
            pixels[x + left, y - top] = tuple(max(0, min(255, round(n))) for n in new)
    return image.resize((1920, 1080), Image.LANCZOS)


def four_swords_battle():
    """Captain's battle picture (2:1), cut at the sides: as near the middle as it can be with the logo on the right whole."""
    picture = Image.open(SPLASH / "fourswords-battle-source.jpg").convert("RGB")
    return picture.crop((128, 0, 1550, 800)).resize((1920, 1080), Image.LANCZOS)


SPLASHES = {"fourswords": four_swords_splash, "fourswords-battle": four_swords_battle}
ICONS = {"jazz": jazz1, "jj2": jazz2, "jj2christmas": christmas, "batterycheck": battery, "jj3": jazz3, "jjgba": advance,
         "fourswords": four_swords}

if __name__ == "__main__":
    to = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent
    for folder in ("icons", "splash"):
        (to / folder).mkdir(parents=True, exist_ok=True)
    for name, draw in ICONS.items():
        draw().convert("RGB").save(to / "icons" / f"{name}.png", optimize=True)
    for name, draw in SPLASHES.items():
        draw().save(to / "splash" / f"{name}.png", optimize=True)
