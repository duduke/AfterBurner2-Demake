#include <gb/gb.h>
#include <gb/cgb.h>
#include "roll.h"
#include "assets.h"

volatile uint8_t roll_active,roll_frames;
uint8_t roll_step,roll_loaded=255;
int8_t roll_direction;
static uint8_t boom_loaded=255;
void load_death_art(uint8_t pose) {
    uint8_t bank=CURRENT_BANK;
    SWITCH_ROM(1);set_sprite_data(42,16,player_explosion[pose]);SWITCH_ROM(bank);
}
uint8_t roll_prepare(void) {
    uint8_t bank=CURRENT_BANK;
    const RollArt *art;
    if(roll_active) {
        if(roll_loaded==roll_step) return 0;
        SWITCH_ROM(155+roll_step);
        art=(const RollArt *)(0x4000+(_cpu==CGB_TYPE ? 0 : sizeof(RollArt)));
        set_sprite_data(24,3,art->effects);set_sprite_data(30,2,art->effects+96);
        if(_cpu!=CGB_TYPE) set_sprite_data(34,4,art->effects+160);
        boom_loaded=255;
        roll_loaded=roll_step;
    } else {
        if(roll_loaded==255) return 0;
        SWITCH_ROM(1);
        if(_cpu==CGB_TYPE) set_sprite_data(24,10,effect_tiles);
        else set_sprite_data(24,14,dmg_effect_tiles);
        roll_loaded=255;
    }
    SWITCH_ROM(bank);return 1;
}
void roll_boom(void) {
    uint8_t bank=CURRENT_BANK;
    const RollArt *art;
    if(boom_loaded==roll_step) return;
    SWITCH_ROM(155+roll_step);
    art=(const RollArt *)(0x4000+(_cpu==CGB_TYPE ? 0 : sizeof(RollArt)));
    set_sprite_data(27,3,art->effects+48);boom_loaded=roll_step;
    SWITCH_ROM(bank);
}
