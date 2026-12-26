"""Check completeness, judge separation and the review ZIP without model calls."""
from pathlib import Path
from zipfile import ZipFile
import json
from suite import ROOT, SRC, files

base = ROOT.parent
judges = set()
answers = {}
for path in sorted(base.rglob('judgments/*.json')):
    grade = json.loads(path.read_text())
    assert not grade['trace'] and not grade['catalog']
    assert grade['thread'] not in judges
    judges.add(grade['thread'])
    records = [json.loads(p.read_text()) for p in
               (path.parent.parent/'runs').glob(path.stem+'-*.json')]
    assert len(records)==9
    assert set(grade['order'])==set(grade['votes'])=={r['id'] for r in records}
    assert len({r['thread'] for r in records})==9
    assert len({(r['arm'],r['rep']) for r in records})==9
    for r in records:
        assert r['catalog']==(r['arm']!='C')
        if not r['catalog']:
            assert not any(t['target'] for t in r['trace'])
        assert r['usage']['input_tokens']>=r['usage']['cached_input_tokens']>=0
        assert r['seconds']>0 and r['usage']['output_tokens']>0
        assert answers.setdefault(r['thread'],r)==r
assert not judges.intersection(answers)
assert len(answers)==387 and len(judges)==46
with ZipFile(base/'candidates.zip') as bundle:
    assert bundle.testzip() is None
    for folder in SRC.iterdir():
        if not folder.is_dir():
            continue
        name = folder.name
        pkg = files(name,'B') if name!='check-decisions' else {'SKILL.md':base/'confirm/candidate.md'}
        proposed = base/'retest'/name/'candidate/candidate.md'
        if proposed.exists():
            pkg['SKILL.md'] = proposed
        for key,source in pkg.items():
            assert bundle.read('candidates/'+name+'/'+key)==source.read_bytes()
print(len(answers),'distinct trials,',len(judges),'independent judge sessions, ZIP matches proposed files')
