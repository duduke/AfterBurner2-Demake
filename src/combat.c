#pragma bank 201
#include "combat.h"
#include "canyon.h"
#include "audio.h"
#include "roll.h"
extern Enemy enemies[2];
extern Shot shots[2],missile,missile2;
extern Incoming incoming[2];
extern uint8_t enemy_visual[2],selected_targets,lock;
extern uint8_t spawn_timer,wave,wave_index,ammo,stage_id;
extern volatile uint8_t stage_due;
volatile uint8_t stage_wave_goal;
uint8_t stage_waves_completed,wave_in_progress;
/* Set by player_hit; a wave cleared without it earns a bonus. */
uint8_t wave_damaged;
extern uint16_t score;
uint8_t difficulty=DIFFICULTY_NORMAL;
static uint16_t wave_rng;

/* Eight wave shapes. The first four are the original pairs (both jets share
   a direction and curve, the second 18 steps behind). The rest mix them:
   one jet from ahead and one from behind, opposite curves, a side-by-side
   entry, and a long stagger. Each row: first jet's direction (1 = from
   ahead) and curve, second jet's direction and curve, then the gap in
   steps before the second jet. Plain bytes, no per-jet bit shifts. */
#define WAVE_SHAPES 8
typedef struct { uint8_t direction[2],pattern[2],gap; } WaveShape;
static const WaveShape wave_shapes[WAVE_SHAPES]={
    {{1,1},{0,0},18},{{0,0},{0,0},18},{{1,1},{1,1},18},{{0,0},{1,1},18},
    {{1,0},{0,0},24},{{1,1},{1,0},18},{{1,1},{0,0},0},{{0,0},{0,0},36},
};

#define WAVE_LANE 24
#define WAVE_LIFETIME 132
/* The rear curve is the negated front curve at the same depth. Generate
   the two offsets side by side using the original integer formulas. */
#define PATH_AT(depth) {WAVE_LANE*(32+(depth))/80, WAVE_LANE*(66L-(depth))*(32+(depth))/5280}
#define PATH_8(depth) PATH_AT(depth), PATH_AT(depth+1), PATH_AT(depth+2), PATH_AT(depth+3), \
                      PATH_AT(depth+4), PATH_AT(depth+5), PATH_AT(depth+6), PATH_AT(depth+7)
static const int8_t wave_paths[WAVE_LIFETIME+1][2]={
    PATH_8(0), PATH_8(8), PATH_8(16), PATH_8(24),
    PATH_8(32), PATH_8(40), PATH_8(48), PATH_8(56),
    PATH_8(64), PATH_8(72), PATH_8(80), PATH_8(88),
    PATH_8(96), PATH_8(104), PATH_8(112), PATH_8(120),
    PATH_AT(128), PATH_AT(129), PATH_AT(130), PATH_AT(131), PATH_AT(132),
};
#undef PATH_8
#undef PATH_AT

int16_t enemy_path_x(const Enemy *enemy) BANKED {
    uint8_t age=enemy->age;
    uint8_t depth=enemy->direction ? age : WAVE_LIFETIME-age;
    int16_t lane=enemy->lane;
    if(age<=WAVE_LIFETIME && (lane==WAVE_LANE || lane==-WAVE_LANE)) {
        int8_t x=wave_paths[depth][enemy->pattern!=0];
        if(enemy->pattern && !enemy->direction) x=-x;
        return lane<0 ? -x : x;
    }
    if(enemy->pattern) return (int32_t)lane*(66-(int16_t)age)*(32+depth)/5280;
    return lane*(32+depth)/80;
}

void begin_waves(uint8_t combat_stage) BANKED {
    stage_waves_completed=0;
    wave_in_progress=0;
    stage_wave_goal=0;
    if(!combat_stage) return;
    /* Seed the stage quota from the player's Start timing on a new run. */
    if(!stage_id) wave_rng=(sys_time ^ ((uint16_t)DIV_REG<<8)) | 1u;
    wave_rng=(wave_rng>>1)^((wave_rng&1u) ? 0xB400u : 0);
    stage_wave_goal=4+(wave_rng&1u);
    wave_index=(uint8_t)(wave_rng>>8)&(WAVE_SHAPES-1);
}

/* Called only when both enemy slots are clear, including their explosions. */
void update_waves(void) BANKED {
    uint8_t i;
    Enemy *enemy;
    if(wave_in_progress) {
        if(stage_waves_completed+1==stage_wave_goal && (incoming[0].active || incoming[1].active)) return;
        wave_in_progress=0;
        if(!wave_damaged) score+=50;
        if(++stage_waves_completed==stage_wave_goal) {
            stage_due=1;
            return;
        }
    }
    if(spawn_timer) return;
    selected_targets=0;
    missile.active=missile2.active=0;
    for(i=0;i<2;i++) {
        const WaveShape *shape=&wave_shapes[wave_index&(WAVE_SHAPES-1)];
        enemy=&enemies[i];
        enemy->active=1;enemy->age=0;enemy->boom=0;
        enemy->lane=i ? WAVE_LANE : -WAVE_LANE;
        enemy->direction=shape->direction[i];
        enemy->pattern=shape->pattern[i];
        enemy->delay=i ? shape->gap : 0;
        enemy->bank=((enemy->lane<0)==enemy->direction) ? 1 : 2;
    }
    wave_in_progress=1;wave_damaged=0;
    wave_index++;wave++;spawn_timer=40;
    if(wave>1 && ammo<10) ammo+=3;
}

void clear_combat(void) BANKED {
    uint8_t i;
    for(i=0;i<2;i++) {enemies[i].active=0;incoming[i].active=0;enemy_visual[i]=255;shots[i].active=0;}
    missile.active=missile2.active=0;selected_targets=0;lock=2;
}

extern uint8_t health,invincible,px,py,state,death_pose;
extern volatile uint8_t death_frames;
void player_hit(void) BANKED {
    static const uint8_t hit_grace[DIFFICULTY_COUNT]={90,60,42};
    uint8_t x,y;
    if(invincible || !health) return;
    health--;wave_damaged=1;invincible=hit_grace[difficulty]-STAGE_TIER(stage_id)*8;
    if(health) {audio_sfx(2);return;}
    if(roll_active && roll_point(px,py,&x,&y)) {
        px=x<16 ? 16 : x>144 ? 144 : x;
        py=y<16 ? 16 : y>112 ? 112 : y;
    }
    roll_cancel();state=5;death_frames=0;death_pose=255;
    /* A continue replays the interrupted wave without losing cleared waves. */
    if(wave_in_progress) {
        wave_in_progress=0;
        wave_index--;wave--;
    }
    clear_combat();audio_sfx(3);
}
