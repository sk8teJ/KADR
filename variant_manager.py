"""Local candidate/acceptance ledger for expensive scene operations."""
from __future__ import annotations
import hashlib, json
from pathlib import Path

def candidate_id(first: str, last: str, method: str, multiplier: int) -> str:
    raw=b'|'.join([Path(first).read_bytes(),Path(last).read_bytes(),method.encode(),str(multiplier).encode()])
    return hashlib.sha256(raw).hexdigest()[:16]

def propose(root: str | Path, first: str, last: str, method='rife49', multiplier=8) -> dict:
    root=Path(root); cid=candidate_id(first,last,method,multiplier)
    path=root/'variants'/cid
    path.mkdir(parents=True,exist_ok=True)
    record={'id':cid,'first':str(first),'last':str(last),'method':method,'multiplier':multiplier,'status':'proposed','accepted':False}
    (path/'variant.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf8')
    return record

def decide(root: str | Path, cid: str, accepted: bool, note='') -> dict:
    path=Path(root)/'variants'/cid/'variant.json'
    record=json.loads(path.read_text(encoding='utf8'))
    record['accepted']=bool(accepted);record['status']='accepted' if accepted else 'rejected';record['note']=note
    path.write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf8')
    return record
