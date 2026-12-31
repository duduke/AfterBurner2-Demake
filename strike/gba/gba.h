#pragma once
typedef unsigned char u8; typedef signed char s8; typedef unsigned short u16; typedef short s16; typedef unsigned u32; typedef int s32;
typedef volatile u16 vu16; typedef volatile u32 vu32;
#define R16(a) (*(vu16*)(0x04000000+(a)))
#define R32(a) (*(vu32*)(0x04000000+(a)))
#define VRAM ((u16*)0x06000000)
#define PAL ((vu16*)0x05000000)
#define IWRAM __attribute__((section(".iwram"),target("arm"),long_call,noinline))
#define EWRAM __attribute__((section(".ewram")))
enum{K_A=1,K_B=2,K_SEL=4,K_START=8,K_RS=16,K_LS=32,K_U=64,K_D=128,K_R=256,K_L=512};
static inline void dma3(const void*s,void*d,u32 halfwords){R32(0xd4)=(u32)s;R32(0xd8)=(u32)d;R32(0xdc)=0x80000000|halfwords;}
static inline void dma3w(const void*s,void*d,u32 words){R32(0xd4)=(u32)s;R32(0xd8)=(u32)d;R32(0xdc)=0x84000000|words;}
