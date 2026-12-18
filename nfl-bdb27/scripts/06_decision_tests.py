"""Tests for 'braking is a decision': (1) do WRs adapt brake by coverage, (2) depth & reverse-causality checks,
(3) generalization to OUT/IN, (4) player-level adaptivity vs production."""
import polars as pl, numpy as np, pandas as pd, statsmodels.formula.api as smf
from scipy.stats import spearmanr
D = "data/raw/nfl-big-data-bowl-2027"
cr = pl.read_csv(f"{D}/combine_results.csv", null_values="NA", infer_schema_length=10000).select("nfl_id","combine_weight")
g = (pl.read_parquet("outputs/game_brakes.parquet").join(cr, on="nfl_id")
     .drop_nulls(["separation_at_pass_forward","cushion","throw_t","team_coverage_man_zone"]).to_pandas())
g["cushion"] = g.cushion.astype(float); g["zone"] = (g.team_coverage_man_zone=="ZONE_COVERAGE").astype(int)
H = g[g.route_ran=="HITCH"].copy()
print("=== 1. Do WRs brake differently by coverage? (HITCH, within player) ===")
for y in ["peak_decel","brake_time","mean_decel"]:
    m = smf.ols(f"{y} ~ zone + v_entry + depth_onset + C(nfl_id)", H).fit()
    print(f"  {y:10s}: zone - man = {m.params['zone']:+.3f}  t={m.tvalues['zone']:+.2f}  (mean {H[y].mean():.2f})")
print("\n=== 2a. Depth control (HITCH, zone vs man) ===")
for cov in [1,0]:
    q = H[H.zone==cov]
    for f in ["separation_at_pass_forward ~ peak_decel + v_entry + cushion + throw_t + C(nfl_id)",
              "separation_at_pass_forward ~ peak_decel + v_entry + cushion + throw_t + depth_onset + depth_stop + lat_onset + C(nfl_id)"]:
        m = smf.ols(f, q).fit(); print(f"  {'zone' if cov else 'man '} {'+depth' if 'depth' in f else 'base  '} n={len(q)} coef={m.params['peak_decel']:+.3f} t={m.tvalues['peak_decel']:+.2f}")
print("\n=== 2b. Reverse causality: habitual style from OTHER snaps (leave-one-out, between-player) ===")
for cov in [1,0]:
    q = H[H.zone==cov].copy()
    sm = q.groupby("nfl_id").peak_decel.transform("sum"); n = q.groupby("nfl_id").peak_decel.transform("count")
    q["loo_style"] = (sm - q.peak_decel) / (n - 1); q = q[n >= 5]
    m = smf.ols("separation_at_pass_forward ~ loo_style + v_entry + cushion + throw_t + depth_onset", q).fit(cov_type="cluster", cov_kwds={"groups": q.nfl_id})
    print(f"  {'zone' if cov else 'man '} n={len(q)} players={q.nfl_id.nunique()} LOO habitual peak_decel coef={m.params['loo_style']:+.3f} t={m.tvalues['loo_style']:+.2f}")
print("\n=== 3. Generalization to other routes (peak_decel x zone interaction, player FE) ===")
for r in ["HITCH","OUT","IN","SLANT","CORNER","POST"]:
    q = g[g.route_ran==r]
    m = smf.ols("separation_at_pass_forward ~ peak_decel*zone + v_entry + cushion + throw_t + depth_onset + C(nfl_id)", q).fit()
    mz = smf.ols("separation_at_pass_forward ~ peak_decel + v_entry + cushion + throw_t + depth_onset + C(nfl_id)", q[q.zone==1]).fit()
    mm = smf.ols("separation_at_pass_forward ~ peak_decel + v_entry + cushion + throw_t + depth_onset + C(nfl_id)", q[q.zone==0]).fit()
    print(f"  {r:6s} n={len(q):5d} zone {mz.params['peak_decel']:+.3f}(t{mz.tvalues['peak_decel']:+.1f})  man {mm.params['peak_decel']:+.3f}(t{mm.tvalues['peak_decel']:+.1f})  interaction t={m.tvalues['peak_decel:zone']:+.2f}")
print("\n=== 4. Player adaptivity (HITCH+OUT+IN): man brake minus zone brake, vs production ===")
S = g[g.route_ran.isin(["HITCH","OUT","IN"])].copy()
S["res"] = smf.ols("peak_decel ~ v_entry + depth_onset + C(route_ran) + combine_weight", S).fit().resid
agg = S.groupby(["nfl_id","zone"]).res.agg(["mean","count"]).unstack()
agg.columns = [f"{a}_{b}" for a,b in agg.columns]; agg = agg[(agg.count_0>=8)&(agg.count_1>=20)]
k = 10; agg["man_b"] = agg.mean_0*agg.count_0/(agg.count_0+k); agg["zone_b"] = agg.mean_1*agg.count_1/(agg.count_1+k)
agg["adapt"] = agg.man_b - agg.zone_b          # high = brakes harder vs man, softer vs zone
pp = (pl.scan_csv(f"{D}/player_play.csv", infer_schema_length=50000, null_values="NA")
      .filter(pl.col("route_ran").is_not_null() & (pl.col("play_nullified_by_penalty")=="N"))
      .group_by("nfl_id").agg(pl.len().alias("routes"), pl.col("target").cast(pl.Float64,strict=False).sum().alias("tgt"),
                              pl.col("rec_yards").cast(pl.Float64,strict=False).sum().alias("yds"),
                              pl.col("separation_at_pass_forward").cast(pl.Float64,strict=False).mean().alias("sep_all")).collect().to_pandas())
pp["tprr"] = pp.tgt/pp.routes; pp["yprr"] = pp.yds/pp.routes
A = agg.reset_index().merge(pp, on="nfl_id")
print(f"  players={len(A)}")
for c in ["sep_all","tprr","yprr"]:
    for x in ["adapt","man_b","zone_b"]:
        r = spearmanr(A[x], A[c]); print(f"  {x:6s} vs {c:7s}: rho={r.statistic:+.3f} p={r.pvalue:.3f}")
A.to_csv("outputs/player_adaptivity.csv", index=False)
