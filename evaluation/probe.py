"""Exploratory variants. Run only after primary runs are complete."""
import concurrent.futures
import json
import random
import shutil
import uuid
from run import ROOT, OUT, CONFIG, NAME, execute

FOLDER = ROOT/'probe'/'runs'
BASE = (ROOT/'candidate.md').read_text()
VARIANTS = {
    'D': BASE.replace(' Check available files first when relevant.', ''),
    'E': BASE.replace('Give just enough context per question. If none remain, say so.',
                      'Output only questions with essential context. If none, say so in one sentence.'),
}


def run(job):
    case, arm, rep = job
    dest = FOLDER/f'{case}-{arm}{rep}.json'
    if dest.exists():
        return
    if arm=='B':
        shutil.copyfile(OUT/dest.name, dest)
        return
    def package(path):
        path.mkdir(parents=True)
        (path/'SKILL.md').write_text(VARIANTS[arm])
    task = CONFIG['tasks'][case]
    record = execute(task['prompt'], package, task.get('files'))
    record.update(case=case, arm=arm, rep=rep, id=uuid.uuid4().hex[:10])
    dest.write_text(json.dumps(record, ensure_ascii=False, indent=2)+'\n')
    print(dest.name, flush=True)


if __name__=='__main__':
    FOLDER.mkdir(exist_ok=True)
    jobs = [(case,a,n) for case,t in CONFIG['tasks'].items() if t['positive']
            for a in 'BDE' for n in (1,2,3)]
    random.Random(842).shuffle(jobs)
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        list(pool.map(run, jobs))
