# After Burner II — Game Boy demake prototype

A native, playable flight/combat prototype for original Game Boy (DMG) and
Game Boy Color (CGB). One 4 MiB MBC5 ROM supports both machines. Written in C with
GBDK-2020; uses normal CPU speed on DMG and double-speed mode on CGB.
Both models share a VBlank-paced gameplay clock.

## Play

Open `build/afterburner.gb` in a Game Boy emulator, or copy it to a compatible
flash cartridge. The ROM detects CGB and enables color palettes automatically.

| Control | Action |
| --- | --- |
| D-pad | Move within the central flight box; left/right bank the jet and world |
| Down / Up | Pull back to climb / push forward to dive |
| SELECT + Left / Right | Perform one full barrel roll in that direction |
| Hold A | Fire guns |
| B | Launch a missile at each selected enemy, up to two per salvo |
| Start | Begin, pause/resume, confirm a game-over choice, or replay after mission completion |
| Up / Down, then A or Start | Choose Continue or Restart on the game-over menu |
| Left / Right on the title screen | Select and preview the starting music |
| Up / Down on the title screen | Cycle Easy, Normal, and Hard |

Normal is the default. Each fighter has one missile launch opportunity on
Easy, two on Normal, and three on Hard. After taking damage, the jet is
protected for about 4.5, 3, or 2.1 seconds respectively. The selected
difficulty applies to the whole mission and carries through Continue and Restart.

MiG-21 waves alternate between coming from ahead and overtaking from behind.
Each wave has two staggered aircraft. A four-wave cycle alternates split passes
and crossing formations. Incoming aircraft grow from the horizon; overtaking
aircraft pass alongside the player and shrink into the distance. Front and rear
views use different intake/exhaust details at all three sizes.

Fly the F-14 and aim with the target reticle. Gun bursts follow a straight path
from the aircraft to the reticle position captured when fired, reaching that
point exactly. The reticle stays 24 pixels ahead of the aircraft center and follows
vertical movement directly. It follows three quarters of horizontal movement,
keeping its horizontal offset from the jet within 10 pixels. Touch an enemy's
current bounds with the reticle to select it. A tracking box surrounds each
selected aircraft and remains when the reticle moves away. Sweep over both
fighters to select two targets, then press B to fire one independently homing
missile per target, subject to ammunition and the two-missile flight limit.
Missiles keep their assigned targets; another press never duplicates an
in-flight target. A destroyed/escaping aircraft loses its box and its missile
cannot transfer to the next wave. Landing, stage changes and restart clear locks.
Kills award
10 points. Missiles have limited ammunition, partially replenished between waves.
Formations continue within each combat stage; the HUD displays the current stage. Aircraft passing or
leaving the screen cause no damage.

Both incoming and overtaking MiGs fire missiles. A missile aims at your position
when launched; move out of its path before it reaches you. Incoming threats grow
as they approach and show `WARN` in the HUD. Missile impacts cost one hull point,
with a short grace period between hits. Three hits end the run. Aircraft passing
or leaving the screen cause no damage.

When the last hull point is lost, the F-14 explodes through eight expanding and
fading frames over about 1.6 seconds. The stage clock stops during the explosion
and game-over menu. Continue restores hull/missiles, clears threats and locks,
and grants temporary protection while preserving stage progress, score and music
position. Restart resets the mission, score and music to the beginning.

The player center stays within x=40..120 and y=64..108, leaving room around the
aircraft and above the HUD. The movement box is invisible during normal play.
Down selects pitch-up art and Up selects pitch-down art; diagonal inputs combine pitch and banking.
SELECT plus a direction triggers a full 360-degree roll over about two seconds.
The world counter-rolls against the F-14 through sixteen orientations; aircraft,
projectiles and the reticle follow the rotating flight view while the HUD stays
upright. Movement is held during the maneuver; guns and missiles still work.
Release the chord before triggering another roll. Pause freezes the roll, and
launch/landing autopilot blocks it. No invulnerability is added by the maneuver.
The resident scenery tiles are reused throughout, so rolling never blanks the LCD.
Banking builds from level through a middle bank to full bank while a direction
is held. Releasing eases back through the midpoint; reversing goes through level
before rolling the other way. Pitch combines with all five roll states.

## Stages and clouds

All 23 environments run in order. Each combat stage draws a four- or five-wave
quota and a starting formation when entered. A wave clears after both fighters
leave or finish exploding. The last wave also clears any remaining hostile
missiles before the next stage begins. Continue replays the interrupted wave.
Runway and carrier landings and both refueling sequences take about 15 seconds
of active play. Canyon obstacle stages take about 30 seconds. Pause and scenery
loading stop the stage clock.
The HUD shows `STG 01` through
`STG 23`, with a short name banner on entry. See [the stage list](assets/stages.md).

