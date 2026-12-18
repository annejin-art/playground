"""Counterfactual validation.
W1 placebo world: shuffle player identity across snaps -> no traits exist; methods must find ~0.
W2 infinite-reps world: disattenuate carryover by both sides' reliability (bootstrap CI).
W3 thesis-false world: burst/brakes carry over as strongly as top speed (true-score link), measured with the
   Combine's actual reliability; simulate n players and ask how often we'd see carryover as low as observed."""
import polars as pl, pandas as pd, numpy as np, statsmodels.formula.api as smf
from scipy.stats import spearmanr
rng = np.random.default_rng(2027); D = "data/raw/nfl-big-data-bowl-2027"
cr = pd.read_csv(f"{D}/combine_results.csv", na_values="NA"); cr = cr[cr.combine_position=="WR"]
# ---------- game per-snap traits ----------
sp = pd.read_parquet("outputs/game_speed.parquet"); go = sp[sp.route_ran=="GO"].dropna(subset=["play_max","s_at_1s"]).copy()
gb = pd.read_parquet("outputs/game_brakes.parquet"); h = gb[gb.route_ran=="HITCH"].merge(cr[["nfl_id","combine_weight"]], on="nfl_id")
h["brake"] = smf.ols("mean_decel ~ v_entry + depth_onset + combine_weight", h).fit().resid
SNAPS = {"top": (go, "play_max", lambda v: np.percentile(v,90)), "burst": (go, "s_at_1s", np.median), "brake": (h, "brake", np.mean)}
def game_player(df, y, f, minn=10): n = df.groupby("nfl_id")[y].transform("size"); return df[n>=minn].groupby("nfl_id")[y].agg(f)
def split_half(df, y, f, minn=10):
    d = df[df.groupby("nfl_id")[y].transform("size")>=minn].copy(); d["half"] = d.groupby("nfl_id").cumcount()%2
    t = d.groupby(["nfl_id","half"])[y].agg(f).unstack().dropna(); r = spearmanr(t[0],t[1]).statistic; return 2*r/(1+r)
def early_late(df, y, N=10):
    d = df.sort_values(["nfl_id","game_id","play_id"]).copy(); d["k"] = d.groupby("nfl_id").cumcount()
    d = d[d.groupby("nfl_id")[y].transform("size") >= N+20]
    e = d[d.k<N].groupby("nfl_id")[y].mean(); l = d[d.k>=N].groupby("nfl_id")[y].mean(); return spearmanr(e, l.loc[e.index]).statistic
print("=== W1 placebo world (player identity shuffled within route type, 200 draws) ===")
for name,(df,y,f) in SNAPS.items():
    real_sh, real_el = split_half(df,y,f), early_late(df,y)
    sims = []
    for _ in range(200):
        d = df.copy(); d[y] = rng.permutation(d[y].values); sims.append((split_half(d,y,f), early_late(d,y)))
    sims = np.array(sims)
    print(f"  {name:5s} split-half real={real_sh:.2f} placebo 95%=[{np.percentile(sims[:,0],2.5):+.2f},{np.percentile(sims[:,0],97.5):+.2f}] | "
          f"early10->late real={real_el:.2f} placebo 95%=[{np.percentile(sims[:,1],2.5):+.2f},{np.percentile(sims[:,1],97.5):+.2f}]")
# ---------- combine per-player + reliabilities ----------
ct = (pl.scan_csv(f"{D}/combine_tracking.csv", infer_schema_length=50000)
      .filter((pl.col("entity_type")=="PLAYER") & (pl.col("drill_type")=="FORTY_YARD_DASH") & pl.col("nfl_id").is_in(cr.nfl_id.tolist()))
      .sort("nfl_id","attempt","time").collect()).with_columns(fi=pl.int_range(pl.len()).over("nfl_id","attempt"))
