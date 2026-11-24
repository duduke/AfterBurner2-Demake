#include "sprites.h"

/* Copy only a completed frame. The interrupt cannot observe a partially
   built list, and the foreground cannot race this VBlank RAM copy. */
void sprites_commit(void) __naked {
__asm
    ld a,(#_sprites_ready)
    or a
    ret Z
    ld hl,#_next_oam
    ld de,#_shadow_OAM
    ld b,#20
commit_oam$:
    ; GBDK places shadow OAM on a page boundary for hardware DMA.
    .rept 8
    ld a,(hl+)
    ld (de),a
    inc e
    .endm
    dec b
    jr NZ,commit_oam$
    xor a
    ld (#_sprites_ready),a
    ret
__endasm;
}
