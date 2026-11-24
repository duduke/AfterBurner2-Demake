#pragma bank 202
#include <gb/cgb.h>
#include "scenery.h"
#include "scenery_internal.h"
static void transfer(uint16_t source) {
    HDMA1_REG=source>>8;HDMA2_REG=source&0xF0;
    HDMA3_REG=0x18;HDMA4_REG=0;
    HDMA5_REG=35; /* 36 * 16 bytes = 18 complete tilemap rows. */
}
void scenery_commit_cgb(void) BANKED {
    uint8_t previous=VBK_REG;
    VBK_REG=1;transfer((uint16_t)cgb_dma_maps+576);
    VBK_REG=0;transfer((uint16_t)cgb_dma_maps);
    VBK_REG=previous;
}
