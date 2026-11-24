#include <gb/gb.h>
#include "hUGEDriver.h"
#include "audio.h"
#include "../assets/music/music_data.h"
#include <string.h>

extern const hUGESong_t afterburner_song;
uint8_t music_bank=2,music_track=0,music_start_track=0;
const hUGESong_t *music_song=&afterburner_song;
const MusicPattern *music_order_table=&music_patterns[0][0];
volatile uint8_t music_ready, music_paused, pulse_sfx_frames, noise_sfx_frames;
uint8_t gun_phase,noise_sfx_kind;
volatile uint16_t music_ticks, music_restarts;
uint8_t music_pattern_buffer[768];
volatile uint8_t music_loaded_order;

static void audio_route(void) {
    /* Lead left, accompaniment right, bass/drums centered. Center the cannon
       while it borrows accompaniment, so gameplay feedback stays balanced. */
    NR51_REG=music_paused ? 0 : pulse_sfx_frames ? 0xFE : 0xDE;
}
static void gun_tick(void) {
    static const uint8_t volumes[9]={9,6,8,5,7,4,6,3,2};
    uint8_t step=gun_phase<9 ? gun_phase++ : 8;
    NR21_REG=0x00;NR22_REG=(volumes[step]<<4)|1;
    NR23_REG=(step&1) ? 0xA0 : 0x40;NR24_REG=0x83;
    if(!noise_sfx_frames) {
        NR41_REG=0;NR42_REG=((volumes[step]/2+1)<<4)|1;
        NR43_REG=(step%3) ? 0x3D : 0x2D;NR44_REG=0x80;
    }
}

static void audio_load_order(uint8_t order) {
    uint8_t ch,bank;
    const uint8_t *data;
    /* Descriptors and instruments share the selected music bank; patterns are banked.
       The unchanged driver sees four stable pointers into the WRAM cache. */
    for(ch=0;ch<4;ch++) {
        bank=music_order_table[(uint16_t)order*4+ch].bank;
        data=music_order_table[(uint16_t)order*4+ch].data;
        SWITCH_ROM(bank);
        memcpy(music_pattern_buffer+ch*192u,data,192);
        SWITCH_ROM(music_bank);
    }
    music_loaded_order=order;
}

static void audio_vblank(void) {
    uint8_t bank;
    if(!music_ready || music_paused) return;
    bank=CURRENT_BANK;
    SWITCH_ROM(music_bank);
    if(pulse_sfx_frames && !--pulse_sfx_frames) {
        NR22_REG=0; hUGE_mute_channel(HT_CH2,HT_CH_PLAY);
        if(!noise_sfx_frames) {NR42_REG=0;hUGE_mute_channel(HT_CH4,HT_CH_PLAY);}
    }
    if(noise_sfx_frames && !--noise_sfx_frames) {
        NR42_REG=0;if(!pulse_sfx_frames) hUGE_mute_channel(HT_CH4,HT_CH_PLAY);
    }
    if(noise_sfx_kind==3 && (noise_sfx_frames==64 || noise_sfx_frames==48 || noise_sfx_frames==32))
        NR43_REG=noise_sfx_frames==64 ? 0x45 : noise_sfx_frames==48 ? 0x55 : 0x65;
    audio_route();
    hUGE_dosound(); music_ticks++;
    if(pulse_sfx_frames) gun_tick();
    audio_route();
    /* Pinned hUGEDriver 6.1.3: current_order is six bytes after mute mask,
       encoded as a byte offset into the pointer list. It changes after the
       old order's last tick, before the next order's first note is read. */
    if(((&hUGE_mute_mask)[6]>>1)!=music_loaded_order)
        audio_load_order((&hUGE_mute_mask)[6]>>1);
    SWITCH_ROM(bank);
}

void audio_restart(void) {
    __critical {
        uint8_t bank=CURRENT_BANK;
        music_ready=0;
        SWITCH_ROM(music_bank);
        NR52_REG=0x80; NR50_REG=0x77; NR51_REG=0xDE;
        NR12_REG=0; NR22_REG=0; NR30_REG=0; NR42_REG=0;
        audio_load_order(0);
        hUGE_init(music_song);
        pulse_sfx_frames=0; noise_sfx_frames=0; gun_phase=0;noise_sfx_kind=0;music_paused=0; music_ticks=0;
        music_restarts++; music_ready=1;
        SWITCH_ROM(bank);
    }
}

void audio_init(void) {
    music_ready=0; music_paused=0; music_restarts=0;
    audio_restart();
    add_VBL(audio_vblank);
}

void audio_pause(uint8_t paused) {
    __critical {
        music_paused=paused;
        audio_route();
    }
}

void audio_sfx(uint8_t kind) {
    /* Driver/channel writes must not interleave with the VBlank player. */
    __critical {
        if(kind==0) {
            hUGE_mute_channel(HT_CH2,HT_CH_MUTE);pulse_sfx_frames=9;gun_phase=0;
            if(!noise_sfx_frames) hUGE_mute_channel(HT_CH4,HT_CH_MUTE);
            gun_tick();
        } else {
            hUGE_mute_channel(HT_CH4,HT_CH_MUTE);noise_sfx_kind=kind;
            noise_sfx_frames=kind==1 ? 12 : kind==3 ? 80 : 18;
            if(kind==3) {pulse_sfx_frames=0;NR22_REG=0;hUGE_mute_channel(HT_CH2,HT_CH_PLAY);}
            NR41_REG=0; NR42_REG=kind==1 ? 0xC2 : kind==3 ? 0xE4 : 0xF3;
            NR43_REG=kind==1 ? 0x35 : 0x57; NR44_REG=0x80;
        }
        audio_route();
    }
}
