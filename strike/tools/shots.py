"""contact sheet from ppm shots: shots.py out.png cols files..."""
import sys; from PIL import Image
f=[Image.open(x) for x in sys.argv[3:]]; c=int(sys.argv[2]); w,h=f[0].size; o=Image.new('RGB',(w*c,h*((len(f)+c-1)//c)))
for i,x in enumerate(f): o.paste(x,(i%c*w,i//c*h))
o.save(sys.argv[1])
