"""Small deterministic Russian command parser for KADR actions.

It returns a proposal only. Applying it remains an explicit project operation.
"""
from __future__ import annotations
import re

ALIASES={'поворот головы':'turn_head','поверни голову':'turn_head','моргание':'blink','моргани':'blink','взгляд':'look','шаг':'step','стой':'hold','удерживай':'hold'}
def parse_command(text: str, fps=24) -> dict:
    raw=text.strip().lower()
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
