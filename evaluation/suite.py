"""Run and independently judge one or more packages from suite/."""
import concurrent.futures as futures
import hashlib
import json
from pathlib import Path
import random
import shutil
import sys
import uuid
import grade
import run

ROOT = run.ROOT/'suite'
SRC = ROOT.parent.parent/'skills'


def files(name, arm):
    folder = SRC/name if arm=='A' else ROOT/name/'candidate'
    result = {}
    for p in folder.rglob('*'):
        if not p.is_file() or '__pycache__' in p.parts:
            continue
        key = str(p.relative_to(folder))
        if key=='inherit.txt':
            for k in p.read_text().splitlines():
                if k.strip():
                    result[k] = SRC/name/k
        else:
            result['SKILL.md' if key=='candidate.md' else key] = p
    assert 'SKILL.md' in result
    return result


def load(name):
    cfg = json.loads((ROOT/name/'tasks.json').read_text())
    assert cfg['skill']==name and len(cfg['tasks'])==3
    assert sum(t['positive'] for t in cfg['tasks'].values())==2
    assert all(len(t['criteria'])==5 for t in cfg['tasks'].values())
    return cfg


def freeze(name):
    paths = [ROOT/'protocol.md', ROOT/name/'tasks.json', Path(__file__),
             ROOT.parent/'grade.py', ROOT.parent/'run.py', ROOT.parent/'suite_score.py']
    paths.extend(p for a in 'AB' for p in files(name,a).values())
    manifest = ''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+
                       str(p.relative_to(SRC.parent))+'\n' for p in sorted(set(paths)))
    path = ROOT/name/'freeze.sha256'
    if path.exists():
        assert path.read_text()==manifest
    else:
        path.write_text(manifest)


def trial(job):
    name, case, arm, rep = job
    folder = ROOT/name
    run.NAME = name  # Workers use separate processes.
    grade.CONFIG = load(name)
    task = grade.CONFIG['tasks'][case]
    if arm=='judge':
        grade.grade(case, folder/'runs', folder/'judgments'/(case+'.json'))
        return
    dest = folder/'runs'/f'{case}-{arm}{rep}.json'
    if dest.exists():
        return
    def package(path):
        for k,p in files(name,arm).items():
            (path/k).parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(p,path/k)
    fixtures = {}
    for key, text in task.get('files',{}).items():
        assert not Path(key).is_absolute() and '..' not in Path(key).parts
        if key.startswith('HOME/'):
            key = '../home/'+key[5:]
        fixtures[key] = text
    record = run.execute(task['prompt'], None if arm=='C' else package, fixtures)
    record.update(case=case, arm=arm, rep=rep, id=uuid.uuid4().hex[:10])
    dest.write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
    print(name, dest.stem, flush=True)


def launch(names, workers):
    jobs = []
    rng = random.Random(977)
    for name in names:
        cfg = load(name)
        freeze(name)
        for folder in ('runs','judgments'):
            (ROOT/name/folder).mkdir(exist_ok=True)
        for rep in range(1,4):
            block = [(name,c,a,rep) for c in cfg['tasks'] for a in 'ABC']
            rng.shuffle(block)
            jobs.extend(block)
    errors = []
    with futures.ProcessPoolExecutor(workers) as pool:
        pending = {pool.submit(trial,j):j for j in jobs}
        while pending:
            done, _ = futures.wait(pending, return_when=futures.FIRST_COMPLETED)
            for f in done:
                j = pending.pop(f)
                if f.exception():
                    errors.append(j)
                    print('ERROR',j,repr(f.exception())[:300],flush=True)
        for name in names:
            for c in load(name)['tasks']:
                if len(list((ROOT/name/'runs').glob(c+'-*.json')))==9:
                    j = (name,c,'judge',0)
                    pending[pool.submit(trial,j)] = j
        for f in futures.as_completed(pending):
            if f.exception():
                errors.append(pending[f])
                print('ERROR',pending[f],repr(f.exception())[:300],flush=True)
    if errors:
        sys.exit(str(errors))


if __name__=='__main__':
    launch(sys.argv[2:],int(sys.argv[1]))
