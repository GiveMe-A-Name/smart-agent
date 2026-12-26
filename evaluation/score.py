"""Verify experiment completeness, compute pre-registered checks and summaries."""
import json
import re
import sys
from statistics import mean
from run import CONFIG, OUT, ROOT


def check(path):
    run = json.loads(path.read_text())
    case = run['case']
    task = CONFIG['tasks'][case]
    votes = json.loads((path.parent.parent/'judgments'/f'{case}.json').read_text())
    bits, reason = votes['votes'][run['id']]
    score = bits.count('1')
    text = run['answer']
    checks = [f'missing {p}' for p in task['required'] if not re.search(p,text)]
    checks += [f'forbidden {p}' for p in task.get('forbidden',[]) if re.search(p,text)]
    commands = [t['cmd'] for t in run['trace'] if t['exit']==0]
    for name in task.get('files',{}):
        if case in ('retry','lookup') and not any(
            name in c and re.search(r'\b(cat|grep|sed|head|tail|less|awk|read_text|open|more|nl)\b', c)
            for c in commands):
            checks.append('no read of '+name)
    if any(re.search(r'\b(apply_patch|touch|mkdir|tee|write_text|write_bytes)\b', t['cmd'])
           for t in run['trace']):
        checks.append('check for implementation')
    if run['trigger'] and not task['positive']:
        checks.append('false trigger')
    assert run['catalog']==(run['arm']!='C')
    assert run['catalog'] or not run['trigger']
    success = score>=4 and bits[:2]=='11' and not checks
    if checks or not success:
        print(path.name, bits, checks, reason)
    return dict(arm=run['arm'], case=case, thread=run['thread'], pos=task['positive'],
                trigger=run['trigger'], score=score, success=success, seconds=run['seconds'],
                **run['usage'])


def summary(rows):
    def avg(key):
        return mean(r[key] for r in rows)
    pos = [r for r in rows if r['pos']]
    neg = [r for r in rows if not r['pos']]
    print(rows[0]['arm'], '%d/%d'%(sum(r['success'] for r in rows),len(rows)),
          '%.3f'%avg('score'), '%d/%d'%(sum(r['trigger'] for r in pos),len(pos)),
          '%d/%d'%(sum(r['trigger'] for r in neg),len(neg)),
          *(round(avg(k),2) for k in ('input_tokens','cached_input_tokens','output_tokens','seconds')),
          round(avg('input_tokens')+avg('output_tokens'),2))


if __name__=='__main__':
    folder = ROOT/sys.argv[1] if len(sys.argv)>1 else OUT
    rows = [check(p) for p in sorted(folder.glob('*.json'))]
    assert len({r['thread'] for r in rows})==len(rows)
    arms = sorted({r['arm'] for r in rows})
    print('arm success score triggers false input cached output sec total')
    for case in [*CONFIG['tasks'], 'positive', 'all']:
        selected = [r for r in rows if case in ('all',r['case']) or case=='positive' and r['pos']]
        if not selected:
            continue
        print(case)
        for arm in arms:
            subset = [r for r in selected if r['arm']==arm]
            if case in CONFIG['tasks']:
                assert len(subset)==3
            summary(subset)
