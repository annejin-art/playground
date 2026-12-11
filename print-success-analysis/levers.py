"""Lever sizing: model-based counterfactuals so overlapping levers are not double-counted.
Each lever: set its driver to a benchmark level, predict failures; 'combined' applies all at once."""
import json, numpy as np, pandas as pd, statsmodels.formula.api as smf
from prep import load
a, p, m = load()
k = p[p.known].copy(); k['fail'] = 1 - k.succ
top = k.material_code.value_counts(); k['mat'] = np.where(k.material_code.isin(top[top >= 150].index), k.material_code, 'OTHER')
k['prev'] = k.prev_outcome.fillna('FIRST')
k['big'] = (k.job_volume_ml > k.job_volume_ml.quantile(.9)).astype(int); k['tall'] = (k.layer_count > k.layer_count.quantile(.9)).astype(int)
k['npr'] = k.groupby('asset_id').fail.transform('size'); k['logn'] = np.log(k.npr)
f = 'fail ~ C(mat, Treatment("FLGPGR05")) + big + tall + C(prev, Treatment("SUCCESS")) + logn'
r = smf.logit(f, data=k).fit(disp=0)
base = r.predict(k).sum(); obs = k.fail.sum(); N = len(k)
coef = r.params
risky = [c.split('[T.')[1][:-1] for c in coef.index if c.startswith('C(mat') and coef[c] > np.log(1.5) and r.pvalues[c] < 0.05]
med_logn = np.log(k.drop_duplicates('asset_id').npr.median())
def cf(d, lever):
    d = d.copy()
    if lever in ('cascade', 'all'): d.loc[d.prev.isin(['FAILURE']), 'prev'] = 'SUCCESS'
    if lever in ('resin', 'all'): d.loc[d.mat.isin(risky), 'mat'] = 'FLGPGR05'
    if lever in ('jobsize', 'all'): d['big'] = 0; d['tall'] = 0
    if lever in ('ramp', 'all'): d['logn'] = np.maximum(d.logn, med_logn)
    if lever in ('unknown_chain', 'all'): d.loc[d.prev == 'UNKNOWN', 'prev'] = 'SUCCESS'
    return d
out = {}
for lv in ['cascade', 'resin', 'jobsize', 'ramp', 'unknown_chain', 'all']:
    av = base - r.predict(cf(k, lv)).sum()
    out[lv] = dict(avoided=float(av), pp=float(av / N), share=float(av / base))
# hardware lever on matched subset (product_set), scaled to fleet by matched share of known prints
km = k[k.matched].merge(a[['asset_id', 'product_set', 'sector']], on='asset_id')
km['ps'] = km.product_set.str.replace(' (Refurb)', '', regex=False)
km = km[km.ps.isin(['Form 4', 'Form 4L', 'Form 4B', 'Form 3', 'Form 3B', 'Form 3L', 'Form 4BL'])]
r2 = smf.logit(f + ' + C(ps, Treatment("Form 4"))', data=km).fit(disp=0)
d2 = km.copy(); d2.loc[d2.ps.isin(['Form 4L', 'Form 4BL', 'Form 3L']), 'ps'] = 'Form 4'
av2 = r2.predict(km).sum() - r2.predict(d2).sum(); scale = N / len(km)
out['large_format'] = dict(avoided=float(av2 * scale), pp=float(av2 / len(km)), share=float(av2 / r2.predict(km).sum()), matched_only=True, avoided_matched=float(av2))
# segment sizes
out['_meta'] = dict(N=N, observed_fail=float(obs), predicted_fail=float(base), risky_resins=risky,
    n_after_fail=int((k.prev == 'FAILURE').sum()), n_after_unknown=int((k.prev == 'UNKNOWN').sum()),
    n_risky=int(k.mat.isin(risky).sum()), n_bigtall=int(((k.big == 1) | (k.tall == 1)).sum()),
    n_low_use=int((k.logn < med_logn).sum()), median_prints=float(np.exp(med_logn)),
    lf_share_matched=float(km.ps.isin(['Form 4L', 'Form 4BL', 'Form 3L']).mean()), unknown=int((~p.known).sum()))
mat_names = p.drop_duplicates('material_code').set_index('material_code').material_name.to_dict()
out['_meta']['risky_names'] = [mat_names.get(c, c) for c in risky]
json.dump(out, open('levers.json', 'w'), indent=1)
for kk, v in out.items():
    if kk != '_meta': print(f"{kk:14s} avoided {v['avoided']:7.0f}  fleet +{v['pp']*100:.2f} pp  share {v['share']:.0%}")
print(out['_meta'])
