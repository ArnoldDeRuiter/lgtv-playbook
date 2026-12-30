# Making the ported games run well on the TV

What was changed in Four Swords and the four Jazz games to make them faster on the LG G5 (webOS TV 10.3.1, Mali-G510, four cores at 1.4 GHz),
December 2026. All of it is in the games. Nothing in the TV's own configuration was changed.

| | Problem | What helped most | Result | Measured on |
| --- | --- | --- | --- | --- |
| **Four Swords** | 37 to 50 pictures a second in the story and the maiden scene | less work per picture, a build for the TV's processor | mostly 57 to 60, slowest ten seconds 54 | the TV |
| **Jazz 3** | 9 pictures a second in the menu, 13 in a level | the graphics chip draws, and faster translated code | about 50 in the menu, 32 to 49 in a level | the TV |
| **Jazz 1** | none seen, 120 at the start | link-time optimisation | still 120, with 80% of a core instead of 97% | the TV |
| **Jazz 2** | a few slow seconds at the start | a shorter search for window messages, a fixed address | still 120, with about 45% of a core instead of 62% | the TV |
| **Jazz GBA** | none seen, 120 at the start | drawing a tile at a time | still 120, with 15% of a core instead of 21% | the TV |

## For all five: build for the TV's own processor

The webOS toolchain builds for a Cortex-A9 of 2007 unless told otherwise. The G5 has far newer cores. The games now ask for a Cortex-A53, which newer
LG TVs can run, and tune for a Cortex-A76:

```
-mcpu=cortex-a53 -mtune=cortex-a76 -mfpu=auto -ffp-contract=off
```

- `-ffp-contract=off` keeps sums the same as before, to the last bit.
- Such a build doesn't start on TVs with an older processor. The Jazz games have `-DWEBOS_CPU=cortex-a9` for those.
- Where: `translated/webos.cmake` in Four Swords, `cmake/targets/webos.cmake` in the Jazz repos.
- Don't expect much from this alone: about 7% for Four Swords in an emulator, nothing measurable for Jazz 1 and 2 there.

## Cheaper memory access

A translated game reads and writes the old machine's memory all the time, so every step there counts.

| | |
| --- | --- |
| Four Swords | The console's memory sits at a fixed address (`0x40000000`) and one test decides if an access is plain memory. Story text: 44 to 53 pictures a second |
| Jazz 1 | Each byte asked in a function call if it was video memory, 3.9 billion times in 66 seconds of the game. Link-time optimisation removes the call |
| Jazz 2 and 3 | Had this already: a game address is the TV's own address, nothing to add (`RECOMP_FLAT_MEMORY`) |
| Jazz GBA | Tried and dropped: no gain |

## Faster translated code (Jazz 3, partly Jazz 2)

Jazz 3 is held back by one processor core. The same six seconds of the village level, played by a script on the TV:

| Change, each on top of the one before | Seconds |
| --- | --- |
| Before | 60.7 |
| Pieces of a function jump straight to each other, memory values may stay in a register, more optimisation, a fixed address | 32.6 to 34.0 |
| The old processor's registers together in memory, each in 8 bytes of its own | 26.2 to 28.4 |

- **A fixed address.** A position-independent program (`-pie`) on 32-bit ARM looks up the address of every variable first. The games now load at a fixed high address. Jazz 2 has this too.
- **Registers apart.** Written one by one and then read two or four at once, the processor has to wait each time. The compiler does that by itself with neighbours. Putting them together
  without space between them made the game *slower*, 37 to 39 seconds. `-fno-tree-slp-vectorize` and 8 bytes each prevent it.
- The same compiler flags gave nothing in Four Swords.
- Details: `docs/decisions.md`, section 26, in `jj3-recomp`.

## The graphics chip

- **Jazz 3** draws in 3D and did so on the processor. `OpenGL=on` is now the default on the TV: [`jazz3-graphics-chip.md`](jazz3-graphics-chip.md).
- **Four Swords** always used the graphics chip. **Detail: Fast** draws at the GameCube's own resolution and takes load off it.
- **Jazz 1, 2 and GBA** draw a small 2D picture on the processor, and SDL scales it up, on the graphics chip where there is one.

## Per game

### Four Swords (`webos` branch)

- **Fewer checks while drawing.** The game sends its drawing in pieces of 32 bytes, and each was followed by a full check. Now that waits while a large
  draw is still coming in.
- **Clouds outside the picture are skipped**, on webOS only. A line `clouds original` in `choices.txt` on the stick turns that off.
- **Map tiles outside the picture are skipped.** Halved that work on a PC, gave nothing measurable in the maiden scene on the TV.
- **The flickering title** was no speed problem but a result of one: a GBA that answered late was taken for unplugged, and a drawing step was left out.
- **Rounding colours** went through a slow function of the TV's old math library, 20% of the thread that prepares points. One instruction does the same: 23% less work there,
  no more pictures a second.
- **Loading goes on while the graphics chip is behind.** Before, everything stood still.

### Jazz 2

Each time the game asked for a window message, the Windows layer looked at all 2048 windows there can be, 1.7 MB of memory, some 2600 times a second. That
was 63% of all processor time. The build now makes room for 256. Tried in Jazz 3 as well: no gain, so not used there.

### Jazz 1

Each time it was closed it left a file of 250 MB on the TV: closing the window while the graphics driver still showed the last picture crashed it. It now ends without closing the window itself.

### Jazz GBA

Drawing the picture took 70% of the time. Tiles are now looked up once instead of for each dot, empty ones are left out, and lines without blending skip that step.
The compiler uses the processor's vectors for the rest. The ARM emulator runs this build slower, as it is slow at vectors, but the TV doesn't.

## How it was measured

1. **A game that plays itself.** A script gives the same buttons each time, so old and new do the same work.
2. **A profile first**, to see which function takes the time. Guesses were wrong more than once, see the changes that gave nothing.
3. **Proof that nothing else changed.** The Jazz games gave the same pictures and sound, byte for byte, before and after. In Four Swords a few pictures in the rain differ, as
   they do between two runs of the same version.
4. **On the TV itself at the end.** A PC and an emulator say what costs less work, not how many pictures the TV gets.

### Careful on the TV itself

**The TV restarted by itself once during these tests** (2026-12-30, about 01:45). It gave `cpuAbnormal` as the reason: its watchdog found the system not answering. It came back normally.
At that time a game ran with raised priority (`renice`) and large files were in `/tmp`, which is memory on the TV. One of those, or both, is the likely cause. So:

- Never raise a program's priority.
- Put test files in `/media/developer`, not `/tmp`.
- Run one test at a time, and look at `MemAvailable` in `/proc/meminfo` first.

After a restart, start each game once in the normal way before testing with a wrapper script: only the installed program itself may ask Homebrew Channel for the USB stick.

Close other games before measuring: one left with Home keeps running. The TV's screen saver costs speed too, and made some early Four Swords numbers too low.
