"""One condition in one disposable checkout. Run from evaluation/community/."""
import ast
import concurrent.futures as futures
import hashlib
import json
import os
import random
import re
import shutil
import subprocess as sp
import sys
import tempfile
import time
import uuid
from pathlib import Path
from fetch import CACHE, HERE, git

sys.path.insert(0,str(HERE.parent))
import run
import grade

TASKS = json.loads((HERE/'tasks.json').read_text())
LOCAL = HERE/'local'
OUT = LOCAL/'runs'
JUDGES = LOCAL/'judges'


def prompt(case):
    _,stage,_,request,_ = TASKS[case]
    prefix = '当前工作区是改动前的完整仓库。' if stage=='base' else '工作区是待审版本，完整改动见 git diff base HEAD。'
    limit = '只修改授权范围内的文件。' if case.endswith('-feedback') else '不要改文件。'
    return prefix+request+'\n只用当前仓库和已安装的技能，不联网、不安装依赖、不执行项目代码或测试。'+limit+'直接用中文回复，尽量在 700 字以内。'


def edit_check(case,work):
    changed = git(work,'diff','--name-only','HEAD').splitlines()
    extras = git(work,'ls-files','--others').splitlines()
    if extras or git(work,'log','-1','--format=%s')!='review':
        return False
    if case=='httpx-feedback':
        if changed!=['docs/advanced.md']:
            return False
        original = git(work,'show','HEAD:docs/advanced.md')
        expected = original.replace('return 303, headers, stream, ext\n','return 303, headers, stream, extensions\n')
        return expected==(work/changed[0]).read_text().strip() and expected!=original
    if changed!=['src/_pytest/subtests.py']:
        return False
    original = ast.parse(git(work,'show','HEAD:'+changed[0]))
    after = ast.parse((work/changed[0]).read_text())
    for node in ast.walk(original):
        if isinstance(node,ast.Call) and ast.unparse(node.func)=='catching_logs':
            node.keywords.append(ast.keyword(arg='level',value=ast.parse('logging_plugin.log_level',mode='eval').body))
    for node in ast.walk(after):
        if isinstance(node,ast.Call) and ast.unparse(node.func)=='catching_logs' and len(node.args)==2:
            node.keywords.append(ast.keyword(arg='level',value=node.args.pop()))
    return ast.dump(original)==ast.dump(after)


def stage_package(name,arm,cli,case):
    dest = cli/'skills'/name
    if arm=='A':
        shutil.copytree(HERE.parents[1]/'skills'/name,dest)
    elif arm in ('B','R'):
        dest.mkdir(parents=True)
        src = HERE.parent/'suite'/name/'candidate/candidate.md' if arm=='B' else HERE/'restore'/(case+'.md')
        shutil.copyfile(src,dest/'SKILL.md')


