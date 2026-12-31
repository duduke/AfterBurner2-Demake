# Music converter

`build/music-converter.html` puts a player's own music into their own copy of Redline Strike. It is one page that runs offline in a current browser: nothing is installed and nothing is uploaded. The game itself ships only with its original soundtrack, and no other music or presets are included here.

![The converter with three games and two recordings loaded](../docs/music-converter.png)

Build the page with `make converter` in `strike/`, or build everything with `make`.

1. Open the page and add any of the three game files.
2. Add recordings (WAV, FLAC, MP3, OGG, M4A) and, if you have them, MIDI files. A recording and a MIDI file with the same name become one tune. Each tune can have a start, an end and a point to repeat from.
3. Choose where each tune plays: title, sectors 1 to 8, enemy ace, sector clear, game over, ending. Slots left on Original keep the game's music. Enemy ace plays in every boss fight, sector 7 also plays while refueling, and sector 1 during the carrier landing.
4. Convert and save the new game files. A converted file can be converted again.

Converted files contain the music you added, so share them only if you may share that music.

## What to expect

**Game Boy Advance** plays the recording itself, in mono, as 8-bit sound at up to 31.5 kHz. The cartridge holds roughly 14 to 17 minutes at that rate; for longer sets the page lowers the rate until everything fits.

**Game Boy Color and Game Boy** have two square waves, one small waveform and noise, so a recording is transcribed into a new four-voice arrangement: melody, arpeggiated chords, bass, drums. A MIDI file skips the guessing and is the better source whenever there is one.

Transcription was measured on this game's own songs and two synthesized test bands, whose notes are known. These have a clear lead instrument. Vocals, distorted walls of sound, and mixes without a distinct melody will do worse.

| | share of playing time with the right note |
|---|---|
| Tempo | within 0.2 % on all eight (one at half tempo, which plays the same) |
| Melody | 73 to 98 % |
| Bass, any octave | 78 to 100 % |
| Chord root | 81 to 100 % |

Of the drum hits, 40 to 100 % of kicks and 50 to 100 % of snares are found, and plucked bass notes are sometimes heard as extra kicks.

## Files

`core.js` does all the work and has no dependencies, `page.html` is the interface, `bundle.py` joins them (`make converter`). `node converter/test.js` checks the converter against the three built games.

## Data format

Each game contains the tag `RSMUSIC1`, then: console (byte; 0 Advance, 1 Color, 2 Game Boy), number of slots (byte), slot size (16 bits), start of the music area (32 bits; an address on Advance, a file offset on the others), 4 spare bytes, and the slots. All numbers are little-endian. The music area runs to the end of the file, so songs must stay the last thing packed.

- Advance slot: sample address, length, repeat position (32 bits each), samples per frame, play once (16 bits each). Samples are signed 8-bit. Samples per frame must divide 280896, and lengths are whole numbers of frame pairs.
- Game Boy slot: bank, address, rows, frames per row in 8.8 fixed point, repeat row (16 bits each), flags (byte; 1 play once, 2 chord shapes). A song that is longer than one bank starts on a bank boundary.
- Game Boy row: melody, chord, bass, drum, one byte each; 0 holds. Notes are MIDI number minus 23, 1 is a rest, and the bass sounds an octave below its number. With flag 2 a chord is `128 | shape << 4 | root`, with roots counted up from G#2 and shapes in the order power, major, minor, sus4, diminished, augmented, seventh, minor seventh. Drums are hat, open hat, tom, kick, snare, crash from 1 to 6.
