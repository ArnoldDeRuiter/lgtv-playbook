# Jazz Jackrabbit 3: drawing with the TV's graphics chip

Done on 2026-12-29 on the LG G5 (webOS TV 10.3.1, Mali-G510, four cores at 1.4 GHz). This is a setting of the game, not of the TV: nothing in
the TV's own configuration was changed.

## What was wrong

Jazz 3 stuttered in its title menu. The game can draw in two ways, and it used the slow one:

| | Who draws | On this TV |
| --- | --- | --- |
| `OpenGL=off` | the processor, every pixel (Unreal's software renderer) | 9 frames a second in the menu |
| `OpenGL=on` | the graphics chip, through OpenGL ES | 26 frames a second in the menu, and the sky has no dot pattern |

**Later the same night the game's own code became about twice as fast**, and the menu now runs at about 50 and a level at 32 to 49: [`game-performance.md`](game-performance.md). The numbers below are from before that.

Measured on the TV with no other game running, 10 seconds each:

| | Frames a second | Slowest frame |
| --- | --- | --- |
| Title menu, software | 9 | 234 ms |
| Title menu, graphics chip | 26 | 51 ms |
| First level (`jvillage`), software | 13 | 177 ms |
| First level (`jvillage`), graphics chip | 13 to 20 | 92 ms |

So it is much better, but not fluid, least of all in a level. Almost all of the game runs in one thread, and that one keeps a core over 90% busy
either way: the processor is the limit now, not the drawing. A lower resolution would not help much with the graphics chip.

The other games for comparison, at their start: Four Swords 60, Jazz 1, Jazz 2 and Jazz GBA 120, which is the TV's own rate.

A game left with Home keeps running, so that you can switch back to it. It also keeps using the processor: Four Swords in the background took most of a
core. Close it before playing Jazz 3.

## What was changed

In the `jj3-recomp` repo, `runtime/fixes.c`: `OpenGL` is on by default in the webOS build (commit `947814a`). Other systems keep it off.

The game writes its settings to the USB stick at the first start and keeps what is there, so the file that existed was changed by hand:

```sh
ssh tvtje "sed -i 's/^OpenGL=off/OpenGL=on/' /tmp/usb/sda/sda/jazz/saves/jj3/fixes.ini"
```

## Turning it off or on

- **In the game:** channel up on the remote opens the menu with this setting, in the title menu; in a level it jumps. It counts from the next start.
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
