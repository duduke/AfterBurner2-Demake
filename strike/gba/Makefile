B=../build
CC=arm-none-eabi-gcc
ELF=$(B)/redline_gba.elf
all: ../build/redline-strike.gba
$(B)/audio/title.pcm: ../tools/synth.py ../tools/songs.py
	cd .. && python3 tools/synth.py build/audio
$(B)/gba/title.bin: gen.py ../tools/artkit.py ../tools/models.py ../tools/r3d.py
	cd .. && python3 gba/gen.py build/gba
$(B)/assets.s: $(B)/audio/title.pcm $(B)/gba/title.bin mkassets.py
	cd .. && python3 gba/mkassets.py build
$(ELF): $(B)/assets.s main.c crt0.s link.ld gba.h
	cd .. && $(CC) -mcpu=arm7tdmi -mthumb -mthumb-interwork -O2 -ffreestanding -fno-strict-aliasing -Wall -Wno-unused -Wno-misleading-indentation -Wno-pointer-sign -nostartfiles -Ibuild -Igba -Wa,-Ibuild -T gba/link.ld gba/crt0.s gba/main.c build/assets.s -o build/redline_gba.elf -lgcc -Wl,-Map=build/gba.map
$(B)/redline-strike.gba: $(ELF)
	arm-none-eabi-objcopy -O binary $< $@
	@ls -la $@; arm-none-eabi-size -A $< | grep -E 'iw|bss|text|ew'
