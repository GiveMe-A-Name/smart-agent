"""Compare a restoration with the original A/B answers on an affected task."""
import concurrent.futures as futures
import hashlib
import json
import shutil
import sys
import uuid
import suite
import run
import grade
from suite_score import evaluate, stats


def test(name, case):
    parent = suite.ROOT/name
    base = parent/'restore'/case
    runs = base/'runs'
    runs.mkdir(exist_ok=True)
    (base/'judgments').mkdir(exist_ok=True)
    changes = base/'candidate.md'
    manifest = base/'freeze.sha256'
    digest = hashlib.sha256(changes.read_bytes()).hexdigest()
    if manifest.exists():
        assert manifest.read_text().split()[0]==digest
    else:
        manifest.write_text(digest+'  candidate.md\n')
    grade.CONFIG = suite.load(name)
    run.NAME = name
    task = grade.CONFIG['tasks'][case]
    def package(path):
        for k,p in suite.files(name,'B').items():
            (path/k).parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(changes if k=='SKILL.md' else p,path/k)
    def generate(n):
        for a in 'AB':
            key = f'{case}-{a}{n}.json'
            shutil.copyfile(parent/'runs'/key,runs/key)
        dest = runs/f'{case}-R{n}.json'
        if not dest.exists():
            fixtures = {k.replace('HOME/','../home/',1):v for k,v in task.get('files',{}).items()}
            r = run.execute(task['prompt'],package,fixtures)
            r.update(case=case,arm='R',rep=n,id=uuid.uuid4().hex[:10])
            dest.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
    with futures.ThreadPoolExecutor(3) as pool:
        list(pool.map(generate,(1,2,3)))
    grade.grade(case,runs,base/'judgments'/(case+'.json'))
    for a in 'ABR':
        print(name,case,a,stats(evaluate(base,task,case,a)))


if __name__=='__main__':
    test(*sys.argv[1:])
