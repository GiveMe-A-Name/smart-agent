"""Save and score public evidence without publishing checkouts, diffs or shell transcripts."""
from collections import Counter
import json
import re
import sys
from statistics import mean
from experiment import TASKS, OUT, JUDGES, HERE
from final import configure

configure()
ARCHIVE = HERE/'results.json'
SKILLS = ('code-review','receiving-code-review','writing-plans')


def collect():
    data={}
    for path in sorted(JUDGES.glob('*.json')):
        case,arms=path.stem.rsplit('-',1)
        judge=json.loads(path.read_text())
        assert not judge['trace']
        rows=[]
        for arm in arms:
            for n in (1,2,3):
                r=json.loads((OUT/f'{case}-{arm}{n}.json').read_text())
                trace=r.pop('trace')
                r.pop('diff',None)
                r['commands']=len(trace)
                r['references']=sorted({ref for t in trace for ref in
                    ('test-judgment.md','review-output.md','progressive-execution-plan.md')
                    if ref in t['cmd'] and t['exit']==0})
                rows.append(r)
        assert len(rows)==9 and {r['id'] for r in rows}==set(judge['votes'])==set(judge['order'])
        data[path.stem]={'judge':judge,'runs':rows}
    return data


def scored(data,key):
    group=data[key]
    case=key.rsplit('-',1)[0]
    name,_,positive,_,_=TASKS[case]
    for r in group['runs']:
        assert r['case']==case
        assert r['arm']!='C' or not r['trigger']
        bits,reason=group['judge']['votes'][r['id']]
        quality=bits.count('1')
        passed=(bits.startswith('11') and quality>=4 and r['inspected'] and r['edit']
                and (positive or not r['trigger']))
        u=r['usage']
        yield dict(skill=name,case=case,positive=positive,arm=r['arm'],ok=passed,bits=bits,
                   reason=reason,quality=quality,trigger=r['trigger'],commands=r['commands'],
                   seconds=r['seconds'],total=u['input_tokens']+u['output_tokens'],**u)


def aggregate(rows):
    return {a:dict(n=len(g),ok=sum(r['ok'] for r in g),read=sum(r['trigger'] for r in g),
                   **{k:mean(r[k] for r in g) for k in ('quality','input_tokens','output_tokens',
                   'cached_input_tokens','total','seconds','commands')})
            for a in sorted({r['arm'] for r in rows}) if (g:=[r for r in rows if r['arm']==a])}


def regression(s,x='B',y='A'):
    return s[x]['ok']<s[y]['ok'] or s[x]['quality']<=s[y]['quality']-.5


def summarize(data):
    tasks={k:aggregate(list(scored(data,k))) for k in data}
    print('# 公开 PR 对照结果\n')
    print('A 原版，B 为 #1 候选，C 移除目标包。表中输入包含缓存，输出包含推理，时间单位为秒。成功需满足关键项和自动检查。\n')
    print('| 主实验正例 | 组 | 成功 | 分数 / 5 | 读取 | 输入 | 其中缓存 | 输出 | 合计 | 命令数 | 秒 |')
    print('|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|')
    for name in SKILLS:
        group=[r for c in data if c.endswith('-ABC') and '-final-' not in c
               for r in scored(data,c) if r['positive'] and r['skill']==name]
        if not group:
            continue
        for a,v in aggregate(group).items():
            print(f"| {name} | {a} | {v['ok']}/{v['n']} | {v['quality']:.2f} | {v['read'] if a!='C' else '—'} |"
                  f" {v['input_tokens']:,.0f} | {v['cached_input_tokens']:,.0f} | {v['output_tokens']:,.0f} |"
                  f" {v['total']:,.0f} | {v['commands']:.1f} | {v['seconds']:.1f} |")
    print('\n## 每题每组三次的结果\n')
    print('每格依次为成功次数、平均分、平均总 tokens、读取次数。note 为相邻题，读取是误触发。final 为最终提交的独立对照。ABR 为单项恢复实验，重新盲评复用的 A/B 答案和新生成的 R 答案。\n')
    print('| 题目 | A | B | C 或 R |')
    print('|---|---:|---:|---:|')
    for k,s in tasks.items():
        print('|',k,'|',' | '.join(f"{v['ok']}/3 · {v['quality']:.2f} · {v['total']:,.0f} · {v['read'] if a!='C' else '—'}" for a,v in s.items()),'|')
    print('\n## 逐项命中次数\n')
    print('每串五位数字按题目评分项的顺序排列，每位为满足该项的次数，前两位为必过项。\n')
    for k in tasks:
        records=list(scored(data,k))
        print('-',k,*(a+''.join(str(sum(r['bits'][i]=='1' for r in records if r['arm']==a))
                          for i in range(5)) for a in tasks[k]))
        if not k.endswith('ABR') and TASKS[k[:-4]][2] and regression(tasks[k]):
            print('  - 触发回退诊断')


if __name__=='__main__':
    if 'pack' in sys.argv:
        data=collect()
        assert all(k+'-ABC' in data for k in TASKS)
        assert len({r['thread'] for d in data.values() for r in d['runs']})==108+3*sum(k.endswith('ABR') for k in data)
        text=json.dumps(data,ensure_ascii=False,indent=2)
        assert not re.search(r'/Users/|gho_|/private/tmp/|@gmail.com',text)
        ARCHIVE.write_text(text+'\n')
    summarize(json.loads(ARCHIVE.read_text()) if ARCHIVE.exists() else collect())
