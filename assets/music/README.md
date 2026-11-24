# After Burner MIDI arrangement

The game also includes **The Final Takeoff** and **Super Stripe**, adapted from
the two supplied MIDI files. Their unchanged sources, editable `song.uge` files
and individual conversion reports are in `final_takeoff/` and `super_stripe/`.
`make music-library` reproduces both arrangements and their official hUGE
exports. Metadata shares bank 171, and 218 deduplicated patterns use banks 249–251.
They reuse the existing 768-byte order buffer and stereo/SFX channel handling.

On the title screen, LEFT/RIGHT selects and previews all three tracks. START
begins with that selection. Music advances to the next selection at stages 9
and 17; restarting returns to the chosen starting track. Continue and pause
retain the current track. The original After Burner arrangement is preserved.

The new arrangements run for approximately 4:19 and 3:23 before looping. They
follow source tempo changes, trim setup silence, and retain the existing volume
limits. The Final Takeoff combines both GS rhythm parts on noise, keeps short
synth stabs and bass rests at tracker-tick resolution, and approximates the
lead and guitar pitch bends with chip slides. Short harmony notes accompany
the opening synth when the guitar is sustaining. Both scores use four Game Boy
voices and approximate the source instrument sounds.
`tools/test_music_library.py` validates complete playback, order streaming,
title selection, stereo output, pause/resume and stage changes on DMG/CGB, and
creates WAV audition clips in `build/`.

The active source is `afterburner-sc-55-gs-.mid`, copied unchanged from the supplied
file. SHA-256 and conversion details are recorded in `conversion.json`.

- `afterburner.uge`: editable hUGETracker v6 arrangement.
- `afterburner.c`: official tracker export with ROM2 instruments/order descriptors.
- `afterburner_patterns_0.c`, `afterburner_patterns_1.c`: exported patterns in ROM128/129.
- `music_data.h`: generated cache/descriptor interface.
- `previous-xm/`: the earlier editable UGE and report, preserved before replacement.
- `Afterburner.xm`: unchanged earlier source; `make music-xm` restores its arrangement.

The MIDI is format 0, 480 PPQN, with twelve note channels and a 172 BPM musical
section. The roughly six-minute arrangement uses 66 orders and 151 deduplicated
patterns. Initial setup silence is trimmed, the drum pickup is retained, and the
ending loops to order 1 (the musical intro), skipping the pickup at order 0.

Pulse 1: channel 4 main lead, channel 1 introductory keyboard. Pulse 2: channel 11
orchestral accents, channel 6/7/8 guitar, channel 12 pad upper voice. Wave: channel 9
bass. Noise: channel 10 drums. MIDI channels are numbered from 1 here.
Octave doubles on channels 2/3 and the delayed lead copy on channel 5 are omitted.
Polyphonic guitar/pad chords use their upper voice. SC-55/GS sampled timbres and
effects, pitch bends and aftertouch are not reproduced. The source's pan settings
are replaced with an arranged stereo mix: lead left, accompaniment right,
bass and drums centered (hUGE effect 8DE). The runtime preserves this routing
and centers gameplay effects. Headphones reproduce stereo; the speaker is mono.

Notes and lengths are quantized to sixteenths; five/six VBlanks per row approximate
172 BPM with less than 0.2% duration error. Lead volume is capped by instrument
selection at 7/15, supporting pulse at 6/15, noise at 8/15. A triangle wave bass
uses 50% output. Gunfire uses a nine-frame pulse/noise cannon burst; missiles and
explosions take priority on noise, including an 80-frame player-destruction rumble.

Regenerate with `make music`. The converter uses only Python's standard library;
the official `uge2source` executable is required for export. Ordinary builds use
the generated C and need only GBDK. For manual tracker edits, save the UGE and
run `python3 tools/export_music.py` then `make`, without regenerating from MIDI.

Exported pattern data is streamed into a 768-byte WRAM cache at order boundaries.
The pinned, unmodified hUGEDriver 6.1.3 library sees stable RAM pattern pointers;
its instruments and order table remain in ROM2. The full-song audio test verifies
every cached pattern against its ROM source before the driver reads it, on DMG
and CGB, and checks looping, pause/restart and SFX sharing.
