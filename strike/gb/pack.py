"""lays the generated data banks behind the code and repairs header size + checksums"""
import sys
c=bytearray(open(sys.argv[1],'rb').read()); p=open(sys.argv[2],'rb').read(); off=8*16384
used=max(i for i,b in enumerate(c[:off]) if b not in(0,255)) 
need=off+len(p); n=1; 
while (32768<<n)<need: n+=1
r=bytearray(b'\xff'*(32768<<n)); r[:off]=c[:off]; r[off:off+len(p)]=p; r[0x148]=n; r[0x14e]=r[0x14f]=0
x=0
for i in range(0x134,0x14d): x=(x-r[i]-1)&255
r[0x14d]=x; s=sum(r)&0xffff; r[0x14e],r[0x14f]=s>>8,s&255; open(sys.argv[3],'wb').write(r); print(sys.argv[3],len(r)//1024,'KB, code ends in bank',used//16384)
