# Redline Strike

![Title screens on Game Boy Advance, Game Boy Color and Game Boy](docs/titles.png)

An original into-the-screen jet shooter with a separate, purpose-built engine for each of three consoles: Game Boy Advance, Game Boy Color and the original Game Boy. You fly an F-14 through eight sectors against MiGs, Sukhois, bombers, transports, ground targets and five bosses, with air refueling and carrier landings in between. The name, sectors, art, music and sound are made for this game.

## Sectors

Each version is drawn separately for its own screen. The pictures show sectors 1 to 4, then 5 to 8.

**Game Boy Advance**

![Eight sectors on Game Boy Advance: sea, desert, forest, city at night, ice, lava, clouds, enemy base](docs/gba.png)

**Game Boy Color**

![The same eight sectors on Game Boy Color](docs/gbc.png)

**Game Boy**

![The same eight sectors on the original Game Boy](docs/gb.png)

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
- **Strike runs** (sectors 2, 5 and 8). Fly over tanks, missile launchers, radar, fuel, flak and silos. Fly low to bring the reticle down to them. The more you hit, the bigger the bonus.
- **Bosses.** Large aircraft are shot down part by part: lock an engine, destroy it, move on to the next. Each part gives back missiles. Sector 1 ends with a sea-skimming ground-effect ship, 2 with an Il-76, 4 with an Su-47 ace, 6 with a Tu-95, and 8 with a Tu-160 followed by two aces.
- **Refueling** (after sectors 3 and 6). Hold the nose in the basket behind the tanker until the bar fills. You get missiles and a spare jet.
- **Carrier landing** (after sectors 4 and 8). Line up with the deck and keep the ball level with the line: too high, ease down; too low, climb. A clean trap gives a spare jet and points. Miss the wires and you go around once.

- **Losing the jet.** The hit that takes your last shield ends in one of three ways, picked at random: the F-14 burns and blows up in the air, goes down nose first trailing fire, or rolls all the way to the ground. Start skips ahead.

![The three endings: explosion, burning dive, roll; Advance on top, Color and original below](docs/losses.png)

Refueling and landing never cost a life.

![A strike run, refueling, a boss and a landing; Advance on top, Color and original below](docs/screens.png)

Pick the starting sector with the D-pad on the title screen. Sweep the reticle over fighters to lock up to three.

## Who you meet

| Sector | Name | Aircraft | Also |
|---|---|---|---|
| 1 | Open Water | MiG-21, MiG-23 | boss: ground-effect ship |
| 2 | Dust Devil | Su-25, MiG-23 | two strike runs; boss: Il-76 |
| 3 | Greenline | MiG-29, MiG-23, An-26 transports | then refueling |
| 4 | Neon Grid | MiG-29, Su-27 | boss: Su-47; then a carrier landing |
| 5 | Whiteout | MiG-31, Su-25, Tu-22M bombers | two strike runs |
| 6 | Fire Ridge | Su-27, MiG-31 | boss: Tu-95; then refueling |
| 7 | Above It All | Su-57, Su-27, Tu-22M bombers | |
| 8 | Black Gate | Su-57, Su-27 | two strike runs; bosses: Tu-160, two Su-47; then the last landing |

## Your own music

The game ships with its original soundtrack only. To play it with other music, open `build/music-converter.html` in a browser and add your own recordings or MIDI files; it writes a personal copy of any of the three games. Recordings play on all three: in 8-bit sound on Advance, and in 4-bit sound on Color and the original Game Boy. See [converter/README.md](converter/README.md).

## Build

Needs Python 3 with numpy, scipy, numba and pillow, `espeak-ng` (radio calls), `arm-none-eabi-gcc`, and [GBDK-2020 4.5.0](https://github.com/gbdk-2020/gbdk-2020/releases/tag/4.5.0).

```sh
cd strike
make -j3 GBDK_HOME=/path/to/gbdk
```

This writes `build/redline-strike.gba`, `.gbc` and `.gb`, and `build/music-converter.html`. A clean build takes under a minute on four cores.

## How each version works

**Game Boy Advance.** The world is drawn level into a mode 4 page by ARM code in fast RAM, and the background affine unit then rotates it, which gives a truly tilting horizon and full 360 degree rolls. Fighters, scenery and smoke are hardware-scaled sprites. HBlank DMA re-seats the background on every line, which bends the whole picture for blast shock rings and heat shimmer. The sun, lens ghosts and weather are additive or scaled sprites. When a frame gets crowded, decoration is dropped before speed. Music is 31.5 kHz PCM streamed from the cartridge; effects are mixed separately.

**Game Boy Color.** Every sector is a pre-rendered loop at several bank and roll angles (4 MB cartridge). Up to 188 tiles a picture are streamed during VBlank and HBlank while the game logic runs in parallel; a scanline interrupt chains the jet's transfer into the ground's, so the ground does not wait for the wings. Palettes move the light through eight steps in each sector. A new aircraft type is loaded between waves in a single VBlank.

**Game Boy.** An interrupt in every HBlank rewrites both scroll registers and the palette, which turns a small tile pattern into a full-screen perspective floor. The horizon tilts with double-buffered strips, and a barrel roll switches to pre-rotated full-screen pictures copied during HBlank, so the world turns through 360 degrees (1 MB cartridge). New aircraft types are loaded between waves, eight tiles a frame, without a pause. The floor is driven from the VBlank interrupt, so it keeps moving at the full refresh rate even when a crowded frame runs long.

## Measured speed

The built-in autopilot, measured in mGBA (Advance) and SameBoy (Color and original), in 5 second windows on the 8-bit machines and 10 second windows on the Advance. The screens refresh 59.7 times a second.

| | Game updates per second | Notes |
|---|---|---|
| Game Boy Advance | 59.6 to 59.7, all sectors | includes strike runs, bosses, refueling and landing |
| Game Boy Color | 57.5 to 59.7, all sectors | lowest during the carrier landing; jet and enemies move at this rate; the ground picture itself changes about 38 to 58 times a second under constant weaving |
| Game Boy | 56.2 to 59.7, all sectors | lowest in the final boss fight; the floor always scrolls at 59.7 |

None of the three has been tried on real hardware yet.

## Test tools

`tools/bench_gba.py` and `tools/bench_gb.py` play the ROM and report frame pacing; `tools/try_gba.sh` and `tools/try_gb.py` run scripted input and make contact sheets; `tools/prof_gb.py` profiles by function. They need the small headless runners `tools/mgba_run.c` (libmgba) and `tools/sb_run.c` (SameBoy) compiled; point `MGBA_RUN` and `GB_RUN` at them. PyBoy is not accurate enough for the original Game Boy's scanline timing.
