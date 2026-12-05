# Generates a butterfly wing texture (one wing pair half, left wing; mirrored in UVs)
from PIL import Image, ImageDraw, ImageFilter
import random, math
random.seed(7)
W=H=512
im=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(im)
# wing silhouette: forewing + hindwing, hinge at left-middle (x=0,y=H/2)
fore=[(0,250),(60,150),(170,60),(330,20),(470,40),(500,90),(430,170),(300,230),(150,262)]
hind=[(0,262),(140,280),(300,320),(380,390),(360,460),(260,500),(150,480),(60,400),(10,320)]
base=(18,24,38,255)
d.polygon(fore,fill=base); d.polygon(hind,fill=base)
# subtle blue-teal sheen near body
sheen=Image.new('RGBA',(W,H),(0,0,0,0)); sd=ImageDraw.Draw(sheen)
sd.ellipse((-140,140,200,400),fill=(30,90,110,140)); sheen=sheen.filter(ImageFilter.GaussianBlur(40))
mask=im.split()[3]
im=Image.composite(Image.alpha_composite(im,sheen),im,mask)
d=ImageDraw.Draw(im)
# veins
for (x0,y0,x1,y1) in [(0,255,420,60),(0,255,330,190),(0,255,470,80),(0,262,300,470),(0,262,370,400),(0,262,180,480)]:
    d.line((x0,y0,x1,y1),fill=(8,10,16,255),width=4)
# white spot band (like the reference butterflies)
for (cx,cy,r) in [(300,95,26),(360,110,20),(410,95,16),(255,140,22),(440,62,10),(470,70,8),(230,330,24),(290,360,20),(200,380,16),(320,410,12)]:
    d.ellipse((cx-r,cy-r*0.7,cx+r,cy+r*0.7),fill=(236,236,228,255))
# pale edge dots
for t in range(14):
    a=t/13
    x=int(470-a*120); y=int(45+a*150); d.ellipse((x-4,y-4,x+4,y+4),fill=(220,220,210,255))
im.putalpha(mask)
im.save('wing.png')
