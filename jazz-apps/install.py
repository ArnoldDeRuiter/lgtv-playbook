#!/usr/bin/env python3
"""Install the Jazz games on the TV with their original icons. Usage: install.py [NAME ...]   (--dry-run only makes the packages)

Names: jazz jj2 jj2christmas batterycheck jj3 jjgba; without one, all of them, one at a time.
Takes the packages as built, changes only the icon, and copies a game to the USB stick when it isn't there yet.
"""
import hashlib
import io
import shlex
import subprocess
import sys
import tarfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
HOME = HERE.parents[1]
BUILT = HOME / "4swd-nx-android/Four-Swords-Adventures-Reunited/private/usb-webos/jazz"
JJ2 = HOME / "jj2-recomp"
GAMES = HOME / "openjazz/games"
STICK = "/tmp/usb/sda/sda"
APPS = "/media/developer/apps/usr/palm/applications"
UPLOAD = "/media/developer/temp/jazz-install.ipk"      # not /tmp: that is the TV's memory
# name: (package, folder on the stick, where to copy it from if it is missing)
PACKAGES = {
    "jazz": (BUILT / "org.jazzrecompiled.jazz_1.3.0_arm.ipk", "jj1", None),
    "jj2": (BUILT / "org.jazzrecompiled.jj2_1.0.0_arm.ipk", "jj2", None),
    "jj2christmas": (JJ2 / "build-jj2-christmas/webos/package/org.jazzrecompiled.jj2christmas_1.0.0_arm.ipk", "jj2-christmas", GAMES / "jj2-christmas"),
    "batterycheck": (JJ2 / "build-battery-check/webos/package/org.jazzrecompiled.batterycheck_1.0.0_arm.ipk", "battery-check", GAMES / "battery-check"),
    "jj3": (BUILT / "org.jazzrecompiled.jj3_1.0.0_arm.ipk", "jj3", None),
    "jjgba": (BUILT / "org.jazzrecompiled.jjgba_1.0.0_arm.ipk", "jjgba.gba", None),
}


def tv(command, **options):
    return subprocess.run(["ssh", "-o", "BatchMode=yes", "-o", "LogLevel=ERROR", "tvtje", command], check=True, stdout=subprocess.PIPE, **options).stdout


def with_icon(package, icon):
    """The same package with another icon.png. Returns it and the checksum of each file in it."""
    parts, at, sums = package.read_bytes(), 8, {}
    result = io.BytesIO()
    result.write(parts[:8])
    while at < len(parts):
        head, size = parts[at:at + 60], int(parts[at + 48:at + 58])
        content = parts[at + 60:at + 60 + size]
        at += 60 + size + size % 2
        if head.startswith(b"data.tar.gz"):
            new = io.BytesIO()
            with tarfile.open(fileobj=io.BytesIO(content)) as old, tarfile.open(fileobj=new, mode="w:gz", format=tarfile.GNU_FORMAT) as out:
                for item in old:
                    data = old.extractfile(item).read() if item.isfile() else None
                    if item.name.endswith("/icon.png"):
                        data = icon
                        item.size = len(data)
                    out.addfile(item, io.BytesIO(data) if data is not None else None)
                    if data is not None and "/applications/" in item.name:
                        sums[item.name.rsplit("/", 1)[1]] = hashlib.sha256(data).hexdigest()
            content = new.getvalue()
        result.write(head[:48] + f"{len(content):<10}".encode() + head[58:] + content + b"\n" * (len(content) % 2))
    return result.getvalue(), sums


def copy_game(folder, source):
    there = f"{STICK}/jazz/{folder}"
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
    names = [a for a in sys.argv[1:] if a != "--dry-run"] or list(PACKAGES)
    for name in names:
        package, game, source = PACKAGES[name]
        app = package.name.split("_")[0]
        print(app, flush=True)
        data, sums = with_icon(package, (HERE / "icons" / f"{name}.png").read_bytes())
        if "--dry-run" in sys.argv:
            print("  ", len(data), "bytes:", ", ".join(sums))
            continue
        copy_game(game, source)
        install(app, data, sums)


if __name__ == "__main__":
    main()
