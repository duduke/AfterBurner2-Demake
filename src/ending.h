#ifndef ENDING_H
#define ENDING_H
#include <gb/gb.h>
extern volatile uint16_t ending_frames;
void ending_begin(void) BANKED;
void ending_tick(void) BANKED;
#endif
