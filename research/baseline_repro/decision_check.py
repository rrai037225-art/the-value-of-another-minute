"""Run with python3 decision_check.py /path/to/JEE_Advanced_Pilot_Logs. Aggregate output only."""
from audit import fit
from pathlib import Path
from collections import defaultdict
import csv,sys,random
from statistics import mean

root=Path(sys.argv[1])
rows=[]
for path in sorted(root.glob('p[0-9][0-9]/*_combined.csv')):
    with path.open(encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            if r['decision']=='Attempt':
                assert r['result'] in ('Correct','Wrong')
                rows.append((r['participant_id'],r['practice_date'],int(r['confidence_pct']),int(r['result']=='Correct')))
ids=sorted(set(r[0] for r in rows))
assert len(ids)==8
def forecast(cut,end):
    train=[r for r in rows if r[1]<cut]
    pooled=fit(train)
    local={p:fit([r for r in train if r[0]==p]) for p in ids}
    for p,d,x,y in rows:
        if cut<=d<end:
            b=pooled.get(x,x/100)
            yield p,d,y,x/100,b,local[p].get(x,b)
fixed=list(forecast('2026-09','2027'))
rolling=[r for i in range(9,13) for r in forecast(f'2026-{i:02}',f'2026-{i+1:02}')]
assert sorted(r[:4] for r in fixed)==sorted(r[:4] for r in rolling)
out=[]
def compare(name,data,base,w,l,tie=False):
    index={'shared':4,'raw':3}[base]
    threshold=l/(w+l)
    def take(v): return v>=threshold if tie else v>threshold
    pairs=defaultdict(list); a=b=ca=cb=0
    for row in data:
        p,d,y=row[:3]
        u,v=take(row[index]),take(row[5])
        pairs[p,d].append((v-u)*(w*y-l*(1-y)))
        if v and not u: a+=1;ca+=y
        if u and not v: b+=1;cb+=y
    groups={p:[sum(v) for (q,d),v in pairs.items() if q==p] for p in ids}
    delta=sum(map(sum,groups.values()))
    assert delta==(w+l)*(ca-cb)-l*(a-b)
    rng=random.Random(20261213)
    draws=sorted(sum(sum(rng.choices(g,k=len(g))) for g in groups.values()) for _ in range(2000))
    out.append([name,base,w,l,'submit' if tie else 'skip',len(data),a,ca,b,cb,delta,draws[49],draws[1949],min(delta-sum(g) for g in groups.values()),max(delta-sum(g) for g in groups.values()),round(mean((r[index]-r[2])**2-(r[5]-r[2])**2 for r in data),7)])
for name,data in [('fixed',fixed),('monthly',rolling)]:
    for w,l in [(4,1),(3,1),(4,2)]:
        for base in ('shared','raw'):
            compare(name,data,base,w,l)
            compare(name,data,base,w,l,True)
for m in range(9,13):
    compare(f'2026-{m:02}',[r for r in fixed if r[1][:7]==f'2026-{m:02}'],'shared',4,1)
with Path(__file__).with_name('decision_checks.csv').open('w',newline='') as f:
    writer=csv.writer(f)
    writer.writerow('fit,baseline,correct,loss,tie,test_n,personal_only,personal_only_correct,baseline_only,baseline_only_correct,personal_minus_baseline,day_resample_lo,day_resample_hi,omit_profile_min,omit_profile_max,brier_improvement'.split(','))
    writer.writerows(out)
