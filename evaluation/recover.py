"""Recover missing CLI records after multi-message output or a parser failure."""
import json
import sys
import uuid
import suite
import run
import grade
from pathlib import Path
import tempfile
import re
from suite import trial as raw_trial

def retry(name,case,arm,n):
    target = suite.ROOT/name/'runs'/f'{case}-{arm}{n}.json'
    if target.exists():
        return
    try:
        raw_trial((name,case,arm,n))
    except ValueError as error:
        tb = error.__traceback__
        while tb and tb.tb_frame.f_code!=run.execute.__code__:
            tb = tb.tb_next
        if not tb or 'events' not in tb.tb_frame.f_locals:
            raise
        data = tb.tb_frame.f_locals
        events = data['events']
        items = data['items']
        finals = [i['text'] for i in items if i.get('phase')=='final_answer']
        usage = [e['usage'] for e in events if e['type']=='turn.completed']
        print('CLI phases', [(i['type'], i.get('phase')) for i in items],len(usage), flush=True)
        assert finals and len(usage)==1
        trace = [dict(cmd=i['command'].replace(data['temp'],'$TRIAL'),exit=i['exit_code'],
                      target=name+'/SKILL.md' in i['command'] or 'name: '+name in i['aggregated_output'])
                 for i in items if i['type']=='command_execution']
        record = dict(answer='\n\n'.join(finals),parts=len(finals),seconds=data['seconds'],
                      usage=usage[0],trace=trace,trigger=any(t['target'] and t['exit']==0 for t in trace),
                      thread=events[0]['thread_id'],catalog=arm!='C',case=case,arm=arm,
                      rep=int(n),id=uuid.uuid4().hex[:10])
        target.write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n')


def blind_scope(folder):
    """Remove explicit package self-identification without dropping the question."""
    grade.CONFIG = suite.load('know-me')
    run.NAME = 'know-me'
    with tempfile.TemporaryDirectory() as tmp:
        for p in (folder/'runs').glob('scope-*.json'):
            row = json.loads(p.read_text())
            row['answer'] = re.sub(r"`?know-me`?\s*技能要求", "", row['answer'])
            row['answer'] = row['answer'].replace('know-me', '协作偏好')
            (Path(tmp)/p.name).write_text(json.dumps(row,ensure_ascii=False))
        grade.grade('scope',Path(tmp),folder/'judgments'/'scope.json')


def dispatch(job):
    name,case,arm,n = job
    if name=='know-me' and case=='scope':
        if arm=='judge':
            return blind_scope(suite.ROOT/name)
        return retry(name,case,arm,n)
    return raw_trial(job)


if __name__=='__main__':
    if sys.argv[1:] == ['judge']:
        blind_scope(suite.ROOT/'know-me')
    else:
        retry(*sys.argv[1:])
