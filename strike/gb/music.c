/* Four-voice player: lead on pulse 1, arpeggiated power chords or harmony on pulse 2, wave bass, noise drums.
 * One row is a 16th note; row length is 8.8 fixed point so the tempo matches the GBA score. */
#include "game.h"
enum{SONG_ONCE=1,SONG_SHAPES=2}; /* shapes: chord rows are 128|shape<<4|root above G#2 (converted music), not open and muted fifths */
static const uint8_t shape1[8]={7,4,3,5,3,4,4,3},shape2[8]={12,7,7,7,6,8,10,10};
static uint8_t have,mb,row[4],n1,n2,n3,flags,playing,arp,arpk,a1,a2,s4,s1,cur,vib,kick; static uint16_t ma,rows,loop,ri,acc,step,f1,f3;
static const uint8_t wave_bass[16]={0xFF,0xFE,0xDC,0xBA,0x98,0x76,0x65,0x54,0xCB,0xA9,0x87,0x65,0x43,0x21,0x10,0x00};
void music_play(uint8_t n){
  uint8_t i;
  NR52_REG=0x80;NR51_REG=0xFF;NR50_REG=0x77;NR30_REG=0;for(i=0;i<16;i++)((volatile uint8_t*)0xFF30)[i]=wave_bass[i];NR30_REG=0x80;NR32_REG=0;
  NR10_REG=0;NR12_REG=0;NR22_REG=0;NR42_REG=0;NR14_REG=0x80;NR24_REG=0x80;NR44_REG=0x80;
  { const Song*s=&music_dir.s[n]; mb=s->bank;ma=s->addr;rows=s->rows;step=s->step;loop=s->loop;flags=s->flags; }
  ri=0;acc=0;playing=1;n1=n2=n3=s1=s4=arp=kick=0;have=0;
}
/* a song longer than one bank (4096 rows) starts on a bank boundary.
 * the score lives in switched banks, so the next row is fetched during the late phase */
void music_fetch(void){if(have||!playing||ri>=rows)return;bcopy(mb+(uint8_t)(ri>>12),(const uint8_t*)(ma+((ri&0xfff)<<2)),row,4);have=1;}
FN void drum(uint8_t d){
  static const uint8_t v[7]={0,0x41,0x52,0xA2,0xB1,0xC2,0x94},p[7]={0,0x11,0x12,0x56,0x55,0x34,0x20};
  if(d==4||d==3){kick=6;} if(s4)return; NR41_REG=0;NR42_REG=v[d];NR43_REG=p[d];NR44_REG=0x80;
}
static void sfx_run(void){
  uint8_t q=sfxq; sfxq=0;
  if(s4&&!--s4){cur=0;} if(s1&&!--s1){NR12_REG=0;NR14_REG=0x80;NR10_REG=0;}
  if(q==SFX_LOCK){NR10_REG=0;NR11_REG=0x80;NR12_REG=0xA2;NR13_REG=0x90;NR14_REG=0x87;s1=7;}
  else if(q==SFX_WARN){NR10_REG=0x1C;NR11_REG=0x40;NR12_REG=0xC1;NR13_REG=0x60;NR14_REG=0x87;s1=9;}
  else if(q==SFX_START){NR10_REG=0x27;NR11_REG=0x80;NR12_REG=0xC5;NR13_REG=0x00;NR14_REG=0x86;s1=30;}
  else if(q&&(q>=cur||!s4)){ static const uint8_t v[10]={0,0x91,0xF3,0xF6,0xC3,0,0,0x0A,0xF4,0},p[10]={0,0x33,0x65,0x76,0x43,0,0,0x42,0x6B,0},l[10]={0,3,22,55,20,0,0,22,34,0};
    if(l[q]){cur=q;s4=l[q];NR41_REG=0;NR42_REG=v[q];NR43_REG=p[q];NR44_REG=0x80;} }
  if(cur==SFX_FIRE&&!(s4&3))NR43_REG=0x43+((20-s4)&0x1c?0x10:0); 
}
void music_tick(void){
  uint8_t n; uint16_t f;
  sfx_run(); if(!playing)return;
  if(acc<0x100){ /* new row */
      if(!have&&(ri<rows))return; acc+=step;
      if(ri>=rows){ if(flags&SONG_ONCE){playing=0;NR12_REG=0;NR22_REG=0;NR32_REG=0;NR14_REG=0x80;NR24_REG=0x80;return;} ri=loop; }
      have=0; ri++; if(ri>=rows&&!(flags&SONG_ONCE))ri=loop;
      if(n=row[0]){ if(n==1){if(!s1){NR12_REG=0x51;NR14_REG=0x80|(f1>>8);}n1=0;} else {n1=n;vib=0;f1=freqs[n];if(!s1){NR10_REG=0;NR11_REG=0x80;NR12_REG=0xC4;NR13_REG=(uint8_t)f1;NR14_REG=0x80|(f1>>8);}} }
      if(n=row[1]){ if(n==1){if(!arp){NR22_REG=0;NR24_REG=0x80;}n2=0;} else if(n&128){arp=1;arpk=0;NR21_REG=0x40;if(flags&SONG_SHAPES){n2=21+(n&15);n=(n>>4)&7;a1=shape1[n];a2=shape2[n];NR22_REG=0x84;}else{n2=n&63;a1=7;a2=12;NR22_REG=(n&64)?0x71:0x84;}f=freqs[n2];NR23_REG=(uint8_t)f;NR24_REG=0x80|(f>>8);} else {arp=0;n2=n;f=freqs[n];NR21_REG=0x40;NR22_REG=0x74;NR23_REG=(uint8_t)f;NR24_REG=0x80|(f>>8);} }
      if(n=row[2]){ if(n==1){NR32_REG=0;n3=0;} else {n3=n;f3=freqs[n+12>95?95:n+12]; f3=freqs[n]; NR30_REG=0x80;NR32_REG=0x20;NR33_REG=(uint8_t)f3;NR34_REG=0x80|(f3>>8);} }
      if(row[3])drum(row[3]);
    }
  acc-=0x100;
  if(n1&&!s1){ if(++vib>12){static const int8_t v[8]={0,1,2,1,0,-1,-2,-1};NR13_REG=(uint8_t)(f1+v[vib&7]);if(vib>200)vib=16;} }
  if(arp&&n2){ if(++arpk==6)arpk=0; if(!(arpk&1)){f=freqs[n2+(arpk==2?a1:arpk==4?a2:0)];NR23_REG=(uint8_t)f;NR24_REG=(f>>8);} }
  if(kick){ static const uint8_t k[7]={0,18,20,23,27,32,40}; f=freqs[k[kick]]; if(--kick){NR32_REG=0x20;}else{f=f3;if(!n3)NR32_REG=0;} NR33_REG=(uint8_t)f;NR34_REG=f>>8; }
}
