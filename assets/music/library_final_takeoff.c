#pragma bank 171

#include "hUGEDriver.h"
#include "music_data.h"
#include <stddef.h>

static const unsigned char order_cnt = 78;





























































































































































static const unsigned char* const order1[] = {music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0};
static const unsigned char* const order2[] = {music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192};
static const unsigned char* const order3[] = {music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384};
static const unsigned char* const order4[] = {music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576};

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
    137,188,222,238,220,187,169,136,135,118,84,67,33,17,35,70,
};

const void __at(171) __bank_final_takeoff_song;
const hUGESong_t final_takeoff_song = {5, &order_cnt, order1, order2, order3,order4, duty_instruments, wave_instruments, noise_instruments, NULL, waves};

extern const unsigned char final_takeoff_P0[];
extern const unsigned char final_takeoff_P1[];
extern const unsigned char final_takeoff_P2[];
extern const unsigned char final_takeoff_P3[];
extern const unsigned char final_takeoff_P4[];
extern const unsigned char final_takeoff_P5[];
extern const unsigned char final_takeoff_P6[];
extern const unsigned char final_takeoff_P7[];
extern const unsigned char final_takeoff_P8[];
extern const unsigned char final_takeoff_P9[];
extern const unsigned char final_takeoff_P10[];
extern const unsigned char final_takeoff_P11[];
extern const unsigned char final_takeoff_P12[];
extern const unsigned char final_takeoff_P13[];
extern const unsigned char final_takeoff_P14[];
extern const unsigned char final_takeoff_P15[];
extern const unsigned char final_takeoff_P16[];
extern const unsigned char final_takeoff_P17[];
extern const unsigned char final_takeoff_P18[];
extern const unsigned char final_takeoff_P19[];
extern const unsigned char final_takeoff_P20[];
extern const unsigned char final_takeoff_P21[];
extern const unsigned char final_takeoff_P22[];
extern const unsigned char final_takeoff_P23[];
extern const unsigned char final_takeoff_P24[];
extern const unsigned char final_takeoff_P25[];
extern const unsigned char final_takeoff_P26[];
extern const unsigned char final_takeoff_P27[];
extern const unsigned char final_takeoff_P28[];
extern const unsigned char final_takeoff_P29[];
extern const unsigned char final_takeoff_P30[];
extern const unsigned char final_takeoff_P31[];
extern const unsigned char final_takeoff_P32[];
extern const unsigned char final_takeoff_P33[];
extern const unsigned char final_takeoff_P34[];
extern const unsigned char final_takeoff_P35[];
extern const unsigned char final_takeoff_P36[];
extern const unsigned char final_takeoff_P37[];
extern const unsigned char final_takeoff_P38[];
extern const unsigned char final_takeoff_P39[];
extern const unsigned char final_takeoff_P40[];
extern const unsigned char final_takeoff_P41[];
extern const unsigned char final_takeoff_P42[];
extern const unsigned char final_takeoff_P43[];
extern const unsigned char final_takeoff_P44[];
extern const unsigned char final_takeoff_P45[];
extern const unsigned char final_takeoff_P46[];
extern const unsigned char final_takeoff_P47[];
extern const unsigned char final_takeoff_P48[];
extern const unsigned char final_takeoff_P49[];
extern const unsigned char final_takeoff_P50[];
extern const unsigned char final_takeoff_P51[];
extern const unsigned char final_takeoff_P52[];
extern const unsigned char final_takeoff_P53[];
extern const unsigned char final_takeoff_P54[];
extern const unsigned char final_takeoff_P55[];
extern const unsigned char final_takeoff_P56[];
extern const unsigned char final_takeoff_P57[];
extern const unsigned char final_takeoff_P58[];
extern const unsigned char final_takeoff_P59[];
extern const unsigned char final_takeoff_P60[];
extern const unsigned char final_takeoff_P61[];
extern const unsigned char final_takeoff_P62[];
extern const unsigned char final_takeoff_P63[];
extern const unsigned char final_takeoff_P64[];
extern const unsigned char final_takeoff_P65[];
extern const unsigned char final_takeoff_P66[];
extern const unsigned char final_takeoff_P67[];
extern const unsigned char final_takeoff_P68[];
extern const unsigned char final_takeoff_P69[];
extern const unsigned char final_takeoff_P70[];
extern const unsigned char final_takeoff_P71[];
extern const unsigned char final_takeoff_P72[];
extern const unsigned char final_takeoff_P73[];
extern const unsigned char final_takeoff_P74[];
extern const unsigned char final_takeoff_P75[];
extern const unsigned char final_takeoff_P76[];
extern const unsigned char final_takeoff_P77[];
extern const unsigned char final_takeoff_P78[];
extern const unsigned char final_takeoff_P79[];
extern const unsigned char final_takeoff_P80[];
extern const unsigned char final_takeoff_P81[];
extern const unsigned char final_takeoff_P82[];
extern const unsigned char final_takeoff_P83[];
extern const unsigned char final_takeoff_P84[];
extern const unsigned char final_takeoff_P85[];
extern const unsigned char final_takeoff_P86[];
extern const unsigned char final_takeoff_P87[];
extern const unsigned char final_takeoff_P88[];
extern const unsigned char final_takeoff_P89[];
extern const unsigned char final_takeoff_P90[];
extern const unsigned char final_takeoff_P91[];
extern const unsigned char final_takeoff_P92[];
extern const unsigned char final_takeoff_P93[];
extern const unsigned char final_takeoff_P94[];
extern const unsigned char final_takeoff_P95[];
extern const unsigned char final_takeoff_P96[];
extern const unsigned char final_takeoff_P97[];
extern const unsigned char final_takeoff_P98[];
extern const unsigned char final_takeoff_P99[];
extern const unsigned char final_takeoff_P100[];
extern const unsigned char final_takeoff_P101[];
extern const unsigned char final_takeoff_P102[];
extern const unsigned char final_takeoff_P103[];
extern const unsigned char final_takeoff_P104[];
extern const unsigned char final_takeoff_P105[];
extern const unsigned char final_takeoff_P106[];
extern const unsigned char final_takeoff_P107[];
extern const unsigned char final_takeoff_P108[];
extern const unsigned char final_takeoff_P109[];
extern const unsigned char final_takeoff_P110[];
extern const unsigned char final_takeoff_P111[];
extern const unsigned char final_takeoff_P112[];
extern const unsigned char final_takeoff_P113[];
extern const unsigned char final_takeoff_P114[];
extern const unsigned char final_takeoff_P115[];
extern const unsigned char final_takeoff_P116[];
extern const unsigned char final_takeoff_P117[];
extern const unsigned char final_takeoff_P118[];
extern const unsigned char final_takeoff_P119[];
extern const unsigned char final_takeoff_P120[];
extern const unsigned char final_takeoff_P121[];
extern const unsigned char final_takeoff_P122[];
extern const unsigned char final_takeoff_P123[];
extern const unsigned char final_takeoff_P124[];
extern const unsigned char final_takeoff_P125[];
extern const unsigned char final_takeoff_P126[];
extern const unsigned char final_takeoff_P127[];
extern const unsigned char final_takeoff_P128[];
extern const unsigned char final_takeoff_P129[];
extern const unsigned char final_takeoff_P130[];
extern const unsigned char final_takeoff_P131[];
extern const unsigned char final_takeoff_P132[];
extern const unsigned char final_takeoff_P133[];
extern const unsigned char final_takeoff_P134[];
extern const unsigned char final_takeoff_P135[];
extern const unsigned char final_takeoff_P136[];
extern const unsigned char final_takeoff_P137[];
extern const unsigned char final_takeoff_P138[];
extern const unsigned char final_takeoff_P139[];
extern const unsigned char final_takeoff_P140[];
extern const unsigned char final_takeoff_P141[];
extern const unsigned char final_takeoff_P142[];
extern const unsigned char final_takeoff_P143[];
extern const unsigned char final_takeoff_P144[];
extern const unsigned char final_takeoff_P145[];
extern const unsigned char final_takeoff_P146[];
extern const unsigned char final_takeoff_P147[];
extern const unsigned char final_takeoff_P148[];
extern const unsigned char final_takeoff_P149[];
extern const unsigned char final_takeoff_P150[];
extern const unsigned char final_takeoff_P151[];
extern const unsigned char final_takeoff_P152[];
extern const unsigned char final_takeoff_P153[];
extern const unsigned char final_takeoff_P154[];
const MusicPattern final_takeoff_patterns[39][4] = {
{{249,final_takeoff_P0},{249,final_takeoff_P1},{249,final_takeoff_P2},{249,final_takeoff_P3}},
{{249,final_takeoff_P4},{249,final_takeoff_P5},{249,final_takeoff_P6},{249,final_takeoff_P7}},
{{249,final_takeoff_P8},{249,final_takeoff_P9},{249,final_takeoff_P10},{249,final_takeoff_P11}},
{{249,final_takeoff_P12},{249,final_takeoff_P13},{249,final_takeoff_P14},{249,final_takeoff_P15}},
{{249,final_takeoff_P16},{249,final_takeoff_P17},{249,final_takeoff_P18},{249,final_takeoff_P19}},
{{249,final_takeoff_P20},{249,final_takeoff_P21},{249,final_takeoff_P22},{249,final_takeoff_P23}},
{{249,final_takeoff_P24},{249,final_takeoff_P25},{249,final_takeoff_P26},{249,final_takeoff_P27}},
{{249,final_takeoff_P28},{249,final_takeoff_P29},{249,final_takeoff_P30},{249,final_takeoff_P31}},
{{249,final_takeoff_P32},{249,final_takeoff_P33},{249,final_takeoff_P34},{249,final_takeoff_P35}},
{{249,final_takeoff_P36},{249,final_takeoff_P37},{249,final_takeoff_P38},{249,final_takeoff_P39}},
{{249,final_takeoff_P40},{249,final_takeoff_P41},{249,final_takeoff_P42},{249,final_takeoff_P43}},
{{249,final_takeoff_P44},{249,final_takeoff_P45},{249,final_takeoff_P46},{249,final_takeoff_P47}},
{{249,final_takeoff_P48},{249,final_takeoff_P49},{249,final_takeoff_P50},{249,final_takeoff_P51}},
{{249,final_takeoff_P52},{249,final_takeoff_P53},{249,final_takeoff_P54},{249,final_takeoff_P55}},
{{249,final_takeoff_P56},{249,final_takeoff_P57},{249,final_takeoff_P58},{249,final_takeoff_P59}},
{{249,final_takeoff_P60},{249,final_takeoff_P61},{249,final_takeoff_P62},{249,final_takeoff_P63}},
{{249,final_takeoff_P64},{249,final_takeoff_P65},{249,final_takeoff_P66},{249,final_takeoff_P67}},
{{249,final_takeoff_P68},{249,final_takeoff_P69},{249,final_takeoff_P70},{249,final_takeoff_P31}},
{{249,final_takeoff_P71},{249,final_takeoff_P72},{249,final_takeoff_P73},{249,final_takeoff_P74}},
{{249,final_takeoff_P75},{249,final_takeoff_P76},{249,final_takeoff_P77},{249,final_takeoff_P78}},
{{249,final_takeoff_P79},{249,final_takeoff_P80},{249,final_takeoff_P81},{249,final_takeoff_P82}},
{{249,final_takeoff_P83},{249,final_takeoff_P84},{250,final_takeoff_P85},{250,final_takeoff_P86}},
{{250,final_takeoff_P87},{250,final_takeoff_P88},{250,final_takeoff_P89},{250,final_takeoff_P90}},
{{250,final_takeoff_P91},{250,final_takeoff_P92},{250,final_takeoff_P93},{250,final_takeoff_P94}},
{{250,final_takeoff_P95},{250,final_takeoff_P96},{250,final_takeoff_P97},{250,final_takeoff_P98}},
{{250,final_takeoff_P99},{250,final_takeoff_P100},{250,final_takeoff_P101},{250,final_takeoff_P102}},
{{250,final_takeoff_P103},{250,final_takeoff_P104},{250,final_takeoff_P105},{250,final_takeoff_P106}},
{{250,final_takeoff_P107},{250,final_takeoff_P108},{250,final_takeoff_P109},{250,final_takeoff_P110}},
{{250,final_takeoff_P111},{250,final_takeoff_P112},{250,final_takeoff_P113},{250,final_takeoff_P114}},
{{250,final_takeoff_P115},{250,final_takeoff_P116},{250,final_takeoff_P117},{250,final_takeoff_P118}},
{{250,final_takeoff_P119},{250,final_takeoff_P120},{250,final_takeoff_P121},{250,final_takeoff_P122}},
{{250,final_takeoff_P123},{250,final_takeoff_P124},{250,final_takeoff_P125},{250,final_takeoff_P126}},
{{250,final_takeoff_P127},{250,final_takeoff_P128},{250,final_takeoff_P129},{250,final_takeoff_P130}},
{{250,final_takeoff_P131},{250,final_takeoff_P132},{250,final_takeoff_P133},{250,final_takeoff_P134}},
{{250,final_takeoff_P135},{250,final_takeoff_P136},{250,final_takeoff_P137},{250,final_takeoff_P138}},
{{250,final_takeoff_P139},{250,final_takeoff_P140},{250,final_takeoff_P141},{250,final_takeoff_P142}},
{{250,final_takeoff_P143},{250,final_takeoff_P144},{250,final_takeoff_P145},{250,final_takeoff_P146}},
{{250,final_takeoff_P147},{250,final_takeoff_P148},{250,final_takeoff_P149},{250,final_takeoff_P150}},
{{250,final_takeoff_P151},{250,final_takeoff_P152},{250,final_takeoff_P153},{250,final_takeoff_P154}},
};
