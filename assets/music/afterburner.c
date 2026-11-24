#pragma bank 2

#include "hUGEDriver.h"
#include "music_data.h"
#include <stddef.h>

static const unsigned char order_cnt = 132;

























































































































































static const unsigned char* const order1[] = {music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0,music_pattern_buffer+0};
static const unsigned char* const order2[] = {music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192,music_pattern_buffer+192};
static const unsigned char* const order3[] = {music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384,music_pattern_buffer+384};
static const unsigned char* const order4[] = {music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576,music_pattern_buffer+576};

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
    {0,128,48,0,128},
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

const void __at(2) __bank_afterburner_song;
const hUGESong_t afterburner_song = {5, &order_cnt, order1, order2, order3,order4, duty_instruments, wave_instruments, noise_instruments, NULL, waves};

extern const unsigned char P0[];
extern const unsigned char P1[];
extern const unsigned char P2[];
extern const unsigned char P3[];
extern const unsigned char P4[];
extern const unsigned char P5[];
extern const unsigned char P6[];
extern const unsigned char P7[];
extern const unsigned char P8[];
extern const unsigned char P9[];
extern const unsigned char P10[];
extern const unsigned char P11[];
extern const unsigned char P12[];
extern const unsigned char P13[];
extern const unsigned char P14[];
extern const unsigned char P15[];
extern const unsigned char P16[];
extern const unsigned char P17[];
extern const unsigned char P18[];
extern const unsigned char P19[];
extern const unsigned char P20[];
extern const unsigned char P21[];
extern const unsigned char P22[];
extern const unsigned char P23[];
extern const unsigned char P24[];
extern const unsigned char P25[];
extern const unsigned char P26[];
extern const unsigned char P27[];
extern const unsigned char P28[];
extern const unsigned char P29[];
extern const unsigned char P30[];
extern const unsigned char P31[];
extern const unsigned char P32[];
extern const unsigned char P33[];
extern const unsigned char P34[];
extern const unsigned char P35[];
extern const unsigned char P36[];
extern const unsigned char P37[];
extern const unsigned char P38[];
extern const unsigned char P39[];
extern const unsigned char P40[];
extern const unsigned char P41[];
extern const unsigned char P42[];
extern const unsigned char P43[];
extern const unsigned char P44[];
extern const unsigned char P45[];
extern const unsigned char P46[];
extern const unsigned char P47[];
extern const unsigned char P48[];
extern const unsigned char P49[];
extern const unsigned char P50[];
extern const unsigned char P51[];
extern const unsigned char P52[];
extern const unsigned char P53[];
extern const unsigned char P54[];
extern const unsigned char P55[];
extern const unsigned char P56[];
extern const unsigned char P57[];
extern const unsigned char P58[];
extern const unsigned char P59[];
extern const unsigned char P60[];
extern const unsigned char P61[];
extern const unsigned char P62[];
extern const unsigned char P63[];
extern const unsigned char P64[];
extern const unsigned char P65[];
extern const unsigned char P66[];
extern const unsigned char P67[];
extern const unsigned char P68[];
extern const unsigned char P69[];
extern const unsigned char P70[];
extern const unsigned char P71[];
extern const unsigned char P72[];
extern const unsigned char P73[];
extern const unsigned char P74[];
extern const unsigned char P75[];
extern const unsigned char P76[];
extern const unsigned char P77[];
extern const unsigned char P78[];
extern const unsigned char P79[];
extern const unsigned char P80[];
extern const unsigned char P81[];
extern const unsigned char P82[];
extern const unsigned char P83[];
extern const unsigned char P84[];
extern const unsigned char P85[];
extern const unsigned char P86[];
extern const unsigned char P87[];
extern const unsigned char P88[];
extern const unsigned char P89[];
extern const unsigned char P90[];
extern const unsigned char P91[];
extern const unsigned char P92[];
extern const unsigned char P93[];
extern const unsigned char P94[];
extern const unsigned char P95[];
extern const unsigned char P96[];
extern const unsigned char P97[];
extern const unsigned char P98[];
extern const unsigned char P99[];
extern const unsigned char P100[];
extern const unsigned char P101[];
extern const unsigned char P102[];
extern const unsigned char P103[];
extern const unsigned char P104[];
extern const unsigned char P105[];
extern const unsigned char P106[];
extern const unsigned char P107[];
extern const unsigned char P108[];
extern const unsigned char P109[];
extern const unsigned char P110[];
extern const unsigned char P111[];
extern const unsigned char P112[];
extern const unsigned char P113[];
extern const unsigned char P114[];
extern const unsigned char P115[];
extern const unsigned char P116[];
extern const unsigned char P117[];
extern const unsigned char P118[];
extern const unsigned char P119[];
extern const unsigned char P120[];
extern const unsigned char P121[];
extern const unsigned char P122[];
extern const unsigned char P123[];
extern const unsigned char P124[];
extern const unsigned char P125[];
extern const unsigned char P126[];
extern const unsigned char P127[];
extern const unsigned char P128[];
extern const unsigned char P129[];
extern const unsigned char P130[];
extern const unsigned char P131[];
extern const unsigned char P132[];
extern const unsigned char P133[];
extern const unsigned char P134[];
extern const unsigned char P135[];
extern const unsigned char P136[];
extern const unsigned char P137[];
extern const unsigned char P138[];
extern const unsigned char P139[];
extern const unsigned char P140[];
extern const unsigned char P141[];
extern const unsigned char P142[];
extern const unsigned char P143[];
extern const unsigned char P144[];
extern const unsigned char P145[];
extern const unsigned char P146[];
extern const unsigned char P147[];
extern const unsigned char P148[];
extern const unsigned char P149[];
extern const unsigned char P150[];

