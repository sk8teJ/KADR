import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from command_parser import parse_command, validate_proposal

a=parse_command('Поверни голову на 35 градусов с кадра 24 за 16 кадров')
assert a['status']=='proposed'
assert a['changes'][0]['type']=='turn_head'
assert a['changes'][0]['start']==24 and a['changes'][0]['end']==40
assert a['changes'][0]['degrees']==35
b=parse_command('сделай неизвестное действие')
assert b['status']=='needs_review'
shift=parse_command('сдвинь действие turn_head на 8 кадров')
assert shift['changes'][0]['operation']=='shift' and shift['changes'][0]['offset']==8
assert validate_proposal(a,96)==[]
assert validate_proposal({'changes':[{'start':90,'end':120}]},96)
print('command parser acceptance passed')
