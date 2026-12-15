"""Split the approved-in-progress model sheet into stable reference views."""
from pathlib import Path
from PIL import Image

root=Path(__file__).parent
source=root/'assets'/'hero01-model-sheet-v1.png'
out=root/'characters'/'hero01'
out.mkdir(parents=True,exist_ok=True)
with Image.open(source).convert('RGBA') as sheet:
    # The generated sheet has four evenly spaced full-body views.
    names=['front','three_quarter','profile','back']
    width,height=sheet.size
    for i,name in enumerate(names):
        left=max(0, int(width*i/4)-18)
        right=min(width, int(width*(i+1)/4)+18)
        crop=sheet.crop((left,0,right,height))
        crop.save(out/f'{name}.png')
print(out)
