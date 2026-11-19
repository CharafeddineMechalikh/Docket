import csv, statistics
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
rows=list(csv.DictReader((ROOT/'examples/calibration/measurements/t4-cross-model-grid-2026-11-19.csv').open()))
# Fit multiplicative correction on batch 2 and 4, evaluate batch 8.
def factor(model, kind, batch):
    rs=[r for r in rows if r['model']==model and r['kind']==kind and int(r['batch']) in (2,4)]
    return statistics.fmean(float(r['measured_s'])/float(r['predicted_s']) for r in rs)
errs=[]
for r in rows:
    if int(r['batch'])!=8: continue
    measured=float(r['measured_s']); base=float(r['predicted_s'])
    pred=base*factor(r['model'],r['kind'],8)
    errs.append((pred-measured)/measured*100)
print('n',len(errs),'mape',statistics.fmean(abs(e) for e in errs),'bias',statistics.fmean(errs),'max',max(abs(e) for e in errs))
