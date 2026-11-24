#ifndef ROLL_H
#define ROLL_H
#include <stdint.h>
#include <gb/gb.h>
typedef struct { uint8_t maps[16][360]; uint8_t spans[16][18][2]; } RollScene;
typedef struct {
    uint8_t maps[16][360],attrs[16][360];
    uint8_t spans[16][18][2],attr_spans[16][18][2];
} CgbRollScene;
typedef struct { uint8_t player[192], enemies[18][96], effects[224]; } RollArt;
extern volatile uint8_t roll_active,roll_frames;
extern uint8_t roll_step,roll_loaded;
extern uint8_t roll_phase,roll_phase_started;
extern int8_t roll_direction;
void roll_update(uint8_t keys,uint8_t pressed,uint8_t allowed,uint8_t bank) BANKED;
void roll_cancel(void) BANKED;
uint8_t roll_project(uint8_t x,uint8_t y,uint8_t *sx,uint8_t *sy) BANKED;
#define roll_point(x,y,sx,sy) (roll_active ? roll_project((x),(y),(sx),(sy)) : (*(sx)=(x),*(sy)=(y),1))
uint8_t roll_prepare(void);
void roll_boom(void);
#endif
