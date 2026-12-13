"""Run with Python 3.10+ and a local data directory. No network or external packages."""
import csv, sys, random, zipfile, io
from collections import defaultdict, Counter
from pathlib import Path
from datetime import datetime
from statistics import mean
from math import sqrt

def fit(rows):
    """Weighted pool-adjacent-violators. Each tied rating enters as one block."""
    counts=defaultdict(list)
    for pid,day,x,y in rows:
        counts[x].append(y)
    blocks=[]
    for x,v in sorted(counts.items()):
        blocks.append(([x],sum(v),len(v)))
        while len(blocks)>1:
            a,b=blocks[-2:]
            if a[1]*b[2]<=b[1]*a[2]: break
            blocks[-2:]=[(a[0]+b[0],a[1]+b[1],a[2]+b[2])]
    return {x:k/n for xs,k,n in blocks for x in xs}

def main(root):
    rows=[]; seen=set(); days=set(); sets=set(); dates=Counter(); audit=Counter()
    old=set()
    if len(sys.argv)>2:
        with zipfile.ZipFile(sys.argv[2]) as z:
            for f in z.namelist():
                if f.endswith('.csv'):
                    old.update(r['utc'] for r in csv.DictReader(io.StringIO(z.read(f).decode('utf-8-sig'))))
    for path in sorted(root.glob('p[0-9][0-9]/*_combined.csv')):
        prev={}
        with path.open(encoding='utf-8-sig') as f:
            for r in csv.DictReader(f):
                p,d,s=r['participant_id'],r['practice_date'],r['set']
                assert p==path.parent.name and r['decision'] in ('Attempt','Skip')
                days.add((p,d)); sets.add((p,s)); dates[d]+=1
                key=(p,s,r['question'])
                audit['duplicate item IDs']+=key in seen
                seen.add(key)
                audit['old UTC matches']+=r['utc'] in old
                t=datetime.fromisoformat(r['utc'].replace('Z','+00:00'))
                if r['solve_sec']:
                    gap=(t-prev[s]).total_seconds()
                    audit['gap discrepancies >0.11s']+=abs(float(r['solve_sec'])-gap)>.11
                else: audit['blank times']+=1
                prev[s]=t
                audit['result mismatches']+=(r['answer']==r['key'])!=(r['result']=='Correct')
                audit[r['decision']]+=1
                if r['decision']=='Attempt':
                    rows.append((p,d,int(r['confidence_pct']),int(r['result']=='Correct')))
                else: audit['skip fields populated']+=all(r[k] for k in ('answer','key','confidence_pct','result'))
    print(len(days),'profile-days',len(sets),'sets',min(dates),max(dates),audit)
    train=[r for r in rows if r[1]<'2026-09-01']
    test=[r for r in rows if r[1]>='2026-09-01']
    ids=sorted({r[0] for r in rows})
    pooled=fit(train)
    personal={p:fit([r for r in train if r[0]==p]) for p in ids}
    print('training / test',len(train),len(test),'pooled map',pooled)
    out=[]; daily=defaultdict(list); cross=Counter()
    for p in ids+['ALL']:
        metrics=[]
        for q,d,x,y in test:
            if p!='ALL' and p!=q: continue
            a=x/100; b=pooled.get(x,a); c=personal[q].get(x,b)
            mark=5*y-1
            metrics.append(((a-y)**2,(b-y)**2,(c-y)**2,mark,mark*(b>.2),mark*(c>.2),int(c<=.2)))
            if p=='ALL':
                daily[q,d].append((b-y)**2-(c-y)**2)
                if c<=.2: cross[q,x]+=1
        cols=list(zip(*metrics))
        out.append([p,len(metrics)]+[round(mean(v),7) for v in cols[:3]]+[sum(v) for v in cols[3:]])
    print('withheld by profile and confidence',cross)
    # Paired resampling of whole practice days within profiles, with fixed training maps.
    groups={p:[(sum(v),len(v)) for (q,d),v in daily.items() if p==q] for p in ids}
    rng=random.Random(20261213); samples=[]
    for _ in range(2000):
        draws=[pair for g in groups.values() for pair in rng.choices(g,k=len(g))]
        samples.append(sum(a for a,b in draws)/sum(b for a,b in draws))
    samples.sort()
    print('paired day bootstrap 2.5%, 97.5%',samples[49],samples[1949])
    with Path(__file__).with_name('results.csv').open('w',newline='') as f:
        w=csv.writer(f); w.writerow('profile,test_n,raw_brier,pooled_brier,personal_brier,all_marks,pooled_marks,personal_marks,personal_withheld'.split(','));w.writerows(out)
    # Equal budgets are deliberately NOT assumed here. Never reallocate saved time.
    with Path(__file__).with_name('sensitivity.csv').open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow('reward,penalty,rule,withheld,marks,delta_vs_all'.split(','))
        for win,loss in [(4,1),(3,1),(4,2)]:
            scores=Counter(); declines=Counter()
            for q,d,x,y in test:
                b=pooled.get(x,x/100); c=personal[q].get(x,b)
                for name,prob in [('all',1),('raw',x/100),('pooled',b),('personal',c)]:
                    accept=prob>loss/(win+loss)
                    declines[name]+=int(not accept)
                    scores[name]+=(win*y-loss*(1-y))*accept
            for name in scores:
                w.writerow([win,loss,name,declines[name],scores[name],scores[name]-scores['all']])
    print('Tested days' ,len(daily))
if __name__=='__main__':
    assert fit([('x','',10,1),('x','',20,0),('x','',20,0)])=={10:1/3,20:1/3}
    main(Path(sys.argv[1]))