Clouds are part of the background, so they pitch and counter-bank with the world
without consuming hardware sprites. Environments include their own scenery and
palettes, with readable monochrome equivalents: palm coasts, runways, forests,
mesas, canyon walls/pillars, lava fields, mountains, snow, storm clouds, stars,
a stronghold and carrier decks. These are original Game Boy approximations.

Stages 8 and 16 are canyon obstacle runs. Enemy waves stop while the player
steers through left/right bends and avoids the rock walls; the second run also
contains approaching pillars. Six spawn formations alternate slalom, offset
and gate lanes, with needle, mesa and split-spire silhouettes. Each pillar keeps
its formation/style from spawn until it passes the player. The second run also
uses an interpolated S-bend course. Perspective rock bands stream down both canyon
walls, accelerating toward the foreground. The eight-phase texture cycle runs
during DMG/CGB banking. The second run's pillars advance from the horizon,
grow through five sizes, and pass below the plane. Two staggered pillars reuse
idle enemy/lock-bracket OAM slots, with at most sixteen pillar sprites visible.
Their 32 shared pattern tiles are cached per scale/style/orientation. CGB keeps
a second set in VRAM bank 1; warmed age/scale transitions switch OAM references.
Banking and full-roll art are precomputed in ROM254/255 and existing stage-bank
tails, with matching pixel collisions for all three styles.
The canyon rim stops below an open sky band. Wall collisions use the generated
world-space geometry; foreground pillar collisions test the actual drawn rock
pixels. Both follow camera pitch, turns and banking. A compact 16×8 hull hitbox
allows wingtip grazes. Impacts cost one hull point with the existing three-second
contact grace, explosion and Continue/Restart flow; stage entry grants 1.5 seconds
to align. Six guard columns per side let the course scroll smoothly by ±40px
without exposing uninitialized tilemap memory. CGB guard expansion is cached;
DMG guard rows refresh only when their edge tiles change. `tools/test_canyons.py` checks the sky,
both walls, pillars, steering clearance, all five bank angles, entry/contact
grace, fatal damage, Continue, camera direction and actual inverted controls.
`make pillars` regenerates pillar art. `tools/test_canyon_motion.py` checks
perspective speed, visible approach/scale, pixel collisions, every normal/roll
art source, scanline limits, pause and restoration of aircraft colors after the
canyon. It writes DMG/CGB forward-motion GIF previews in `build/`.

The startup title uses original native-pixel artwork: a large italic warm-color
logo, a rear-view F-14 with swept wings, twin canted fins and two circular engine
nozzles over a carrier, sunset ocean and a blinking START prompt.
It uses 185 CGB / 183 DMG background tiles and no hardware sprites. LEFT/RIGHT selects and
previews the three-track soundtrack; START launches with that selection.
`make intro` regenerates the artwork; the title and all prompts work on DMG/CGB.
After the final carrier landing, a timed ending taxis the jet onto the deck,
shows the carrier crew's homecoming illustration, and presents final score and
pilot rank. The mission clock stays stopped; START begins a fresh mission.
`tools/test_enhancements.py` checks every ending phase and replay on both models.
Stage 1 begins with a scripted three-second carrier catapult and climb; the deck,
island and parked aircraft pass down beneath the jet and disappear behind it,
then give way to open ocean. Stages 3 and 23 automatically align the F-14,
descend, flare and touch down on the runway/carrier. Wheels and a ground shadow
appear at touchdown. After a short service delay, missiles reload one at a time
to 12; the HUD changes from APPR to LAND, LOAD and RDY. Stage 3 takes off again
before stage 4. Stage 23 ends with the rearmed jet parked on deck and
`MISSION COMPLETE`. Start replays from stage 1. Landing autopilot suppresses
steering and weapons; stages 11/19 remain controllable refueling interludes.
These are scripted landing/service sequences; there is no fuel simulation.

To change the environments, edit `tools/generate_stages.py` and run `make stages`
then `make`. The generated `src/stages/` files are included in the project, so
ordinary builds do not regenerate scenery. `assets/stages.json` records each
view's palette, tile budget, ROM bank and animation detail. Each environment has
five bank angles. A compact 38-glyph font (space, hyphen, digits and uppercase
letters) occupies tiles 218–255, leaving 218 resident scenery tiles on both
models. CGB adds 256 tiles in VRAM bank 1 for a total of 474 unique scenery tiles.
Each CGB map cell selects its tile bank through its attributes. All detailed
neutral views retain their exact source art and all four animation phases;
remaining atlas entries are selected across ordinary banking and full rolls.
The larger atlas reduces rotated-edge approximation without consuming sprites.

## Build

