import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from command_parser import parse_command

a=parse_command('Поверни голову на 35 градусов с кадра 24 за 16 кадров')
assert a['status']=='proposed'
assert a['changes'][0]['type']=='turn_head'
assert a['changes'][0]['start']==24 and a['changes'][0]['end']==40
assert a['changes'][0]['degrees']==35
b=parse_command('сделай неизвестное действие')
assert b['status']=='needs_review'
print('command parser acceptance passed')
