# Making the ported games run well on the TV

What was changed in Four Swords and the four Jazz games to make them faster on the LG G5 (webOS TV 10.3.1, Mali-G510, four cores at 1.4 GHz),
December 2026. All of it is in the games. Nothing in the TV's own configuration was changed.

| | Problem | What helped most | Result | Measured on |
| --- | --- | --- | --- | --- |
| **Four Swords** | 37 to 50 pictures a second in the story and the maiden scene | less work per picture, a build for the TV's processor | mostly 57 to 60, slowest ten seconds 54 | the TV |
| **Jazz 3** | 9 pictures a second in the menu | the graphics chip draws, not the processor | 26 in the menu, 13 to 20 in a level | the TV |
| **Jazz 1** | none seen, 120 at the start | link-time optimisation | 35% less processor time | a laptop |
| **Jazz 2** | a few slow seconds at the start | a shorter search for window messages | 54% less processor time | a laptop |
| **Jazz GBA** | none seen, 120 at the start | drawing a tile at a time | 26% less processor time | a laptop |

**The changes of Jazz 1, 2 and GBA, and Jazz 3's build for the TV's processor, haven't run on the TV yet.** Until then their gain there is unknown.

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
- **Loading goes on while the graphics chip is behind.** Before, everything stood still.

### Jazz 2

Each time the game asked for a window message, the Windows layer looked at all 2048 windows there can be, 1.7 MB of memory, some 2600 times a second. That
was 63% of all processor time. The build now makes room for 256. Tried in Jazz 3 as well: no gain, so not used there.

### Jazz GBA

Drawing the picture took 70% of the time. Tiles are now looked up once instead of for each dot, empty ones are left out, and lines without blending skip that step.
The compiler uses the processor's vectors for the rest. The ARM emulator runs this build slower, as it is slow at vectors: check on the TV.

## How it was measured

1. **A game that plays itself.** A script gives the same buttons each time, so old and new do the same work.
2. **A profile first**, to see which function takes the time. Guesses were wrong more than once, see the changes that gave nothing.
3. **Proof that nothing else changed.** The Jazz games gave the same pictures and sound, byte for byte, before and after. In Four Swords a few pictures in the rain differ, as
   they do between two runs of the same version.
4. **On the TV itself at the end.** A PC and an emulator say what costs less work, not how many pictures the TV gets.

Close other games before measuring: one left with Home keeps running. The TV's screen saver costs speed too, and made some early Four Swords numbers too low.
