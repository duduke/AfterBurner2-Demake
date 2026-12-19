GBDK_HOME ?= $(CURDIR)/.tools/gbdk
LCC := $(GBDK_HOME)/bin/lcc
PYTHON ?= python3
ROM := build/afterburner.gb
STAGES := $(wildcard src/stages/*.c)
MUSIC_PATTERNS := $(wildcard assets/music/afterburner_patterns_*.c)
MUSIC_LIBRARY := $(wildcard assets/music/library_*.c)
ROLLS := $(wildcard src/rolls/*.c)
AIRCRAFT := $(wildcard src/aircraft/*.c)
ENHANCEMENTS := $(wildcard src/enhancements/*.c)
MOTION := $(wildcard src/motion/*.c)

.PHONY: all clean assets test test-audio test-stages test-visibility test-targeting test-recovery test-rolls test-optimizations test-backgrounds benchmark rolls stages preview music music-xm
all: $(ROM)

assets: src/assets.h
src/assets.h src/assets.c src/aircraft_colors.h: tools/generate_assets.py tools/generate_stages.py tools/graphics_layout.py tools/aircraft_details.py tools/canyon_geometry.py
	$(PYTHON) $<

SOURCES := src/stage_extras.c src/ending.c src/ending_art.c src/enhancement_art.c src/main.c src/pillar_art.c src/pillar_roll_art.c src/canyon_pillars.c src/canyon.c src/intro.c src/intro_art.c src/audio_tracks.c src/aircraft.c src/aircraft_transfer.c src/combat.c src/font.c src/hud.c src/menu.c src/audio.c src/scenery.c src/scenery_queue.c src/scenery_dma.c src/scenery_dma_commit.c src/roll.c src/roll_math.c src/sprites.c src/sprite_commit.c src/assets.c assets/music/afterburner.c $(MUSIC_PATTERNS) $(MUSIC_LIBRARY) $(STAGES) $(ROLLS) $(AIRCRAFT) $(ENHANCEMENTS) $(MOTION)
OBJECTS := $(patsubst %.c,build/obj/%.o,$(SOURCES))
HEADERS := $(wildcard src/*.h) assets/music/music_data.h vendor/hugedriver/include/hUGEDriver.h

$(ROM): $(OBJECTS) vendor/hugedriver/gbdk/hUGEDriver.lib Makefile
	$(LCC) -Wm-yc -Wm-ynAFTERBURNER -Wm-yt0x19 -Wm-yo256 -Wl-m -Wl-j -o $@ $(OBJECTS) vendor/hugedriver/gbdk/hUGEDriver.lib

build/obj/%.o: %.c $(HEADERS) Makefile
	@mkdir -p $(@D)
	$(LCC) -Ivendor/hugedriver/include -c -o $@ $<

music:
	$(PYTHON) tools/convert_midi.py assets/music/afterburner-sc-55-gs-.mid
	$(PYTHON) tools/export_music.py

music-xm:
	$(PYTHON) tools/convert_music.py assets/music/Afterburner.xm
	$(PYTHON) tools/export_music.py

.PHONY: music-library intro pillars
pillars:
	$(PYTHON) tools/generate_pillars.py

.PHONY: music-library intro
music-library:
	$(PYTHON) tools/add_music.py

intro:
	$(PYTHON) tools/generate_intro.py

test: $(ROM)
	.tools/venv/bin/python tools/smoke_test.py

test-audio: $(ROM)
	.tools/venv/bin/python tools/test_audio.py

test-stages: $(ROM)
	.tools/venv/bin/python tools/test_stages.py

test-visibility: $(ROM)
	.tools/venv/bin/python tools/test_visibility.py

test-targeting: $(ROM)
	.tools/venv/bin/python tools/test_targeting.py

test-recovery: $(ROM)
	.tools/venv/bin/python tools/test_recovery.py

test-rolls: $(ROM)
	.tools/venv/bin/python tools/test_rolls.py

stages:
	$(PYTHON) tools/canyon_geometry.py
	$(PYTHON) tools/generate_stages.py
	$(PYTHON) tools/generate_scenery_motion.py

rolls:
	$(PYTHON) tools/generate_rolls.py
	$(PYTHON) tools/generate_aircraft.py

.PHONY: aircraft
aircraft:
	$(PYTHON) tools/generate_aircraft.py

src/roll_tables.h: tools/generate_projection.py
	$(PYTHON) $<

preview: $(ROM)
	.tools/venv/bin/python tools/preview_sprites.py
	.tools/venv/bin/python tools/preview_aircraft.py

.PHONY: test-aircraft
test-aircraft: $(ROM)
	.tools/venv/bin/python tools/test_aircraft.py

clean:
	rm -rf build

test-optimizations: $(ROM)
	.tools/venv/bin/python tools/test_optimizations.py

test-backgrounds: $(ROM)
	.tools/venv/bin/python tools/test_backgrounds.py

.PHONY: test-colors
test-colors: $(ROM)
	.tools/venv/bin/python tools/test_colors.py

benchmark: $(ROM)
	.tools/venv/bin/python tools/benchmark.py

.PHONY: enhancements
enhancements:
	$(PYTHON) tools/generate_enhancements.py
	$(PYTHON) tools/generate_ending.py
	$(PYTHON) tools/generate_scenery_motion.py
