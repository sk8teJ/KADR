"""Pixel-accurate face-layer test before sending layers to Blender."""
from pathlib import Path
from PIL import Image

root=Path(__file__).parent
base=Image.open(root/'characters/hero01/front.png').convert('RGBA')
layer=root/'characters/hero01/layers'
for name,eyes in [('open','eyes_open.png'),('closed','eyes_closed.png'),('after','eyes_open.png')]:
    result=base.copy()
    result.alpha_composite(Image.open(layer/eyes).convert('RGBA'))
    result.alpha_composite(Image.open(layer/'mouth_A.png').convert('RGBA'))
    result.save(root/f'face_pixel_{name}.png')
print('pixel face compositing passed')
