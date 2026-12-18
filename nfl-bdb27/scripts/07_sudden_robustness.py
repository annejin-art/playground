"""(1) between-player share across metrics/routes + positive control (speed);
(2) combine->game carryover for speed vs brakes; (3) trait vs separation with role controls."""
import polars as pl, pandas as pd, numpy as np, statsmodels.formula.api as smf
from scipy.stats import spearmanr
D = "data/raw/nfl-big-data-bowl-2027"
cr = pl.read_csv(f"{D}/combine_results.csv", null_values="NA", infer_schema_length=10000).with_columns(
    [pl.col(c).cast(pl.Float64, strict=False) for c in ["forty","ten_yd_split"]])
wr = cr.filter(pl.col("combine_position")=="WR")
def share(df, y, ctrl):
    d = df.dropna(subset=[y]).copy(); d["r"] = smf.ols(f"{y} ~ {ctrl}", d).fit().resid if ctrl else d[y]
    n = d.groupby("nfl_id").r.transform("count"); d = d[n >= 15]
    m = smf.mixedlm("r ~ 1", d, groups=d.nfl_id).fit(); vb = float(m.cov_re.iloc[0,0])
    return vb/(vb+m.scale), d.nfl_id.nunique(), len(d)
g = pl.read_parquet("outputs/game_brakes.parquet").to_pandas()
print("=== 1. Between-player share of variance (controls: entry speed + depth) ===")
for r in ["HITCH","OUT","IN"]:
    q = g[g.route_ran==r]
    for y in ["peak_decel","mean_decel","brake_time","speed_shed"]:
        s, p, n = share(q, y, "v_entry + depth_onset"); print(f"  {r:5s} {y:10s} share={s:.3f} players={p} snaps={n}")
# positive control: per-play speed features for all WR pass routes
pp = (pl.scan_csv(f"{D}/player_play.csv", infer_schema_length=50000, null_values="NA")
      .filter(pl.col("route_ran").is_not_null() & pl.col("nfl_id").is_in(wr["nfl_id"].implode()) & (pl.col("play_nullified_by_penalty")=="N") & pl.col("game_id").is_in(pl.read_csv(f"{D}/games.csv").filter(pl.col("season_type")=="REG")["game_id"].implode()))
      .select("game_id","play_id","nfl_id","route_ran","lined_up_position","separation_at_pass_forward","team_abbr").collect())
frames = []
for yr in (2023, 2024, 2025):
    t = (pl.scan_csv(f"{D}/game_tracking_{yr}.csv", infer_schema_length=50000, null_values="NA")
         .join(pp.lazy().select("game_id","play_id","nfl_id"), on=["game_id","play_id","nfl_id"], how="semi")
         .select("game_id","play_id","nfl_id","time","s","event").sort("game_id","play_id","nfl_id","time").collect())
    t = t.with_columns(fi=pl.int_range(pl.len()).over("game_id","play_id","nfl_id"))
    snap = t.filter(pl.col("event")=="ball_snap").group_by("game_id","play_id","nfl_id").agg(pl.col("fi").first().alias("snap_fi"))
    t = t.join(snap, on=["game_id","play_id","nfl_id"]).with_columns(rel=pl.col("fi")-pl.col("snap_fi")).filter((pl.col("rel")>=0)&(pl.col("rel")<=40))
    frames.append(t.group_by("game_id","play_id","nfl_id").agg(play_max=pl.col("s").max(),
                  s_at_1s=pl.col("s").filter(pl.col("rel")==10).first(), s_at_2s=pl.col("s").filter(pl.col("rel")==20).first()))
    print(yr, "done", flush=True)
sp = pl.concat(frames).join(pp, on=["game_id","play_id","nfl_id"]).to_pandas()
print("\n=== Positive control: speed features share ===")
for r in ["GO","HITCH"]:
    q = sp[sp.route_ran==r]
    for y in ["play_max","s_at_1s","s_at_2s"]:
        s, p, n = share(q, y, None); print(f"  {r:5s} {y:8s} share={s:.3f} players={p} snaps={n}")
print("\n=== 2. Combine -> game carryover: speed vs brakes ===")
ct = (pl.scan_csv(f"{D}/combine_tracking.csv", infer_schema_length=50000)
      .filter((pl.col("entity_type")=="PLAYER") & (pl.col("drill_type")=="FORTY_YARD_DASH") & pl.col("nfl_id").is_in(wr["nfl_id"].implode()))
      .sort("nfl_id","attempt","time").collect())
ct = ct.with_columns(fi=pl.int_range(pl.len()).over("nfl_id","attempt"))
st = ct.filter(pl.col("s")>0.5).group_by("nfl_id","attempt").agg(pl.col("fi").min().alias("f0"))
ct = ct.join(st, on=["nfl_id","attempt"]).with_columns(rel=pl.col("fi")-pl.col("f0"))
c40 = ct.group_by("nfl_id","attempt").agg(c_max=pl.col("s").max(), c_1s=pl.col("s").filter(pl.col("rel")==10).first()).group_by("nfl_id").agg(pl.col("c_max").max(), pl.col("c_1s").max()).to_pandas()
go = sp[sp.route_ran=="GO"].groupby("nfl_id").agg(g_max=("play_max", lambda v: np.percentile(v, 90)), g_1s=("s_at_1s","median"), n=("play_max","size")).reset_index()
go = go[go.n>=10]
C = c40.merge(go, on="nfl_id").merge(wr.select("nfl_id","forty","ten_yd_split").to_pandas(), on="nfl_id")
for a,b in [("c_max","g_max"),("forty","g_max"),("c_1s","g_1s"),("ten_yd_split","g_1s")]:
    q = C.dropna(subset=[a,b]); r = spearmanr(q[a], q[b]); print(f"  {a:12s} -> {b:6s} rho={r.statistic:+.3f} p={r.pvalue:.3g} n={len(q)}")
print("  (brakes, from round 1: combine brake -> game brake rho=+0.12, n=67)")
print("\n=== 3. Brake trait vs avg separation, with role controls ===")
h = g[g.route_ran=="HITCH"].copy(); h["res"] = smf.ols("peak_decel ~ v_entry + depth_onset", h).fit().resid
trait = h.groupby("nfl_id").res.agg(["mean","count"]).reset_index().rename(columns={"mean":"trait"}); trait = trait[trait["count"]>=15]
role = sp.groupby("nfl_id").agg(slot=("lined_up_position", lambda v: np.mean(v=="SLOT_WR")),
        deep=("route_ran", lambda v: np.mean(np.isin(v, ["GO","POST","CORNER"]))), sep=("separation_at_pass_forward","mean"),
        team=("team_abbr", lambda v: v.mode()[0])).reset_index()
T = trait.merge(role, on="nfl_id").merge(go[["nfl_id","g_max"]], on="nfl_id", how="left")
print("  raw:", round(spearmanr(T.trait, T.sep).statistic,3), " n=", len(T))
for f in ["sep ~ trait", "sep ~ trait + slot + deep", "sep ~ trait + slot + deep + g_max"]:
    q = T.dropna(); m = smf.ols(f, q).fit(); print(f"  {f:35s} trait coef={m.params['trait']:+.3f} t={m.tvalues['trait']:+.2f} n={len(q)}")
print("  corr(trait, slot)=%.2f corr(trait, deep)=%.2f" % (spearmanr(T.trait,T.slot).statistic, spearmanr(T.trait,T.deep).statistic))
sp.to_parquet("outputs/game_speed.parquet"); C.to_csv("outputs/carryover_speed.csv", index=False)
