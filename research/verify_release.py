"""Read-only checks on the December eight-profile archive and release. Run after run_all.py."""
import csv, math, random, sys, statistics as st
from collections import Counter, defaultdict
from pathlib import Path
from xml.etree import ElementTree as ET
from datetime import datetime

here=Path(__file__).resolve().parent
def read(path):
    with path.open(encoding='utf-8-sig') as stream:
        return list(csv.DictReader(stream))
def table(name):
    return read(here/'tables'/(name+'.csv'))

records=[r for f in sorted(Path(sys.argv[1]).glob('p??/*_combined.csv')) for r in read(f)]
train=defaultdict(Counter)
test=[]
skips=Counter()
prev={}
gaps=[]
for r in records:
    p,d,c=r['participant_id'],r['practice_date'],int(r['confidence_pct'])
    y=int(r['answer']==r['key'])
    assert r['result']==('Correct' if y else 'Wrong')
    group=(p,r['set'],d)
    now=datetime.fromisoformat(r['utc'].replace('Z','+00:00'))
    if group in prev:
        gap=(now-prev[group]).total_seconds()
        assert gap>0
        gaps.append((r['subject'],r['decision'],gap))
    prev[group]=now
    if r['decision']=='Skip':
        skips[c]+=1
    elif d<'2026-09-01':
        train[p][c,y]+=1
    else:
        test.append((p,d,c,y))
assert (len(records),len(prev),len(gaps),sum(skips.values()),len(test))==(76550,1583,74967,13177,26489)
assert sum(c==20 for _,_,c,_ in test)==114
for row in table('timing_cutoff_sensitivity'):
    xs=sorted(t for s,a,t in gaps if row['subject'] in ('ALL',s) and row['decision'] in ('ALL',a) and t<=float(row['cutoff_sec']))
    assert len(xs)==int(row['n_retained']) and round(st.median(xs),1)==float(row['median_sec'])
for row in table('skip_manski_bounds'):
    pool=[r for r in records if row['confidence_pct'] in ('ALL',r['confidence_pct'])]
    k=sum(r['decision']=='Attempt' and r['answer']==r['key'] for r in pool)
    u=sum(r['decision']=='Skip' for r in pool)
    assert [round(x/len(pool)*100,2) for x in (k,k+u,u)]==[float(row[key]) for key in ['manski_lower_bound_pct','manski_upper_bound_pct','manski_width_pp']]
for row in table('skip_conditional_scenarios'):
    # Printed probability has only two decimal places in percent.
    w,l,n=map(int,(row['win'],row['loss'],row['n_skips']))
    assert abs(float(row['expected_marks_delta_vs_0'])-n*((w+l)*float(row['implied_skip_acc_pct'])/100-l))<=.051+n*(w+l)*.00005
# Independent isotonic max-min characterization and bisection of the penalized score.
levels=[0,20,25,40,60,80,100]
def iso(z):
    xs=[c for c in levels if z[c,1]+z[c,0]]
    def avg(i,j):
        return sum(z[c,1] for c in xs[i:j])/sum(z[c,0]+z[c,1] for c in xs[i:j])
    return {x:max(min(avg(i,j) for j in range(k+1,len(xs)+1)) for i in range(k+1)) for k,x in enumerate(xs)}
def shifted(q,b):
    q=min(.9999,max(.0001,q))
    return q/(q+(1-q)*math.exp(-b))
def root(z,group,v):
    a,b=-20.,20.
    for _ in range(60):
        m=(a+b)/2
        if sum(n*(y-shifted(group[c],m)) for (c,y),n in z.items())>m/v: a=m
        else: b=m
    return m
