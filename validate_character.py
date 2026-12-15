import json
from pathlib import Path

root=Path(__file__).parent
schema=json.loads((root/'character_schema.json').read_text(encoding='utf8'))
layers=json.loads((root/'character_layers.json').read_text(encoding='utf8'))
required={'front','three_quarter','profile','back'}
assert required <= set(schema['reference_views'])
assert layers['character']==schema['id']
ids=[x['id'] for x in layers['layers']]
assert len(ids)==len(set(ids))
assert all(x['z']>=0 for x in layers['layers'])
for action,data in layers['actions'].items():
    assert data['track'] in ids, (action,data['track'])
    assert data.get('manual_override') or len(data['states'])==len(data.get('frames', []))
print('character layer contract passed')