st = ct.filter(pl.col("s")>0.5).group_by("nfl_id","attempt").agg(pl.col("fi").min().alias("f0"))
ct = ct.join(st, on=["nfl_id","attempt"]).with_columns(rel=pl.col("fi")-pl.col("f0"))
a = ct.group_by("nfl_id","attempt").agg(c_top=pl.col("s").max(), c_burst=pl.col("s").filter(pl.col("rel")==10).first()).to_pandas()
a["k"] = a.groupby("nfl_id").cumcount()
def two_trial(col): t = a.pivot(index="nfl_id", columns="k", values=col)[[0,1]].dropna(); return spearmanr(t[0],t[1]).statistic
cb = pd.read_parquet("outputs/combine_brakes.parquet"); cb = cb[cb.drill.isin(["CURL_ROUTE_RIGHT","COMEBACK_ROUTE_RIGHT"])].merge(cr[["nfl_id","combine_weight"]], on="nfl_id")
cb["res"] = np.nan
for d_, q in cb.groupby("drill"): cb.loc[q.index,"res"] = smf.ols("mean_decel ~ v_entry + combine_weight", q).fit().resid
pv = cb.groupby(["nfl_id","drill"]).res.mean().unstack().dropna()
# reliability of the Combine *score used* (mean of available trials), via Spearman-Brown for 2 trials
r1 = {"top": two_trial("c_top"), "burst": two_trial("c_burst"), "brake": spearmanr(pv.iloc[:,0], pv.iloc[:,1]).statistic}
rel_c = {k: 2*v/(1+v) for k,v in r1.items()}
comb = pd.concat([a.groupby("nfl_id").c_top.max(), a.groupby("nfl_id").c_burst.mean(), cb.groupby("nfl_id").res.mean().rename("c_brake")], axis=1)
cmap = {"top":"c_top","burst":"c_burst","brake":"c_brake"}
print("\n=== W2 infinite-reps world (disattenuated carryover, 2000 bootstrap draws) ===")
obs = {}
for name,(df,y,f) in SNAPS.items():
    gp = game_player(df,y,f); rel_g = split_half(df,y,f)
    J = pd.concat([comb[cmap[name]], gp], axis=1, join="inner").dropna(); J.columns = ["c","g"]
    r = spearmanr(J.c, J.g).statistic; obs[name] = (r, len(J), rel_g)
    boots = []
    for _ in range(2000):
        s = J.sample(len(J), replace=True, random_state=rng.integers(1e9)); boots.append(spearmanr(s.c, s.g).statistic / np.sqrt(rel_c[name]*rel_g))
    print(f"  {name:5s} n={len(J)} observed={r:+.2f}  rel_combine={rel_c[name]:.2f} rel_game={rel_g:.2f}  "
          f"ceiling={np.sqrt(rel_c[name]*rel_g):.2f}  infinite-reps link={r/np.sqrt(rel_c[name]*rel_g):+.2f} 95%CI=[{np.percentile(boots,2.5):+.2f},{np.percentile(boots,97.5):+.2f}]")
true_link_top = obs["top"][0] / np.sqrt(rel_c["top"]*obs["top"][2])
print(f"\n=== W3 thesis-false world: true link = top speed's ({true_link_top:.2f}), actual reliabilities, 10000 sims ===")
for name in ["burst","brake"]:
    r_obs, n, rel_g = obs[name]; rc = rel_c[name]
    exp_obs = true_link_top*np.sqrt(rc*rel_g); hits = 0; sims = []
    for _ in range(10000):
        T = rng.normal(size=(n,2)) @ np.linalg.cholesky([[1,true_link_top],[true_link_top,1]]).T
        c = np.sqrt(rc)*T[:,0] + np.sqrt(1-rc)*rng.normal(size=n); g = np.sqrt(rel_g)*T[:,1] + np.sqrt(1-rel_g)*rng.normal(size=n)
        sims.append(spearmanr(c,g).statistic)
    sims = np.array(sims)
    print(f"  {name:5s}: expected observed carryover {exp_obs:.2f} (sim median {np.median(sims):.2f}); P(see <= {r_obs:.2f}) = {np.mean(sims<=r_obs):.4f}")
    # same world but Combine as reliable as for top speed
    rc2 = rel_c["top"]; sims2 = []
    for _ in range(3000):
        T = rng.normal(size=(n,2)) @ np.linalg.cholesky([[1,true_link_top],[true_link_top,1]]).T
        c = np.sqrt(rc2)*T[:,0] + np.sqrt(1-rc2)*rng.normal(size=n); g = np.sqrt(rel_g)*T[:,1] + np.sqrt(1-rel_g)*rng.normal(size=n)
        sims2.append(spearmanr(c,g).statistic)
    print(f"         if Combine were as reliable as the 40 (rel {rc2:.2f}): expected carryover {np.median(sims2):.2f}")
