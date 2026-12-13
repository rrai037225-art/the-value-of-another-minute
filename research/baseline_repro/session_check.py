import csv,sys
from collections import defaultdict,Counter
from pathlib import Path
from datetime import datetime
from statistics import median
sets=defaultdict(list)
days=defaultdict(list)
profile=Counter()
skips=Counter()
for f in sorted(Path(sys.argv[1]).glob('p??/*_combined.csv')):
    with f.open(encoding='utf-8-sig') as h:
        for r in csv.DictReader(h):
            p=r['participant_id']
            profile[p]+=1
            t=datetime.fromisoformat(r['utc'].replace('Z','+00:00'))
            sets[p,r['set']].append(t)
            days[p,r['practice_date']].append(t)
            if r['decision']=='Skip':
                skips[r['result']]+=1
def stats(groups):
    spans=[(max(ts)-min(ts)).total_seconds()/60 for ts in groups.values()]
    return len(spans),sum(map(len,groups.values())),round(median(spans),1)
print('Group count, entries, median timestamp span in minutes (not active solving time)')
print('sets',stats(sets),'days',stats(days))
print('rows',profile,'skip fields',skips)
