#ifndef SPRITES_H
#define SPRITES_H
#include <gb/gb.h>
typedef struct {uint8_t id,x,y,tile,prop;} SpriteCommand;
extern SpriteCommand sprite_commands[40];
extern uint8_t sprite_count;
extern OAM_item_t next_oam[40];
extern volatile uint8_t sprites_ready;
void sprites_flush(void) BANKED;
void sprites_init_colors(void) BANKED;
void sprites_commit(void);
#endif
