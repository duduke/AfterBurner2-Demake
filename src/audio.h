#ifndef AUDIO_H
#define AUDIO_H
#include <gb/gb.h>
extern uint8_t music_track,music_start_track;
void audio_select(uint8_t track) BANKED;
void audio_stage(uint8_t stage) BANKED;
void audio_init(void);
void audio_restart(void);
void audio_pause(uint8_t paused);
void audio_sfx(uint8_t kind);
#endif
