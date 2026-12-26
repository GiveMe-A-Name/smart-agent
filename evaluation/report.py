"""Build an offline scorecard. Use after archive.py unpack or a complete live run."""
import contextlib
import io
import json
from pathlib import Path
import re
import suite
import suite_score
import score
from suite_score import scores, stats
from suite import ROOT, SRC, files

BASE = ROOT.parent


def decisions(folder):
    rows = []
    for p in sorted((BASE/folder/'runs').glob('*.json')):
        with contextlib.redirect_stdout(io.StringIO()):
            row = score.check(p)
        record = json.loads(p.read_text())
        # The frozen checker misses ripgrep content searches. Both flagged
        # records have 11111, all required literals and no forbidden matches.
        if folder=='confirm' and p.name in ('lookup-B3.json','lookup-C3.json'):
            assert row['score']==5 and not row['trigger']
            assert any(t['exit']==0 and re.search(r"rg -n -i .+ settings\.toml",t['cmd'])
                       for t in record['trace'])
            assert all(re.search(k,record['answer']) for k in score.CONFIG['tasks']['lookup']['required'])
            assert not re.search('[？?]',record['answer'])
            row['success'] = True
        row.update(ok=row['success'], sec=row['seconds'], false=row['trigger'] and not row['pos'])
        rows.append(row)
    assert len(rows)==45
    overall = {a:stats([r for r in rows if r['arm']==a]) for a in 'ABC'}
    cases = {c:{a:stats([r for r in rows if r['arm']==a and r['case']==c])
                for a in 'ABC'} for c in score.CONFIG['tasks']}
    return overall,cases


def decide(name,s,cases):
    check = name.startswith('check-decisions')
    a,b,c = (s[k] for k in 'ABC')
    def eligible(x):
        return (x['quality']>=4 and x['positive']>=(8 if check else 5)
                and x['ok']-x['positive']>=(5 if check else 3) and x['false']==0)
    def matches(x,y):
        return (s[x]['ok']>=s[y]['ok'] and s[x]['quality']+.15>=s[y]['quality']
                and (not check or s[x]['positive']>=s[y]['positive'])
                and all(t[x]['ok']>=t[y]['ok']-1 for t in cases.values()))
    if eligible(c) and matches('C','A') and matches('C','B') and c['cost']<=min(a['cost'],b['cost']):
        return 'RETIRE'
    if not check:
        source = name.split()[0]
        entry = BASE/'retest'/source/'candidate/candidate.md' if name.endswith(' B2') else files(source,'B')['SKILL.md']
        assert entry.stat().st_size<files(source,'A')['SKILL.md'].stat().st_size
    if eligible(b) and matches('B','A') and b['trigger']>=(8 if check else 5) and (
            b['cost']<=a['cost']*.99 if check else b['cost']<a['cost']):
        return 'OPTIMIZE'
    return 'KEEP'


def repetition(name):
    try:
        suite.ROOT = suite_score.ROOT = BASE/'retest'
        return scores(name,False)
    finally:
        suite.ROOT = suite_score.ROOT = ROOT


def render():
    data = {'check-decisions B1':decisions(''), 'check-decisions B2':decisions('confirm')}
    for name in sorted(p.name for p in SRC.iterdir() if p.is_dir() and p.name!='check-decisions'):
        data[name] = scores(name,False)
        if (BASE/'retest'/name/'freeze.sha256').exists():
            data[name+' B2'] = repetition(name)
    print('# A/B/C 计分卡\n')
    print('每行是一组试验的单次均值。质量满分 5。缓存已计入输入，推理已计入输出。触发以成功读取目标文件为准。C 未安装目标，无法误触发。结论按各组预注册规则计算，B1 与 B2 分开报告。\n')
    print('| Skill | 结论 | 组 | 成功 | 质量 | 正例读取 | 误触发 | 输入 | 其中缓存 | 输出 | 合计 | 秒 |')
    print('|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|')
    for name,(s,cases) in data.items():
        n = 9 if name.startswith('check-decisions') else 6
        for a,v in s.items():
            key = name if a=='A' else ''
            result = decide(name,s,cases) if a=='A' else ''
            trigger = f"{v['trigger']}/{n}" if a!='C' else '—'
            fp = f"{v['false']}/{v['n']-n}" if a!='C' else '—'
            print(f"| {key} | {result} | {a} | {v['ok']}/{v['n']} | {v['quality']:.2f} | {trigger} | {fp} |"
                  f" {v['inp']:,.1f} | {v['cached']:,.1f} | {v['out']:,.1f} | {v['cost']:,.1f} | {v['time']:.2f} |")
    print('\n复验 check-decisions 的两次 rg 读取已复核，详见 [说明](check-decisions.md)。brainstorming 的读取数按整条命令退出码统计。另有 A 3 次、B 2 次先读取了存在的技能文件，再尝试读不存在的 reminder.txt，整条命令退出码为 1。若算入前半段，正例读取分别为 6/6 和 5/6。receiving-code-review 原版另有 2 次在读取后执行 git ls-files 失败，算入后为 6/6。两者的结论不变。')
    print('\n## 逐题成功次数与平均质量\n')
    print('| Skill | 题目 | A 成功 | A 分 | B 成功 | B 分 | C 成功 | C 分 |')
    print('|---|---|---:|---:|---:|---:|---:|---:|')
    for name,(_,cases) in data.items():
        for case,s in cases.items():
            print('|',name,'|',case,'|',' | '.join(f"{v['ok']}/3 | {v['quality']:.2f}" for v in s.values()),'|')


if __name__=='__main__':
    render()
