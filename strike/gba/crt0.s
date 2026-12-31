    .section .header,"ax"
    .arm
    .global _start
_start:
    b   1f
    .incbin "header.bin"          @ 188 bytes: logo, title, checksum
1:  mov r0,#0x12
    msr cpsr_c,r0
    ldr sp,=0x03007fa0
    mov r0,#0x1f
    msr cpsr_c,r0
    ldr sp,=0x03007f00
    ldr r0,=__iw_lma
    ldr r1,=__iw_start
    ldr r2,=__iw_end
2:  cmp r1,r2
    ldrlo r3,[r0],#4
    strlo r3,[r1],#4
    blo 2b
    ldr r1,=__bss_start
    ldr r2,=__bss_end
    mov r3,#0
3:  cmp r1,r2
    strlo r3,[r1],#4
    blo 3b
    ldr r0,=main
    mov lr,pc
    bx  r0
4:  b 4b
    .pool

@ ---- interrupt entry: VBlank only ------------------------------------------------------------
    .section .iwram,"ax",%progbits
    .arm
    .global isr
isr:
    mov r3,#0x04000000
    ldr r2,[r3,#0x200]
    and r1,r2,r2,lsr #16
    add r0,r3,#0x200
    strh r1,[r0,#2]
    ldr r0,=0x03007ff8
    ldrh r2,[r0]
    orr r2,r2,r1
    strh r2,[r0]
    push {lr}
    ldr r0,=vblank
    mov lr,pc
    bx r0
    pop {lr}
    bx lr
    .pool

@ ---- textured span renderers. One screen row, 4 pixels per word --------------------------------
@ r0 dst  r1 texture row  r2 u (top bits index the row)  r3 du  [sp] fog/bank OR word  [sp+4] words (x4)
.macro SPAN name, sh, half
    .global \name
\name:
    push {r4-r11,lr}
    ldr r4,[sp,#36]
    ldr r5,[sp,#40]
1:
  .irp o,r6,r7,r8,r9
  .if \half
    ldrb \o,[r1,r2,lsr #\sh]
    add r2,r2,r3
    ldrb r10,[r1,r2,lsr #\sh]
    add r2,r2,r3
    orr \o,\o,r10,lsl #16
    orr \o,\o,\o,lsl #8
  .else
    ldrb \o,[r1,r2,lsr #\sh]
    add r2,r2,r3
    ldrb r10,[r1,r2,lsr #\sh]
    add r2,r2,r3
    ldrb r11,[r1,r2,lsr #\sh]
    add r2,r2,r3
    ldrb lr,[r1,r2,lsr #\sh]
    add r2,r2,r3
    orr \o,\o,r10,lsl #8
    orr \o,\o,r11,lsl #16
    orr \o,\o,lr,lsl #24
  .endif
    orr \o,\o,r4
  .endr
    stmia r0!,{r6-r9}
    subs r5,r5,#4
    bgt 1b
    pop {r4-r11,lr}
    bx lr
.endm
SPAN span7, 25, 0
SPAN span7h,25, 1
SPAN span6, 26, 0
SPAN span5, 27, 0
SPAN span4, 28, 0
SPAN span8, 24, 0
SPAN span8h,24, 1

    .global fill32            @ r0 dst r1 word r2 words (multiple of 4)
fill32:
    push {r4-r5}
    mov r3,r1
    mov r4,r1
    mov r5,r1
1:  stmia r0!,{r1,r3-r5}
    subs r2,r2,#4
    bgt 1b
    pop {r4-r5}
    bx lr
