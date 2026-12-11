"""Print success-rate diagnostic. Run: python analysis.py  (expects data/base_asset.csv, data/base_print.csv)
Writes results.json and charts/*.png. All numbers in report.html come from results.json."""
import json, numpy as np, pandas as pd
import statsmodels.formula.api as smf
from statsmodels.stats.power import NormalIndPower
from statsmodels.stats.proportion import proportion_effectsize
from scipy import stats
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from prep import load

a, p, m = load()
R = {}
k = p[p.known].copy()                                   # known-outcome prints (SUCCESS/FAILURE)
k['fail'] = 1 - k.succ

def rate(df, by, mn=0):
    r = df.groupby(by, dropna=False, observed=True).agg(n=('outcome', 'size'), known=('known', 'sum'),
                                                         succ=('succ', 'mean'))
    r['fails'] = ((1 - r.succ) * r.known).fillna(0).round().astype(int)
    r['fail_share'] = r.fails / r.fails.sum()
    return r[r.known >= mn].sort_values('fails', ascending=False)

# ---------- 2. validation ----------
R['rows_print'] = len(p); R['rows_asset'] = len(a)
R['assets_in_print'] = p.asset_id.nunique()
R['assets_matched'] = int(p.drop_duplicates('asset_id').matched.sum())
R['rows_matched'] = int(p.matched.sum())
R['dup_rows'] = int(p.duplicated(['asset_id', 'start_timestamp']).sum())
R['date_min'] = str(p.start_timestamp.min()); R['date_max'] = str(p.start_timestamp.max())
R['n_success'] = int((p.outcome == 'SUCCESS').sum()); R['n_fail'] = int((p.outcome == 'FAILURE').sum())
R['n_unknown'] = int((p.outcome == 'UNKNOWN').sum())
R['unknown_rate'] = R['n_unknown'] / len(p)
R['success_rate'] = R['n_success'] / (R['n_success'] + R['n_fail'])
R['vote_rate'] = float(p.is_vote_success.mean())
R['neg_duration'] = int((p.dur_h < 0).sum()); R['missing_end'] = int(p.end_timestamp.isna().sum())
R['open_material_mode'] = int(p.material_family.isna().sum())
R['serials_multi_account'] = int((a.groupby('printer_serial').account_id.nunique() > 1).sum())
R['vote_vs_outcome'] = pd.crosstab(p.outcome, p.is_vote_success).to_dict()
assert R['n_success'] + R['n_fail'] + R['n_unknown'] == len(p)

# ---------- 3. trend ----------
wk = rate(p, 'week').sort_index()
R['weekly'] = [dict(week=str(i), n=int(r.n), succ=float(r.succ)) for i, r in wk.iterrows()]
w = k.groupby('week').succ.agg(['sum', 'size'])
R['weekly_chi2_p'] = float(stats.chi2_contingency(np.c_[w['sum'], w['size'] - w['sum']])[1])
# mix-adjusted weekly (direct standardisation on material family x size decile)
k['volq'] = pd.qcut(k.job_volume_ml, 10, labels=False)
k['fam'] = k.material_family.fillna('Open material')
cell = k.groupby(['week', 'fam', 'volq']).succ.mean().rename('cs').reset_index()
wts = k.groupby(['fam', 'volq']).size().rename('w').reset_index()
std = cell.merge(wts, on=['fam', 'volq']).groupby('week').apply(lambda d: np.average(d.cs, weights=d.w), include_groups=False)
R['weekly_mix_adj'] = {str(i): float(v) for i, v in std.items()}

# ---------- 3. segment breakdowns ----------
def tolist(df, keys, top=None):
    df = df.head(top) if top else df
    out = []
    for i, r in df.iterrows():
        d = {'key': (str(i) if pd.isna(i) else i) if not isinstance(i, tuple) else ' | '.join(map(str, i))}
        d.update(n=int(r.n), known=int(r.known), succ=float(r.succ), fails=int(r.fails), fail_share=float(r.fail_share))
        out.append(d)
    return out
R['by_family'] = tolist(rate(p.assign(fam=p.material_family.fillna('Open material mode')), 'fam'), 'fam')
R['by_material'] = tolist(rate(p, 'material_name', 100), 'material_name', 15)
R['by_volume_decile'] = tolist(rate(p.assign(v=pd.qcut(p.job_volume_ml, 10)), 'v').sort_index(), 'v')
R['by_layer_decile'] = tolist(rate(p.assign(v=pd.qcut(p.layer_count, 10)), 'v').sort_index(), 'v')
mm = m[m.matched]
R['by_product_set'] = tolist(rate(mm, 'product_set', 100), 'product_set')
R['by_sector'] = tolist(rate(mm, 'sector', 100), 'sector')

