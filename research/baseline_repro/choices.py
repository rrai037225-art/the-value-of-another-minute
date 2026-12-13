"""Descriptive decision counts only. No use of keys or reconstructed skip outcomes."""
import csv, sys
from pathlib import Path
from collections import Counter
def main(root):
    counts=Counter()
    for path in sorted(root.glob('p[0-9][0-9]/*_combined.csv')):
        with path.open(encoding='utf-8-sig') as f:
            for r in csv.DictReader(f):
                assert r['decision'] in ['Attempt','Skip']
                c=int(r['confidence_pct'])
                for profile in ('All',path.parent.name):
                    counts[profile,c,r['decision']]+=1
    assert counts
    with Path(__file__).with_name('choices.csv').open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['profile','confidence_pct','attempt','skip','skip_pct'])
        for p,c in sorted({(p,c) for p,c,d in counts}):
            a,b=counts[p,c,'Attempt'],counts[p,c,'Skip']
            w.writerow([p,c,a,b,round(100*b/(a+b),2)])
if __name__=='__main__':
    main(Path(sys.argv[1]))
