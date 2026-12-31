# Redline Strike: `make` builds all three ROMs and the music converter page into build/. Needs python3 (numpy, scipy, numba, pillow), espeak-ng,
# arm-none-eabi-gcc and GBDK-2020 4.5 (GBDK_HOME, default ../.tools/gbdk).
all: gba gbc gb converter
gba: ; $(MAKE) -C gba
gbc: ; gb/build.sh cgb
gb: ; gb/build.sh dmg
converter: ; python3 converter/bundle.py build/music-converter.html
.PHONY: all gba gbc gb converter
