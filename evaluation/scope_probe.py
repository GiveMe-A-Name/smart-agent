"""Diagnostic only. Restore A's scope sentence against the B2 baseline."""
from pathlib import Path
import concurrent.futures as futures
import hashlib
import shutil
import recover
import suite
import suite_score

suite.ROOT = suite_score.ROOT = suite.ROOT.parent/'retest'
name = 'know-me'
base = suite.ROOT/name
probe = base/'restore'/'scope'
runs = probe/'runs'
entry = probe/'candidate.md'
if __name__=='__main__':
    runs.mkdir(exist_ok=True)
    (probe/'judgments').mkdir(exist_ok=True)
    digest=hashlib.sha256(entry.read_bytes()).hexdigest()+'  candidate.md\n'
    manifest=probe/'freeze.sha256'
    if not manifest.exists():
        manifest.write_text(digest)
    assert manifest.read_text()==digest
    original = suite.files
    def files(n, arm):
        pkg = original(n,arm)
        if arm=='R':
            pkg['SKILL.md']=entry
        return pkg
    suite.files=files
    for p in (base/'runs').glob('scope-[AB]*.json'):
        shutil.copyfile(p,runs/p.name)
    def generate(rep):
        # recover uses suite.ROOT to find its output directory
        recover.retry(name,'scope','R',rep)
        shutil.move(base/'runs'/f'scope-R{rep}.json',runs/f'scope-R{rep}.json')
    with futures.ThreadPoolExecutor(3) as pool:
        list(pool.map(generate,[n for n in (1,2,3) if not (runs/f'scope-R{n}.json').exists()]))
    recover.blind_scope(probe)
    for a in 'ABR':
        print(a,suite_score.stats(suite_score.evaluate(probe,suite.load(name)['tasks']['scope'],'scope',a)))
