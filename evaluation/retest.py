"""Fresh A/B/C repeat for a targeted restoration, using the original tasks."""
import shutil
import sys
import suite
import suite_score
import recover


def repeat(name, case):
    original = suite.ROOT
    suite.ROOT = suite_score.ROOT = original.parent/'retest'
    folder = suite.ROOT/name
    if not folder.exists():
        folder.mkdir(parents=True)
        shutil.copyfile(original/'protocol.md',suite.ROOT/'protocol.md')
        shutil.copyfile(original/name/'tasks.json',folder/'tasks.json')
        shutil.copytree(original/name/'candidate',folder/'candidate')
        shutil.copyfile(original/name/'restore'/case/'candidate.md',folder/'candidate/candidate.md')
    assert (original/name/'tasks.json').read_bytes()==(folder/'tasks.json').read_bytes()
    assert (original/'protocol.md').read_bytes()==(suite.ROOT/'protocol.md').read_bytes()
    assert (original/name/'restore'/case/'candidate.md').read_bytes()==(folder/'candidate/candidate.md').read_bytes()
    # trial workers must inherit the retest directory.
    if name=='know-me':
        suite.trial = recover.dispatch
    suite.launch([name],8 if name=='know-me' else 4)
    suite_score.scores(name)


if __name__=='__main__':
    import multiprocessing
    multiprocessing.set_start_method('fork')
    repeat(*sys.argv[1:])
