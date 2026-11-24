#include <string.h>
#include <gb/cgb.h>
#include "aircraft.h"
/* Three consecutive writes after a Mode 0/1 STAT sample finish within
   72 dots of the sample, before Mode 2 can give way to Mode 3. A whole
   tile fits when LY is 144..152. Keep interrupts enabled while waiting. */
static void blit_dmg(uint8_t slot,uint8_t count,const uint8_t *data) __naked __sdcccall(0) {
__asm
    ldhl sp,#2
    ld a,(hl+)
    swap a
    ld e,a
    and #0x0f
    add #0x80
    ld d,a
    ld a,e
    and #0xf0
    ld e,a
    ld a,(hl+)
    ld b,a
    ld a,(hl+)
    ld h,(hl)
    ld l,a
blit_tile$:
    di
    ldh a,(#0x44)
    cp #144
    jr C,blit_visible$
    cp #153
    jr NC,blit_visible$
    .rept 15
    ld a,(hl+)
    ld (de),a
    inc e
    .endm
    jr blit_last_write$
blit_visible$:
    ei
    ld c,#5
blit_group$:
    di
    ldh a,(#0x41)
    and #2
    jr NZ,blit_wait$
    .rept 3
    ld a,(hl+)
    ld (de),a
    inc e
    .endm
    ei
    dec c
    jr NZ,blit_group$
blit_last$:
    di
    ldh a,(#0x41)
    and #2
    jr NZ,blit_tail_wait$
blit_last_write$:
    ld a,(hl+)
    ld (de),a
    ei
    inc de
    dec b
    jr NZ,blit_tile$
    ret
blit_wait$:
    ei
    jr blit_group$
blit_tail_wait$:
    ei
    jr blit_last$
__endasm;
}
/* These small fixed-ROM bridges can switch the source bank while the
   animation controller and its tables remain safely in bank 243.
   Aircraft uploads run in the foreground with interrupts enabled. */
void aircraft_blit(uint8_t bank,uint8_t slot,uint8_t count,const uint8_t *data) {
    uint8_t previous=CURRENT_BANK;
    SWITCH_ROM(bank);
    if(_cpu==CGB_TYPE) set_sprite_data(slot,count,data);
    else blit_dmg(slot,count,data);
    SWITCH_ROM(previous);
}
void aircraft_copy(uint8_t bank,void *dest,const void *data,uint8_t count) {
    uint8_t previous=CURRENT_BANK;
    SWITCH_ROM(bank);memcpy(dest,data,count);SWITCH_ROM(previous);
}
/* Patch records start with a little-endian mask of one or two bytes.
   Packed tiles follow in bit order. Keep the ROM bank selected until
   the whole record has been applied to the WRAM destination. */
void aircraft_apply_patch(uint8_t bank,uint8_t *dest,const uint8_t *record,uint8_t mask_bytes) __naked __sdcccall(1) {
__asm
    ld b,a
    ldh a,(__current_bank + 0)
    push af
    ld a,b
    ldh (__current_bank + 0),a
    ld (#_rROMB0),a
    ; Record pointer and mask width follow the return address and saved AF.
    ldhl sp,#4
    ld a,(hl+)
    ld c,a
    ld a,(hl+)
    ld b,a
    ld a,(hl)
    ld l,c
    ld h,b
    dec a
    ld a,(hl+)
    ld c,a
    ld b,#0
    jr Z,patch_next$
    ld a,(hl+)
    ld b,a
patch_next$:
    ld a,b
    or c
    jr Z,patch_done$
    srl b
    rr c
    jr NC,patch_skip$
    .rept 16
    ld a,(hl+)
    ld (de),a
    inc de
    .endm
    jr patch_next$
patch_skip$:
    ld a,e
    add #16
    ld e,a
    jr NC,patch_next$
    inc d
    jr patch_next$
patch_done$:
    pop af
    ldh (__current_bank + 0),a
    ld (#_rROMB0),a
    pop hl
    add sp,#3
    jp (hl)
__endasm;
}
/* Only this short bridge must execute in fixed ROM while reading a scenery
   bank. Cache lookup and buffer management live in bank 202. */
extern uint8_t *cgb_dma_maps;
void scenery_expand_cgb(uint8_t bank,const uint8_t *map,const uint8_t *attrs) {
    uint8_t previous=CURRENT_BANK,row;
    uint8_t *dest=cgb_dma_maps;
    SWITCH_ROM(bank);
    for(row=0;row<18;row++,dest+=32,map+=20,attrs+=20) {
        memcpy(dest,map,20);memcpy(dest+576,attrs,20);
    }
    SWITCH_ROM(previous);
}