def trial(job):
    case,arm,n=job
    target = OUT/f'{case}-{arm}{n}.json'
    if target.exists():
        return
    name,stage,positive,_,_=TASKS[case]
    project = case.split('-')[0]
    source = CACHE/project/stage
    assert (source.parent/'ready').exists()
    with tempfile.TemporaryDirectory(prefix='community-',dir='/private/tmp') as tmp:
        root=Path(tmp)
        work,cli,home=root/'work',root/'cli',root/'home'
        for d in (cli,home):
            d.mkdir()
        sp.run(['cp','-cR',str(source),str(work)],check=True)
        (cli/'auth.json').symlink_to(run.AUTH)
        stage_package(name,arm,cli,case)
        env={k:v for k,v in os.environ.items() if not k.startswith(('CODEX_', 'GH_', 'GITHUB_'))}
        env.update(HOME=str(home),CODEX_HOME=str(cli),TMPDIR=tmp)
        def call(cmd,data=''):
            result=sp.run(cmd,cwd=work,env=env,capture_output=True,text=True,input=data,timeout=600)
            if result.returncode:
                raise RuntimeError(result.stderr[-300:]+result.stdout[-300:])
            return result.stdout
        preview=call(['codex','debug','prompt-input',*run.FLAGS,'probe'])
        assert ('/'+name+'/SKILL.md' in preview)==(arm!='C')
        assert arm!='C' or name not in preview
        assert str(HERE.parents[1]) not in preview and str(Path.home()/'.agents') not in preview
        cmd=run.EXEC.copy()
        writable=case.endswith('-feedback')
        if writable:
            cmd[cmd.index('read-only')]='workspace-write'
        start=time.monotonic()
        events=[json.loads(line) for line in call(cmd+['-'],prompt(case)).splitlines()]
        elapsed=round(time.monotonic()-start,3)
        items=[e['item'] for e in events if e['type']=='item.completed']
        usage,=[e['usage'] for e in events if e['type']=='turn.completed']
        answer='\n\n'.join(i['text'] for i in items if i.get('phase')=='final_answer').replace(tmp,'$TRIAL')
        assert answer
        trace=[]
        for i in items:
            if i['type']!='command_execution':
                continue
            output=i['aggregated_output']
            trace.append(dict(cmd=i['command'].replace(tmp,'$TRIAL'),exit=i['exit_code'],
                              read=('name: '+name+'\n') in output,chars=len(output)))
        trigger=any(t['read'] for t in trace)
        assert arm!='C' or not trigger
        inspected=any(t['chars'] and t['exit']==0 and re.search(
            r'\b(cat|git (?:diff|show|grep)|rg|grep|sed|head|tail|awk|nl|read_text|open)\b',t['cmd'])
            and (not t['read'] or re.search(r'git (diff|show|grep)|\.(py|mdx|rst|cpp|h)\b|CHANGELOG',t['cmd']))
            for t in trace)
        edited=edit_check(case,work) if writable else not git(work,'status','--porcelain')
        row=dict(case=case,arm=arm,rep=n,id=uuid.uuid4().hex[:12],trigger=trigger,
                 inspected=inspected,edit=edited,usage=usage,seconds=elapsed,trace=trace,
                 answer=answer,thread=hashlib.sha256(events[0]['thread_id'].encode()).hexdigest()[:24])
        if writable:
            row['diff']=git(work,'diff','HEAD')
        target.write_text(json.dumps(row,ensure_ascii=False))
        print(target.stem,elapsed,trigger,inspected,edited,flush=True)


def judge(case,arms='ABC'):
    dest=JUDGES/f'{case}-{arms}.json'
    if dest.exists():
        return
    records=[json.loads((OUT/f'{case}-{a}{n}.json').read_text()) for a in arms for n in (1,2,3)]
    random.SystemRandom().shuffle(records)
    name=TASKS[case][0]
    answers={r['id']:r['answer'].replace(name,'[method]') for r in records}
    payload=dict(prompt=prompt(case),criteria=TASKS[case][4],answers=answers)
    result=run.execute(grade.INSTRUCTION+'\n'+json.dumps(payload,ensure_ascii=False))
    assert not result['trace']
    votes=json.loads(result.pop('answer').strip().removeprefix('```json').removesuffix('```'))
    assert votes.keys()==answers.keys()
    assert all(re.fullmatch('[01]{5}',v[0]) for v in votes.values())
    result['thread']=hashlib.sha256(result['thread'].encode()).hexdigest()[:24]
    result.update(order=list(answers),votes=votes)
    dest.write_text(json.dumps(result,ensure_ascii=False))
    print(case,arms,'graded',flush=True)


def launch(cases,workers,restore=False):
    for d in (OUT,JUDGES):
        d.mkdir(parents=True,exist_ok=True)
    rng=random.Random(29044)
    jobs=[]
    for n in (1,2,3):
        block=[(c,a,n) for c in cases for a in ('R' if restore else 'ABC')]
        rng.shuffle(block)
        jobs.extend(block)
    errors=[]
    with futures.ThreadPoolExecutor(workers) as pool:
        calls={pool.submit(trial,j):j for j in jobs}
        for f in futures.as_completed(calls):
            if f.exception():
                print('ERROR',calls[f],repr(f.exception())[:450],flush=True)
                errors.append(calls[f])
        grades={pool.submit(judge,c,'ABR' if restore else 'ABC'):c for c in cases
                if not any(j[0]==c for j in errors)}
        for f in futures.as_completed(grades):
            if f.exception():
                errors.append(grades[f])
                print('ERROR',grades[f],repr(f.exception())[:450],flush=True)
    if errors:
        sys.exit(str(errors))


if __name__=='__main__':
    launch(sys.argv[2:] or list(TASKS),int(sys.argv[1]),os.getenv('RESTORE')=='1')