pred={}
for p,z in train.items():
    rest=sum((v for k,v in train.items() if k!=p),Counter())
    g=iso(rest)
    prior=st.mean(root(v,g,10)**2 for k,v in train.items() if k!=p)
    delta=root(z,g,prior)
    row=next(r for r in table('hierarchical_params') if r['profile']==p)
    assert round(prior,4)==float(row['prior_tau2']) and round(delta,4)==float(row['eb_shift_delta'])
    # Profile out the intercept, then bisect the slope score.
    xs={x:math.log(v/(1-v)) for x,v in g.items()}
    left,right=0.5,1.5
    for _ in range(45):
        slope=(left+right)/2
        scaled={x:1/(1+math.exp(-v*slope)) for x,v in xs.items()}
        intercept=root(z,scaled,prior)
        platt={x:shifted(v,intercept) for x,v in scaled.items()}
        if sum(n*(y-platt[x])*xs[x] for (x,y),n in z.items())>(slope-1)/.15: left=slope
        else: right=slope
    assert round(slope,4)==float(row['eb_platt_b']) and round(intercept,4)==float(row['eb_platt_a'])
    pred[p]={'hier_eb_platt':platt,'lopo_shared':g,'raw':{c:c/100 for c in levels},'personal_pava':g|iso(z),
             'hier_eb_shift':{c:shifted(g[c],delta) for c in levels},
             'base_rate':dict.fromkeys(levels,sum(v*y for (c,y),v in rest.items())/sum(rest.values()))}
summary={}
for r in table('lopo_model_summary'):
    p,w,l,m=r['scope'],int(r['win']),int(r['loss']),r['model']
    summary[p,w,l,m]=int(r['marks'])

    pairs=[(pred[q][m][x],y) for q,d,x,y in test if p in ('ALL',q)]
    assert round(st.mean((v-y)**2 for v,y in pairs),6)==float(r['brier'])
    assert sum(((w+l)*y-l) for v,y in pairs if v>l/(w+l))==int(r['marks'])
for r in table('lopo_model_contrasts'):
    p,w,l,a,b=r['scope'],int(r['win']),int(r['loss']),r['model_a'],r['model_b']
    assert summary[p,w,l,a]-summary[p,w,l,b]==int(r['marks_a_minus_b'])==(w+l)*(int(r['a_only_correct'])-int(r['b_only_correct']))-l*(int(r['a_only_submits'])-int(r['b_only_submits']))
    if w==4 and l==1:
        assert abs(float(r['brier_reduction_a_over_b'])-st.mean((pred[q][b][x]-y)**2-(pred[q][a][x]-y)**2 for q,d,x,y in test if p in ('ALL',q)))<.00000051
    if p!='ALL' or a!='hier_eb_shift' or b!='raw': continue
    days=defaultdict(Counter)
    for q,d,x,y in test:
        days[q][d]+=((pred[q][a][x]>l/(w+l))-(pred[q][b][x]>l/(w+l)))*((w+l)*y-l)
    rng=random.Random(20261213)
    clusters=[list(days[q].values()) for q in sorted(days)]
    draws=sorted(sum(sum(rng.choices(g,k=len(g))) for g in clusters) for _ in range(2000))
    assert [draws[50],draws[1949]]==[int(r['marks_ci_lo']),int(r['marks_ci_hi'])]
html=(here.parent/'paper'/'index.html').read_text()
assert '$' not in html and '@@' not in html and html.count('<svg ')==4
for f in (here/'figures').glob('*.svg'):
    ET.parse(f)
    assert f.read_text().strip() in html
    if f.name.startswith('fig2'): assert '>+33</text>' in f.read_text()
assert len(table('lopo_model_contrasts'))==270 and len(summary)==162
for r in table('monthly_refit_contrasts'):
    assert 5*(int(r['a_correct'])-int(r['b_correct']))-int(r['a_only'])+int(r['b_only'])==int(r['marks_a_minus_b'])
for r in table('adaptation_learning_curve'):
    horizon=int(r['horizon'].split('d')[0])
    n=sum(n for z in train.values() for n in z.values())
    assert int(r['target_train_attempts'])==(0 if r['model']=='lopo_shared' else {0:0,14:2190,30:6429,60:14256,153:n}[horizon])
assert len(table('prospective_power_curve'))==10
for r in table('prospective_budget_sim'):
    assert float(r['mean_items_reached'])*75+float(r['mean_extra_60s_used'])*60<=3600.7
