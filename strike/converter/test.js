/* node converter/test.js : checks the converter on tones and notes it makes itself, against the three built games in build/ */
'use strict';
const MC=require('./core.js'),fs=require('fs'),assert=require('assert'),path=require('path');
const B=path.join(__dirname,'../build/redline-strike.'),load=e=>MC.openRom(new Uint8Array(fs.readFileSync(B+e)));
const SR=44100,hz=m=>440*2**((m-69)/12);
/* 16 bars at 120: a scale over a pedal bass with a click on every beat */
const scale=[72,74,76,77,79,81,83,84],secs=32,x=new Float32Array(SR*secs);
for(let i=0;i<secs*4;i++){const a=i*SR/4,m=scale[(i>>1)%8],b=45;for(let j=0;j<SR/4;j++){const t=j/SR,u=(i%2)*.25+t;x[a+j]+=.3*Math.sin(2*Math.PI*hz(m)*u)*Math.exp(-u*2)+.1*Math.sin(4*Math.PI*hz(m)*u)*Math.exp(-u*3);
  for(let h=1;h<6;h++)x[a+j]+=.2/h*Math.sin(2*Math.PI*hz(b)*h*(i/4+t));if(i%2===0)x[a+j]+=.6*Math.sin(2*Math.PI*(60*t+2*(1-Math.exp(-t*40))))*Math.exp(-t*30);}}
const s=MC.transcribe(x,SR,{});assert(Math.abs(s.bpm/120-1)<.004||Math.abs(s.bpm/60-1)<.004||Math.abs(s.bpm/240-1)<.004,'tempo '+s.bpm);
{let cur=0,ok=0,n=0,bs=0,cb=0;const T=s.step/256/MC.FPS;for(let r=0;r<s.rows.length/4;r++){const v=s.rows[r*4],w=s.rows[r*4+2];if(v)cur=v;if(w)cb=w;const t=s.t0+(r+.5)*T;if(t<0||t>=secs)continue;n++;ok+=cur+23===scale[Math.floor(t*2)%8];bs+=(cb+11)%12===45%12;}assert(ok/n>.9,'melody '+ok/n);assert(bs/n>.9,'bass '+bs/n);}
/* resampler keeps a tone's level and pitch */
{const t=Float32Array.from({length:SR},(_,i)=>Math.sin(2*Math.PI*1000*i/SR)),y=MC.resample(t,SR,31536);let e=0;for(let i=2000;i<29000;i++)e=Math.max(e,Math.abs(y[i]-Math.sin(2*Math.PI*1000*i/31536)));assert(e<.02,'resample '+e);}
/* MIDI: running status, two tempos in sequence, drums */
{const ev=[0,0xff,0x51,3,7,0xa1,0x20, 0,0x90,72,100, 0,0x91,40,90, 0,0x99,36,100, 0x60,0x80,72,0, 0,0x90,74,100, 0x60,74,0, 0,0x81,40,0, 0,0xff,0x2f,0],f=Uint8Array.from([77,84,104,100,0,0,0,6,0,0,0,1,0,96,77,84,114,107,0,0,0,ev.length,...ev]);
 const a=MC.arrange(MC.parseMidi(f)),n=a.rows.length/4;assert.equal(n,16);assert.equal(a.rows[0],72-23);assert.equal(a.rows[8*4],74-23);assert.equal(a.rows[2],40-11);assert.equal(a.rows[3],4);}
