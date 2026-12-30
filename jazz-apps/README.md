# Jazz games and Four Swords on the TV, with their original icons

For Captain's own TV only. The packages and icons contain parts of the games: never publish them, and keep this repository private.

| Name | Icon |
|---|---|
| `jazz` | the icon that came with the GOG copy of the first game |
| `jj2` | the icon in `Jazz2_NonPlus.exe` |
| `jj2christmas` | the icon in its `Jazz2.exe` (the same head as `jj2`), in the snow |
| `batterycheck` | the icon in `Battery.exe` |
| `jj3` | the logo in its `Help` folder; its own icon is only 32x32 |
| `jjgba` | Jazz from the main menu, as a Game Boy Advance game has no icon |
| `fourswords` | the memory card icon in its save file, and the green picture in `splash/` as splash screen, widened to fill the screen |
| `fourswords-rupees` | the icon Four Swords is built with, and the same splash screen |

The home screen draws an icon at 115 pixels on a rounded tile of 126, and fills the rest with `iconColor` from `appinfo.json`. Without that colour the
icon is a square on the tile. `install.py` takes the colour of the icon's corner, so the whole edge of an icon should have that colour.
The home screen also remembers a picture by its file name, so `install.py` puts a part of the icon's checksum in that name.

```sh
python3 -I jazz-apps/icons.py                  # draw icons/ and splash/ again from the games (needs Pillow)
python3 -I jazz-apps/install.py --dry-run      # only try to make the packages
python3 -I jazz-apps/install.py jj2 jj3        # install these; without a name, all seven, one at a time
python3 -I jazz-apps/install.py fourswords-rupees   # Four Swords with its other icon
python3 -I jazz-apps/install.py fourswords --battle # Four Swords with the battle picture as splash screen
```

`install.py` takes the `.ipk` files as they were built, changes only `icon.png` and `iconColor` (and the splash screen of Four Swords), and checks every file on the TV afterwards. It stops when the
game is running. A missing `jj2-christmas` or `battery-check` folder is copied to `jazz/` on the USB stick. Saves in `jazz/saves/` are left alone.

The packages come from `private/usb-webos/` in Four Swords, and for Battery Check and Christmas from `make NAME TARGET=webos` in `jj2-recomp`.
After installing a package any other way, the plain icon is back: run `install.py` again.
