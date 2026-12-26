"""Create offline fixtures with GitHub-verified complete trees, no upstream history."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess as sp, json, shutil, tempfile, tarfile

HERE = Path(__file__).resolve().parent
CACHE = HERE/'cache'
SOURCES = json.loads((HERE/'sources.json').read_text())


def git(work,*args):
    return sp.check_output(['git','-c','core.autocrlf=false','-c','core.hooksPath=/dev/null',
                            '-c','user.name=Fixture','-c','user.email=fixture@example.invalid',
                            *args],cwd=work,text=True).strip()


def build(name):
    repo,number,base,review = SOURCES[name]
    work = CACHE/name
    if (work/'ready').exists():
        return
    work.mkdir(parents=True,exist_ok=True)
    for label,sha in [('base',base),('review',review)]:
        expected = sp.check_output(['gh','api',f'repos/{repo}/git/commits/{sha}','--jq','.tree.sha'],text=True).strip()
        archive = CACHE/(sha+'.tar.gz')
        if not archive.exists():
            sp.run(['curl','--retry','3','-fsSL',f'https://codeload.github.com/{repo}/tar.gz/{sha}',
                    '-o',str(archive)],check=True)
        with tempfile.TemporaryDirectory(dir=CACHE) as tmp:
            with tarfile.open(archive) as t:
                t.extractall(tmp,filter='data')
            src, = Path(tmp).iterdir()
            if name=='mpl':
                # GitHub expands export-subst placeholders in this one file.
                (src/'.git_archival.txt').write_bytes(sp.check_output(
                    ['curl','--retry','3','-fsSL',f'https://raw.githubusercontent.com/{repo}/{sha}/.git_archival.txt']))
            if label=='review':
                shutil.copytree(work/'base'/'.git',src/'.git')
            else:
                git(src,'init','-q','-b','snapshot')
            git(src,'add','-f','-A','.')
            tree = git(src,'write-tree')
            print(name,label,tree,expected,flush=True)
            if tree!=expected:
                raise ValueError('Source tree mismatch '+name+' '+label)
            git(src,'commit','-qm',label,'--no-gpg-sign')
            if label=='base':
                git(src,'branch','base')
            if not (work/label).exists():
                src.rename(work/label)
    summary = git(work/'review','diff','--shortstat','base','HEAD')
    print(name,summary,flush=True)
    (work/'ready').write_text(summary)


if __name__=='__main__':
    CACHE.mkdir(exist_ok=True)
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(build,SOURCES))
