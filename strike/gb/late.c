/* Second half of every frame plus menus and stage flow. Bank 1: runs once the ground stream has finished. */
#pragma bank 1
#include "game.h"
uint8_t hud[40],hudshown[40],hudrows; uint8_t en_id[14];
static uint8_t hudi; static uint8_t sector,dstage; static uint8_t bossw; extern const uint8_t*path6;
enum{HEAD,OVERT,CROSS,SPLIT,HELIX,DIVE,BOSS,HVY,GROUND,HEAVY};
enum{MIG21,MIG29,SU27,SU47,MIG23,MIG31,SU25,SU57,AN26,TU22,LUN,IL76,TU95,TU160,KC135,GDESERT,GICE,GBASE,CARR};
static const uint8_t hpk[10]={2,3,4,6,3,5,5,6,9,10};
/* per sector: pattern, count, type. GROUND: that many targets go by; HEAVY: a large aircraft, shot down part by part */
static const uint8_t plan[8][36]={
 {HEAD,3,MIG21,OVERT,2,MIG23,SPLIT,4,MIG21,CROSS,3,MIG23,OVERT,3,MIG21,HEAD,4,MIG23,DIVE,3,MIG21,HEAVY,1,LUN,255},
 {OVERT,3,SU25,GROUND,14,GDESERT,SPLIT,4,SU25,CROSS,4,MIG23,GROUND,18,GDESERT,HEAD,5,SU25,HELIX,4,MIG23,HEAVY,1,IL76,255},
 {SPLIT,4,MIG29,HELIX,4,MIG23,HVY,2,AN26,OVERT,4,MIG29,HEAD,5,MIG23,HVY,2,AN26,DIVE,4,MIG29,SPLIT,5,MIG23,HELIX,4,MIG29,255},
 {HEAD,5,MIG29,OVERT,4,SU27,CROSS,5,MIG29,HELIX,4,SU27,DIVE,4,MIG29,SPLIT,5,SU27,OVERT,5,MIG29,BOSS,1,SU47,255},
 {DIVE,4,MIG31,GROUND,18,GICE,OVERT,5,MIG31,HEAD,5,SU25,GROUND,22,GICE,HELIX,5,MIG31,HVY,2,TU22,SPLIT,5,MIG31,HVY,3,TU22,255},
 {HELIX,5,SU27,CROSS,5,MIG31,OVERT,5,SU27,DIVE,5,MIG31,HEAD,5,SU27,SPLIT,5,MIG31,OVERT,5,SU27,HELIX,5,MIG31,HEAVY,1,TU95,255},
 {OVERT,5,SU57,HEAD,5,SU27,HVY,3,TU22,DIVE,5,SU57,HELIX,5,SU27,CROSS,4,TU22,SPLIT,5,SU57,OVERT,5,SU27,HELIX,5,SU57,255},
 {SPLIT,5,SU57,GROUND,22,GBASE,OVERT,5,SU57,HELIX,5,SU27,GROUND,26,GBASE,CROSS,5,SU57,HEAD,5,SU27,HEAVY,1,TU160,BOSS,2,SU47,255}};
