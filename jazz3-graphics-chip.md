# Jazz Jackrabbit 3: drawing with the TV's graphics chip

Done on 2026-12-29 on the LG G5 (webOS TV 10.3.1, Mali-G510, four cores at 1.4 GHz). This is a setting of the game, not of the TV: nothing in
the TV's own configuration was changed.

## What was wrong

Jazz 3 stuttered in its title menu. The game can draw in two ways, and it used the slow one:

| | Who draws | On this TV |
| --- | --- | --- |
| `OpenGL=off` | the processor, every pixel (Unreal's software renderer) | stutters in the menu |
| `OpenGL=on` | the graphics chip, through OpenGL ES | smooth, and the sky has no dot pattern |

Almost all of the game runs in one thread, so three of the four cores can't help it. Measured in the menu, that thread used 78% of a core with
the software renderer and 91% with OpenGL. So OpenGL is not less work for the processor. No frame rate was measured: that it is smooth is what
it looked like on the TV. Heavier levels haven't been checked.
Four Swords was also still running in the background during these measurements, so the numbers alone may be lower.

## What was changed

In the `jj3-recomp` repo, `runtime/fixes.c`: `OpenGL` is on by default in the webOS build (commit `947814a`). Other systems keep it off.

The game writes its settings to the USB stick at the first start and keeps what is there, so the file that existed was changed by hand:

```sh
ssh tvtje "sed -i 's/^OpenGL=off/OpenGL=on/' /tmp/usb/sda/sda/jazz/saves/jj3/fixes.ini"
```

## Turning it off or on

- **In the game:** the remote's red button opens the menu with this setting. It counts from the next start.
- **By hand:** change `OpenGL=` in `jazz/saves/jj3/fixes.ini` on the stick.

## Is it in use?

After a start, the game's log names the chip:

```sh
ssh tvtje "grep GL_RENDERER /tmp/usb/sda/sda/jazz/saves/jj3/System/JAZZ3D.log"    # Mali-G510
```

No such line means the software renderer was used.

## The TV's own SDL

All five games (Four Swords and the four Jazz games) first quit at once. They carried the SDL library of the webOS toolchain, which can't open
a window on the TV. They now use the TV's own, `/usr/lib/libSDL2-2.0.so.0` (2.0.14), so a package for this TV should not bring that one along.
