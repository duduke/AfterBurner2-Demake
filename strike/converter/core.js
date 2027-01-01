/* Redline Strike music converter: everything that is not user interface. No dependencies; runs in a page, a worker or Node.
 * Audio comes in as mono Float32Array + sample rate, or as a standard MIDI file; what goes out is a patched copy of the game. */
'use strict';
const MC=(()=>{
const FPS=16777216/280896, TAG='RSMUSIC1';
const SLOTS=['Title screen','Sector 1','Sector 2','Sector 3','Sector 4','Sector 5','Sector 6','Sector 7','Sector 8','Enemy ace','Sector clear','Game over','Ending'];
const ONCE=new Set([10,11]);
const KIND={gba:0,gbc:1,gb:2};

/* ================= signal helpers ================= */
/** windowed-sinc resampler */
function resample(x,from,to,band=Infinity){ /* band: keep only what a rate this low could carry */
  if(from===to&&band>=from)return x;
  const n=Math.floor(x.length*to/from),o=new Float32Array(n),r=from/to,fc=Math.min(1,to/from,band/from)*.94,W=Math.ceil(16/fc),Q=256,tab=new Float32Array((W+1)*Q+2);
  for(let i=0;i<tab.length;i++){const t=i/Q,a=Math.PI*t*fc,w=t<W?.5+.5*Math.cos(Math.PI*t/W):0;tab[i]=(i?Math.sin(a)/a:1)*fc*w;}
  for(let i=0;i<n;i++){const p=i*r,c=Math.floor(p),f=p-c;let s=0;
    for(let k=Math.max(-W+1,-c),e=Math.min(W,x.length-1-c);k<=e;k++){const d=Math.abs(k-f)*Q,j=d|0;s+=x[c+k]*(tab[j]+(tab[j+1]-tab[j])*(d-j));}
    o[i]=s;}
  return o;
}
function fftPlan(n){
  const c=new Float64Array(n/2),s=new Float64Array(n/2),rev=new Uint32Array(n),b=Math.log2(n);
  for(let i=0;i<n/2;i++){c[i]=Math.cos(2*Math.PI*i/n);s[i]=-Math.sin(2*Math.PI*i/n);}
  for(let i=0;i<n;i++){let r=0;for(let k=0;k<b;k++)r|=(i>>k&1)<<(b-1-k);rev[i]=r;}
  return (re,im)=>{
    for(let i=0;i<n;i++){const j=rev[i];if(j>i){let t=re[i];re[i]=re[j];re[j]=t;t=im[i];im[i]=im[j];im[j]=t;}}
    for(let l=2;l<=n;l<<=1){const h=l>>1,st=n/l;for(let i=0;i<n;i+=l)for(let k=0,q=0;k<h;k++,q+=st){const a=i+k,d=a+h,xr=re[d]*c[q]-im[d]*s[q],xi=re[d]*s[q]+im[d]*c[q];re[d]=re[a]-xr;im[d]=im[a]-xi;re[a]+=xr;im[a]+=xi;}}
  };
}
/** calls f(frame, magnitudes) for windows centred on the given sample positions; two real frames per complex FFT */
function stft(x,win,size,at,count,f){
  const go=fftPlan(size),w=new Float32Array(win),re=new Float64Array(size),im=new Float64Array(size),h=size/2,A=new Float32Array(h),B=new Float32Array(h);
  let ws=0;for(let i=0;i<win;i++)ws+=w[i]=.5-.5*Math.cos(2*Math.PI*(i+.5)/win);
  for(let k=0;k<count;k+=2){
    re.fill(0);im.fill(0);const a=Math.round(at(k)-win/2),b=Math.round(at(k+1)-win/2);
    for(let i=0;i<win;i++){re[i]=(x[a+i]||0)*w[i];im[i]=(x[b+i]||0)*w[i];}
    go(re,im);
    for(let i=1;i<h;i++){const p=re[i],q=im[i],r=re[size-i],s=im[size-i];A[i]=Math.hypot(p+r,q-s)/ws;B[i]=Math.hypot(q+s,r-p)/ws;}
    f(k,A);if(k+1<count)f(k+1,B);
  }
}
const pct=(a,p)=>{const s=Float32Array.from(a).sort();return s.length?s[Math.min(s.length-1,Math.floor(p*s.length))]:0;};

/** cut to [start,end) seconds, or trim silence when they are not given */
function cut(x,sr,o){
  let a=0,b=x.length;
  if(o.start>0)a=Math.min(b,Math.round(o.start*sr));else if(!o.keepSilence){while(a<b&&Math.abs(x[a])<.003)a++;a=Math.max(0,a-Math.round(sr*.01));}
  if(o.end>0)b=Math.min(b,Math.round(o.end*sr));else while(b>a&&Math.abs(x[b-1])<.003)b--;
  if(b-a<sr/2)throw new Error('There is less than half a second of sound between the start and end points.');
  return {x:x.subarray(a,b),from:a/sr};
}

/* ================= Game Boy Advance: 8-bit recordings ================= */
/* samples per frame; every entry divides the 280896 cycles of a frame, and two frames are a whole number of DMA bursts */
const RATES=[528,448,352,304,264,176];
const rateHz=spf=>spf*FPS;
/** -> {pcm:Int8Array, loop, spf}. The level follows the built-in songs: compressed a little, soft clipped, noise shaped */
function toPcm(src,sr,spf,o={}){
  const c=cut(src,sr,o),hz=rateHz(spf),y=resample(c.x,sr,hz);
  let lp=0,hp=0,px=0,e=0,pre=1-Math.exp(-2*Math.PI*Math.min(5500,hz*.3)/hz);
  const att=1-Math.exp(-1/(hz*.021)),k=1-2*Math.PI*35/hz;
  let rms=0;for(let i=0;i<y.length;i++)rms+=y[i]*y[i];rms=Math.sqrt(rms/y.length)||1;
  for(let i=0;i<y.length;i++){let v=y[i]/rms;hp=k*(hp+v-px);px=v;v=hp;e+=(v*v-e)*att;v*=Math.min(1.6,Math.pow(1/(Math.sqrt(e)+.02),.4));lp+=(v-lp)*pre;y[i]=v+.3*(v-lp);}
  const top=pct(y.length>4e5?y.filter((_,i)=>i%7===0).map(Math.abs):y.map(Math.abs),.995)||1;
  const block=spf*2,n=Math.max(1,Math.round(y.length/block))*block,pcm=new Int8Array(n);
  let e1=0,e2=0,seed=1;
  for(let i=0;i<n;i++){
    const v=i<y.length?Math.tanh(y[i]/top*1.05)*104:0,w=v-1.4*e1+.55*e2;seed=Math.imul(seed,1103515245)+12345|0;
    let q=Math.floor(w+((seed>>>16&1023)/1023-.5)*.6+.5);q=q<-127?-127:q>127?127:q;e2=e1;e1=Math.max(-1.5,Math.min(1.5,q-w));pcm[i]=v===0&&i>=y.length?0:q;
  }
  const at=o.loop>0?Math.round((o.loop-c.from)*hz/block)*block:0;
  return {pcm,spf,loop:Math.max(0,at<n?at:0)};
}

/* ================= Game Boy and Color: 4-bit recordings =================
 * The wave channel plays 32 samples a block and 5, 6 or 8 blocks a frame. When each block starts, and how long the channel is
 * silent while it is loaded, is fixed by the players in gb/music.c; samples are taken from the recording at exactly the moments
 * at which they will sound. start: clocks from the frame's first block; per: clocks a sample; gap: clocks of silence. */
const FRAME=70224,every=(n,b)=>Array.from({length:n},(_,i)=>i*b),line=l=>Math.round(l*456);
const WAVE={
  1:{8:{per:274,gap:184,start:every(8,8768)},6:{per:366,gap:184,start:every(6,11712)},5:{per:438,gap:184,start:every(5,14016)}},
  2:{5:{per:438,gap:368,start:[0,31,62,93,124].map(line)}}};
const BLOCKS={1:[8,6,5],2:[5]},waveRate=blocks=>16*blocks*FPS;   /* bytes a second */
/** kind 1 = Color, 2 = Game Boy -> {wave:Uint8Array, blocks, loop (bytes)} */
function toWave(src,sr,kind,blocks,o={}){
  const c=cut(src,sr,o),W=WAVE[kind][blocks],fs=4194304/W.per,hz=fs*4,y=resample(c.x,sr,hz,fs),n=y.length;
  /* keep the level nearly constant: sixteen steps leave no room for quiet passages */
  let hp=0,px=0,rms=0;const k=1-2*Math.PI*60/hz;for(let i=0;i<n;i++){const v=y[i];hp=k*(hp+v-px);px=v;y[i]=hp;rms+=hp*hp;}rms=Math.sqrt(rms/n)||1;
  let e=1,lp=0;const slow=1-Math.exp(-1/(hz*.15)),pre=1-Math.exp(-2*Math.PI*2800/hz);
  for(let i=0;i<n;i++){let v=y[i]/rms;e+=(v*v-e)*slow;v*=Math.min(3,Math.pow(1/(Math.sqrt(e)+.02),.6));lp+=(v-lp)*pre;y[i]=v+.8*(v-lp);}
  const some=new Float32Array(Math.ceil(n/7));for(let i=0;i<n;i+=7)some[i/7]=Math.abs(y[i]);const top=pct(some,.985)||1,lim=Math.tanh(1.1);
  const at=t=>{const p=t*hz/4194304,i=p|0,f=p-i;return i+1<n?Math.tanh((y[i]*(1-f)+y[i+1]*f)/top*1.1)/lim*7.5:0;};
  const frames=Math.max(1,Math.round(n/hz*FPS)),wave=new Uint8Array(frames*16*blocks);let err=0,q=0,w=0;
  for(let f=0;f<frames;f++)for(const s of W.start){const t=f*FRAME+s;
    for(let i=0;i<32;i++){const want=at(t+W.gap+(i+.5)*W.per),p=Math.max(0,Math.min(15,Math.round(want-.7*err+7.5)));
      if(i)q=p-7.5;                                      /* the first sample of a block is still the last one of the block before */
      err=Math.max(-2,Math.min(2,.3*err+q-want));wave[w>>1]|=i&1?p:p<<4;w++;}}
  const lf=o.loop>0?Math.round((o.loop-c.from)*FPS):0;
  return {wave,blocks,kind,loop:lf>0&&lf<frames-1?lf*16*blocks:0};
}
/** what comes out of the wave channel, for listening before building */
function previewWave(s){
  const W=WAVE[s.kind][s.blocks],sr=32768,x=new Float32Array(Math.floor(s.wave.length/(16*s.blocks)*FRAME/128));let q=0,w=0;
  for(let f=0;w<s.wave.length;f++)W.start.forEach((a,j)=>{const t=f*FRAME+a,end=f*FRAME+(j+1<W.start.length?W.start[j+1]:FRAME);
    for(let i=Math.ceil((t+W.gap)/128),e=Math.min(x.length,Math.ceil(end/128));i<e;i++){const m=Math.floor((i*128-t-W.gap)/W.per),b=s.wave[w+((m&31)>>1)];if(m)q=((m&1?b&15:b>>4)-7.5)/7.5;x[i]=q*.8;}w+=16;});
  return {x,sr};
}

/* ================= Game Boy and Color: four-voice arrangement =================
 * a row = lead, chord or second voice, bass, drum; one byte each (format in README.md) */
const OFF=1,note=m=>{while(m<36)m+=12;while(m>107)m-=12;return m-23;},bassNote=m=>{while(m<24)m+=12;while(m>60)m-=12;return m-11;};
/* chord voice: 128 | shape<<4 | root, roots counted up from G#2 */
const SHAPES=[[7,12],[4,7],[3,7],[5,7],[3,6],[4,8],[4,10],[3,10]],POWER=0,MAJOR=1,MINOR=2,chordRow=(pc,shape)=>128|shape<<4|(pc+4)%12;
const DRUM={hat:1,open:2,tom:3,kick:4,snare:5,crash:6};

/** beat period and phase in seconds, from an onset curve sampled at `rate` */
function findBeat(on,rate){
  const n=on.length,ac=l=>{let s=0;const a=Math.floor(l),f=l-a;for(let i=0;i+a+1<n;i++)s+=on[i]*(on[i+a]*(1-f)+on[i+a+1]*f);return s/(n-a);};
  let best=-1,T=.5;
  for(let bpm=70;bpm<200;bpm*=1.004){const l=60/bpm*rate;if(l*4>n)continue;const s=(ac(l)+.6*ac(l*2)+.4*ac(l*4)+.5*ac(l/2)+.3*ac(l/4))*Math.exp(-.5*Math.pow(Math.log2(bpm/135)/.75,2));if(s>best){best=s;T=l;}}
  /* refine period and phase together: strongest comb over ever longer stretches */
  const comb=(P,ph,len)=>{let s=0,c=0;for(let t=ph;t<len-1;t+=P/2){const i=t|0,f=t-i;s+=(on[i]*(1-f)+on[i+1]*f)*(c&1?.5:1);c++;}return s/c;};
  let ph=0;
  for(let len=Math.min(n,rate*12),w=.015;;w=4/len,len=Math.min(n,len*2)){
    let b=-1,bp=T,bf=0;const st=T/len;                 /* one frame of drift over the stretch */
    for(let P=T*(1-w);P<=T*(1+w);P+=st)for(let f=0;f<P;f+=1){const s=comb(P,f,len);if(s>b){b=s;bp=P;bf=f;}}
    T=bp;ph=bf;if(len>=n)break;
  }
  return {T:T/rate,phase:ph/rate};
}
/** Viterbi path over sal[row*states+s]; change(row) is the cost of moving to another state */
function track(sal,rows,S,change){
  let D=new Float64Array(S),E=new Float64Array(S);const back=new Uint8Array(rows*S);
  for(let r=0;r<rows;r++){let b=0;for(let s=1;s<S;s++)if(D[s]>D[b])b=s;const j=D[b]-change(r);
    for(let s=0;s<S;s++){const stay=D[s]>=j;E[s]=(stay?D[s]:j)+sal[r*S+s];back[r*S+s]=stay?s:b;}[D,E]=[E,D];}
  const o=new Uint8Array(rows);let b=0;for(let s=1;s<S;s++)if(D[s]>D[b])b=s;
  for(let r=rows-1;r>=0;r--){o[r]=b;b=back[r*S+b];}
  return o;
}
/** full mix -> rows. Good at tempo, bass line and drums; the lead is a best guess whenever several parts are loud at once */
function transcribe(src,sr0,o={},say=()=>{}){
  const c=cut(src,sr0,o),SR=22050,x=resample(c.x,sr0,SR);say(.15);
  /* onset curves, 5.8 ms apart, in three bands */
  const H=128,F=Math.floor(x.length/H),bz=SR/512,band=[[1,3],[Math.round(1500/bz),Math.round(5000/bz)],[Math.round(7500/bz),250]],flux=band.map(()=>new Float32Array(F)),all=new Float32Array(F),prev=new Float32Array(256);
  stft(x,512,512,k=>k*H,F,(k,m)=>{let t=0;for(let i=1;i<256;i++){const v=Math.log1p(m[i]*600),d=v-prev[i];prev[i]=v;m[i]=d>0?d:0;t+=m[i];}
    all[k]=t;band.forEach(([a,b],j)=>{let s=0;for(let i=a;i<=b;i++)s+=m[i];flux[j][k]=s/(b-a+1);});});
  /* the lowest band needs a longer window than a hat does */
  const low=new Float32Array(F);let pl=0;stft(x,1024,1024,k=>k*H,F,(k,m)=>{const v=Math.log1p((m[2]+m[3]+m[4]+m[5])*150);low[k]=Math.max(0,v-pl);pl=v;});flux[0]=low;
  const rate=SR/H,bg=new Float32Array(F);{let s=0,w=Math.round(rate*.35);for(let i=0;i<F+w;i++){if(i<F)s+=all[i];if(i>=2*w)s-=all[i-2*w];if(i>=w&&i-w<F)bg[i-w]=s/(2*w);}}
  const on=all.map((v,i)=>Math.max(0,v-bg[i]));say(.3);
  const beat=findBeat(on,rate);let div=1;while(beat.T/(div*2)*FPS>=2.6)div*=2;
  const step=Math.round(beat.T/div*FPS*256),T=step/256/FPS,sub=Math.max(1,div>>2);           /* sub = rows per 16th note */
  let t0=beat.phase%beat.T;if(t0>beat.T*.75)t0-=beat.T;while(t0>T)t0-=T*sub;
  const rows=Math.max(1,Math.round((x.length/SR-t0)/T)),out=new Uint8Array(rows*4);say(.4);
  const strength=new Float32Array(rows),dr=flux.map(()=>new Float32Array(rows));
  for(let r=0;r<rows;r++){const a=Math.max(0,Math.round((t0+(r-.45)*T)*rate)),b=Math.min(F,Math.round((t0+(r+.55)*T)*rate));for(let i=a;i<b;i++){strength[r]=Math.max(strength[r],on[i]);flux.forEach((f,j)=>{if(f[i]>dr[j][r])dr[j][r]=f[i];});}}
  const sTop=pct(strength,.9)||1;
  /* pitch: spectral peaks vote for the fundamentals that could have produced them */
  const N=4096,bin=SR/N,LO=28,NP=72,salB=new Float32Array(rows*NP),salL=new Float32Array(rows*NP),chroma=new Float32Array(rows*12),peaks=[];let tx=0,ty=0;
  stft(x,3072,N,r=>(t0+(r+.5)*T)*SR,rows,(r,m)=>{
    const p=[];let mx=0;for(let i=8;i<1000;i++)if(m[i]>mx)mx=m[i];
    for(let i=6;i<1000;i++)if(m[i]>m[i-1]&&m[i]>=m[i+1]&&m[i]>mx*.012&&m[i]>1e-5){const a=Math.log(m[i-1]+1e-9),b=Math.log(m[i]),d=Math.log(m[i+1]+1e-9),q=.5*(a-d)/(a-2*b+d),f=(i+q)*bin,mi=69+12*Math.log2(f/440);p.push([mi,m[i]]);if(f>150&&f<2500){const w=Math.sqrt(m[i]);tx+=w*Math.cos(2*Math.PI*mi);ty+=w*Math.sin(2*Math.PI*mi);}}
    peaks[r]=p;});
  say(.75);
  const tune=Math.atan2(ty,tx)/2/Math.PI,HARM=[0,12,19.02,24,27.86,31.02,33.69,36];
  let loud=new Float32Array(rows);
  peaks.forEach((p,r)=>{for(const[mi0,a]of p){const mi=mi0-tune,g=Math.pow(a,.8);loud[r]+=a*a;
    for(let h=0;h<8;h++){const f=mi-HARM[h],k=Math.round(f)-LO;if(k<0||k>=NP)continue;const d=Math.abs(f-k-LO),w=d<.2?1:Math.cos((d-.2)/.3*Math.PI/2);salB[r*NP+k]+=g*Math.pow(.75,h)*w;salL[r*NP+k]+=a*Math.pow(.6,h)*w;}
    if(mi>47&&mi<84){const k=Math.round(mi);if(Math.abs(mi-k)<.35)chroma[r*12+k%12]+=g;}}
  });
  loud=loud.map(Math.sqrt);const gate=pct(loud,.6)*.06;
  const change=c=>r=>(r%sub?1.6:1)*c*(1.5-Math.min(1,strength[r]/sTop));
  const voice=(sal,lo,n,cost,w)=>{const S=n+1,v=new Float32Array(rows*S);for(let r=0;r<rows;r++){let mx=0,av=0;for(let k=0;k<n;k++){const s=sal[r*NP+lo-LO+k]*w(lo+k,r);v[r*S+k]=s;av+=s;if(s>mx)mx=s;}av/=n;for(let k=0;k<n;k++)v[r*S+k]=mx?(v[r*S+k]-av)/(mx-av+1e-9):0;v[r*S+n]=loud[r]<gate?3:.25;}return track(v,rows,S,change(cost)).map(s=>s===n?0:s+lo);};
  /* bass: low fundamentals win ties with their own octaves */
  const bass=voice(salB,28,25,1.1,m=>1-.028*(m-28));
  /* lead: ignore what the bass already explains, prefer the middle of a singing range */
  const lead=voice(salL,58,34,.7,(m,r)=>{const d=bass[r]?m-bass[r]:-1;return (d===12||d===24||d===19||d===36?.72:1)*(1-Math.pow(Math.abs(m-79)/34,2));});
  say(.85);
  /* chords, one decision per half beat */
  const seg=Math.max(1,div>>1),cs=Math.ceil(rows/seg),cv=new Float32Array(cs*24),bh=new Float32Array(12);
  for(let s=0;s<cs;s++){const h=new Float32Array(12);bh.fill(0);let t=0;for(let r=s*seg;r<Math.min(rows,(s+1)*seg);r++){for(let k=0;k<12;k++){h[k]+=chroma[r*12+k];t+=chroma[r*12+k];}if(bass[r])bh[bass[r]%12]++;}
    for(let k=0;k<12;k++)for(let mi=0;mi<2;mi++)cv[s*24+k*2+mi]=t?((h[k]+.8*h[(k+3+(mi?0:1))%12]+h[(k+7)%12])/t+.18*bh[k]/seg):0;}
  const chord=track(cv,cs,24,s=>s%2?.32:.2);
  /* write the voices */
  const put=(v,ch,enc)=>{let cur=0;for(let r=0;r<rows;r++){const n=v[r],hit=n&&(n!==cur||(ch===0?r%sub===0&&strength[r]>sTop*.9&&r-last>=sub*2:r%sub===0&&strength[r]>sTop*.55));if(hit){out[r*4+ch]=enc(n);last=r;}else if(!n&&cur)out[r*4+ch]=OFF;cur=n;}};let last=0;
  const clean=v=>{for(let r=1;r<rows-1;r++)if(v[r]!==v[r-1]&&v[r]!==v[r+1])v[r]=v[r-1];return v;};
  put(clean(lead),0,note);last=0;put(clean(bass),2,bassNote);
  let shape=0;for(let s=0;s<cs;s++){const r=s*seg,q=loud[r]<gate;if(q)out[r*4+1]=OFF;else if(!s||chord[s]!==chord[s-1]||s%2===0){
    /* the third is only played when the recording has one: a wrong third is worse than an open fifth */
    let a=0,b=0,c=0,e=s;while(e<cs&&chord[e]===chord[s])e++;const k=chord[s]>>1,at=i=>(k+i)%12;for(let i=s*seg;i<Math.min(rows,e*seg);i++){a+=chroma[i*12+at(chord[s]&1?3:4)];b+=chroma[i*12+at(7)];c+=chroma[i*12+k];}
    if(!s||chord[s]!==chord[s-1])shape=a>.4*Math.min(b,c)?(chord[s]&1?MINOR:MAJOR):POWER;out[r*4+1]=chordRow(k,shape);}}
  /* drums: a row counts when its onset stands clear of its neighbourhood */
  const hits=(d,k,min)=>{const top=pct(d,.97)||1;return r=>{let s=0,c=0;for(let i=Math.max(0,r-8);i<Math.min(rows,r+9);i++){s+=d[i];c++;}return d[r]>top*min&&d[r]>s/c*k&&d[r]>=(d[r-1]||0)&&d[r]>(d[r+1]||0);};};
  const K=hits(dr[0],1.5,.5),S=hits(dr[1],1.7,.6),A=hits(dr[2],.7,.08);
  for(let r=0;r<rows;r++)out[r*4+3]=S(r)?DRUM.snare:K(r)?DRUM.kick:A(r)?DRUM.hat:0;
  const loopRow=o.loop>0?Math.round((o.loop-c.from-t0)/T/div)*div:0;say(1);
  return {rows:out,step,loop:loopRow>0&&loopRow<rows-1?loopRow:0,bpm:60/beat.T,t0};
}

/* ================= standard MIDI files ================= */
function parseMidi(b){
  const V=new DataView(b.buffer,b.byteOffset,b.byteLength),id=p=>String.fromCharCode(...b.subarray(p,p+4));
  if(b.length<14||id(0)!=='MThd')throw new Error('That is not a standard MIDI file.');
  const div=V.getUint16(12);if(div&0x8000)throw new Error('MIDI files with SMPTE timing are not supported.');
  const ev=[];let p=8+V.getUint32(4);
  while(p+8<=b.length){const type=id(p),len=V.getUint32(p+4);p+=8;const end=Math.min(b.length,p+len);
    if(type==='MTrk'){let t=0,run=0;const vl=()=>{let v=0,c;do{c=b[p++];v=v<<7|c&127;}while(c&128&&p<end);return v;};
      while(p<end){t+=vl();let s=b[p];if(s&128)p++;else s=run;
        if(s===255){const k=b[p++],l=vl();if(k===0x51)ev.push({t,k:'tempo',v:b[p]<<16|b[p+1]<<8|b[p+2]});p+=l;}
        else if(s===0xf0||s===0xf7){const l=vl();p+=l;}
        else{run=s;const h=s>>4,c=s&15,a=b[p++],d=h===12||h===13?0:b[p++];if(h===9&&d)ev.push({t,k:'on',c,n:a,v:d});else if(h===8||h===9)ev.push({t,k:'off',c,n:a});else if(h===12)ev.push({t,k:'prog',c,n:a});}}}
    p=end;}
  ev.sort((a,b)=>a.t-b.t||(a.k==='off'?-1:b.k==='off'?1:0));
  let us=500000,lt=0,sec=0;const open={},prog={},notes=[],tempi=[];
  for(const e of ev){sec+=(e.t-lt)*us/div/1e6;lt=e.t;
    if(e.k==='tempo'){us=e.v||us;tempi.push([sec,us/1e6]);}else if(e.k==='prog')prog[e.c]=e.n;
    else{const key=e.c<<7|e.n;if(open[key]){open[key].b=sec;delete open[key];}if(e.k==='on')notes.push(open[key]={a:sec,b:sec+.1,n:e.n,v:e.v,c:e.c,p:prog[e.c]||0});}}
  for(const k in open)open[k].b=sec;
  if(!notes.length)throw new Error('That MIDI file has no notes in it.');
  return {notes,end:sec,tempi};
}
/** MIDI -> rows. Channel 10 is drums; the bass is the lowest part, the lead the busiest single line above it, the rest becomes chords */
function arrange(midi,o={}){
  const from=o.start>0?o.start:Math.min(...midi.notes.map(n=>n.a)),to=o.end>0?o.end:midi.end;
  const ns=midi.notes.filter(n=>n.a>=from-1e-3&&n.a<to);if(!ns.length)throw new Error('There are no notes between the start and end points.');
  /* one tempo -> rows on its grid; a changing tempo -> a fine fixed grid that any tempo lands close to */
  const inside=[...new Set(midi.tempi.filter((t,i)=>t[0]<to&&(midi.tempi[i+1]||[1e9])[0]>from).map(t=>t[1]))],beat=inside.length>1?0:inside[0]||.5;
  let div=1;if(beat){while(beat/(div*2)*FPS>=2.6)div*=2;}
  const step=Math.round(beat?beat/div*FPS*256:3*256),T=step/256/FPS,rows=Math.max(1,Math.round((to-from)/T)),out=new Uint8Array(rows*4),R=t=>Math.round((t-from)/T);
  const ch={};for(const n of ns)if(n.c!==9)(ch[n.c]=ch[n.c]||[]).push(n);
  const info=Object.values(ch).map(l=>{const dur=l.reduce((s,n)=>s+n.b-n.a,0),cover=new Set();for(const n of l)for(let r=R(n.a);r<Math.max(R(n.a)+1,R(n.b));r++)cover.add(r);
    return {l,mean:l.reduce((s,n)=>s+n.n*(n.b-n.a),0)/dur,poly:dur/T/Math.max(1,cover.size),cover:cover.size/rows,vel:l.reduce((s,n)=>s+n.v,0)/l.length,prog:l[0].p};});
  const bassy=i=>(i.prog>=32&&i.prog<40?-30:0)+i.mean;
  const bs=info.length>1||info[0]&&info[0].mean<50?info.reduce((a,i)=>bassy(i)<bassy(a)?i:a):null,rest=info.filter(i=>i!==bs);
  const leady=i=>i.cover*2+i.vel/90+(i.mean>62?.7:0)+(i.mean-60)/40-(i.poly-1)*1.2+(i.prog>=80&&i.prog<88?.6:0);
  const ld=rest.length?rest.reduce((a,i)=>leady(i)>leady(a)?i:a):null;
  const mono=(l,pick,c,enc)=>{const cur=new Int16Array(rows),hit=new Uint8Array(rows);
    for(const n of l){const a=R(n.a),b=Math.max(a+1,R(n.b));for(let r=a;r<b&&r<rows;r++)if(!cur[r]||pick(n.n,cur[r])){cur[r]=n.n;hit[r]=r===a?1:0;}else if(cur[r]===n.n&&r===a)hit[r]=1;}
    for(let r=0;r<rows;r++){const p=r?cur[r-1]:0;if(cur[r]&&(hit[r]||cur[r]!==p))out[r*4+c]=enc(cur[r]);else if(!cur[r]&&p)out[r*4+c]=OFF;}return cur;};
  if(ld)mono(ld.l,(a,b)=>a>b,0,note);if(bs)mono(bs.l,(a,b)=>a<b,2,bassNote);
  /* everything else: a triad where one fits, otherwise its top note */
  const others=rest.filter(i=>i!==ld).flatMap(i=>i.l).concat(ld&&ld.poly>1.6?ld.l:[]);
  if(others.length){const at=Array.from({length:rows},()=>[]),st=new Uint8Array(rows);for(const n of others){const a=R(n.a);if(a<rows)st[Math.max(0,a)]=1;for(let r=Math.max(0,a);r<Math.max(a+1,R(n.b))&&r<rows;r++)at[r].push(n.n);}
    let pv=0;for(let r=0;r<rows;r++){let v=0;if(at[r].length){const pc=new Set(at[r].map(n=>n%12));let bestS=.5;
        if(pc.size>1){const all=[...pc];for(const k of all)SHAPES.forEach((iv,sh)=>{let s=Math.min(...at[r])%12===k?.3:0;for(const i of new Set(iv.map(i=>i%12).filter(i=>i)))s+=pc.has((k+i)%12)?1:-1;if(s>bestS){bestS=s;v=chordRow(k,sh);}});}
        if(!v)v=note(Math.max(...at[r]));}
      if(v&&(v!==pv||st[r]))out[r*4+1]=v;else if(!v&&pv)out[r*4+1]=OFF;pv=v;}}
  const kind=n=>n<37?DRUM.kick:n===38||n===40||n===39||n===37?DRUM.snare:n===42||n===44?DRUM.hat:n===46||n===51||n===59||n===53?DRUM.open:n===49||n===57||n===55||n===52?DRUM.crash:n>=41&&n<=50?DRUM.tom:DRUM.hat,rank=[0,1,2,3,5,6,4];
  for(const n of ns)if(n.c===9){const r=R(n.a),k=kind(n.n);if(r<rows&&rank[k]>rank[out[r*4+3]])out[r*4+3]=k;}
  const lp=o.loop>0?Math.round((o.loop-from)/T):0;
  return {rows:out,step,loop:lp>0&&lp<rows-1?lp:0,bpm:beat?60/beat:0};
}
/** the arrangement as the console will play it (envelopes, arpeggios, kick on the bass voice), for listening before building */
function preview(s,sr=32768){
  const rows=s.rows.length/4,per=sr/FPS,frames=Math.ceil(rows*s.step/256),o=new Float32Array(Math.ceil(frames*per)),hz=n=>440*Math.pow(2,(n+23-69)/12);
  let acc=0,ri=0,f1=0,e1=0,b2=0,f2=0,e2=0,d2=0,iv=null,ak=0,f3=0,kick=0,nz=0,nv=0,nd=0,p1=0,p2=0,p3=0,lf=0x7fff,np=0,nh=0;const KF=[0,18,20,23,27,32,40];
  for(let f=0;f<frames;f++){
    if(acc<256&&ri<rows){acc+=s.step;const[a,b,c,d]=s.rows.subarray(ri*4,ri*4+4);ri++;
      if(a===1)e1=0;else if(a){f1=hz(a);e1=12;}
      if(b===1)e2=0;else if(b&128){iv=[0,...SHAPES[b>>4&7]];b2=21+(b&15);e2=8;d2=1/(4*FPS/64);ak=0;}else if(b){iv=null;b2=b;e2=7;d2=1/(4*FPS/64);}
      if(c===1)f3=0;else if(c)f3=hz(c)/2;
      if(d){const v=[0,4,5,10,11,12,9][d],p=[0,1,2,6,2,4,4][d];nv=v;nd=v/([0,1,2,2,1,2,4][d]*v*FPS/64);nh=[0,262144,131072,5461,6553,16384,131072][d];if(d===3||d===4)kick=6;}}
    acc-=256;f2=hz(b2+(iv?iv[(ak++>>1)%3]:0));let w=f3;if(kick)w=hz(KF[kick--])/2;
    const i0=Math.round(f*per),i1=Math.min(o.length,Math.round((f+1)*per));
    for(let i=i0;i<i1;i++){p1=(p1+f1/sr)%1;p2=(p2+f2/sr)%1;p3=(p3+w/sr)%1;np+=nh/sr;while(np>=1){np--;const t=(lf^lf>>1)&1;lf=lf>>1|t<<14;}
      o[i]=((p1<.5?1:-1)*e1/15+(p2<.25?1:-1)*e2/15+(w?1-2*p3:0)*.8+(lf&1?1:-1)*nv/15)*.2;}
    e1=Math.max(0,e1-1/(4*FPS/64));e2=Math.max(0,e2-d2);nv=Math.max(0,nv-nd);
  }
  return {x:o,sr};
}

/* ================= game files ================= */
/* directory: tag[8] kind slots size16 pool32 spare32, then the slots */
function openRom(b){
  const V=new DataView(b.buffer,b.byteOffset,b.byteLength);let i=-1;
  for(let p=0,e=Math.min(b.length-32,1<<18);p<e&&i<0;p++)if(b[p]===82&&String.fromCharCode(...b.subarray(p,p+8))===TAG)i=p;
  if(i<0)throw new Error('This is not a Redline Strike game file, or it is from before custom music was added.');
  const kind=b[i+8],n=b[i+9],sz=V.getUint16(i+10,true),gba=kind===0;let pool=V.getUint32(i+12,true);if(gba)pool-=0x08000000;
  if(kind>2||n!==SLOTS.length||sz!==(gba?16:14)||pool>b.length)throw new Error('This game file and this converter are from different versions. Use the ones that came together.');
  const slots=[];for(let k=0;k<n;k++){const p=i+20+k*sz;
    if(gba){const at=V.getUint32(p,true)-0x08000000,len=V.getUint32(p+4,true);slots.push({data:b.slice(at,at+len),loop:V.getUint32(p+8,true),spf:V.getUint16(p+12,true),once:V.getUint16(p+14,true),key:at});}
    else{const g=j=>V.getUint16(p+j,true),at=g(0)*16384+(g(2)&0x3fff),to=(bk,ad)=>bk*16384+ad-0x4000;if(b[p+10]&4){slots.push({data:b.slice(at,to(g(6),g(4))),blocks:b[p+11],loop:to(g(12),g(8))-at,flags:b[p+10],key:at});continue;}slots.push({data:b.slice(at,at+g(4)*4),step:g(6),loop:g(8),flags:b[p+10],key:at});}}
  return {bytes:b,kind,dir:i,sz,pool,slots};
}
/** new = {slot: toPcm() result} on Advance, {slot: toWave() result or {rows,step,loop}} on the others. Songs that no slot uses any more are dropped */
function build(rom,fresh){
  const gba=rom.kind===0,parts=[],seen=new Map();let at=rom.pool;const max=gba?32<<20:rom.kind===1?8<<20:4<<20,slots=[];
  rom.slots.forEach((old,k)=>{
    const n=fresh[k];let e;
    if(!n)e={...old};else if(gba)e={data:new Uint8Array(n.pcm.buffer,n.pcm.byteOffset,n.pcm.length),loop:n.loop,spf:n.spf,once:ONCE.has(k)?1:0,key:n};
    else if(n.wave)e={data:n.wave,blocks:n.blocks,loop:n.loop,flags:(ONCE.has(k)?1:0)|4,key:n};
    else e={data:n.rows,step:n.step,loop:n.loop,flags:(ONCE.has(k)?1:0)|2,key:n};
    if(!e.data.length)throw new Error('Empty song.');
    const wave=!gba&&e.flags&4;if(!gba&&!wave&&e.data.length>4*16384)throw new Error(SLOTS[k]+': this song is too long for the Game Boy versions. Set an end point.');
    e.wave=wave;slots.push(e);});
  /* four-voice songs go first: their player only reaches the first 4 MB */
  for(const e of gba?slots:[...slots.filter(e=>!e.wave),...slots.filter(e=>e.wave)]){
    if(!seen.has(e.key)){if(gba||e.wave)at=(at+15)&~15;else if(at%16384+e.data.length>16384)at=Math.ceil(at/16384)*16384;seen.set(e.key,at);parts.push([at,e.data]);at+=e.data.length;}
    e.at=seen.get(e.key);}
  if(gba)at+=64;
  if(at>max)throw Object.assign(new Error('The music does not fit in the cartridge.'),{over:at-max});
  let size=at;if(!gba){size=32768;while(size<at)size*=2;}
  const b=new Uint8Array(size).fill(gba?0:255);b.set(rom.bytes.subarray(0,rom.pool));for(const[p,d]of parts)b.set(d,p);
  const V=new DataView(b.buffer);
  slots.forEach((e,k)=>{const p=rom.dir+20+k*rom.sz;
    if(gba){V.setUint32(p,e.at+0x08000000,true);V.setUint32(p+4,e.data.length,true);V.setUint32(p+8,e.loop,true);V.setUint16(p+12,e.spf,true);V.setUint16(p+14,e.once,true);}
    else if(e.flags&4){const ad=(o,a)=>{V.setUint16(a,0x4000|o&0x3fff,true);return o>>14;},end=e.at+e.data.length;V.setUint16(p,ad(e.at,p+2),true);V.setUint16(p+6,ad(end,p+4),true);V.setUint16(p+12,ad(e.at+e.loop,p+8),true);b[p+10]=e.flags;b[p+11]=e.blocks;}
    else{V.setUint16(p+11,0,true);V.setUint16(p+12,0,true);V.setUint16(p,e.at>>14,true);V.setUint16(p+2,0x4000|e.at&0x3fff,true);V.setUint16(p+4,e.data.length/4,true);V.setUint16(p+6,e.step,true);V.setUint16(p+8,e.loop,true);b[p+10]=e.flags;}});
  if(!gba){b[0x148]=Math.log2(size/32768);let x=0;for(let i=0x134;i<0x14d;i++)x=x-b[i]-1&255;b[0x14d]=x;b[0x14e]=b[0x14f]=0;let s=0;for(let i=0;i<size;i++)s+=b[i];b[0x14e]=s>>8&255;b[0x14f]=s&255;}
  return b;
}
/** highest sample rate at which these lengths (seconds, one per different song) fit beside what stays in the cartridge */
function pickRate(rom,seconds,replaced){
  const kept=new Map();rom.slots.forEach((s,k)=>{if(!replaced.has(k))kept.set(s.key,s.data.length+16);});
  const room=(32<<20)-rom.pool-64-[...kept.values()].reduce((a,b)=>a+b,0),need=spf=>seconds.reduce((a,s)=>a+s*rateHz(spf)+spf*2+16,0);
  const spf=RATES.find(r=>need(r)<=room);return {spf:spf||0,room:room/rateHz(RATES[RATES.length-1]),fullRoom:room/rateHz(RATES[0])};
}
/** 4-bit recordings on Color and Game Boy: the best quality at which every tune plays in full or for at least 90 seconds, or else the lowest.
 * seconds: one length per different recording; songs: number of new four-voice songs. cap: tunes longer than this have to be cut */
function pickBlocks(rom,seconds,songs,replaced){
  const kept=new Map();rom.slots.forEach((s,k)=>{if(!replaced.has(k))kept.set(s.key,s.data.length+(s.blocks?16:16384));});
  const max=rom.kind===1?8<<20:4<<20,free=max-rom.pool-songs*65536-[...kept.values()].reduce((a,b)=>a+b,0)-seconds.length*1024;let best;
  for(const blocks of BLOCKS[rom.kind]){const room=Math.max(0,free/waveRate(blocks));let left=room,cap=Infinity;
    [...seconds].sort((a,b)=>a-b).some((s,i,a)=>{const share=left/(a.length-i);if(s>share){cap=share;return true;}left-=s;});
    best={blocks:cap<5?0:blocks,cap,room};if(cap>=90)break;}
  return best;
}
return {SLOTS,ONCE,KIND,FPS,RATES,rateHz,resample,cut,toPcm,toWave,previewWave,BLOCKS,waveRate,transcribe,parseMidi,arrange,preview,openRom,build,pickRate,pickBlocks};
})();
if(typeof module!=='undefined')module.exports=MC;