const MusicPattern music_patterns[MUSIC_ORDER_COUNT][4] = {
{{128,P0},{128,P0},{128,P1},{128,P2}},
{{128,P3},{128,P0},{128,P4},{128,P5}},
{{128,P3},{128,P0},{128,P4},{128,P6}},
{{128,P3},{128,P0},{128,P4},{128,P7}},
{{128,P3},{128,P8},{128,P4},{128,P9}},
{{128,P3},{128,P10},{128,P11},{128,P12}},
{{128,P13},{128,P14},{128,P15},{128,P16}},
{{128,P3},{128,P17},{128,P11},{128,P16}},
{{128,P13},{128,P18},{128,P15},{128,P16}},
{{128,P0},{128,P19},{128,P20},{128,P21}},
{{128,P22},{128,P23},{128,P24},{128,P25}},
{{128,P26},{128,P27},{128,P28},{128,P29}},
{{128,P30},{128,P23},{128,P24},{128,P29}},
{{128,P31},{128,P32},{128,P33},{128,P34}},
{{128,P35},{128,P36},{128,P37},{128,P38}},
{{128,P39},{128,P40},{128,P41},{128,P42}},
{{128,P43},{128,P44},{128,P45},{128,P46}},
{{128,P47},{128,P48},{128,P49},{128,P50}},
{{128,P51},{128,P52},{128,P53},{128,P54}},
{{128,P55},{128,P56},{128,P57},{128,P58}},
{{128,P59},{128,P60},{128,P61},{128,P62}},
{{128,P63},{128,P64},{128,P65},{128,P29}},
{{128,P66},{128,P67},{128,P68},{128,P29}},
{{128,P69},{128,P64},{128,P65},{128,P29}},
{{128,P70},{128,P71},{128,P72},{128,P73}},
{{128,P74},{128,P75},{128,P76},{128,P38}},
{{128,P77},{128,P78},{128,P79},{129,P80}},
{{129,P81},{129,P82},{129,P83},{129,P84}},
{{129,P85},{129,P86},{129,P87},{128,P50}},
{{129,P88},{129,P89},{129,P90},{129,P91}},
{{129,P92},{129,P93},{129,P94},{129,P95}},
{{128,P3},{128,P0},{128,P4},{129,P96}},
{{128,P3},{128,P0},{128,P4},{129,P97}},
{{129,P98},{129,P99},{129,P100},{129,P101}},
{{129,P102},{129,P99},{129,P100},{129,P103}},
{{129,P104},{129,P99},{129,P100},{129,P101}},
{{129,P105},{129,P106},{129,P107},{129,P108}},
{{128,P3},{129,P109},{128,P11},{128,P16}},
{{128,P13},{128,P14},{128,P15},{128,P16}},
{{128,P3},{128,P17},{128,P11},{128,P16}},
{{128,P13},{128,P18},{128,P15},{128,P16}},
{{129,P110},{129,P111},{129,P112},{129,P113}},
{{129,P114},{128,P36},{128,P37},{128,P38}},
{{129,P115},{129,P116},{129,P117},{128,P38}},
{{129,P118},{128,P36},{128,P37},{128,P38}},
{{129,P119},{128,P40},{128,P41},{128,P42}},
{{129,P120},{128,P44},{128,P45},{129,P121}},
{{128,P47},{128,P48},{128,P49},{128,P50}},
{{129,P122},{128,P52},{128,P53},{128,P54}},
{{128,P55},{128,P56},{128,P57},{129,P123}},
{{129,P124},{129,P125},{129,P126},{129,P127}},
{{128,P47},{128,P48},{128,P49},{128,P50}},
{{128,P51},{128,P52},{128,P53},{128,P54}},
{{128,P55},{128,P56},{128,P57},{128,P58}},
{{129,P128},{129,P129},{129,P130},{129,P131}},
{{129,P132},{129,P129},{129,P133},{128,P58}},
{{129,P134},{129,P129},{129,P135},{129,P131}},
{{129,P136},{129,P129},{129,P133},{128,P58}},
{{129,P137},{129,P129},{129,P135},{129,P131}},
{{129,P138},{129,P129},{129,P133},{128,P58}},
{{129,P139},{129,P129},{129,P135},{129,P131}},
{{129,P140},{129,P129},{129,P133},{128,P58}},
{{129,P141},{129,P142},{129,P143},{129,P144}},
{{128,P3},{128,P0},{129,P145},{129,P96}},
{{129,P146},{128,P0},{129,P145},{129,P96}},
{{129,P147},{129,P148},{129,P149},{129,P150}},
};
