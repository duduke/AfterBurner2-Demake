#pragma bank 171

#include "hUGEDriver.h"
#include "music_data.h"
#include <stddef.h>

static const unsigned char order_cnt = 62;

































































static const unsigned char* const order1[] = {music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0};
static const unsigned char* const order2[] = {music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192};
static const unsigned char* const order3[] = {music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384};
static const unsigned char* const order4[] = {music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576};

static const hUGEDutyInstr_t duty_instruments[] = {
    {0,64,80,0,128},
    {0,64,96,0,128},
    {0,64,112,0,128},
    {0,128,66,0,128},
    {0,128,82,0,128},
    {0,128,98,0,128},
    {0,0,65,0,128},
    {0,0,81,0,128},
    {0,128,82,0,128},
    {0,128,98,0,128},
};
static const hUGEWaveInstr_t wave_instruments[] = {
    {0,64,0,0,128},
};
static const hUGENoiseInstr_t noise_instruments[] = {
    {130,0,0,0,0},
    {129,0,0,0,0},
    {65,0,0,0,0},
    {99,0,0,0,0},
    {98,0,0,0,0},
};

static const unsigned char waves[] = {
    1,35,69,103,137,171,205,239,254,220,186,152,118,84,50,16,
};

const void __at(171) __bank_super_stripe_song;
const hUGESong_t super_stripe_song = {5, &order_cnt, order1, order2, order3,order4, duty_instruments, wave_instruments, noise_instruments, NULL, waves};