# ---------- 3. hypothesis: failure cascade ----------
R['by_prev'] = tolist(rate(p, 'prev_outcome'), 'prev_outcome')
s = k.copy(); s['pf'] = s.groupby('asset_id').fail.shift(); s['ppf'] = s.groupby('asset_id').fail.shift(2)
two = s.groupby(['ppf', 'pf']).succ.agg(['mean', 'size'])
R['after_two'] = {f'{int(i[0])}{int(i[1])}': dict(succ=float(r['mean']), n=int(r['size'])) for i, r in two.iterrows()}
R['fails_that_follow_fail'] = float((k[k.fail == 1].prev_outcome == 'FAILURE').mean())
# within-printer control: leave-one-out printer fail rate quintile
g = k.groupby('asset_id'); k['an'] = g.fail.transform('size'); k['loo'] = (g.fail.transform('sum') - k.fail) / (k.an - 1)
kk = k[k.an >= 5].copy(); kk['q'] = pd.qcut(kk.loo.rank(method='first'), 5, labels=False)
wq = kk[kk.prev_outcome.isin(['SUCCESS', 'FAILURE'])].pivot_table(index='q', columns='prev_outcome', values='succ', aggfunc=['mean', 'size'])
R['worst_quintile'] = dict(after_fail=float(wq[('mean', 'FAILURE')].loc[4]), after_succ=float(wq[('mean', 'SUCCESS')].loc[4]),
                           n_after_fail=int(wq[('size', 'FAILURE')].loc[4]))
# what the user does after a failure
f = p.copy(); g2 = f.groupby('asset_id')
f['nxt'] = g2.outcome.shift(-1); f['nmat'] = g2.material_code.shift(-1); f['nvol'] = g2.job_volume_ml.shift(-1); f['ngap'] = g2.gap_h.shift(-1)
ff = f[(f.outcome == 'FAILURE') & f.nxt.isin(['SUCCESS', 'FAILURE'])].copy()
ff['ns'] = (ff.nxt == 'SUCCESS').astype(float)
ff['same'] = (ff.nmat == ff.material_code) & ((ff.nvol / ff.job_volume_ml).between(0.9, 1.1))
ff['fast'] = ff.ngap <= 0.5
beh = ff.groupby(['same', 'fast']).ns.agg(['mean', 'size'])
R['retry_behaviour'] = {f"{'same_job' if i[0] else 'changed_job'}|{'within_30m' if i[1] else 'later'}": dict(succ=float(r['mean']), n=int(r['size'])) for i, r in beh.iterrows()}
R['retry_same_job_share'] = float(ff.same.mean()); R['retry_fast_share'] = float(ff.fast.mean())
R['after_fail_known_n'] = len(ff)

# multivariate check (all prints): does the cascade survive material/size/experience controls?
top = k.material_code.value_counts(); k['mat'] = np.where(k.material_code.isin(top[top >= 150].index), k.material_code, 'OTHER')
k['prev'] = k.prev_outcome.fillna('FIRST'); k['big'] = (k.job_volume_ml > k.job_volume_ml.quantile(.9)).astype(int)
k['tall'] = (k.layer_count > k.layer_count.quantile(.9)).astype(int); k['logn'] = np.log(k.groupby('asset_id').fail.transform('size'))
cl = dict(cov_type='cluster', cov_kwds={'groups': pd.factorize(k.asset_id)[0]})
r1 = smf.logit('fail ~ C(mat, Treatment("FLGPGR05")) + big + tall + C(prev, Treatment("SUCCESS")) + logn', data=k).fit(disp=0, **cl)
def orow(r, name):
    return dict(OR=float(np.exp(r.params[name])), lo=float(np.exp(r.conf_int().loc[name, 0])), hi=float(np.exp(r.conf_int().loc[name, 1])), p=float(r.pvalues[name]))
R['logit_all'] = {'prev_failure': orow(r1, 'C(prev, Treatment("SUCCESS"))[T.FAILURE]'), 'big_job': orow(r1, 'big'), 'tall_job': orow(r1, 'tall'),
                  'Rigid 10K V1.1': orow(r1, 'C(mat, Treatment("FLGPGR05"))[T.FLRG1011]'),
                  'Tough 2000 V2': orow(r1, 'C(mat, Treatment("FLGPGR05"))[T.FLTO2002]')}
# matched subset: hardware + sector (does segment survive mix controls?)
km = k[k.matched].merge(a[['asset_id', 'product_set', 'sector']], on='asset_id')
km['ps'] = km.product_set.str.replace(' (Refurb)', '', regex=False)
km = km[km.ps.isin(['Form 4', 'Form 4L', 'Form 4B', 'Form 3', 'Form 3B', 'Form 3L', 'Form 4BL'])]
r2 = smf.logit('fail ~ C(ps, Treatment("Form 4")) + C(mat, Treatment("FLGPGR05")) + big + tall + C(prev, Treatment("SUCCESS")) + C(sector, Treatment("Dental"))',
               data=km).fit(disp=0, cov_type='cluster', cov_kwds={'groups': pd.factorize(km.asset_id)[0]})
