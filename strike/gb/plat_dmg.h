/* shared between plat_dmg.c (bank 0: interrupts, copy loops, per-frame work) and plat_dmg1.c (bank 1: roll director, loading) */
#pragma once
#include "game.h"
typedef struct{uint8_t b,n; uint16_t s,d;}Run;
#define SKYROW(b) ((b)?11:0)                /* sky rows 0-4 + strip rows 5-10, and the same again from row 11 */
extern uint8_t isr_ram[48],plat[12],tvb;
extern uint8_t world,half_,scy_,bgp0,jbank,jleft,jleft3,jkind,mapst[2],stw,job,latacc,st_b[6]; extern uint16_t jsrc,jdst,st_a[6];
extern uint8_t vn,vb,vgo,hqn,pr[8],rowsn,fph,latshown; extern uint16_t vs,vd; extern int8_t r_rc[RN],r_rs[RN];
extern uint8_t rst,rn,rbuf,rlc,rscy,rpub,rjet,rdir,rqn,rqi,c_n,c_lim; extern Run rq[6]; extern uint16_t c_s,c_d;
void pump(void);
