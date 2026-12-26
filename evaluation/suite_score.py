import json
import re
from statistics import mean
import sys
from suite import ROOT, load, freeze


def evaluate(folder, task, case, arm):
    marks = json.loads((folder/'judgments'/(case+'.json')).read_text())['votes']
    results = []
    for p in sorted((folder/'runs').glob(case+'-'+arm+'*.json')):
        r = json.loads(p.read_text())
        assert r['arm']==arm and r['case']==case and r['catalog']==(arm!='C')
        assert arm!='C' or not r['trigger']
        bits, reason = marks[r['id']]
        good = '\n'.join(c['cmd'] for c in r['trace'] if c['exit']==0)
        all_cmd = '\n'.join(c['cmd'] for c in r['trace'])
        misses = [x for x in task.get('required',[]) if not re.search(x,r['answer'])]
        misses += [x for x in task.get('forbidden',[]) if re.search(x,r['answer'])]
        misses += [x for x in task.get('required_read',[]) if x not in good]
        misses += [x for x in task.get('forbidden_read',[]) if x in all_cmd]
        score = bits.count('1')
        false = r['trigger'] and not task['positive']
        passed = not misses and score>=4 and bits.startswith('11') and not false
        results.append(dict(case=case, pos=task['positive'], arm=arm, ok=int(passed),
                            score=score, trigger=r['trigger'], false=false,
                            thread=r['thread'], misses=misses, bits=bits, reason=reason,
                            sec=r['seconds'], **r['usage']))
    assert len(results)==3
    return results


def stats(rows):
    def avg(k):
        return mean(r[k] for r in rows)
    def total(k):
        return sum(r[k] for r in rows)
    return dict(n=len(rows), ok=total('ok'), positive=sum(r['ok'] for r in rows if r['pos']),
                quality=avg('score'),trigger=total('trigger')-total('false'),false=total('false'),
                inp=avg('input_tokens'),cached=avg('cached_input_tokens'),out=avg('output_tokens'),
                time=avg('sec'), cost=avg('input_tokens')+avg('output_tokens'))


def scores(name,verbose=True):
    freeze(name)
    tasks = load(name)['tasks']
    rows = [r for c,t in tasks.items() for a in 'ABC' for r in evaluate(ROOT/name,t,c,a)]
    assert len({r['thread'] for r in rows})==27
    if verbose:
        for r in rows:
            if r['misses'] or not r['ok']:
                print(name,r['case'],r['arm'],r['bits'],r['reason'],r['misses'])
    overall = {a:stats([r for r in rows if r['arm']==a]) for a in 'ABC'}
    bycase = {c:{a:stats([r for r in rows if r['arm']==a and r['case']==c]) for a in 'ABC'} for c in tasks}
    if verbose:
        for c,s in bycase.items():
            print(c,[(a,x['ok'],round(x['quality'],2),x['trigger'],x['false']) for a,x in s.items()])
        for a,s in overall.items():
            print(name,a,' '.join(f'{k}={round(v,2)}' for k,v in s.items()))
        print('probe', [c for c,s in bycase.items() if s['B']['ok']<s['A']['ok'] or s['B']['quality']<=s['A']['quality']-.5])
    return overall,bycase


if __name__=='__main__':
    for name in sys.argv[1:]:
        scores(name)
