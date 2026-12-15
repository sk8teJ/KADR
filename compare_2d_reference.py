"""Draw three 2D key poses for importing into OpenToonz."""
from pathlib import Path
from PIL import Image, ImageDraw

out=Path(__file__).parent/'opentoonz_compare'
out.mkdir(exist_ok=True)
def pose(name, angle):
    im=Image.new('RGBA',(512,288),(18,24,44,255)); d=ImageDraw.Draw(im)
    cx,cy=256,150
    d.rectangle((cx-38,cy,cx+38,260),fill=(70,110,210,255),outline='white',width=3)
    d.ellipse((cx-44,cy-90,cx+44,cy),fill=(205,165,130,255),outline='white',width=3)
    d.polygon([(cx-48,cy-86),(cx,cy-122),(cx+52,cy-80),(cx+30,cy-70),(cx-28,cy-72)],fill=(45,30,70,255))
    eye_x=cx+int(angle*0.35)
    d.ellipse((eye_x-5,cy-54,eye_x+5,cy-44),fill='black')
    d.line((cx,cy-40,cx+int(angle*.4),cy-35),fill='black',width=3)
    d.line((cx-38,cy+18,cx-82,cy+70),fill=(70,110,210,255),width=16)
    d.line((cx+38,cy+18,cx+82,cy+70),fill=(70,110,210,255),width=16)
    im.save(out/f'{name}.png')
pose('pose_front',0); pose('pose_middle',18); pose('pose_right',35)
print(out)
