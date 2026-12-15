import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from kadr_core import normalize_shot, render_frame, track_exposure, duration_frames, shift_action

root = Path(__file__).parent
image = str(root / 'assets' / '15bfac9c915720c68ead6a5f6c71106455a6ddfbd7115883c18875f67fafe02f.png')
other = str(root / 'assets' / 'f91fd17e9fb3bce3848f80d3f5ebdb266af5c39bdb4c88a1c496213cb5c55842.png')
shot = normalize_shot({
    'id': 'S001', 'seconds': 4, 'bg': image,
    'tracks': [
        {'id': 'hero', 'kind': 'character', 'visible': True, 'x': 200, 'y': 80,
         'scale': .4, 'exposure': [{'start': 0, 'end': 24, 'image': image},
                                    {'start': 24, 'end': 41, 'image': other},
                                    {'start': 41, 'end': 96, 'image': image}]},
        {'id': 'eyes', 'kind': 'face', 'visible': False, 'image': other},
        {'id': 'motion', 'kind': 'action', 'visible': True, 'keyframes': [
            {'id': 'turn_head', 'start': 24, 'end': 41, 'poses': [image, other]}
        ]}
    ]
})
assert duration_frames(shot) == 96
assert track_exposure(shot['tracks'][0], 23, 96) == image
assert track_exposure(shot['tracks'][0], 24, 96) == other
assert track_exposure(shot['tracks'][0], 41, 96) == image
motion = shot['tracks'][2]
assert track_exposure(motion, 24, 96) == image
assert track_exposure(motion, 33, 96) == other
shift_action(shot, 'turn_head', 8)
assert motion['keyframes'][0]['start'] == 32
assert motion['keyframes'][0]['end'] == 49
assert track_exposure(motion, 31, 96) is None
assert track_exposure(motion, 32, 96) == image
hidden = render_frame(shot, 30)
shot['tracks'][1]['visible'] = True
visible = render_frame(shot, 30)
hidden.save(root / 'Stage1-track-hidden.png')
visible.save(root / 'Stage1-track-visible.png')
assert hidden.tobytes() != visible.tobytes()
print('track isolation acceptance passed')
