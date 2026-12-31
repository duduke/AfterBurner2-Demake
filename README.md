# Redline Strike

An original into-the-screen jet shooter for Game Boy Advance, Game Boy Color and the original Game Boy, with a separate engine built for each. Fly an F-14 through eight sectors of MiGs, Sukhois, bombers and ground targets, bring down five bosses, refuel in the air and land on a carrier.

![Gameplay: strike run, refueling, boss and landing; Advance on top, Color and original below](strike/docs/gameplay.gif)

![Eight sectors on Game Boy Advance](strike/docs/gba.png)

[See all eight sectors on Game Boy Color and Game Boy](strike/README.md#sectors)

## Build and play

You need Python 3 with numpy, scipy, numba and pillow, `espeak-ng`, `arm-none-eabi-gcc`, and [GBDK-2020 4.5.0](https://github.com/gbdk-2020/gbdk-2020/releases/tag/4.5.0).

```sh
git clone https://github.com/duduke/AfterBurner2-Demake.git
cd AfterBurner2-Demake/strike
make -j3 GBDK_HOME=/path/to/gbdk
```

This writes to `strike/build/`:

| File | For |
|---|---|
| `redline-strike.gba` | Game Boy Advance |
| `redline-strike.gbc` | Game Boy Color |
| `redline-strike.gb` | Game Boy |
| `music-converter.html` | putting your own music in any of the three |

Open a game in an emulator. All three run at close to 60 frames a second in mGBA and SameBoy. None has been tried on real hardware yet.

## Controls

| | Game Boy Advance | Game Boy Color / Game Boy |
|---|---|---|
| Steer | D-pad (Down climbs) | D-pad (Down climbs) |
| Guns / missiles | A / B | A / B |
| Afterburner | R | Select |
| Air brake | L | not available |
| Barrel roll | double-tap Left or Right | double-tap Left or Right |
| Pause | Start | Start |

## Learn more

- [Game guide](strike/README.md): missions, bosses, how each version works, measured speed and test tools.
- [Music converter](strike/converter/README.md): play with your own recordings or MIDI files.
