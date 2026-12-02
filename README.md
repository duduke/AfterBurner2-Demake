# After Burner II for Game Boy

An unofficial, playable flight-combat demake for the original Game Boy (DMG) and Game Boy Color (CGB). Fly an F-14 from carrier launch through 23 stages, lock onto two enemies at once, and barrel-roll through incoming fire. The same ROM runs in monochrome or color, depending on the system.

![Side-by-side gameplay showing monochrome Game Boy on the left and Game Boy Color on the right](docs/gameplay.png)

## Build and play

You’ll need Git, Make, Python 3, and GBDK-2020. The commands use a Unix-style shell. [Download GBDK-2020 4.5.0](https://github.com/gbdk-2020/gbdk-2020/releases/tag/4.5.0)

1. Clone the repository and enter the project folder.

   ```sh
   git clone https://github.com/duduke/AfterBurner2-Demake.git
   cd AfterBurner2-Demake
   ```

2. Extract GBDK to `.tools/gbdk` so the compiler is at `.tools/gbdk/bin/lcc`. Run `make` from the project folder. If GBDK is already installed elsewhere, run `make GBDK_HOME=/path/to/gbdk`.
3. Open `build/afterburner.gb` in a Game Boy emulator or copy it to a compatible flash cartridge. Both DMG and CGB modes are tested in an emulator. Testing on original hardware is still pending.

## Controls

| Input | Action |
| --- | --- |
| Left / Right | Steer and bank |
| Down / Up | Pull back to climb / push forward to dive |
| Hold Select + Left or Right | Barrel roll once. Release the buttons before rolling again |
| Hold A | Fire the gun toward the reticle |
| B | Fire one missile per locked target, up to two |
| Start | Begin, pause, or resume |
| Title screen Up / Down | Cycle Easy, Normal, and Hard |
| Title screen Left / Right | Select and preview a music track |
| Game over Up / Down, then A or Start | Choose Continue or Restart |

## Your first flight

- Sweep the reticle over an enemy to lock on. The lock stays after you move away, so you can tag a second enemy and fire at both with B.
- A **WARN** indicator means a missile is inbound. Move away from the position it was launched at.
- Each combat stage ends once four or five enemy waves clear. Canyon stages are timed obstacle runs, while landings and refueling take about 15 seconds each. Continue replays the interrupted wave. [Stage guide](assets/stages.md)

## Roadmap

These are ideas for future versions, in rough priority order.

### Gameplay and presentation

- **Stage-specific enemy formations.** Give selected stages their own attack patterns, with distinct approaches and wave combinations.
- **Smoother scenery and aircraft scaling.** Add more gradual scenery transitions and intermediate enemy sizes as fighters approach or recede.
- **Soundtrack polish.** Refine the arrangements and balance music against weapon and warning sounds.

### New ways to play

- **Practice mode.** Replay unlocked stages to learn canyon routes, combat waves, and landing approaches.
- **Manual landings.** Offer an optional landing challenge where players control alignment and descent before touchdown.
- **Local high scores.** Keep best scores and ranks by difficulty on cartridges that support saving.

Test changes on original Game Boy and Game Boy Color hardware, with particular attention to frame pacing, sprite visibility, and audio balance.

## Run the emulator tests

```sh
python3 -m venv .tools/venv
.tools/venv/bin/python -m pip install pyboy==2.9.0 pillow==13.0.0
make test
```

The smoke test boots the built ROM in both modes and writes screenshots to `build/`. Run `make test-stages`, `make test-rolls`, or `make test-targeting` for focused checks. Run `make benchmark` for emulator performance measurements.

## Explore the project

| Where | What you’ll find |
| --- | --- |
| [Source](src/) | Gameplay, rendering, audio, and generated cartridge data |
| [Tools](tools/) | Asset generators, emulator tests, and benchmark scripts |
| [Stage guide](assets/stages.md) | All 23 stages and their environments |
| [Soundtrack notes](assets/music/README.md) | Music selection, arrangements, and how to regenerate them |
| [Development notes](docs/development-notes.md) | Gameplay details, graphics, ROM layout, and performance history |