R['logit_matched'] = {n.split('[T.')[1].rstrip(']'): orow(r2, n) for n in r2.params.index if n.startswith('C(ps') or n.startswith('C(sector')}

# ---------- 3. concentration ----------
ag = k.groupby('asset_id').agg(n=('fail', 'size'), f=('fail', 'sum')).sort_values('f', ascending=False)
R['assets_known'] = len(ag); R['assets_any_fail'] = int((ag.f > 0).sum())
R['concentration'] = []
for q in [0.05, 0.10, 0.20]:
    n = int(len(ag) * q); R['concentration'].append(dict(top=q, assets=n, fail_share=float(ag.f.iloc[:n].sum() / ag.f.sum()), print_share=float(ag.n.iloc[:n].sum() / ag.n.sum())))
top10 = set(ag.index[:int(len(ag) * .1)])
R['after_fail_in_top10_share'] = float(k[k.prev_outcome == 'FAILURE'].asset_id.isin(top10).mean())
# Rigid 10K is mostly a cascade story
for code, nm in [('FLRG1011', 'Rigid 10K V1.1'), ('FLTO2002', 'Tough 2000 V2')]:
    sm = k[k.material_code == code]
    R[f'mat_{code}'] = dict(name=nm, succ=float(sm.succ.mean()), after_succ=float(sm[sm.prev_outcome == 'SUCCESS'].succ.mean()),
                           assets=int(sm.asset_id.nunique()), known=len(sm))

# ---------- 4. challenge: unknown outcomes ----------
R['unknown_by_prev'] = p.groupby(p.prev_outcome.fillna('FIRST')).known.apply(lambda x: 1 - x.mean()).to_dict()
v = p.copy(); v['pv'] = v.groupby('asset_id').is_vote_success.shift()
R['vote_cascade'] = {'after_success_outcome': float(p[p.prev_outcome == 'SUCCESS'].is_vote_success.mean()),
                     'after_failure_outcome': float(p[p.prev_outcome == 'FAILURE'].is_vote_success.mean())}
R['worst_case_success'] = R['n_success'] / len(p)

# ---------- 5. cost & opportunity ----------
fl = p[p.outcome == 'FAILURE']
R['fail_ml'] = float(fl.job_volume_ml.sum()); R['fail_hours'] = float(fl.dur_h.clip(lower=0).sum())
R['fail_ml_per'] = float(fl.job_volume_ml.mean()); R['fail_hours_per'] = R['fail_hours'] / len(fl)
base = R['by_prev']; bf = next(x for x in base if x['key'] == 'FAILURE')
n_af, s_af = bf['known'], bf['succ']; tot_known = R['n_success'] + R['n_fail']
R['opportunity'] = []
for lab, tgt in [('Low', 0.65), ('Mid', 0.72), ('High', 0.80)]:
    av = n_af * (tgt - s_af)
    R['opportunity'].append(dict(scenario=lab, target=tgt, avoided=round(av), pp=av / tot_known,
                                 new_rate=(R['n_success'] + av) / tot_known, ml=av * R['fail_ml_per'], hours=av * R['fail_hours_per']))
R['after_fail_n'] = int(n_af); R['after_fail_succ'] = float(s_af)
# experiment sizing: next-print success after a failure, MDE +5pp
es = proportion_effectsize(s_af + 0.05, s_af)
n_arm = NormalIndPower().solve_power(es, alpha=0.05, power=0.8, ratio=1)
ev_per_asset = k[k.prev_outcome == 'FAILURE'].groupby('asset_id').size()
R['experiment'] = dict(baseline=s_af, mde=0.05, n_per_arm=int(np.ceil(n_arm)), deff=1.5, n_per_arm_deff=int(np.ceil(n_arm * 1.5)),
                       events_per_month=int(n_af), assets_with_events=int(ev_per_asset.size), weeks=float(np.ceil(n_arm * 1.5 * 2 / n_af * 4.3)))

fm = p.copy(); fm['first_on_mat'] = ~fm.duplicated(['asset_id', 'material_code'])
fm = fm[fm.known & (fm.seq > 1)].groupby('first_on_mat').succ.mean()
R['first_on_material'] = dict(first=float(fm[True]), repeat=float(fm[False]))