extern const unsigned char super_stripe_P0[];
extern const unsigned char super_stripe_P1[];
extern const unsigned char super_stripe_P2[];
extern const unsigned char super_stripe_P3[];
extern const unsigned char super_stripe_P4[];
extern const unsigned char super_stripe_P5[];
extern const unsigned char super_stripe_P6[];
extern const unsigned char super_stripe_P7[];
extern const unsigned char super_stripe_P8[];
extern const unsigned char super_stripe_P9[];
extern const unsigned char super_stripe_P10[];
extern const unsigned char super_stripe_P11[];
extern const unsigned char super_stripe_P12[];
extern const unsigned char super_stripe_P13[];
extern const unsigned char super_stripe_P14[];
extern const unsigned char super_stripe_P15[];
extern const unsigned char super_stripe_P16[];
extern const unsigned char super_stripe_P17[];
extern const unsigned char super_stripe_P18[];
extern const unsigned char super_stripe_P19[];
extern const unsigned char super_stripe_P20[];
extern const unsigned char super_stripe_P21[];
extern const unsigned char super_stripe_P22[];
extern const unsigned char super_stripe_P23[];
extern const unsigned char super_stripe_P24[];
extern const unsigned char super_stripe_P25[];
extern const unsigned char super_stripe_P26[];
extern const unsigned char super_stripe_P27[];
extern const unsigned char super_stripe_P28[];
extern const unsigned char super_stripe_P29[];
extern const unsigned char super_stripe_P30[];
extern const unsigned char super_stripe_P31[];
extern const unsigned char super_stripe_P32[];
extern const unsigned char super_stripe_P33[];
extern const unsigned char super_stripe_P34[];
extern const unsigned char super_stripe_P35[];
extern const unsigned char super_stripe_P36[];
extern const unsigned char super_stripe_P37[];
extern const unsigned char super_stripe_P38[];
extern const unsigned char super_stripe_P39[];
extern const unsigned char super_stripe_P40[];
extern const unsigned char super_stripe_P41[];
extern const unsigned char super_stripe_P42[];
extern const unsigned char super_stripe_P43[];
extern const unsigned char super_stripe_P44[];
extern const unsigned char super_stripe_P45[];
extern const unsigned char super_stripe_P46[];
extern const unsigned char super_stripe_P47[];
extern const unsigned char super_stripe_P48[];
extern const unsigned char super_stripe_P49[];
extern const unsigned char super_stripe_P50[];
extern const unsigned char super_stripe_P51[];
extern const unsigned char super_stripe_P52[];
extern const unsigned char super_stripe_P53[];
extern const unsigned char super_stripe_P54[];
extern const unsigned char super_stripe_P55[];
extern const unsigned char super_stripe_P56[];
extern const unsigned char super_stripe_P57[];
extern const unsigned char super_stripe_P58[];
extern const unsigned char super_stripe_P59[];
extern const unsigned char super_stripe_P60[];
extern const unsigned char super_stripe_P61[];
extern const unsigned char super_stripe_P62[];
const MusicPattern super_stripe_patterns[31][4] = {
{{250,super_stripe_P0},{250,super_stripe_P1},{250,super_stripe_P2},{250,super_stripe_P3}},
{{250,super_stripe_P4},{250,super_stripe_P5},{250,super_stripe_P6},{250,super_stripe_P7}},
{{250,super_stripe_P8},{250,super_stripe_P9},{250,super_stripe_P10},{250,super_stripe_P11}},
{{250,super_stripe_P12},{250,super_stripe_P13},{250,super_stripe_P14},{251,super_stripe_P15}},
{{251,super_stripe_P16},{251,super_stripe_P17},{251,super_stripe_P18},{251,super_stripe_P15}},
{{250,super_stripe_P12},{250,super_stripe_P13},{251,super_stripe_P19},{251,super_stripe_P15}},
{{251,super_stripe_P20},{251,super_stripe_P21},{251,super_stripe_P22},{251,super_stripe_P23}},
{{251,super_stripe_P24},{251,super_stripe_P25},{251,super_stripe_P26},{251,super_stripe_P27}},
{{251,super_stripe_P16},{251,super_stripe_P28},{251,super_stripe_P29},{251,super_stripe_P30}},
{{250,super_stripe_P12},{250,super_stripe_P13},{251,super_stripe_P31},{251,super_stripe_P15}},
{{251,super_stripe_P16},{251,super_stripe_P17},{251,super_stripe_P32},{251,super_stripe_P15}},
{{250,super_stripe_P12},{250,super_stripe_P13},{251,super_stripe_P33},{251,super_stripe_P15}},
{{251,super_stripe_P20},{251,super_stripe_P21},{251,super_stripe_P34},{251,super_stripe_P23}},
{{251,super_stripe_P24},{251,super_stripe_P25},{251,super_stripe_P35},{251,super_stripe_P27}},
{{251,super_stripe_P36},{251,super_stripe_P37},{251,super_stripe_P38},{251,super_stripe_P30}},
{{250,super_stripe_P4},{250,super_stripe_P5},{251,super_stripe_P39},{250,super_stripe_P7}},
{{250,super_stripe_P8},{250,super_stripe_P9},{251,super_stripe_P40},{250,super_stripe_P11}},
{{250,super_stripe_P12},{250,super_stripe_P13},{251,super_stripe_P41},{251,super_stripe_P15}},
{{251,super_stripe_P16},{251,super_stripe_P17},{251,super_stripe_P42},{251,super_stripe_P15}},
{{250,super_stripe_P12},{250,super_stripe_P13},{251,super_stripe_P43},{251,super_stripe_P15}},
{{251,super_stripe_P20},{251,super_stripe_P44},{251,super_stripe_P45},{251,super_stripe_P23}},
{{251,super_stripe_P24},{251,super_stripe_P46},{251,super_stripe_P47},{251,super_stripe_P27}},
{{251,super_stripe_P16},{251,super_stripe_P48},{251,super_stripe_P49},{251,super_stripe_P30}},
{{250,super_stripe_P12},{250,super_stripe_P13},{251,super_stripe_P50},{251,super_stripe_P15}},
{{251,super_stripe_P16},{251,super_stripe_P17},{251,super_stripe_P51},{251,super_stripe_P15}},
{{250,super_stripe_P12},{250,super_stripe_P13},{250,super_stripe_P14},{251,super_stripe_P15}},
{{251,super_stripe_P20},{251,super_stripe_P44},{251,super_stripe_P52},{251,super_stripe_P23}},
{{251,super_stripe_P24},{251,super_stripe_P53},{251,super_stripe_P54},{251,super_stripe_P27}},
{{251,super_stripe_P36},{251,super_stripe_P55},{251,super_stripe_P56},{251,super_stripe_P30}},
{{250,super_stripe_P4},{251,super_stripe_P57},{251,super_stripe_P58},{250,super_stripe_P7}},
{{251,super_stripe_P59},{251,super_stripe_P60},{251,super_stripe_P61},{251,super_stripe_P62}},
};
