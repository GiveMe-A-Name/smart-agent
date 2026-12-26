"""Recompute both-judge endpoint rates from the anonymized votes."""
import sys
import json
from outcomes import DIR, CRITERIA
from results import ARCHIVE, HERE, TASKS, SKILLS

VOTES=HERE/'votes.json'


def table():
    records=json.loads(ARCHIVE.read_text())
    votes=json.loads(VOTES.read_text())
    assert len(set(v['thread'] for v in votes.values()))==18
    print('# 补充盲评 · 能否支持工程决策\n')
    print('三项都通过且文件检查通过才算成功。每格依次是两位裁判各自判成功的份数和共同判成功的份数。每题每组 3 份，主实验每个技能每组 6 份。\n')
    print('| 任务 | A 原版 | B 精简 | C 无目标包 |')
    print('|---|---:|---:|---:|')
    totals={name:{a:[0,0,0] for a in 'ABC'} for name in SKILLS}
    agree=0
    for case in CRITERIA:
        data=records[case+'-ABC']['runs']
        group={a:[0,0,0] for a in 'ABC'}
        for r in data:
            a=r['arm']
            binary=[votes[case+'-'+str(n)]['votes'][r['id']]=='111' and r['edit'] and r['inspected']
                    for n in (1,2)]
            agree+=binary[0]==binary[1]
            for i,count in enumerate([*binary,all(binary)]):
                group[a][i]+=count
                if not case.endswith('-final'):
                    totals[TASKS[case][0]][a][i]+=count
        print('|',case,'|',' | '.join(' / '.join(map(str,g)) for g in group.values()),'|')
    for name,group in totals.items():
        print('|',name,'主实验合计 |',' | '.join(' / '.join(map(str,g)) for g in group.values()),'|')
    print(f'\n裁判对是否成功的判断一致 {agree}/81。两位裁判是相同模型的独立会话。此项分析在看到严格评分后加入，不参与原门槛判定。')


if __name__=='__main__':
    if 'pack' in sys.argv:
        VOTES.write_text(json.dumps({p.stem:json.loads(p.read_text()) for p in sorted(DIR.glob('*.json'))},indent=2)+'\n')
    table()
