#!/usr/bin/env python3
"""Install the Jazz games and Four Swords on the TV with their original icons. Usage: install.py [NAME ...]   (--dry-run only makes the packages)

Names: jazz jj2 jj2christmas batterycheck jj3 jjgba fourswords; without one, all of them, one at a time.
fourswords-rupees is Four Swords with the icon it was built with. --battle gives it the other splash screen.
Takes the packages as built, changes only the icon and the splash screen, and copies a game to the USB stick when it isn't there yet.
"""
import hashlib
import io
import json
import shlex
import subprocess
import sys
import tarfile
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
HOME = HERE.parents[1]
USB = HOME / "4swd-nx-android/Four-Swords-Adventures-Reunited/private/usb-webos"
BUILT = USB / "jazz"
JJ2 = HOME / "jj2-recomp"
GAMES = HOME / "openjazz/games"
STICK = "/tmp/usb/sda/sda"
APPS = "/media/developer/apps/usr/palm/applications"
UPLOAD = "/media/developer/temp/jazz-install.ipk"      # not /tmp: that is the TV's memory
FOUR_SWORDS = ("org.reunited.fourswords", USB / "four-swords/four-swords.ipk", "four-swords/game.ciso", None)
# name: (app, package, game on the stick, where to copy it from if it is missing)
PACKAGES = {
    "jazz": ("org.jazzrecompiled.jazz", BUILT / "org.jazzrecompiled.jazz_1.3.0_arm.ipk", "jazz/jj1", None),
    "jj2": ("org.jazzrecompiled.jj2", BUILT / "org.jazzrecompiled.jj2_1.0.0_arm.ipk", "jazz/jj2", None),
    "jj2christmas": ("org.jazzrecompiled.jj2christmas", JJ2 / "build-jj2-christmas/webos/package/org.jazzrecompiled.jj2christmas_1.0.0_arm.ipk", "jazz/jj2-christmas", GAMES / "jj2-christmas"),
    "batterycheck": ("org.jazzrecompiled.batterycheck", JJ2 / "build-battery-check/webos/package/org.jazzrecompiled.batterycheck_1.0.0_arm.ipk", "jazz/battery-check", GAMES / "battery-check"),
    "jj3": ("org.jazzrecompiled.jj3", BUILT / "org.jazzrecompiled.jj3_1.0.0_arm.ipk", "jazz/jj3", None),
    "jjgba": ("org.jazzrecompiled.jjgba", BUILT / "org.jazzrecompiled.jjgba_1.0.0_arm.ipk", "jazz/jjgba.gba", None),
    "fourswords": FOUR_SWORDS,
    "fourswords-rupees": FOUR_SWORDS,
}


def tv(command, **options):
    return subprocess.run(["ssh", "-o", "BatchMode=yes", "-o", "LogLevel=ERROR", "tvtje", command], check=True, stdout=subprocess.PIPE, **options).stdout


def with_pictures(package, icon, splash):
    """The same package with another icon.png, a splash screen if there is one, and the icon's edge colour for the rounded tile around it. Returns it and the checksum of each file in it."""
    parts, at, sums = package.read_bytes(), 8, {}
    icon_name = f"icon-{hashlib.sha256(icon).hexdigest()[:8]}.png"      # the home screen keeps showing the old picture under an old name
    result = io.BytesIO()
    result.write(parts[:8])
    while at < len(parts):
        head, size = parts[at:at + 60], int(parts[at + 48:at + 58])
        content = parts[at + 60:at + 60 + size]
        at += 60 + size + size % 2
        if head.startswith(b"data.tar.gz"):
            new = io.BytesIO()
            with tarfile.open(fileobj=io.BytesIO(content)) as old, tarfile.open(fileobj=new, mode="w:gz", format=tarfile.GNU_FORMAT) as out:
                def add(item, data):
                    item.size = len(data)
                    out.addfile(item, io.BytesIO(data))
                    if "/applications/" in item.name:
                        sums[item.name.rsplit("/", 1)[1]] = hashlib.sha256(data).hexdigest()

                for item in old:
                    if not item.isfile():
                        out.addfile(item)
                        continue
                    data = old.extractfile(item).read()
                    if item.name.endswith("/icon.png"):
                        data = icon
                        item.name = item.name.replace("icon.png", icon_name)
                    if item.name.endswith("/appinfo.json"):
                        edge = "#%02x%02x%02x" % Image.open(io.BytesIO(icon)).convert("RGB").getpixel((0, 0))
                        extra = {"icon": icon_name, "largeIcon": icon_name, "iconColor": edge} | ({"splashBackground": "splash.png"} if splash else {})
                        data = json.dumps(json.loads(data) | extra, indent=1).encode()
                    if splash and item.name.endswith("/appinfo.json"):
                        picture = tarfile.TarInfo(item.name.replace("appinfo.json", "splash.png"))
                        picture.mode = 0o644
                        add(picture, splash)
                    add(item, data)
            content = new.getvalue()
        result.write(head[:48] + f"{len(content):<10}".encode() + head[58:] + content + b"\n" * (len(content) % 2))
    return result.getvalue(), sums


