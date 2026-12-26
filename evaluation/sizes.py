"""uv run --no-project --with tiktoken==0.14.0 python sizes.py"""
from pathlib import Path
import tiktoken
from suite import ROOT, SRC, files

enc = tiktoken.get_encoding('o200k_base')


def measure(paths):
    def size(ps):
        return sum(p.stat().st_size for p in ps), sum(len(enc.encode(p.read_text())) for p in ps)
    return (*size([paths['SKILL.md']]), *size([p for p in paths.values() if p.suffix=='.md']),
            *size(list(paths.values())))


def row(name,a,b):
    x,y = measure(a),measure(b)
    print('|',name,'|', ' | '.join(f'{i:,} → {j:,}' for i,j in zip(x,y)), '|')


print('| Skill | 入口 B | 入口 tokens | 全部 Markdown B | 全部 Markdown tokens | 整包 B | 整包 tokens |')
print('|---|---:|---:|---:|---:|---:|---:|')
for folder in sorted(SRC.iterdir()):
    name = folder.name
    if not folder.is_dir():
        continue
    if name=='check-decisions':
        for version,p in [('B1','candidate.md'),('B2','confirm/candidate.md')]:
            row(name+' '+version, files(name,'A'), {'SKILL.md':ROOT.parent/p})
    else:
        row(name,files(name,'A'),files(name,'B'))

        for variant in (ROOT.parent/'retest'/name/'candidate').glob('candidate.md'):
            row(name+' B2',files(name,'A'),dict(files(name,'B'), **{'SKILL.md':variant}))
