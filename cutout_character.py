"""Extract the contiguous neutral background from full character poses."""
from pathlib import Path
from PIL import Image, ImageDraw

root=Path(__file__).parent
src=root/'characters'/'hero01'
out=src/'cutouts'
out.mkdir(exist_ok=True)
for name in ('front','three_quarter','profile','blink_full'):
    path=src/(name+'.png')
    im=Image.open(path).convert('RGBA')
    for seed in ((0,0),(im.width-1,0),(0,im.height-1),(im.width-1,im.height-1)):
        ImageDraw.floodfill(im,seed,(0,0,0,0),thresh=24)
    im.save(out/(name+'.png'))
print(out)
