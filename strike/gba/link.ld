ENTRY(_start)
MEMORY {
  rom (rx) : ORIGIN = 0x08000000, LENGTH = 32M
  iw (rwx) : ORIGIN = 0x03000000, LENGTH = 0x7c00
  ew (rw) : ORIGIN = 0x02000000, LENGTH = 256K
}
SECTIONS {
  .header : { KEEP(*(.header)) } >rom
  .text : { *(.text*) *(.rodata*) . = ALIGN(4); } >rom
  .iw : { __iw_start = .; *(.iwram*) *(.data*) . = ALIGN(4); __iw_end = .; } >iw AT>rom
  __iw_lma = LOADADDR(.iw);
  .bss (NOLOAD) : { __bss_start = .; *(.bss*) *(COMMON) . = ALIGN(4); __bss_end = .; } >iw
  .ew (NOLOAD) : { *(.ewram*) } >ew
  .assets : { . = ALIGN(4); *(.assets*) } >rom
  .music : { . = ALIGN(4); __music = .; *(.music*) } >rom   /* last: the music converter rewrites everything from here on */
  /DISCARD/ : { *(.ARM.exidx*) *(.comment) *(.note*) }
}