def copy_game(folder, source):
    there = f"{STICK}/{folder}"
    if tv(f"test -e {there} && echo yes || true").strip():
        return
    if source is None:
        raise SystemExit(f"{there} is missing: copy that game to the stick first")
    print(f"  copying {folder} to the stick")
    part = f"{there}.part"
    pack = subprocess.Popen(["tar", "-C", str(source), "-cf", "-", "."], stdout=subprocess.PIPE)
    tv(f"mkdir -p {part} && tar -xof - -C {part}", stdin=pack.stdout)
    if pack.wait():
        raise SystemExit("tar failed")
    sums = "".join(f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.relative_to(source)}\n" for f in sorted(source.rglob("*")) if f.is_file())
    tv(f"cd {part} && sha256sum -c - >/dev/null && sync && mv {part} {there}", input=sums.encode())


def install(app, package, sums):
    if tv(f"ls -l /proc/[0-9]*/exe 2>/dev/null | grep -F '/{app}/' || true").strip():
        raise SystemExit(f"{app} is running on the TV: close it first")
    tv(f"mkdir -p {UPLOAD.rsplit('/', 1)[0]} && cat > {UPLOAD}", input=package)
    try:
        if tv(f"sha256sum {UPLOAD}").split()[0].decode() != hashlib.sha256(package).hexdigest():
            raise SystemExit("the package arrived damaged")
        payload = f'{{"id":"{app}","ipkUrl":"{UPLOAD}","subscribe":true}}'
        call = subprocess.Popen(["ssh", "-tt", "-o", "BatchMode=yes", "-o", "LogLevel=ERROR", "tvtje",
                                 "luna-send -w 60000 -i luna://com.webos.appInstallService/dev/install " + shlex.quote(payload)],
                                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, text=True)
        last = ""
        for line in call.stdout:
            last = line.strip() or last
            low = line.lower().replace(" ", "")
            if '"state":"installed"' in low or "failed" in low or '"returnvalue":false' in low:
                break
        call.terminate()
        call.wait()
    finally:
        tv(f"rm -f {UPLOAD}")
    listing = "".join(f"{value}  {name}\n" for name, value in sums.items())
    check = subprocess.run(["ssh", "-o", "BatchMode=yes", "-o", "LogLevel=ERROR", "tvtje", f"cd {APPS}/{app} && sha256sum -c -"], input=listing.encode(), capture_output=True)
    if check.returncode:
        # webOS may rewrite appinfo.json, so name what differs and let the reader judge.
        print("  differs:", check.stdout.decode().strip().replace("\n", "; "), check.stderr.decode().strip(), "| installer said:", last)
    else:
        print("  installed, every file as sent")


def main():
    names = [a for a in sys.argv[1:] if not a.startswith("--")] or [n for n in PACKAGES if n != "fourswords-rupees"]
    for name in names:
        app, package, game, source = PACKAGES[name]
        splash = HERE / "splash" / (name.split("-")[0] + ("-battle.png" if "--battle" in sys.argv else ".png"))
        print(app, flush=True)
        data, sums = with_pictures(package, (HERE / "icons" / f"{name}.png").read_bytes(), splash.read_bytes() if splash.exists() else None)
        if "--dry-run" in sys.argv:
            print("  ", len(data), "bytes:", ", ".join(sums))
            continue
        copy_game(game, source)
        install(app, data, sums)


if __name__ == "__main__":
    main()
