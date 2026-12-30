#!/usr/bin/env python3
"""Draw the launcher icons of the Jazz games from Captain's own copies. Usage: icons.py [OUTPUT_FOLDER]   (default: icons/ here)

The pictures belong to the makers of the games: keep them in this private repository.
"""
import io
import random
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw

HOME = Path(__file__).resolve().parents[2]
JAZZ = HOME / "openjazz"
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
    """A square that is lighter in the middle."""
    image = Image.new("RGBA", (SIZE, SIZE))
    for y in range(SIZE):
        for x in range(SIZE):
            far = min(1, ((x - SIZE / 2) ** 2 + (y - SIZE / 2) ** 2) ** .5 / (SIZE * .68))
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
    for _ in range(34):
        x, y, r = dice.randrange(SIZE), dice.randrange(SIZE - 14), dice.choice((2, 2, 4))
        draw.rectangle((x, y, x + r - 1, y + r - 1), fill="white")
    draw.ellipse((-30, 108, 90, 170), fill=(225, 235, 250))
    draw.ellipse((40, 112, 170, 170), fill="white")
    return on(image, program_icon(JAZZ / "games/jj2-christmas/Jazz2.exe"), 2)


def battery():
    return on(backdrop((70, 150, 170), (10, 40, 65)), program_icon(JAZZ / "games/battery-check/Battery.exe"), 2)


def jazz3():
    """The logo that came with the game, without the line of text under it."""
    logo = Image.open(JAZZ / "games/jj3/Help/logo.bmp").convert("RGB")
    image = Image.new("RGBA", (SIZE, SIZE), "white")
    title, ship = logo.crop((90, 4, 484, 219)), logo.crop((3, 160, 199, 250))
    ImageDraw.Draw(title).rectangle((0, 156, 105, 215), fill="white")       # the ship's top, drawn below instead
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
    picture = picture.crop((115, 0, 217, 102))
    return picture.resize((408, 408), Image.NEAREST).resize((SIZE, SIZE), Image.LANCZOS)


ICONS = {"jazz": jazz1, "jj2": jazz2, "jj2christmas": christmas, "batterycheck": battery, "jj3": jazz3, "jjgba": advance}

if __name__ == "__main__":
    to = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "icons"
    to.mkdir(parents=True, exist_ok=True)
    for name, draw in ICONS.items():
        draw().convert("RGB").save(to / f"{name}.png", optimize=True)