assert len(list((here/'tables').glob('*.csv')))==15
print('Release checks passed for six model summaries, contrast arithmetic, main shift vs raw score intervals, timing counts, bounds and rendering.')
# Compare each protocol row with its generated power or budget result.
import re
protocol=(here/'PROSPECTIVE_PILOT_PROTOCOL.md').read_text().splitlines()
for r in table('prospective_power_curve'):
    text=next(line for line in protocol if line.startswith('|') and ('`'+r['n_total']+'`') in line)
    values=[float(v) for v in re.findall(r'([\d.]+)%',text)]
    i=int(float(r['true_interaction_pp'])==15)
    assert values[i::2]==[float(r['power_between_arm_pct']),float(r['power_within_trial_dy_pct'])]
for r in table('prospective_budget_sim'):
    text=next(line for line in protocol if line.startswith('|') and ('`'+r['policy']+'`') in line)
    assert list(map(float,re.findall(r'`([0-9.]+)(?: s)?`',text)))==list(map(float,list(r.values())[1:]))
# Recompute every scenario from raw answer-key comparisons.
strata=defaultdict(list)
for r in records:
    if r['decision']=='Attempt':
        strata[r['participant_id'],r['confidence_pct']].append(int(r['answer']==r['key']))
rates={k:st.mean(z) for k,z in strata.items()}
for subset in ['all_skips','40pct_skips']:
    rs=[r for r in records if r['decision']=='Skip' and (subset=='all_skips' or r['confidence_pct']=='40')]
    n=len(rs)
    mu=math.fsum(rates.get((r['participant_id'],r['confidence_pct']),.25) for r in rs)
    scenarios=[0,.15*n,.25*n,sum(r['answer']==r['key'] for r in rs),.7*mu,mu,n]
    for w,l in [(4,1),(3,1),(4,2)]:
        rows=[r for r in table('skip_conditional_scenarios') if (r['skip_subset'],int(r['win']),int(r['loss']))==(subset,w,l)]
        assert len(rows)==7
        for r,k in zip(rows,scenarios):
            assert abs((w+l)*k-l*n-float(r['expected_marks_delta_vs_0']))<.050001
            assert abs(k/n*100-float(r['implied_skip_acc_pct']))<.005001
print('All 42 scenarios, 10 power rows and 8 budget rows checked.')
# Independent bootstrap using a common set of resampled day indices per scope.
# Shared indices across models are valid because the pipeline resets the same seed.
for scope in sorted(train)+['ALL']:
    groups=defaultdict(dict)
    for q,d,x,y in test:
        if scope in ('ALL',q):
            groups[q].setdefault(d,[]).append((x,y))
    keys=[(q,d) for q in sorted(groups) for d in groups[q]]
    idx={key:i for i,key in enumerate(keys)}
    blocks=[[idx[q,d] for d in groups[q]] for q in sorted(groups)]
    rng=random.Random(20261213)
    samples=[[ix for block in blocks for ix in rng.choices(block,k=len(block))] for _ in range(2000)]
    counts=[len(groups[q][d]) for q,d in keys]
    sizes=[sum(counts[ix] for ix in sample) for sample in samples]
    def interval(vals,average):
        draws=sorted(sum(vals[ix] for ix in sample)/(size if average else 1) for sample,size in zip(samples,sizes))
        return draws[50],draws[1949]
    cache={}
    for r in table('lopo_model_contrasts'):
        if r['scope']!=scope:continue
        a,b=r['model_a'],r['model_b']
        w,l=int(r['win']),int(r['loss'])
        if (a,b) not in cache:
            diffs=[sum((pred[q][b][x]-y)**2-(pred[q][a][x]-y)**2 for x,y in groups[q][d]) for q,d in keys]
            cache[a,b]=interval(diffs,True)
        assert tuple(round(t,6) for t in cache[a,b])==(float(r['brier_ci_lo']),float(r['brier_ci_hi']))
        marks=[sum(((pred[q][a][x]>l/(w+l))-(pred[q][b][x]>l/(w+l)))*((w+l)*y-l) for x,y in groups[q][d]) for q,d in keys]
        assert interval(marks,False)==(int(r['marks_ci_lo']),int(r['marks_ci_hi']))
print('All 270 frozen contrasts passed both interval checks.')
