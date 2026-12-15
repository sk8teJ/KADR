import json, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from kadr_core import normalize_shot, duration_frames, render_frame, export_video
from variant_manager import propose, decide

root=Path(__file__).parent
shots=[normalize_shot(x) for x in json.loads((root/'pilot_scene.json').read_text(encoding='utf8'))]
assert duration_frames(shots[0])==240
for frame in (0,47,48,95,96,239): render_frame(shots[0],frame,640).save(root/f'pilot_{frame:03}.png')
export_video(root/'pilot_scene.mp4',shots)
record=propose(root, str(root/'pilot_000.png'), str(root/'pilot_239.png'))
assert record['status']=='proposed'
accepted=decide(root,record['id'],True,'Technical pilot passed, artistic review pending')
assert accepted['accepted'] is True
print('stage 4/5 acceptance passed')
