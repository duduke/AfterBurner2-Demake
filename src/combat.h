#ifndef COMBAT_H
#define COMBAT_H
#include <gb/gb.h>
typedef struct { uint8_t active, x, y, age, origin_x, origin_y, target_x, target_y; } Shot;
typedef struct { uint8_t active, age, x, y, boom; int8_t lane; uint8_t direction, pattern, delay, bank; } Enemy;
typedef struct { uint8_t active, age, x, y, origin_x, origin_y, target_x, target_y; } Incoming;
enum { DIFFICULTY_EASY, DIFFICULTY_NORMAL, DIFFICULTY_HARD, DIFFICULTY_COUNT };
extern uint8_t difficulty;
/* 0 for stages 1-8, 1 for 9-16, 2 for 17-23: added to the chosen difficulty
   so later stages fire more often and recover from hits sooner. */
#define STAGE_TIER(stage) ((stage)>=16 ? 2 : (stage)>=8 ? 1 : 0)
void clear_combat(void) BANKED;
extern volatile uint8_t stage_wave_goal;
extern uint8_t stage_waves_completed,wave_in_progress;
void begin_waves(uint8_t combat_stage) BANKED;
void update_waves(void) BANKED;
int16_t enemy_path_x(const Enemy *enemy) BANKED;
#endif