for(const e of['gba','gbc','gb']){
  const r=load(e),same=MC.openRom(MC.build(r,{}));
  same.slots.forEach((q,i)=>assert.deepEqual(q.data,r.slots[i].data,e+' keeps slot '+i));
  const song=e==='gba'?MC.toPcm(x,SR,352,{loop:8}):MC.transcribe(x,SR,{loop:8}),once=MC.openRom(MC.build(r,{2:song,10:song}));
  assert(once.slots[2].key===once.slots[10].key,'shared');assert.deepEqual(once.slots[1].data,r.slots[1].data);assert(once.slots[2].loop>0);
  const b=once.bytes;if(e==='gba'){assert.equal(once.slots[10].once,1);assert.equal(once.slots[2].once,0);assert.equal(once.slots[2].spf,352);assert.equal(song.pcm.length%704,0);}
  else{assert.equal(once.slots[10].flags,3);assert.equal(b.length,32768<<b[0x148]);let h=0;for(let i=0x134;i<0x14d;i++)h=h-b[i]-1&255;assert.equal(h,b[0x14d]);let g=0;b.forEach((v,i)=>{if(i!==0x14e&&i!==0x14f)g+=v;});assert.equal(g&65535,b[0x14e]<<8|b[0x14f]);}
  /* converting back to one shared song gives the space back */
  const all={};for(let i=0;i<13;i++)all[i]=song;assert(MC.build(once,all).length<=r.bytes.length);
}
/* 4-bit recordings: a slow sweep comes back out of the wave channel; every player timing */
for(const[e,kind]of[['gbc',1],['gb',2]])for(const blocks of MC.BLOCKS[kind]){
  const y=Float32Array.from({length:SR*4},(_,i)=>.5*Math.sin(2*Math.PI*(300+100*i/SR)*i/SR)),w=MC.toWave(y,SR,kind,blocks,{loop:2}),p=MC.previewWave(w);
  assert.equal(w.wave.length%(16*blocks),0);assert.equal(w.loop,Math.round(2*MC.FPS)*16*blocks);
  let a=0,b=0,c=0;for(let i=9000;i<p.x.length-9000;i++){const t=i/p.sr,v=Math.sin(2*Math.PI*(300+100*t)*t);a+=v*p.x[i];b+=v*v;c+=p.x[i]**2;}assert(a/Math.sqrt(b*c)>.9,'wave '+e+blocks+' '+a/Math.sqrt(b*c));
  const r=load(e),row=MC.transcribe(x,SR,{}),q=MC.openRom(MC.build(r,{1:w,2:row,9:w,11:w}));assert.deepEqual(q.slots[1].data,w.wave);assert.equal(q.slots[1].loop,w.loop);assert.equal(q.slots[1].blocks,blocks);assert.equal(q.slots[1].flags,4);assert.equal(q.slots[11].flags,5);
  assert(q.slots[2].key<q.slots[1].key&&q.slots[9].key===q.slots[1].key);assert.deepEqual(q.slots[2].data,row.rows);assert.deepEqual(q.slots[0].data,r.slots[0].data);
  const again=MC.openRom(MC.build(q,{}));again.slots.forEach((s,i)=>assert.deepEqual(s.data,q.slots[i].data));
}
/* what pickBlocks promises fits, cut or not */
for(const e of['gbc','gb']){const r=load(e),all=new Set(r.slots.keys());for(const lens of[[60],[180,200,170,190,210,180],Array(13).fill(200)]){const p=MC.pickBlocks(r,lens,0,all),f={};
  for(let i=0;i<13;i++)f[i]=i>=lens.length?f[0]:{wave:new Uint8Array(Math.round(Math.min(p.cap,lens[i])*MC.FPS)*16*p.blocks),blocks:p.blocks,loop:0};assert(MC.build(r,f).length<=(e==='gbc'?8:4)<<20);}
  assert.equal(MC.pickBlocks(r,[60],0,all).cap,Infinity);assert.throws(()=>MC.build(r,{1:{wave:new Uint8Array(9<<20),blocks:5,loop:0}}),/fit/);}
/* the promised rate really fits, and a longer set does not */
{const r=load('gba'),lens=[400,400,300],p=MC.pickRate(r,lens,new Set([1,2,3])),f={};assert(p.spf&&p.spf<528);lens.forEach((l,i)=>f[i+1]={pcm:new Int8Array(Math.round(l*MC.rateHz(p.spf)/p.spf/2)*p.spf*2),spf:p.spf,loop:0});assert(MC.build(r,f).length<=32<<20);
 assert.throws(()=>MC.build(r,{1:{pcm:new Int8Array(33<<20),spf:528,loop:0}}),/fit/);assert.equal(MC.pickRate(r,[9000],new Set([1])).spf,0);}
assert.throws(()=>MC.openRom(new Uint8Array(40000)),/not a Redline/);
console.log('converter: all checks passed');
