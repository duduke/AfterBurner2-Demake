/* Second half of every frame plus menus and stage flow. Bank 1: runs once the ground stream has finished. */
#pragma bank 1
#include "game.h"
uint8_t hud[40],hudshown[40],hudrows; uint8_t en_id[14];
static uint8_t hudi; static uint8_t sector,dstage; static uint8_t bossw; extern uint16_t path6;
enum{HEAD,OVERT,CROSS,SPLIT,HELIX,DIVE,BOSS};
static const uint8_t types[8][2]={{0,1},{0,1},{1,0},{1,2},{2,0},{2,1},{1,2},{2,1}};
static const uint8_t plan[8][24]={
 {HEAD,3,OVERT,2,SPLIT,4,CROSS,3,OVERT,3,HEAD,4,DIVE,3,SPLIT,4,OVERT,4,255},
 {OVERT,3,CROSS,4,HEAD,4,DIVE,3,HELIX,4,SPLIT,4,CROSS,4,OVERT,4,HEAD,5,255},
 {SPLIT,4,HELIX,4,OVERT,4,CROSS,4,HEAD,5,DIVE,4,SPLIT,5,OVERT,4,HELIX,4,255},
 {HEAD,5,OVERT,4,CROSS,5,HELIX,4,DIVE,4,SPLIT,5,OVERT,5,BOSS,1,255},
 {DIVE,4,OVERT,5,HEAD,5,CROSS,5,HELIX,5,SPLIT,5,DIVE,5,OVERT,5,HEAD,5,HELIX,5,255},
 {HELIX,5,CROSS,5,OVERT,5,DIVE,5,HEAD,5,SPLIT,5,OVERT,5,CROSS,5,DIVE,5,HELIX,5,255},
 {OVERT,5,HEAD,5,DIVE,5,HELIX,5,CROSS,5,SPLIT,5,OVERT,5,HEAD,5,HELIX,5,SPLIT,5,255},
 {SPLIT,5,OVERT,5,HELIX,5,DIVE,5,CROSS,5,OVERT,5,HEAD,5,HELIX,5,BOSS,2,255}};
