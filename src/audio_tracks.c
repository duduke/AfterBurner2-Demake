#pragma bank 171
#include "audio.h"
#include "hUGEDriver.h"
#include "../assets/music/music_data.h"
extern uint8_t music_bank;
extern const hUGESong_t *music_song;
extern const MusicPattern *music_order_table;
extern const hUGESong_t afterburner_song,final_takeoff_song,super_stripe_song;
extern const MusicPattern final_takeoff_patterns[][4],super_stripe_patterns[][4];
void audio_select(uint8_t track) BANKED {
    if(track>2) track=0;
    __critical {
        music_track=track;
        music_bank=track ? 171 : 2;
        music_song=track==1 ? &final_takeoff_song : track==2 ? &super_stripe_song : &afterburner_song;
        music_order_table=track==1 ? &final_takeoff_patterns[0][0] : track==2 ? &super_stripe_patterns[0][0] : &music_patterns[0][0];
        audio_restart();
    }
}
void audio_stage(uint8_t stage) BANKED {
    uint8_t track=music_start_track+stage/8;
    if(track>=3) track-=3;
    if(track!=music_track) audio_select(track);
}
