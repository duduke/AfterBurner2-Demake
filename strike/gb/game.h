#pragma once
#define FN  /* file-local, but left visible to the profiler */
#include <gb/gb.h>
#include <gb/cgb.h>
#include <gb/hardware.h>
#include <gb/isr.h>
#include <stdint.h>
#include <string.h>
#include "assets.h"
#ifdef CGB
#define NE 5
#else
#define NE 4
#endif
#define ABS8(x) ((uint8_t)((int8_t)(x)<0?-(x):(x)))
typedef struct{ uint8_t on,type,pat,mir; uint16_t t; const uint8_t*path; int8_t px,py; uint8_t fl; int8_t ox,oy; uint8_t hp,lock,mis,flash,fired,boss; uint8_t sx,sy,vis; uint8_t kind,gnd,ga; int8_t ln;
#ifndef CGB
  uint8_t lk; int8_t fx,fy;   /* cached formation offset */
#endif
}Enemy;
#ifndef CGB
typedef struct{uint8_t k,x,y,id,lock;}DL; extern DL dl[NE];   /* what draw() needs to know about each fighter */
#endif
typedef struct{ uint8_t on,t; int8_t x0,y0; uint8_t tx,ty; uint8_t sz; uint8_t sx,sy; }EShot;   /* incoming */
typedef struct{ uint8_t on,t,tgt,x0,y0,tx,ty; }PShot;
typedef struct{ uint8_t t,x,y,big; }Boom;
extern Enemy en[NE]; extern EShot es[3]; extern PShot ps[2]; extern Boom bm[4];
extern uint8_t plx,ply,hy,rx,ry,hull,lives,ammo,chain,chaint,inv,roll,frame,stage,demo,locks,warn,shake,spd,phase,wave,wt,alive,over,heat,burnlock,plf,plbuf,plshown,plpend,front,late_frames,cleared,rollcd,flash,bot;
extern int8_t bank,rolldir,vx,vy,wang; extern uint8_t wmir; extern uint8_t score[7],hi[7]; extern uint8_t keys,hit,prevk; extern uint16_t mesgt; extern uint8_t retry; void game_frame(void); void path_fetch(void);
extern uint8_t gone,dbx[12],dby[12]; /* losing the jet, see fall() in late.c */
extern uint8_t six; void hurt(void); extern uint8_t *op; extern uint8_t hud[40],hudshown[40]; extern uint8_t hudrows;

#define PATHP(n) ((const uint8_t*)(PATHS_A+path_off[n]))
#ifdef CGB
#define HUDBASE 0x64
#define HUDMAP 0x9800
#define OFONT 180
#else
#define HUDMAP 0x9C00
#define OFONT 64
#endif
extern uint8_t st[2],obq,obslot,obkind; /* what the two sprite slots hold, and the one being changed */
extern uint8_t gmode,cruise,gx,gy,bigon,ghit; /* gmode: 0 fighters, 1 boss, 2 refueling, 3 landing */
extern uint16_t t_frames,t_vbl,t_flips; extern uint8_t t_worst;
void add_score(uint8_t hundreds,uint8_t tens);
/* platform layer: plat_cgb.c / plat_dmg.c */
void plat_init(void); void plat_vbl(void); void plat_sync(void); void plat_plan(void); void plat_load(void); void mission_draw(void); void mission_tick(void); void boss_start(uint8_t kind); void mission(uint8_t m); void deck_screen(const char*s); void efire(uint8_t x,uint8_t y); void place(int8_t x,int8_t y); int8_t mul6(int8_t a,int8_t b); void boom(uint8_t x,uint8_t y,uint8_t big); uint8_t rnd(void); void spawn(uint8_t pat,uint8_t i,uint8_t kind,uint8_t slot); extern uint8_t qx,qy,qv,fe,obn,ol,rngv;
void plat_picture(uint8_t which); void plat_fade(uint8_t lv); void plat_world_on(void); void plat_blank(uint8_t on); void plat_light(void); void plat_roll(void); extern uint8_t rv_on; extern int8_t rv_c,rv_s;
void vcopy(uint8_t bank,uint16_t src,uint16_t dst,uint16_t n);
void bcopy(uint8_t bank,const uint8_t*src,uint8_t*dst,uint8_t n);
/* late phase, bank 1 */
void late(void); void flow_title(void); void load_stage(void); void music_play(uint8_t n); void music_tick(void); void music_fetch(void); void pcm_sync(void); void pcm_idle(void); void pcm_hold(uint8_t on); void say(const char*s); void hud_reset(void); void ending(void); void game_over(void);
enum{MUS_TITLE,MUS_SECTOR,MUS_ACE=9,MUS_CLEAR,MUS_OVER,MUS_ENDING}; /* slots of music_dir */
enum{SFX_NONE,SFX_GUN,SFX_BOOM,SFX_BIG,SFX_FIRE,SFX_LOCK,SFX_WARN,SFX_ROLL,SFX_HIT,SFX_START};
extern volatile uint8_t sfxq; void snd_sfx(uint8_t n);
#define SFX(n) (sfxq=(n)>sfxq?(n):sfxq)
#define GO1() SWITCH_ROM(1)
