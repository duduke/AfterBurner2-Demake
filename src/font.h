#ifndef FONT_H
#define FONT_H
#include <gb/gb.h>
#define FONT_BASE 218
#define FONT_COUNT 38
void font_write(uint8_t x,uint8_t y,const char *s,uint8_t window) BANKED;
#endif
