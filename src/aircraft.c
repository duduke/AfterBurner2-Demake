#pragma bank 243
#include <gb/cgb.h>
#include "aircraft.h"
#include "assets.h"
#include "roll.h"
#include "aircraft_layout.h"
#include "enhancements.h"
typedef char source_layout_check[sizeof(AircraftSource)==3 ? 1 : -1];
extern uint8_t tick,stage_id,player_pose,landing_state,health;
extern uint16_t stage_time;
uint8_t player_animation=0,enemy_design=0,enemy_animation[2]={0,0};
/* Separate animation frames stay resident in the unused sprite-pattern area.
   Selecting an OAM tile replaces repeated uploads to a visible frame. */
uint8_t player_tile=0,enemy_tiles[2]={12,18};
static const uint8_t player_slots[3]={0,58,70};
static uint8_t dmg_frames[3]={255,255,255},dmg_next;
static uint8_t enemy_frames[2][2]={{255,255},{255,255}};
static uint8_t player_cached_pose=255,player_cached_angle=254,player_cached_frame=255;
static uint8_t enemy_cached_visual[2]={255,255},enemy_cached_design[2]={255,255};
static uint8_t enemy_cached_angle[2]={254,254},enemy_cached_frame[2]={255,255};
static uint8_t scratch[192];
uint8_t player_vram_bank=0,player_damage_stage=0;
int8_t player_pitch=0;
static uint8_t pitch_tick=255,player_cached_damage=255,cgb_next=0;
static uint16_t cgb_keys[8]={65535,65535,65535,65535,65535,65535,65535,65535};
/* Double the sampling rate while keeping the same overall pulse period. */
static const uint8_t player_sequence[8]={0,3,1,4,2,4,1,3};
static const uint8_t enemy_sequence[4]={0,2,1,2};
static const uint8_t delta_index[5][5]={
    {0,0,1,2,3},{0,0,4,5,6},{1,4,0,7,8},{2,5,7,0,9},{3,6,8,9,0}
};
static const uint16_t enemy_offsets[18]={
    0,96,192,288,352,416,480,496,512,
    528,624,720,816,880,944,1008,1024,1040
};
static void upload_tiles(const AircraftSource *source,uint8_t slot,uint8_t count,uint16_t changed) {
    uint8_t start=0,length;
    if(changed==0xFFFF) {aircraft_blit(source->bank,slot,count,source->data);return;}
    /* Write runs of changed tiles into a slot containing the same geometry. */
    while(changed) {
        while(!(changed&1)) {changed>>=1;start++;}
        length=0;
        do {changed>>=1;length++;} while(changed&1);
        aircraft_blit(source->bank,slot+start,length,source->data+((uint16_t)start<<4));
        start+=length;
    }
}
static void design(void) {enemy_design=stage_id>>1;if(enemy_design>10) enemy_design=10;}
void aircraft_player(uint8_t pose) BANKED {
    uint8_t model=_cpu==CGB_TYPE ? 0 : 1,angle=roll_active ? roll_step : 255;
    uint8_t frame=player_sequence[(roll_active ? tick>>1 : tick)&7],published_pose;
    uint8_t bank_pose=pose,orientation,entry=0;
    int8_t target=0;
    uint16_t key,upload_mask=0xFFFF;
    AircraftSource source,patch;
    if(pose>=10) {target=2;bank_pose-=10;}
    else if(pose>=5) {target=-2;bank_pose-=5;}
    design();
    player_damage_stage=health>=3 ? 0 : health==2 ? 1 : 2;
    if((stage_id==2 || stage_id==22) && landing_state>=1 && landing_state<=3) {frame=0;target=0;player_pitch=0;}
    if((uint8_t)(tick-pitch_tick)>=2) {
        if(player_pitch<target) player_pitch++;
        else if(player_pitch>target) player_pitch--;
        pitch_tick=tick;
    }
    if((stage_id==0 && stage_time<180) || stage_id==2 || stage_id==22) player_pitch=target;
    pose=bank_pose+(player_pitch==-2 ? 5 : player_pitch==2 ? 10 : player_pitch==-1 ? 15 : player_pitch==1 ? 20 : 0);
    if(roll_active) pose=0;
    published_pose=roll_active ? 32+roll_step : pose;
    if(pose==player_cached_pose && angle==player_cached_angle && frame==player_cached_frame && player_damage_stage==player_cached_damage) {player_pose=published_pose;return;}
    orientation=roll_active ? 25+roll_step : pose;
    key=((uint16_t)player_damage_stage<<9)|((uint16_t)frame<<6)|orientation;
    player_vram_bank=model ? 0 : 1;
    if(!model) {
        for(entry=0;entry<8;entry++) if(cgb_keys[entry]==key) break;
        if(entry<8) {player_tile=entry*12;goto published;}
        /* Never rewrite the visible or just-queued F-14 frame. */
        while(cgb_next*12==player_tile || ((shadow_OAM[0].prop&S_BANK) && cgb_next*12==shadow_OAM[0].tile)) cgb_next=(cgb_next+1)&7;
        entry=cgb_next;cgb_next=(cgb_next+1)&7;player_tile=entry*12;
    } else {
        if(pose!=player_cached_pose || angle!=player_cached_angle || player_damage_stage!=player_cached_damage) {
            dmg_frames[0]=dmg_frames[1]=dmg_frames[2]=255;
        }
        for(entry=0;entry<3;entry++) if(dmg_frames[entry]==frame) break;
        if(entry<3) {player_tile=player_slots[entry];goto published;}
        /* Avoid replacing the current or queued frame if one is still in flight. */
        do {
            entry=dmg_next;
            if(++dmg_next==3) dmg_next=0;
        } while(player_slots[entry]==player_tile ||
                (shadow_OAM[0].y && player_slots[entry]==shadow_OAM[0].tile));
        if(dmg_frames[entry]!=255) {
            key=((uint16_t)player_damage_stage*41+orientation)*20;
            aircraft_copy(253,&upload_mask,player_tile_deltas+key+delta_index[frame][dmg_frames[entry]]*2,2);
        }
        player_tile=player_slots[entry];
    }
    if(frame>=3) {
        aircraft_copy(253,&source,player_motion_sources+
            (((uint16_t)player_damage_stage*2+model)*2+frame-3)*41+orientation,3);
    } else if(roll_active) {
        source.bank=frame ? 242 : 155+roll_step;
        source.data=frame ? aircraft_player_roll+((uint16_t)(frame-1)*2+model)*3072+((uint16_t)roll_step*192) : (const uint8_t *)(0x4000+(model ? 2144 : 0));
    } else if(pose>=15) {
        source.bank=252;source.data=intermediate_player_art+((uint16_t)frame*20+model*10+pose-15)*192;
    } else {
        source.bank=frame ? 241 : 1;
        source.data=frame ? aircraft_player_frames+((uint16_t)(frame-1)*2+model)*2880+((uint16_t)pose*192) : (model ? dmg_player_poses[pose] : player_poses[pose]);
    }
    if(player_damage_stage && frame<3) {
        aircraft_copy(source.bank,scratch,source.data,192);
        key=(((uint16_t)(player_damage_stage-1)*2+model)*3+frame)*41+orientation;
        aircraft_copy(252,&patch,player_damage_sources+key,3);
        aircraft_apply_patch(patch.bank,scratch,patch.data,2);
        source.bank=243;source.data=scratch;
    }
    if(!model) VBK_REG=1;
    upload_tiles(&source,player_tile,12,upload_mask);
    if(!model) {
        VBK_REG=0;
        cgb_keys[entry]=((uint16_t)player_damage_stage<<9)|((uint16_t)frame<<6)|orientation;
    } else dmg_frames[entry]=frame;
published:
    player_cached_pose=pose;player_cached_angle=angle;player_cached_frame=frame;player_cached_damage=player_damage_stage;
    player_animation=frame;player_pose=published_pose;
}
static void rolled_source(uint8_t family,uint8_t model,uint8_t visual,AircraftSource *source) {
    if(family<4) {
        source->bank=155+roll_step;
        source->data=(const uint8_t *)(0x4000+(family ? 4288+(uint16_t)(family-1)*3456+(uint16_t)model*1728 : 192+(model ? 2144 : 0)));
    } else {
        source->bank=203+roll_step*2+(family>=8);
        source->data=(const uint8_t *)(0x4000+(uint16_t)(family-(family>=8 ? 8 : 4))*3456+(uint16_t)model*1728);
    }
    source->data+=(uint16_t)visual*96;
}
static void enemy_motion_source(AircraftSource *source) {
    uint8_t orientation=roll_active ? roll_step+1 : 0;
    aircraft_copy(253,source,enemy_motion_sources+(uint16_t)orientation*11+enemy_design,3);
}
void aircraft_enemy(uint8_t index,uint8_t count,uint8_t visual) BANKED {
    uint8_t model=_cpu==CGB_TYPE ? 0 : 1,angle=roll_active ? roll_step : 255;
    uint8_t phase=tick>>(roll_active ? 2 : 1);
    uint8_t frame=enemy_sequence[(phase+index*2)&3],changed,slot,upload_mask=255;
    AircraftSource source,delta,motion;
    design();
    changed=visual!=enemy_cached_visual[index] || enemy_design!=enemy_cached_design[index] || angle!=enemy_cached_angle[index];
    if(!changed && frame==enemy_cached_frame[index]) return;
    if(changed) enemy_frames[index][0]=enemy_frames[index][1]=255;
    if(enemy_frames[index][0]==frame) slot=0;
    else if(enemy_frames[index][1]==frame) slot=1;
    else {
        slot=enemy_tiles[index]<82;
        /* Keep the published frame until its replacement can use the other slot. */
        if(!changed && shadow_OAM[12+index*6].y &&
           shadow_OAM[12+index*6].tile==(slot ? 82 : 12)+index*6) return;
        enemy_tiles[index]=(slot ? 82 : 12)+index*6;
        if(frame==2 || enemy_frames[index][slot]!=255) enemy_motion_source(&motion);
        if(enemy_frames[index][slot]!=255) {
            uint8_t previous=enemy_frames[index][slot];
            /* The first three pair indices for three frames are 0, 1, 2. */
            uint8_t pair=(frame+previous)-1;
            aircraft_copy(motion.bank,&upload_mask,motion.data+2220+(uint16_t)visual*6+model*3+pair,1);
        }
        if(frame==2) {
            source=motion;
            source.data+=(model ? 1056 : 0)+enemy_offsets[visual];
        } else if(!roll_active) {
            source=normal_sources[enemy_design];
            source.data+=(uint16_t)model*3456+(uint16_t)frame*1728+(uint16_t)visual*96;
        } else {
            rolled_source(enemy_design,model,visual,&source);
            if(frame) {
                aircraft_copy(155+roll_step,&delta,(const void *)(0x4000+14656+((uint16_t)enemy_design*36+model*18+visual)*3),3);
                aircraft_copy(source.bank,scratch,source.data,count<<4);
                aircraft_apply_patch(delta.bank,scratch,delta.data,1);
                source.bank=243;source.data=scratch;
            }
        }
        upload_tiles(&source,enemy_tiles[index],count,upload_mask==255 ? 0xFFFF : upload_mask);
        enemy_frames[index][slot]=frame;
    }
    enemy_tiles[index]=(slot ? 82 : 12)+index*6;
    enemy_cached_visual[index]=visual;enemy_cached_design[index]=enemy_design;
    enemy_cached_angle[index]=angle;enemy_cached_frame[index]=frame;enemy_animation[index]=frame;
}
void aircraft_enemy_colors(uint8_t index,uint8_t visual,uint8_t *dest) BANKED {
    AircraftSource source;
    uint8_t orientation=roll_active ? roll_step+1 : 0;
    if(enemy_animation[index]==2) {
        enemy_motion_source(&source);
        source.data+=2112+(uint16_t)visual*6;
    } else {
        source=material_sources[enemy_design];
        source.data+=(uint16_t)enemy_animation[index]*1836+(uint16_t)orientation*108+(uint16_t)visual*6;
    }
    aircraft_copy(source.bank,dest,source.data,6);
}
