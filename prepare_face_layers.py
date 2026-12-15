"""Create deterministic transparent face layer prototypes for hero01."""
from pathlib import Path
from PIL import Image, ImageDraw

out=Path(__file__).parent/'characters'/'hero01'/'layers'
out.mkdir(parents=True,exist_ok=True)
size=(461,887)
def save_eye(name, closed=False):
    im=Image.new('RGBA',size,(0,0,0,0));d=ImageDraw.Draw(im)
    # Coordinates are in the cropped front-view canvas, not the full sheet.
    y=166
    if closed:
        d.arc((210,y-8,238,y+12),180,360,fill=(24,28,44,255),width=4)
        d.arc((275,y-8,303,y+12),180,360,fill=(24,28,44,255),width=4)
    else:
        for x in (204,258):
            d.ellipse((x-13,y-8,x+13,y+8),fill=(245,244,235,255),outline=(24,28,44,255),width=3)
            d.ellipse((x-4,y-5,x+4,y+6),fill=(24,28,44,255))
    im.save(out/f'eyes_{name}.png')
def save_mouth(name, shape):
    im=Image.new('RGBA',size,(0,0,0,0));d=ImageDraw.Draw(im)
    if shape=='closed': d.line((224,214,247,214),fill=(80,35,48,255),width=3)
    elif shape=='A': d.ellipse((224,207,247,225),fill=(70,24,38,255),outline=(24,28,44,255),width=2)
    elif shape=='O': d.ellipse((227,205,245,226),fill=(70,24,38,255),outline=(24,28,44,255),width=2)
    elif shape=='smile': d.arc((222,204,249,226),0,180,fill=(80,35,48,255),width=3)
    im.save(out/f'mouth_{name}.png')
save_eye('open');save_eye('closed',True)
for name in ('closed','A','O','smile'):save_mouth(name,name)
print(out)
