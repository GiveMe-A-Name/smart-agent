"""Archive per-turn evidence, deduplicating regraded answers, for offline replay."""
import hashlib
import json
import re
from pathlib import Path
import sys

root = Path(__file__).resolve().parent
archive = root/'evidence.jsonl'


def public_record(path):
    text = re.sub(r'/private/tmp/trial-[a-zA-Z0-9_-]+', '$TRIAL', path.read_text())
    record = json.loads(text)
    tid = record['thread']
    if not tid.startswith('anon-'):
        record['thread'] = 'anon-' + hashlib.sha256(tid.encode()).hexdigest()[:24]
    return record


def pack():
    seen = {}
    # Primary trials first so reused anchors can refer back to them.
    paths = sorted([*root.rglob('runs/*.json'), *root.rglob('judgments/*.json')],
                   key=lambda p:(len(p.parts),str(p)))
    with archive.open('x') as stream:
        for path in paths:
            record = public_record(path)
            key = str(path.relative_to(root))
            tid = record['thread']
            if tid in seen:
                original = seen[tid]
                assert public_record(root/original)==record
                record = original
            else:
                seen[tid] = key
            print(json.dumps([key,record],ensure_ascii=False),file=stream)


def unpack():
    records = {}
    for line in archive.read_text().splitlines():
        name, record = json.loads(line)
        path = root/name
        if not (path.resolve().is_relative_to(root) and path.suffix=='.json'
                and path.parent.name in ('runs','judgments')):
            sys.exit(f'Invalid record path {name}')
        if isinstance(record,str):
            record = records[record]
        records[name] = record
        path.parent.mkdir(exist_ok=True,parents=True)
        if path.exists():
            assert public_record(path)==record
        else:
            path.write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n')


if __name__=='__main__':
    if sys.argv[1:]==['pack']:
        pack()
    elif sys.argv[1:]==['unpack']:
        unpack()
    else:
        sys.exit('archive.py pack|unpack')