static uint8_t curk,gleft,gi;
static const char*const names[8]={"OPEN WATER","DUST DEVIL","GREENLINE","NEON GRID","WHITEOUT","FIRE RIDGE","ABOVE IT ALL","BLACK GATE"};
static uint8_t gl(char c){if(c>='0'&&c<='9')return c-'0';if(c>='A'&&c<='Z')return c-'A'+10;if(c=='!')return 36;if(c=='.')return 37;return 38;}
void puts_at(uint8_t p,const char*s){while(*s)hud[p++]=gl(*s++);}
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
  for(g=gmode==1?6:hudrows==2?12:5;g&&n<3;g--){ if(++hudi>=40)hudi=0; if(hud[hudi]!=hudshown[hudi]){hudshown[hudi]=hud[hudi]; *q++=hudi<20?hudi:hudi+12; *q++=HUDBASE+hud[hudi]; n++;} }
  hqn=n;
}
#endif
void spawn(uint8_t pat,uint8_t i,uint8_t kind,uint8_t slot){
  uint8_t k; Enemy*e=en; for(k=0;k<NE;k++,e++)if(!e->on)break; if(k==NE)return;
  memset(e,0,sizeof(Enemy)); e->on=1;alive++;
#ifndef CGB
  e->lk=255;dl[k].k=0;
#endif
 e->pat=pat;e->mir=i&1;
  e->type=slot; e->kind=kind; if(kind<10)e->hp=hpk[kind]; if(kind==AN26)e->fired=9;
  k=(i+1)>>1; e->px=-128;
  switch(pat){
    case HEAD:e->t=-(int16_t)(i*24);e->ox=(DIV_REG&31)-16;e->oy=(DIV_REG>>5)-4;break;
    case OVERT:e->t=-(int16_t)(i*18);e->ox=k*7;e->oy=-(k<<2);break;
    case CROSS:e->t=-(int16_t)(i*17);e->mir=(wave>>1)&1;e->oy=(i&1)?6:-6;break;
    case SPLIT:e->t=-(int16_t)(k*10);e->ox=(i&1)?-(k*9):k*9;e->oy=-(k*4);if(!i)e->ox=0;break;
    case HELIX:e->t=-(int16_t)(i*24);e->mir=0;break;
    case DIVE:e->t=-(int16_t)(i*22);e->ox=(i&1)?-k*5:k*8;break;
    case HVY:e->t=-(int16_t)(i*40);e->ox=k*12;e->oy=-(k*5);break;
    case BOSS:e->boss=1;e->hp=24+stage*2;e->t=i?-90:0;e->mir=i;break;
  }
  if((int16_t)e->t<0)e->t|=0x8000; else e->t=0;
  e->path=PATHP(pat);
}
/* ground targets come up one at a time in shifting lanes; on the original Game Boy every third one is an aircraft head on */
static void ground_next(void){
  static const int8_t lane[8]={-30,34,-78,8,82,-48,56,-12}; Enemy*e=en; uint8_t k,s=0,v=gi%3==2;
#ifdef CGB
  s=st[1]==curk;
#endif
  for(k=0;k<NE;k++,e++)if(!e->on)break; if(k==NE)return;
  gi++;gleft--;
#ifndef CGB
  if(v){spawn(HEAD,0,SU25,s);return;}
#endif
  spawn(GROUND,0,curk,s); e->gnd=v?9:1; e->hp=2; e->t=30; e->ln=lane[gi&7]+(int8_t)(rnd()&15);
}
/* find a sprite slot holding this type, or have one changed; 255 = not yet */
static uint8_t slot_for(uint8_t kind){
  uint8_t i,k,u; Enemy*e;
  if(obq==1)return 255;
  if(obq==2){ st[obslot]=obkind; obq=0;
#ifdef CGB
    while(STAT_REG&2); set_sprite_palette(3+obslot,1,en_pal+obkind*4);
#endif
  }
#ifdef CGB
  if(st[0]==kind)return 0; if(st[1]==kind)return 1;
  for(i=kind>=LUN&&kind<=TU160?0:1;i!=255;i--){ u=0; for(e=en,k=0;k<NE;k++,e++)if(e->on&&e->type==i)u=1; if(!u)break; }
  if(i==255)return 255;
#else
  if(st[0]==kind)return 0; if(alive)return 255; i=0;
#endif
  obslot=i;obkind=kind;st[i]=255;obq=1; return 255;
}
void load_enemy(uint8_t slot,uint8_t type){ /* with the display off */
  uint16_t n=EN_OBJS*32u; uint8_t id=ID_EN+slot*EN_OBJS;
#ifdef CGB
  uint16_t first=id<64?(64-id)*32u:0; if(first>n)first=n;
  VBK_REG=0; if(first)vcopy(en_bank[type],en_addr[type],0x8000+id*32u,first);
  VBK_REG=1; if(n>first)vcopy(en_bank[type],en_addr[type]+first,0x8000+(id<64?0:id-64)*32u,n-first);
  VBK_REG=0; set_sprite_palette(3+slot,1,en_pal+type*4);
#else
  if(type==CARR)n=CARRIER_OBJS*32u; vcopy(en_bank[type],en_addr[type],0x8000+id*32u,n);
#endif
}
/* a fighter drops in behind: roll within two and a half seconds and it overshoots into the gunsight */
static void tail(void){
  if(roll>8){six=0;say("OVERSHOOT!");add_score(10,0);SFX(SFX_ROLL);spawn(OVERT,1,curk,st[0]==curk?0:1);return;}
  if(!(six&15))SFX(SFX_WARN);else if(!(six&7))SFX(SFX_GUN);
  if(six==75||six==1)hurt(); six--;
}
/* ---- losing the F-14: 0 it burns and blows up in the air, 1 it goes down nose first trailing fire, 2 it rolls all the way down.
 * Picked at random. 1 and 2 end on the ground. The wreckage is the twelve objects of the jet itself, let go of each other. ---- */
