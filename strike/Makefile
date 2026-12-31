# Redline Strike: `make` builds all three ROMs into build/. Needs python3 (numpy, scipy, numba, pillow), espeak-ng,
# arm-none-eabi-gcc and GBDK-2020 4.5 (GBDK_HOME, default ../.tools/gbdk).
all: gba gbc gb
gba: ; $(MAKE) -C gba
gbc: ; gb/build.sh cgb
gb: ; gb/build.sh dmg
.PHONY: all gba gbc gb
