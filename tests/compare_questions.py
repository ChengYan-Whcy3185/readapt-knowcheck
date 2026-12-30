"""Recalculate the structural comparison from stored questions. No model calls."""
import csv, json
from pathlib import Path
from itertools import combinations
from statistics import mean

ROOT=Path(__file__).resolve().parents[1]
D=ROOT/'docs/comparison'
def load(path):
    return json.loads(path.read_text(encoding='utf8'))
def passages():
    with (ROOT/'docs/KnowCheck-cases.csv').open(encoding='utf-8-sig') as f:
        data={r['编号']:r['测试段落'] for r in csv.DictReader(f)}
    data.update({r['id']:r['text'] for r in load(ROOT/'docs/KnowCheck-fresh-cases.json')})
    return data
def questions(q):
    if 'items' in q:
        return q['items']
    assert q['status']=='ready' and q['scenario'].count('{condition}')==1
    assert len(set(q['conditions']))==2 and q['conditions'][0] in q['quote']
    qs=[[q['scenario'].replace('{condition}',v),q['question'],q['options'],a,q['explanation']]
        for v,a in zip(q['conditions'],q['answers'],strict=True)]
    return qs+[[q['transfer'][k] for k in ('scenario','question','options','answer','explanation')]]
def inspect(q,text):
    qs=questions(q)
    assert len(qs)==3 and all(s and p and e and len(o)==len(set(o))==3 and
        all(o) and type(a)==int and 0<=a<=2 for s,p,o,a,e in qs)
    assert q['quote'] and q['quote'] in text
    pair=any(a[1:3]==b[1:3] and a[0]!=b[0] for a,b in combinations(qs,2))
    length=sum(len(s+p+''.join(o)) for s,p,o,a,e in qs)
    return pair,length
if __name__=='__main__':
    texts=passages()
    review=load(D/'review.json')
    assert set(review)==set(texts)-{'N1','N2'}
    lines=[]
    for arm,name in enumerate(('ordinary','paired')):
        records=load(D/(name+'.json'))
        assert set(records)==set(texts)
        rows=[]
        for key,text in texts.items():
            r=records[key]
            if key not in review:
                assert r.get('reason') and not ('items' in r or 'scenario' in r)
                continue
            candidate,size=inspect(r,text)
            reasoning,transfer,single,why=review[key][arm]
            assert not single or candidate
            rows.append([name,key,int(reasoning),int(transfer),int(candidate and single),size,why])
        lines+=rows
        print(name, 'format+quote',len(rows),'insufficient',len(records)-len(rows),
              'reasoning, transfer, pair', [sum(x[i] for x in rows) for i in (2,3,4)],
              'mean characters',mean(x[5] for x in rows))
    with (D/'results.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(['组别','编号','推理','跨场景','单条件对照','题面字符数','复核理由'])
        w.writerows(lines)