uint8_t doom; static uint8_t fdir,fhy; static int8_t dvy[12];
static void shatter(void){
  uint8_t k,x=plx-20; gone=over; flash=6; shake=24; roll=0; SFX(SFX_BIG);
  for(k=0;k<12;k++){ dbx[k]=x; dby[k]=k<6?ply-8:ply+8; dvy[k]=(k<6?-4:-2)-(int8_t)(rnd()&3); x+=8; if(k==5)x=plx-20; }
  boom(plx-14,ply-6,1);boom(plx+14,ply-2,1);boom(plx,ply-14,1);boom(plx+2,ply+4,1);
}
static void fall(void){
  uint8_t k,t; if(over==255)return; t=++over;
  if(t==2){ k=rnd(); doom=k<85?0:k<170?1:2; fdir=plx<80; fhy=hy; roll=0; six=0; }
  if(shake)shake--;
  hy=fhy+((shake&2)?1:0);
  if(gone){
    static const int8_t dvx[6]={-3,-2,-1,1,2,3};
    if(!(t&3)){ if(wang)wang--; bank-=bank>>2; if(spd>24)spd-=2; }
    k=(uint8_t)(t-gone); if(k<30&&!(k&7))boom(dbx[k>>2],dby[k>>2],0);
    if(k>58||t>250){over=255;return;}
    for(k=t&1;k<12;k+=2)if(dby[k]){ dbx[k]+=dvx[k>5?k-6:k]; dby[k]+=dvy[k]; if(!(t&6))dvy[k]++; if(dby[k]>150||dbx[k]>168)dby[k]=0; }
    return; }
  if(!(t&7)){ boom(plx-12+(rnd()&23),ply-6-(rnd()&7),0); SFX(t&8?SFX_BOOM:SFX_HIT); }
  if(!doom){ plf=(t&8)?15:19; if(!(t&3)&&ply>50)ply--; if(t==36)shatter(); return; }
  if(spd<56)spd++;
  if(t<14){if(t&1)ply--;} else if(t<50?(t&1):1)ply++;
  if(!(t&3)&&fhy>40)fhy--;
  if(doom==1){ plf=(t&16)?(fdir?5:1):(fdir?6:0); bank=fdir?20:-20; wang=(t&16)?2:3; wmir=!fdir; if(!(t&3)){if(fdir)plx++;else plx--;} }
  else { k=t-6;
    if(t==7)SFX(SFX_ROLL);
    if(t>6&&k<34){ static const uint8_t ra[17]={1,2,4,5,5,6,6,7,7,8,8,8,7,7,6,6,5}; uint8_t d=k>>1; roll=k; rolldir=fdir?1:-1; wang=d<11?ra[d]:ra[21-d]; wmir=(d<11)==!fdir; }
    else { roll=0; wang=2; wmir=!fdir; }
    k=(t>>1)&15; plf=42+(fdir?k:(16-k)&15); }
  if(ply>=118)shatter();
}
static void director(void){
  uint8_t i; const uint8_t*p;
  if(wt)wt--;
  if(six){if(cleared|over)six=0;else tail();}
  if(cleared){cleared++;if(cleared==200)cleared=199;return;}
  if(over){fall();return;}
  if(gmode){mission_tick();return;}
  if(gleft|gi){ /* strike run */
    if(gleft){if(!wt){ground_next();wt=16;}return;}
    if(alive)return; cruise=32; { static char b[]="TARGETS 00"; uint8_t t=0,n=ghit; while(n>9){n-=10;t++;} b[8]='0'+t;b[9]='0'+n; say(b); } add_score(ghit*2,0); if(ghit+(ghit>>1)>=gi)add_score(25,0); gi=0; wt=70; }
  if(wt||alive>1||(alive&&bossw))return;
  i=wave+1; p=&plan[stage][(uint8_t)(i+i+i)];
  if(*p==255){if(alive)return;cleared=1;music_play(MUS_CLEAR);say("SECTOR CLEAR");add_score(10*(stage+1),0);return;}
  if(*p>=BOSS&&*p!=HVY&&alive)return;
  if((i=slot_for(p[2]))==255)return;
  curk=p[2]; wave++;
  if(*p==GROUND){gleft=p[1];gi=ghit=0;cruise=24;wt=40;say("GROUND TARGETS");return;}
  if(*p==HEAVY){bossw=1;music_play(MUS_ACE);boss_start(curk);return;}
  if(*p==BOSS){if(!bossw)music_play(MUS_ACE);bossw=1;say("ENEMY ACE");}
  { uint8_t s=i; for(i=0;i<p[1];i++)spawn(p[0],i,curk,s); } wt=*p==HVY?200:130;
  if((stage||wave>2)&&wave%3==2&&!bossw&&*p!=HVY){six=150;say("CHECK SIX!");}
}
extern uint8_t t_state;
static void pause(void){ /* START: hold everything, sound included, until START again */
  uint8_t s=spd,k=J_START,j; spd=0; NR51_REG=0; pcm_hold(1); say("PAUSED");
  for(;;){ vsync(); GO1();
#ifdef CGB
    WY_REG=128; while(LY_REG<146);
#else
    plat_vbl(); GO1();
#endif
    hud_push(); j=joypad(); if((j&~k)&J_START)break; k=j; }
  spd=s; keys=j; mesgt=1; NR51_REG=0xFF; pcm_hold(0);
}
void late(void){
#ifdef CGB
  music_fetch();
#endif
  if(gmode)mission_draw();
  director(); hud_push();
#ifdef CGB
  plat_light();
#endif
  if((hit&J_START)&&!demo)pause();
}
void load_stage(void){
  uint8_t i;
  st[0]=plan[stage][2];st[1]=plan[stage][5];obq=0;gleft=gi=0;cruise=32; if(gmode<2)gmode=0;else st[0]=gmode==2?KC135:CARR;
  for(i=0;i<NE;i++){en[i].on=0;
#ifndef CGB
    dl[i].k=0;
#endif
  } for(i=0;i<3;i++)es[i].on=0; for(i=0;i<4;i++)bm[i].t=0; ps[0].on=ps[1].on=0;
  six=alive=locks=warn=shake=over=gone=cleared=bossw=roll=rollcd=flash=0; bank=vx=vy=0; plx=80;ply=88;rx=80;ry=50;hy=52;wang=0;wmir=0; wave=255;wt=100;spd=48;heat=48;burnlock=0;inv=60;plpend=0;
  if(ammo<40)ammo=40;
  for(i=0;i<14;i++)en_id[i]=en_ids[i]; path6=PATHP(BOSS);
  plat_load();
#ifdef CGB
  load_enemy(0,st[0]);load_enemy(1,st[1]); VBK_REG=1;vcopy(SMALL_B,SMALL_A,0x8000+(ID_SMALL-64)*32u,SMALL_N);VBK_REG=0;
#else
  vcopy(SMALL_B,SMALL_A,0x8000+ID_SMALL*32u,SMALL_N); load_enemy(0,st[0]);
#endif
  if(bot>>2)wave=(bot>>2)-2;
  hud_reset(); music_play(MUS_SECTOR+stage);
  { static char b[20]; static const char h[]="SECTOR 1 X3"; for(i=0;i<12;i++)b[i]=h[i]; b[7]='1'+stage;b[10]='1'+lives; say(gmode==2?"TANKER AHEAD":gmode?"CALL THE BALL":retry?b:names[stage]); if(!retry)mesgt=130; retry=1; }
  keys=J_START; /* one still held from skipping the crash must not pause */ memset((void*)shadow_OAM,0,160); t_frames=0; t_worst=0; plat_world_on(); GO1();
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
/* after a trap: the jet on the flight deck */
void deck_screen(const char*s){
  uint16_t t; uint8_t n=0; while(s[n])n++; n=80-(n<<2); plat_picture(2); for(t=0;t<9;t++){plat_fade(t);tick();}
  for(t=0;t<260;t++){tick();otext(n,8,s);onum(52,130,score);oend();if(t>40&&(hit&(J_START|J_A)))break;}
  for(t=8;t!=0xffff;t--){plat_fade(t);tick();}
}
