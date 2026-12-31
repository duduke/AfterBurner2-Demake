# Redline Strike

An original into-the-screen jet shooter with a separate, purpose-built engine for each of three consoles: Game Boy Advance, Game Boy Color and the original Game Boy. You fly an F-14 against MiGs and Sukhois through eight sectors. The name, sectors, art, music and sound are made for this game; nothing is taken from another game, and it shares no code or data with the rest of this repository.

![Three sectors on Game Boy Advance, Game Boy Color and Game Boy](docs/screens.png)

## Controls

| | Game Boy Advance | Game Boy Color / Game Boy |
|---|---|---|
| Steer | D-pad (Down climbs) | D-pad (Down climbs) |
| Guns | A | A |
| Missile at a locked target | B | B |
| Afterburner | R | Select |
| Air brake | L | not available |
| Barrel roll (dodges missiles) | double-tap Left or Right | double-tap Left or Right |
| Pause | Start | Start |

- **CHECK SIX!** An enemy is on your tail. Roll (or brake, on the Advance) and it overshoots into your sights. Ignore it and it fires.
- **LOW PASS** (Advance only). A run of obstacles stands in your path. Weave between them, or roll through. Near misses score.

Pick the starting sector with the D-pad on the title screen. Sweep the reticle over fighters to lock up to three.

## Your own music

The game ships with its original soundtrack only. To play it with other music, open `build/music-converter.html` in a browser and add your own recordings or MIDI files; it writes a personal copy of any of the three games. See [converter/README.md](converter/README.md).

## Build

Needs Python 3 with numpy, scipy, numba and pillow, `espeak-ng` (radio calls), `arm-none-eabi-gcc`, and [GBDK-2020 4.5.0](https://github.com/gbdk-2020/gbdk-2020/releases/tag/4.5.0).

```sh
cd strike
make -j3 GBDK_HOME=/path/to/gbdk
```

This writes `build/redline-strike.gba`, `.gbc` and `.gb`, and `build/music-converter.html`. A clean build takes under a minute on four cores.

## How each version works

**Game Boy Advance.** The world is drawn level into a mode 4 page by ARM code in fast RAM, and the background affine unit then rotates it, which gives a truly tilting horizon and full 360 degree rolls. Fighters, scenery and smoke are hardware-scaled sprites. HBlank DMA re-seats the background on every line, which bends the whole picture for blast shock rings and heat shimmer. The sun, lens ghosts and weather are additive or scaled sprites. When a frame gets crowded, decoration is dropped before speed. Music is 31.5 kHz PCM streamed from the cartridge; effects are mixed separately.

**Game Boy Color.** Every sector is a pre-rendered loop at several bank and roll angles (4 MB cartridge). Up to 188 tiles a picture are streamed during VBlank and HBlank while the game logic runs in parallel; a scanline interrupt chains the jet's transfer into the ground's, so the ground does not wait for the wings. Palettes move the light through eight steps in each sector.

**Game Boy.** An interrupt in every HBlank rewrites both scroll registers and the palette, which turns a small tile pattern into a full-screen perspective floor. The horizon tilts with double-buffered strips, and a barrel roll switches to pre-rotated full-screen pictures copied during HBlank, so the world turns through 360 degrees (1 MB cartridge). The floor is driven from the VBlank interrupt, so it keeps moving at the full refresh rate even when a crowded frame runs long.

## Measured speed

The built-in autopilot, measured in mGBA (Advance) and SameBoy (Color and original), in 5 second windows on the 8-bit machines and 10 second windows on the Advance. The screens refresh 59.7 times a second.

| | Game updates per second | Notes |
|---|---|---|
| Game Boy Advance | 59.1 to 59.7 | runs starting at sectors 1, 3, 5 and 7 |
| Game Boy Color | 59.3 to 59.7, all sectors | jet and enemies move at this rate; the ground picture itself changes about 41 to 54 times a second under constant weaving |
| Game Boy | 57.9 to 59.7, all sectors | the floor always scrolls at 59.7 |

None of the three has been tried on real hardware yet.

## Test tools

`tools/bench_gba.py` and `tools/bench_gb.py` play the ROM and report frame pacing; `tools/try_gba.sh` and `tools/try_gb.py` run scripted input and make contact sheets; `tools/prof_gb.py` profiles by function. They need the small headless runners `tools/mgba_run.c` (libmgba) and `tools/sb_run.c` (SameBoy) compiled; point `MGBA_RUN` and `GB_RUN` at them. PyBoy is not accurate enough for the original Game Boy's scanline timing.
