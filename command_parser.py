"""Small deterministic Russian command parser for KADR actions.

It returns a proposal only. Applying it remains an explicit project operation.
"""
from __future__ import annotations
import re

ALIASES={'поворот головы':'turn_head','поверни голову':'turn_head','моргание':'blink','моргани':'blink','взгляд':'look','шаг':'step','стой':'hold','удерживай':'hold'}
def parse_command(text: str, fps=24) -> dict:
    raw=text.strip().lower()
    shift_match=re.search(r'(?:сдвинь|перенеси)\s+(?:действие\s+)?([a-zа-я_]+)\s+на\s+([+-]?\d+)\s*кадр',raw)
    if shift_match:
        return {'status':'proposed','changes':[{'operation':'shift','id':shift_match.group(1),'offset':int(shift_match.group(2))}],'unknown':[],'source':text}
    action=None
    for phrase,name in ALIASES.items():
        if phrase in raw: action=name;break
    if not action:
        return {'status':'needs_review','changes':[],'unknown':text}
    frame_match=re.search(r'(?:кадр(?:а|ов)?|с кадра)\s*(\d+)',raw)
    start=int(frame_match.group(1)) if frame_match else 0
    duration_match=re.search(r'(?:за|в течение)\s*(\d+)\s*(?:кадр(?:а|ов)?|секунд(?:у|ы)?)',raw)
    if duration_match:
        amount=int(duration_match.group(1));duration=amount*fps if 'секунд' in duration_match.group(0) else amount
    else: duration=24
    degrees_match=re.search(r'(\d+)\s*градус',raw)
    change={'id':action,'type':action,'start':start,'end':start+duration}
    if degrees_match: change['degrees']=int(degrees_match.group(1))
    return {'status':'proposed','changes':[change],'unknown':[],'source':text}

def validate_proposal(proposal: dict, total_frames: int) -> list[str]:
    errors=[]
    for change in proposal.get('changes',[]):
        if change.get('operation')=='shift':
            if not change.get('id'): errors.append('Не указано действие для сдвига')
            continue
        if change.get('start',0)<0 or change.get('end',0)>total_frames:
            errors.append('Действие выходит за границы плана')
        if change.get('end',0)<=change.get('start',0): errors.append('Конец действия должен быть позже начала')
    return errors