# ---------- measurement gap (unknown outcomes) ----------
u = p[p.outcome == 'UNKNOWN']
R['unk'] = dict(n=len(u), ge15=int((u.dur_h >= 0.25).sum()), lt5=int((u.dur_h < 1 / 12).sum()), med_h=float(u.dur_h.median()),
                succ_med_h=float(p[p.outcome == 'SUCCESS'].dur_h.median()), fail_med_h=float(p[p.outcome == 'FAILURE'].dur_h.median()),
                succ_lt5=int((p[p.outcome == 'SUCCESS'].dur_h < 1 / 12).sum()),
                unk_after_unk=float((p[p.prev_outcome == 'UNKNOWN'].outcome == 'UNKNOWN').mean()),
                unk_vs_fail=float(len(u) / R['n_fail']))
# ---------- printer-level test sizing ----------
pw = NormalIndPower()
R['test'] = dict(printers_first_fail=int(k[k.fail == 1].asset_id.nunique()),
                 n_arm_5pp=int(np.ceil(pw.solve_power(proportion_effectsize(s_af + .05, s_af), alpha=.05, power=.8))),
                 n_arm_10pp=int(np.ceil(pw.solve_power(proportion_effectsize(s_af + .10, s_af), alpha=.05, power=.8))),
                 power_490=float(pw.power(proportion_effectsize(s_af + .05, s_af), nobs1=490, alpha=.05)),
                 calls_per_month=int(((k.fail == 1) & (k.prev_outcome == 'FAILURE')).sum()))
json.dump(R, open('results.json', 'w'), indent=1, default=str)

# ---------- charts ----------
plt.rcParams.update({'font.size': 11, 'axes.spines.top': False, 'axes.spines.right': False})
RED, BLUE, GREY = '#e6261f', '#0a5cff', '#9aa0a6'
fig, ax = plt.subplots(figsize=(8, 4))
lab = ['After a success', 'First print in window', 'After unknown outcome', 'After a failure', 'After two failures']
pv = {str(x['key']): x['succ'] for x in R['by_prev']}
vals = [pv['SUCCESS'], pv['nan'], pv['UNKNOWN'], pv['FAILURE'], R['after_two']['11']['succ']]
ax.barh(lab[::-1], [v * 100 for v in vals[::-1]], color=[RED, RED, GREY, GREY, BLUE])
for i, v in enumerate(vals[::-1]): ax.text(v * 100 + 1, i, f'{v:.0%}', va='center')
ax.set_xlim(0, 105); ax.set_xlabel('Next-print success rate (%)')
ax.set_title('After one failure, the next print is ~10x more likely to fail', loc='left', fontweight='bold')
fig.tight_layout(); fig.savefig('charts/1_cascade.png', dpi=160); plt.close()

fig, ax = plt.subplots(figsize=(8, 4))
c = R['concentration']; ax.bar([f"Top {int(x['top']*100)}% printers" for x in c], [x['fail_share'] * 100 for x in c], color=RED, label='share of failures')
ax.bar([f"Top {int(x['top']*100)}% printers" for x in c], [x['print_share'] * 100 for x in c], color=GREY, width=0.4, label='share of prints')
ax.legend(frameon=False); ax.set_ylabel('%')
ax.set_title('10% of printers produce 62% of failures', loc='left', fontweight='bold')
fig.tight_layout(); fig.savefig('charts/2_concentration.png', dpi=160); plt.close()

fig, ax = plt.subplots(figsize=(8, 4.5))
mat = sorted(R['by_material'], key=lambda x: x['succ'])[:10]
ax.barh([x['key'] for x in mat][::-1], [x['succ'] * 100 for x in mat][::-1], color=BLUE)
ax.axvline(R['success_rate'] * 100, color=RED, ls='--'); ax.set_xlim(50, 100); ax.set_xlabel('Success rate (%) — dashed = fleet average')
ax.set_title('Rigid 10K and Tough resins trail the fleet', loc='left', fontweight='bold')
fig.tight_layout(); fig.savefig('charts/3_materials.png', dpi=160); plt.close()

fig, ax = plt.subplots(figsize=(8, 3.6))
ax.plot([x['week'] for x in R['weekly']], [x['succ'] * 100 for x in R['weekly']], marker='o', color=BLUE, label='raw')
ax.plot(list(R['weekly_mix_adj']), [v * 100 for v in R['weekly_mix_adj'].values()], marker='o', color=GREY, ls='--', label='mix-adjusted')
ax.set_ylim(88, 96); ax.legend(frameon=False); ax.set_ylabel('Success rate (%)')
ax.set_title('October was flat: ~92% every week', loc='left', fontweight='bold')
fig.tight_layout(); fig.savefig('charts/4_weekly.png', dpi=160); plt.close()
print(json.dumps({k: R[k] for k in ['success_rate', 'unknown_rate', 'after_fail_succ', 'opportunity', 'experiment']}, indent=1, default=str))
