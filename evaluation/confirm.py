"""Repeat the complete trial with B2 substituted for B."""
import concurrent.futures
import random
import shutil
import run
from probe import VARIANTS

base = run.ROOT/'confirm'
run.OUT = base/'runs'
candidate = base/'candidate.md'
assert candidate.read_text()==VARIANTS['E'].replace(' Check available files first when relevant.', '')
original_stage = run.stage


def stage(arm, path):
    if arm=='A':
        original_stage(arm, path)
    else:
        path.mkdir(parents=True)
        shutil.copyfile(candidate, path/'SKILL.md')


if __name__=='__main__':
    run.stage = stage
    run.OUT.mkdir(exist_ok=True)
    rng = random.Random(843)
    jobs = []
    for rep in range(1,4):
        block = [(case, arm, rep) for case in run.CONFIG['tasks'] for arm in 'ABC']
        rng.shuffle(block)
        jobs.extend(block)
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        list(pool.map(run.run, jobs))