Requires Python 3, Make and [GBDK-2020 4.5.0](https://github.com/gbdk-2020/gbdk-2020/releases/tag/4.5.0).
Extract the appropriate GBDK archive so that `.tools/gbdk/bin/lcc` exists, then:

```sh
make
```

For a GBDK installation elsewhere:

```sh
make GBDK_HOME=/absolute/path/to/gbdk
```

The asset generator uses only Python's standard library. `src/assets.c` and
`src/assets.h` are generated and included for convenience. Edit `tools/generate_assets.py` to change
the original pixel art or font; `make` regenerates the header automatically.

## Emulator checks

```sh
python3 -m venv .tools/venv
.tools/venv/bin/pip install pyboy==2.9.0 pillow==13.0.0
make test
make test-audio
make test-stages
make preview
```

Tests boot the compiled ROM as DMG and CGB, exercise steering, all four movement
bounds, timed bank buildup/release/reversal, all fifteen F-14 poses and their VRAM uploads,
fixed reticle spacing independent of lock, MiG banking and crossing reversals,
pause/resume, off-center gun/reticle convergence,
controlled gun and homing missile encounters, alternating front/rear waves and
formation patterns, all incoming sprite sizes, distinct front/rear silhouettes
and their VRAM uploads, real enemy missile launches/hits/dodges from both wave
directions, natural idle-play game over, restart, and a snapshot check of the
hardware sprite scanline budget. They also
check the dual-mode cartridge header and its checksum. Controlled encounters use
symbol addresses from the compiler's `.noi` file. Screenshots are saved under
`build/`, including a side-by-side `preview.png`.
`make preview` renders all fifteen F-14 poses in `build/aircraft-preview.png` and all
MiG bank/size/view combinations in `build/enemy-preview.png`.

## Scope and next steps

This is an initial technical prototype, not a completed port. The camera follows
behind a 32×24-pixel F-14 with swept wings, twin fins and separated exhausts. Banking
tilts the sky/sea in the opposite direction to the jet at about 56 degrees,
compared with the jet's 35-degree roll. MiGs bank at 30 degrees. Rotated sprite
silhouettes are fitted into their tile canvases to preserve wing tips.
Gunfire converges on the aiming reticle,
overtaking enemies shrink toward the horizon, and sea texture becomes broader
toward the foreground.
It includes an animated sea, moving horizon, fifteen F-14 poses, three enemy sizes,
targeting, guns, missiles, explosion animation, simple sound effects, and HUD.
The rear-view F-14 has swept wing panels, separate engine fairings, twin exhausts,
splayed fins and pitch-dependent fuselage depth. All fifteen flight poses and
sixteen barrel-roll frames retain the 32x24, twelve-sprite footprint; keeping
that footprint leaves scanline space for nearby aircraft and weapons.
MiG-21 sprites have delta wings and one fin, drawn individually at 24×16, 16×16
and 8×8. Head-on views have higher wings, a compact fin, canopy and a prominent
dark circular intake with a central shock cone. Tail-on views have a taller fin,
lower wings/tailplanes, a bright nozzle and trailing afterburner. Front/rear
silhouettes differ at every size and bank angle, including on monochrome DMG.
Those are the opening enemy type. Enemy families change every two numbered
stages; landing/refueling stages continue to suppress enemy waves.

| Stages | Enemy design |
| --- | --- |
| 1–2 | MiG-21 delta |
| 3–4 | MiG-23 swept wing |
| 5–6 | Mirage delta |
| 7–8 | F-104 needle |
| 9–10 | MiG-29 twin tail |
| 11–12 | Su-27 heavy fighter |
| 13–14 | Draken double delta |
| 15–16 | Viggen canard |
| 17–18 | Su-25 attack jet |
| 19–20 | F-111 swing wing |
| 21–22 | YF-23 diamond |
| 23 | Carrier landing, no enemy waves |

These are original low-resolution approximations, with distinct silhouettes at
all three distances, front/rear views and independent left/right banking. The
aircraft now include canopy frames/reflections, wing leading-edge highlights,
aileron breaks, panel seams and individual engine-cowl details within the same
sprite footprints. Distant eight-pixel silhouettes retain their clear outlines.
Scenery adds island chains, coastal foam, layered forest canopy, mountain ridges
and snowcaps, canyon strata, volcanic smoke and structure/deck markings. These
details are baked into the existing resident atlases and rotated ROM maps.
The art regression snapshots were refreshed for this requested detail revision;
independent source/ROM comparisons and DMG visibility checks remain enabled. The
F-14 has five pitch levels across five bank angles (25 poses), with eased
intermediate climb/dive poses during manual flight. Three hull conditions show
a clean aircraft, scorched panels, and critical damage with one darkened nozzle
and a sputtering smoke trace. Damage art uses sparse tile patches in existing
stage-bank tails; collision dimensions and the twelve player sprites stay the
same. The F-14 has five afterburner/stabilator frames across all poses, hull
conditions and sixteen roll orientations. All eleven enemy families use three
nozzle/intake/canopy frames at every scale and orientation. The added frames
double the animation sampling rate without shortening the pulse cycle. In
normal flight the player advances at up to about 20 steps per second and each
enemy at 10, staggered between the two aircraft. Rolls use half those rates.
Landed jets hold the resting frame during rearming.

DMG F-14 frames share tiles 0–11, 58–69 and 70–81. Both models share tiles
12–23 and 82–93 between enemy frames. On a cache miss with the same geometry,
ROM masks limit the transfer to the tiles that changed. Cache hits switch
tile references. The added frames use the existing VRAM and OAM allocations.
CGB caches eight complete F-14 pose/frame/hull combinations in VRAM
bank 1 (tiles 0–95), plus alternate pillar scales/styles in tiles 96–127. Its
OAM bank bits follow the selected cache entry. VBlank background DMA preserves
the interrupted foreground VRAM bank, so bank-1 sprite uploads remain safe.
The five frames of a steady CGB pose fit in that cache. `make enhancements`
regenerates the in-between frames, intermediate pitch poses, damage patches,
rock variants and ending art.
Rolled enemies use sparse ROM delta records to construct a frame on cache misses. The
player still uses twelve hardware sprites; enemies still use six, four or one.
New art remains separate for DMG contrast and CGB material colors. `make aircraft`
regenerates it; `make rolls` also reapplies the aircraft extensions to the base
roll art. `make test-aircraft` verifies every design at every distance, every
roll orientation, all player/enemy animation frames and stage/service behavior
on both models. `make preview` includes animated aircraft/design contact sheets.
Visual art and sound effects are original approximations. Music is adapted from
the user-supplied XM; no Sega ROM data or extracted graphics are included. The four-wave enemy-pattern cycle repeats inside the 23-stage mission; this is
not a frame-exact recreation of the original game.

Each environment uses five precomputed bank angles with animated tilemaps and
a shared resident tile dictionary per environment. Banking only uploads a new
map with the LCD running; tiles and palettes are replaced at stage changes.
Neutral views retain their exact tiles; rotated edge tiles are matched into the
218-tile DMG atlas or 474-tile CGB atlas. Both the horizon and water crests tilt;
pitch shifts the world vertically. This is a stepped banking effect, rather than
continuous rotation. DMG runs at its normal CPU speed; CGB enables double speed.
Middle roll is 18 degrees on the F-14 and about 27 degrees on the scene; full roll
is 35 and about 56 degrees respectively. Full roll needs ten consecutive game
updates in one direction; release/reversal eases the roll amount toward level.
Player poses combine level/up/down pitch with neutral/mid-left/full-left/mid-right/full-right roll. MiGs bank
along their own flight-path tangent, including reversals in crossing formations;
camera movement does not choose their roll. Pose data is kept in ROM and uploaded
to fixed sprite slots only when its appearance changes, keeping within DMG VRAM.

Visual/gameplay reference: [NES Longplay [593] After Burner (Unlicensed)](https://www.youtube.com/watch?v=m9WO9PHf3Tc),
especially the steep rolling world around 2:00 and the close aiming/aircraft
relationship around 2:18. The selected angles and spacing are Game Boy design
choices informed by those views, rather than measurements or copied assets.

On monochrome hardware, aircraft use separate white-filled sprites with black
outlines, tracers/missiles are bolder, and the reticle is a stable outlined 16x16
marker. Weapons and aiming graphics get sprite-budget priority. Backgrounds
use three lighter shades, reserving black for gameplay outlines and text;
night skies remain dark gray. The player stays visible during damage recovery.
Each target uses two opposing corner brackets (upper left and lower right),
costing two sprites instead of four. Two locks release four sprite slots,
reducing that combat configuration from 39 to 35 sprites. DMG's single-lock
configuration peaks at 36 because it keeps the larger reticle. With both targets locked,
DMG retains its compact bold reticle. The released slots remain spare rather
than widening the player and increasing crowding on its scanlines.
These contrast changes are selected only outside CGB mode. CGB keeps the same
pixel geometry and original 8x8 reticle, with separate material color palettes.
`make test-visibility` verifies both modes,
the CGB artwork baseline, day/night readability and scanline sprite limits.

CGB scenery uses seven palettes for the original base colors, atmosphere/clouds,
water, vegetation/terrain, rock/mountains, structures and sun/lava/snow accents.
Palette 7 stays reserved for the HUD. All materials share the same sky color at
transparent-looking edges; material assignments are generated in world space
and follow every ordinary bank angle and full barrel-roll orientation. Sunset,
dawn and refueling retain their stage-specific ambient colors.

Aircraft use all eight CGB sprite palettes: F-14 wings, MiG wings, weapons/blasts,
target brackets, bright fuselage/blue canopy, warm engine exhaust, nose-on MiG
finish and tail-on MiG finish. Generated per-tile assignments follow all fifteen
player poses and sixteen roll orientations without adding sprites or tile art.
Palette assignments are cached when poses change and applied inside the OAM
batcher, avoiding a second per-frame command-processing pass.
`make test-colors` checks actual CGB palette RAM and aircraft OAM assignments,
HUD isolation, and byte-identical DMG maps/atlases/rolled art against
`assets/dmg-art-baseline.json`.

## Music

An optional expressive comparison can be generated with
`.tools/venv/bin/python tools/compare_music.py` after building the game. It writes
an isolated reference ROM, candidate ROM and matching A/B WAV files under
`build/music-comparison/`; it never replaces the production soundtrack or ROM.
The clips use the same playback gain and contain music-time excerpts 22–32 and
57–69 seconds, separated by 0.75 seconds of silence.

The candidate restores pitch bends on allocated lead/guitar voices using MIDI
RPN pitch-bend sensitivity (12 semitones for this score), with 71 precomputed
six-tick frequency curves totaling 852 bytes. hUGEDriver effect 6 callbacks apply
those curves without retriggering envelopes and respect borrowed/muted channels.
Pulse duties, peak levels and bass waveform are refined while retaining the
same notes, channel allocation, percussion, timing and stereo. Candidate UGE
effect-6 IDs require the generated `music_expression.h` callback; audition the
provided ROM/WAV rather than treating that UGE as a standalone tracker preview.
`tools/test_audio.py` accepts `--rom`, `--metadata` and `--output-dir` to validate
an isolated candidate, including every curve's actual APU register writes.

The supplied `afterburner-sc-55-gs-.mid` is arranged for hUGETracker and plays
through hUGEDriver 6.1.3. The editable song is `assets/music/afterburner.uge`;
exported GBDK sources are included, so ordinary builds need no tracker.
The approximately six-minute score retains its drum pickup, intro, verse/chorus
sections and ending, then loops to the musical intro without repeating the pickup.
Initial MIDI setup silence is trimmed. All 66 arranged order positions are kept.

The soundtrack also contains **The Final Takeoff** (4:19, 39 orders) and
**Super Stripe** (3:23, 31 orders), converted from the two additional supplied
MIDI files. Title-screen LEFT/RIGHT previews and selects the starting score.
The Final Takeoff uses both source rhythm parts, short synth stabs and bass
rests, and pitch slides on the lead and guitar.
Stages 9 and 17 advance to the next score, wrapping through all three. Each
score loops independently within its stage block; Continue retains its position
and Restart returns to the chosen starting score. `make music-library` rebuilds
the additional editable UGE files and banked exports. Sources, timing, voice
allocation and conversion limitations are documented in `assets/music/README.md`.

Pulse 1 carries the main lead and introductory keyboard. Pulse 2 supports it with
orchestral accents, guitar and a quiet pad upper voice. Wave carries a triangle
bass; noise carries drums. Octave doubles and the delayed lead copy are omitted;
polyphonic chords use their upper voice. Timing is quantized to sixteenths with
less than 0.2% duration error at the source's 172 BPM. Pitch bends, GS effects,
and aftertouch are not reproduced. Source MIDI panning is replaced by a stereo
arrangement: lead left, accompaniment right, bass and percussion centered.
The stereo mix is audible through headphones; the built-in speaker is mono.
These are chip instruments,
rather than SC-55 samples. See `assets/music/conversion.json` for details.

Melody peaks at 7/15, supporting pulse at 6/15, percussion at 8/15; bass uses
50% wave output. Gunfire uses a nine-VBlank modulated low pulse/noise burst for
a mechanical cannon sound, centered in stereo. Missiles/explosions have priority
on noise for 12/18 VBlanks; the player's destruction uses an 80-VBlank falling
rumble. Music continues and regains those channels when
the effects finish. Pause freezes/silences playback; a new run restarts the song.

The music driver runs once per VBlank. A 768-byte WRAM cache holds the current four
patterns; after each order ends, the next patterns are copied from banked ROM
before the driver reads their first row. Driver instruments and order tables
use ROM2 for After Burner and ROM171 for the additional scores. All three reuse
the same buffer. Bank changes restore the foreground bank. Scenery uploads and
screen-off requests are handled before music, avoiding missed VBlank windows.

Run `make music` to regenerate from MIDI using the official hUGETracker 1.0.11
Mac `uge2source` executable in `.tools/hugetracker/`. For edits made in the
tracker, save the UGE, run `python3 tools/export_music.py`, then `make`.
`make music-xm` restores the earlier XM arrangement; its last editable UGE and
conversion report are also retained in `assets/music/previous-xm/`.

`make test-audio` checks every streamed pattern and the complete song through
its restart loop on both DMG and CGB, plus pause/restart and SFX channel sharing.
It writes `build/audio-validation.json` and a roughly 90-second emulator-recorded
`build/afterburner-music-preview.wav`, including the main lead entrance.
This optional check requires PyBoy, NumPy, and FFmpeg.

The dual-mode MBC5 ROM is 4 MB. Fixed ROM0 contains code and driver; ROM1 contains
common graphics, font and stage names; ROM2 holds music descriptors/instruments.
Banks 3–127 hold the banked environments, including post-launch ocean and intro.
Banks 128–129 contain music patterns. Audio quality still needs console testing.
Banks 130–154 hold full-roll maps, 155–170 hold rolled sprite art for both models,
and 171 contains roll-control/projection code. The ROM remains 4 MB. Regenerate
roll data with `make rolls` after changing scenery or aircraft/effect art.
`make test-rolls` checks both full rotations, every frame, transforms, pause,
LCD continuity, normal-art restoration, death/continue and landing restrictions.

## Performance

Gameplay advances once per three VBlanks (about 19.9 Hz) on both models, with a
bounded catch-up queue. Rendering and input sampling run independently; pressed
buttons are retained until the next gameplay step. Music, stage duration,
landing/rearming and the death animation stay on the display clock. This keeps
CGB double speed from changing movement and weapon timing relative to DMG.
Climbing moves the horizon downward and diving moves it upward. SCY ranges
from 0 to 16 over the flight box, about 50% more travel than the previous 11px,
while keeping every visible pixel within the loaded 18-row scenery map.
The render loop waits for VBlank only when the current iteration has not already
crossed one while committing scenery. This avoids an extra idle display frame.

Roll projection uses exact ROM product tables and 16-bit sums, retaining the old
truncation and clipping. Sprites are queued in priority order, checked against
the ten-per-scanline limit in a register-based batcher, and committed as complete
OAM lists during VBlank. Scripted scenery phases and adjacent roll angles use
precomputed changed row spans on DMG; text overlays mark damaged map cells for
restoration. Cruising scenery plays eight texture phases in reverse, moving
water and terrain markings toward the player in two-pixel steps at about 20 Hz.
Each of the 95 cruise views holds its tilemap steady between phases. VBlank
updates up to six shared tile patterns on DMG and twelve on CGB, using slots
released from that view's static atlas. The base atlas is restored for rolls.
The cycle starts after the stage banner. Launch, landing and refueling use
their scripted phases. `make stages` regenerates both sets of scenery data.
To verify pixel direction, cadence and pause behavior on both models, run
`.tools/venv/bin/python tools/test_ground_motion.py`.
CGB caches four aligned 32-wide tile-ID/attribute map pairs in WRAM (4,608 bytes
plus alignment). Each cruise view uses one map pair for all eight phases.
Scripted views and rolls use phase-specific maps. Cache misses expand ROM rows
before requesting a commit.
During VBlank, hardware general-purpose DMA copies both 576-byte maps,
keeping bank selection and tile IDs synchronized without LCD blanking. Font
and menu overlays explicitly select bank 0; HUD text retains its own palette.
The maps, tile atlases and font stay resident between stage changes.
See [CGB DMA timing](https://github.com/gbdev/pandocs/blob/master/src/CGB_Registers.md)
for the hardware transfer constraints.
The HUD redraws changed values, and roll graphics omit unused landing/CGB-reticle
tiles while loading enemy-explosion graphics on demand.

Banks 172–175 hold the sprite batcher, HUD, scenery queue, compact font renderer
and menu code. Banks 176–200 hold CGB full-roll maps and attributes; 201 holds
combat reset code, shared hull-damage handling and canyon collision data/code;
202 holds the CGB DMA cache/commit routines and title screen. Additional
aircraft variants, animation art, palette data and their controller use banks
203–248 plus unused space in existing roll-art banks and bank 201. Additional
music patterns use banks 249–251. Pillar art/controller use 254/255; banks
252 holds intermediate F-14 art and far-pointer tables. Bank 253 indexes the
in-between frames, which are packed into tails of the normal and roll-map banks.
Music metadata shares bank 171;
title art/code shares bank 202.
Individual used banks also have spare space.
Ordinary
builds cache objects under `build/obj/`; `make clean` forces a complete rebuild.
`make test-optimizations` validates all 327,680 visible projection inputs, every
normal/roll patch span, CPU mode, shared gameplay timing and atomic sprite
priority under congestion. Existing gameplay, graphics and full-song checks
remain available through their `make test-*` targets. `make test-backgrounds`
compares all 500 animation maps and 400 roll maps with the source art, verifies
font/atlas separation, and writes `build/background-quality.json`. Stage tests
check both VRAM banks and their attributes; roll tests verify DMA starts and
finishes inside VBlank.
`tools/test_render_cache.py` also checks all resident aircraft frames against
independent ROM decoding, zero repeat uploads while an animation frame is held, all four CGB
DMA buffers, presented OAM references and measured stack separation from globals.

`make benchmark` writes `build/performance-after.json`. To compare a saved ROM
and its matching `.noi` file, run `tools/benchmark.py --rom /path/to/saved.gb
--output /path/to/results.json` with the project's virtual-environment Python.
Measurements count render/update entries over emulated display frames, with
synthetic sustained-combat cases. Optional `--function-timings` uses guest-cycle
return hooks; optimized tail calls can make those hooks ambiguous. Render
throughput counts repeated presentation frames;
it is separate from the shared gameplay rate and is not a hardware FPS claim.

The resident-animation/DMA-cache build measured the following draws per second
over the same 1,800 emulated display frames per case:

| Scenario | DMG before → after | CGB before → after |
| --- | --- | --- |
| Flight | 17.6 → 26.2 | 35.5 → 52.8 |
| Sustained combat | 12.4 → 19.9 | 29.9 → 49.8 |
| Barrel rolls | 10.7 → 10.9 | 25.9 → 45.8 |

Both retain 19.9 gameplay updates per second. DMG full-screen rotation remains
limited by tilemap transfers. `build/optimization-report.json` records ROM
hashes, the comparison and memory use. The additional scenery buffers consume
3,456 bytes of spare WRAM; after the current enhancements, globals leave 1,315
bytes before stack use, with 1,209 bytes of separation observed in the
cache/interrupt test. Sprite-pattern
capacity remaining is two tiles on each model; CGB's extra 128 sprite patterns
now hold aircraft and pillar caches. Peak
OAM usage remains within the previous combat budget; canyon runs reuse idle
enemy/lock slots for pillars. These measurements have not been verified on hardware.
The visual enhancement pass's memory totals and original music-pattern check
are recorded in `build/content-report.json`.

The next rendering pass stages DMG map pointers before VBlank and uses a
contiguous VRAM writer for changed spans and full maps. It also batches the
player's sprite commands, unrolls the common scanline checks and skips
projection for inactive enemies. The same 1,800-frame benchmark measured:

| Scenario | DMG before → after | CGB before → after |
| --- | --- | --- |
| Flight | 24.9 → 31.7 | 52.2 → 53.9 |
| Sustained combat | 19.9 → 24.9 | 49.8 → 49.8 |
| Barrel rolls | 9.6 → 12.8 | 44.2 → 46.1 |

The gameplay clock averaged 19.9 updates per second in all six cases.
The ROM hashes and emulator counts are in `build/performance-enhancements.json`
and `build/performance-after.json`.

The aircraft in-between frames use about 525 KiB of switchable ROM. The
recovery pass speeds up the OAM command
queue and groups DMG tile and tilemap uploads into two writes per STAT check.
The foreground uploader masks interrupts during each pair. Both writes fit
within the access window even when the STAT check catches the end of blanking.
[Pan Docs VRAM access timing](https://github.com/gbdev/pandocs/blob/master/src/Accessing_VRAM_and_OAM.md)

| Scenario | DMG with in-betweens → recovery pass | CGB with in-betweens → recovery pass |
| --- | --- | --- |
| Flight | 28.1 → 33.5 | 53.2 → 53.6 |
| Sustained combat | 22.1 → 29.0 | 49.8 → 49.6 |
| Barrel rolls | 11.9 → 15.3 | 45.8 → 45.8 |

These are draws per second over the same 1,800-frame benchmark. Both models
still average 19.9 gameplay updates per second. The recovery build's ROM hash
and counts are in `build/performance-dmg-recovered.json`.

The eight-phase cruise scenery uses about 265 KiB of switchable ROM, leaving
about 159 KiB across bank tails. Queued pattern updates run alongside the
foreground loop. In the same benchmark the scenery pass measured:

| Scenario | DMG recovery → smoother scenery | CGB recovery → smoother scenery |
| --- | --- | --- |
| Flight | 33.5 → 40.9 | 53.6 → 58.7 |
| Sustained combat | 29.0 → 35.4 | 49.6 → 55.7 |
| Barrel rolls | 15.3 → 15.6 | 45.8 → 46.6 |

The gameplay clock still averages 19.9 updates per second on both models.
The current ROM hash and counts are in `build/performance-scenery-motion.json`.

On a damaged player or rolled enemy cache miss, the patch reader now applies
the mask and every packed tile under one ROM bank selection. The base frame
and patch descriptor still have their own banked reads. Profile this path
with `.tools/venv/bin/python tools/benchmark_aircraft_patches.py`. To compare
an earlier build, pass its ROM with `--rom` and keep its matching `.noi`
beside it.

| DMG cache miss | Median prep cycles without VBlank | Median total cycles |
| --- | --- | --- |
| Damaged player in flight | 25,172 → 13,716 | 110,142 → 95,242 |
| Damaged player during a roll | 26,132 → 13,808 | 52,050 → 35,044 |
| Rolled enemy | 11,956 → 9,076 | 22,218 → 21,266 |

The profiler samples 240 forced misses per case. Total time includes VRAM
waits and interrupts. The standard DMG emulator benchmark measures 40.9
draws/s in flight, 35.5 in combat and 15.8 in rolls, up from 40.9, 35.2 and
15.6 respectively.

DMG roll tilemap copies keep row pointers in registers and write up to three
cells per successful STAT check outside the VBlank burst path. Run
`.tools/venv/bin/python tools/benchmark_roll_vram.py` to profile alternating
left and right rolls under sustained combat. To use a saved build, pass `--rom`
and `--scenery-symbols` with the matching `.noi` beside the ROM.

| DMG metric | Before | After |
| --- | ---: | ---: |
| Adjacent roll map, median cycles | 42,498 | 30,308 |
| Adjacent roll map, median failed STAT poll cycles | 11,328 | 7,008 |
| Adjacent roll map, median cells written | 261 | 261 |
| Full roll map, median cycles | 35,420 | 34,988 |
| Synchronous roll map request, median cycles | 106,786 | 72,252 |
| Barrel roll draws/s, standard benchmark | 15.76 | 17.59 |

Each run covers 1,800 display frames. The request time includes waiting for
VBlank. The standard benchmark recorded 600 gameplay updates per run and
46.62 CGB roll draws/s in both builds. Background captures at all 16 roll
angles match pixel for pixel on both models.

Flight and combat use sequential stores for sprite commands, a faster OAM
staging copy, and exact integer lookups for projectile interpolation and
stock enemy paths. DMG aircraft uploads also write more bytes per safe VRAM
window. The same 1,800-display-frame benchmark measured:

| Scenario | DMG draws/s before → after | CGB draws/s before → after |
| --- | ---: | ---: |
| Flight | 40.95 → 49.47 | 58.67 → 59.63 |
| Sustained combat | 35.47 → 43.73 | 59.73 → 59.73 |
| Sustained combat with curved waves | 21.93 → 44.66 | 59.73 → 59.73 |

CGB already reaches the display ceiling in sustained combat. Mean gameplay
update time fell from 7.10 to 5.19 ms in the standard combat fixture and from
12.24 to 4.78 ms with curved waves. Both models completed 600 gameplay
updates per run. Use `tools/benchmark.py --curved-waves --function-timings`
for the curved-wave timings.

Next: smoother scenery transitions, more aircraft size steps, authored stage-specific
combat formations, landing physics, and further arrangement polish. Emulator checks have passed in both modes; hardware behavior and audio
quality still need validation on actual consoles.

## Files

- `src/main.c`: game loop, rendering, controls, combat and palettes.
- `src/audio.c`: music playback, bank switching, pause/restart and SFX sharing.
- `src/scenery.c`, `src/stages/`: banked scenery loading and generated environments.
- `tools/generate_stages.py`: all 23 environment designs and cloud generation.
- `tools/test_stages.py`: clock, pause, banked views, landing/rearm/takeoff and completion QA.
- `assets/music/`: source MIDI/XM, editable UGE, exported C and conversion notes.
- `tools/convert_midi.py`, `tools/convert_music.py`, `tools/export_music.py`: reproducible music conversion.
- `tools/test_audio.py`: full-song and audio/gameplay integration checks.
- `tools/generate_assets.py`: original 2bpp tile and sprite generation.
- `tools/smoke_test.py`: compiled-ROM integration checks and screenshots.
- `tools/test_targeting.py`: exact bounds, persistent dual locks, salvo homing, target loss, ammunition and lock-box OAM checks.
- `tools/test_recovery.py`: player explosion, continue/restart, frozen death clock, cannon modulation and sound preview.
- `tools/preview_sprites.py`: pose and aircraft scale contact sheets.
- `Makefile`: build and validation commands.

Toolchain downloads and Python packages are isolated in ignored `.tools/`.
