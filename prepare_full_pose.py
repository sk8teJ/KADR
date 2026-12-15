from pathlib import Path
from PIL import Image
root=Path(__file__).parent
base=Image.open(root/'characters/hero01/front.png').convert('RGBA')
blink=Image.open(root/'characters/hero01/blink_full.png').convert('RGBA').resize(base.size,Image.Resampling.LANCZOS)
blink.save(root/'characters/hero01/blink_full.png')
print(base.size)
