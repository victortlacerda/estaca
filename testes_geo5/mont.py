import sys, glob
from PIL import Image
o, pad, W, *cx = sys.argv[1:]; W=int(W); b=tuple(map(int,cx))
fs=sorted(glob.glob(pad)); ims=[Image.open(f).convert("RGB").crop(b) for f in fs]
w,h=b[2]-b[0],b[3]-b[1]; im=Image.new("RGB",(w*W,h*((len(ims)+W-1)//W)))
for i,m in enumerate(ims): im.paste(m,(w*(i%W),h*(i//W)))
im.save(o); print(fs)