static const char*const names[8]={"OPEN WATER","DUST DEVIL","GREENLINE","NEON GRID","WHITEOUT","FIRE RIDGE","ABOVE IT ALL","BLACK GATE"};
static uint8_t gl(char c){if(c>='0'&&c<='9')return c-'0';if(c>='A'&&c<='Z')return c-'A'+10;if(c=='!')return 36;if(c=='.')return 37;return 38;}
static void puts_at(uint8_t p,const char*s){while(*s)hud[p++]=gl(*s++);}
void say(const char*s){uint8_t n=0,i;for(i=20;i<40;i++)hud[i]=38;while(s[n])n++;puts_at(20+((20-n)>>1),s);mesgt=100;hudrows=2;}
void hud_reset(void){uint8_t i;for(i=0;i<40;i++){hud[i]=38;hudshown[i]=255;}hudrows=1;mesgt=0;}
#ifdef CGB
static void hud_push(void){ /* at most two changed cells per frame, waiting for the LCD to leave VRAM alone */
  uint8_t n=0,g=10; while(g--&&n<2&&(uint8_t)(LY_REG-139)>6){ if(++hudi>=40)hudi=0; if(hud[hudi]!=hudshown[hudi]){hudshown[hudi]=hud[hudi]; set_vram_byte((uint8_t*)(HUDMAP+(hudi<20?hudi:hudi+12)),HUDBASE+hud[hudi]);n++;} }
}
#else
extern uint8_t hqn,hq[8]; /* the floor interrupt owns every HBlank, so changed cells are queued for plat_vbl */
static void hud_push(void){
  uint8_t g,n=0; uint8_t*q=hq; if(hqn)return;
  for(g=hudrows==2?12:5;g&&n<3;g--){ if(++hudi>=40)hudi=0; if(hud[hudi]!=hudshown[hudi]){hudshown[hudi]=hud[hudi]; *q++=hudi<20?hudi:hudi+12; *q++=HUDBASE+hud[hudi]; n++;} }
  hqn=n;
}
#endif
static void spawn(uint8_t pat,uint8_t i){
  uint8_t k; Enemy*e=en; for(k=0;k<NE;k++,e++)if(!e->on)break; if(k==NE)return;
  memset(e,0,sizeof(Enemy)); e->on=1;alive++;
#ifndef CGB
  e->lk=255;dl[k].k=0;
#endif
 e->pat=pat;e->mir=i&1;
  e->type=wave&1; e->boss=0; e->hp=2+(e->type?typB:typA);
#ifndef CGB
  e->type=0;
#endif
  k=(i+1)>>1; e->px=-128;
  switch(pat){
    case HEAD:e->t=-(int16_t)(i*24);e->ox=(DIV_REG&31)-16;e->oy=(DIV_REG>>5)-4;break;
    case OVERT:e->t=-(int16_t)(i*18);e->ox=k*7;e->oy=-(k<<2);break;
    case CROSS:e->t=-(int16_t)(i*17);e->mir=(wave>>1)&1;e->oy=(i&1)?6:-6;break;
    case SPLIT:e->t=-(int16_t)(k*10);e->ox=(i&1)?-(k*9):k*9;e->oy=-(k*4);if(!i)e->ox=0;break;
    case HELIX:e->t=-(int16_t)(i*24);e->mir=0;break;
    case DIVE:e->t=-(int16_t)(i*22);e->ox=(i&1)?-k*5:k*8;break;
    case BOSS:e->boss=1;e->type=1;e->hp=24+stage*2;e->t=i?-90:0;e->mir=i;break;
  }
  if((int16_t)e->t<0)e->t|=0x8000; else e->t=0;
  e->path=pathbuf+path_off[pat];
}
static void load_enemy(uint8_t slot,uint8_t type){ /* stage load or, for the ace, one blanked frame */
  uint16_t n=EN_OBJS*32u; uint8_t id=ID_EN+slot*EN_OBJS;
#ifdef CGB
  uint16_t first=id<64?(64-id)*32u:0; if(first>n)first=n;
  VBK_REG=0; if(first)vcopy(en_bank[type],en_addr[type],0x8000+id*32u,first);
  VBK_REG=1; if(n>first)vcopy(en_bank[type],en_addr[type]+first,0x8000+(id<64?0:id-64)*32u,n-first);
  VBK_REG=0; set_sprite_palette(3+slot,1,en_pal+type*4);
#else
  vcopy(en_bank[type],en_addr[type],0x8000+id*32u,n);
#endif
}
/* a fighter drops in behind: roll within two and a half seconds and it overshoots into the gunsight */
static void tail(void){
  if(roll>8){six=0;say("OVERSHOOT!");add_score(10,0);SFX(SFX_ROLL);spawn(OVERT,1);return;}
  if(!(six&15))SFX(SFX_WARN);else if(!(six&7))SFX(SFX_GUN);
  if(six==75||six==1)hurt(); six--;
}
static void director(void){
  uint8_t i; const uint8_t*p;
  if(wt)wt--;
  if(six){if(cleared|over)six=0;else tail();}
  if(cleared){cleared++;if(cleared==200)cleared=199;return;}
  if(over){over++;return;}
  if(wt||alive>1||(alive&&bossw))return;
  p=&plan[stage][(uint8_t)(wave+1)<<1];
  if(*p==255){if(alive)return;cleared=1;music_play(MUS_CLEAR);say("SECTOR CLEAR");add_score(10*(stage+1),0);return;}
  if(*p==BOSS){if(alive)return;bossw=1;music_play(MUS_ACE);say("ENEMY ACE");
#ifndef CGB
    plat_blank(1); load_enemy(0,3); plat_blank(0);
#endif
  }
  wave++; for(i=0;i<p[1];i++)spawn(p[0],i); wt=130;
  if((stage||wave>2)&&wave%3==2&&!bossw){six=150;say("CHECK SIX!");}
}
extern uint8_t t_state;
static void pause(void){ /* START: hold everything, sound included, until START again */
  uint8_t s=spd,k=J_START,j; spd=0; NR51_REG=0; say("PAUSED");
  for(;;){ vsync(); GO1();
#ifdef CGB
    WY_REG=128; while(LY_REG<146);
#else
    plat_vbl(); GO1();
#endif
    hud_push(); j=joypad(); if((j&~k)&J_START)break; k=j; }
  spd=s; keys=j; mesgt=1; NR51_REG=0xFF;
}
void late(void){
#ifdef CGB
  music_fetch();
#endif
  director(); hud_push();
#ifdef CGB
  plat_light();
#endif
  if((hit&J_START)&&!demo)pause();
}
void load_stage(void){
  uint8_t i;
  typA=types[stage][0];typB=types[stage][1]; if(stage==3||stage==7)typB=3;
  for(i=0;i<NE;i++){en[i].on=0;
#ifndef CGB
    dl[i].k=0;
#endif
  } for(i=0;i<3;i++)es[i].on=0; for(i=0;i<4;i++)bm[i].t=0; ps[0].on=ps[1].on=0;
  six=alive=locks=warn=shake=over=cleared=bossw=roll=rollcd=flash=0; bank=vx=vy=0; plx=80;ply=88;rx=80;ry=50;hy=52;wang=0;wmir=0; wave=255;wt=100;spd=48;heat=48;burnlock=0;inv=60;plpend=0;
  if(ammo<40)ammo=40;
  for(i=0;i<14;i++)en_id[i]=en_ids[i]; path6=path_off[6];
  plat_load();
#ifdef CGB
  vcopy(PATHS_B,PATHS_A,(uint16_t)pathbuf,PATH_BYTES);
#endif
#ifdef CGB
  load_enemy(0,typA);load_enemy(1,typB); VBK_REG=1;vcopy(SMALL_B,SMALL_A,0x8000+(ID_SMALL-64)*32u,SMALL_N);VBK_REG=0;
#else
  load_enemy(0,typA); vcopy(SMALL_B,SMALL_A,0x8000+ID_SMALL*32u,SMALL_N);
#endif
#ifndef CGB
#endif
  hud_reset(); music_play(MUS_SECTOR+stage);
  { static char b[20]; static const char h[]="SECTOR 1 X3"; for(i=0;i<12;i++)b[i]=h[i]; b[7]='1'+stage;b[10]='1'+lives; say(retry?b:names[stage]); if(!retry)mesgt=130; retry=1; }
  t_frames=0; t_worst=0; plat_world_on(); GO1();
}
/* ---- text made of 8x8 objects, used over full-screen pictures ---- */
static uint8_t on;
static void otext(uint8_t x,uint8_t y,const char*s){uint8_t*o=(uint8_t*)shadow_OAM+(on<<2);while(*s){if(*s!=' '&&on<40){*o++=y+16;*o++=x+8;*o++=OFONT+gl(*s);*o++=0;on++;}x+=8;s++;}}
static void onum(uint8_t x,uint8_t y,const uint8_t*d){uint8_t i;static char b[8];for(i=0;i<7;i++)b[i]='0'+d[i];b[7]=0;otext(x,y,b);}
static void oend(void){uint8_t i;for(i=on<<2;i<160;i++)((uint8_t*)shadow_OAM)[i]=0;on=0;}
static void tick(void){vsync();GO1();music_fetch();music_tick();prevk=keys;keys=joypad();hit=keys&~prevk;frame++;}
void flow_title(void){
  uint16_t t; uint8_t i; char s[2]; s[1]=0;
  plat_picture(0); music_play(MUS_TITLE); demo=0; bot&=3;
  for(i=0;i<9;i++){plat_fade(i);tick();}
  for(t=0;t<1000;t++){
    tick(); if(hit&(J_UP|J_RIGHT)){sector=(sector+1)&7;SFX(SFX_LOCK);t=0;} if(hit&(J_DOWN|J_LEFT)){sector=(sector-1)&7;SFX(SFX_LOCK);t=0;}
    if(!(t&32))otext(36,120,"PRESS START"); s[0]='1'+sector;otext(44,132,"SECTOR ");otext(108,132,s); oend();
    if(hit&(J_START|J_A)){SFX(SFX_START);for(i=0;i<30;i++)tick();goto go;}
  }
  demo=1;
go:
  for(i=8;i!=255;i--){plat_fade(i);tick();}
  stage=demo?dstage:sector; if(demo)dstage=(dstage+3)&7;
  for(i=0;i<7;i++)score[i]=0; hull=4;lives=2;ammo=40;chain=chaint=0;frame=0;retry=0;
}
static void hiscore(void){uint8_t i;for(i=0;i<7;i++){if(score[i]>hi[i])break;if(score[i]<hi[i])return;}for(i=0;i<7;i++)hi[i]=score[i];}
void game_over(void){
  uint16_t t; hiscore(); plat_picture(1); music_play(MUS_OVER); for(t=0;t<9;t++){plat_fade(t);tick();}
  for(t=0;t<700;t++){tick();otext(44,8,"GAME OVER");onum(52,112,score);otext(44,126,"HI");onum(64,126,hi);if(!(t&32)&&t<600)otext(48,20,"CONTINUE");oend();
    if(t>30&&(hit&J_START)){uint8_t i;for(i=0;i<7;i++)score[i]=0;lives=2;retry=0;break;}}
  for(t=8;t!=0xffff;t--){plat_fade(t);tick();}
}
void ending(void){
  uint16_t t; hiscore(); plat_picture(1); music_play(MUS_ENDING); for(t=0;t<9;t++){plat_fade(t);tick();}
  for(t=0;t<1400;t++){tick();otext(36,10,"SKIES CLEAR");otext(44,24,"HEAD HOME");onum(52,120,score);oend();if(t>120&&(hit&J_START))break;}
  for(t=8;t!=0xffff;t--){plat_fade(t);tick();}
}
