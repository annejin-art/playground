"""Early-season sudden leaderboard (first 6 rookie games) vs Combine, plus validation vs rest-of-rookie-season production."""
import polars as pl, pandas as pd, numpy as np, statsmodels.formula.api as smf
from scipy.stats import spearmanr
D = "data/raw/nfl-big-data-bowl-2027"; K = 6
games = pd.read_csv(f"{D}/games.csv")[["game_id","season","week","season_type"]]
players = pd.read_csv(f"{D}/players.csv", na_values="NA")
cr = pd.read_csv(f"{D}/combine_results.csv", na_values="NA"); cr = cr[cr.combine_position=="WR"]
# combine brake residual (same as before)
cb = pd.read_parquet("outputs/combine_brakes.parquet"); cb = cb[cb.drill.isin(["CURL_ROUTE_RIGHT","COMEBACK_ROUTE_RIGHT"])].merge(cr[["nfl_id","combine_weight"]], on="nfl_id")
cb["res"] = np.nan
for d, q in cb.groupby("drill"): cb.loc[q.index,"res"] = smf.ols("mean_decel ~ v_entry + combine_weight", q).fit().resid
comb = cr[["nfl_id","forty","ten_yd_split","combine_weight"]].merge(cb.groupby("nfl_id").res.mean().rename("cmb_brake").reset_index(), on="nfl_id", how="left")
# all WR regular-season routes -> rookie-season game order
pp = (pl.scan_csv(f"{D}/player_play.csv", infer_schema_length=50000, null_values="NA")
      .filter(pl.col("route_ran").is_not_null() & pl.col("nfl_id").is_in(cr.nfl_id.tolist()) & (pl.col("play_nullified_by_penalty")=="N"))
      .select("game_id","play_id","nfl_id","target","rec_yards","separation_at_pass_forward").collect().to_pandas())
pp = pp.merge(games, on="game_id").merge(players[["nfl_id","draft_year"]], on="nfl_id")
pp = pp[(pp.season_type=="REG") & (pp.season==pp.draft_year)].copy()
gorder = pp[["nfl_id","game_id","week"]].drop_duplicates().sort_values(["nfl_id","week"])
gorder["gnum"] = gorder.groupby("nfl_id").cumcount() + 1
pp = pp.merge(gorder[["nfl_id","game_id","gnum"]], on=["nfl_id","game_id"])
for c in ["target","rec_yards","separation_at_pass_forward"]: pp[c] = pd.to_numeric(pp[c], errors="coerce")
late = pp[pp.gnum > K].groupby("nfl_id").agg(late_routes=("play_id","size"), late_tgt=("target","sum"), late_yds=("rec_yards","sum"), late_sep=("separation_at_pass_forward","mean")).reset_index()
late["late_yprr"] = late.late_yds/late.late_routes; late["late_tprr"] = late.late_tgt/late.late_routes
# early game traits
sp = pd.read_parquet("outputs/game_speed.parquet").merge(gorder[["nfl_id","game_id","gnum"]], on=["nfl_id","game_id"])
go = sp[(sp.route_ran=="GO") & (sp.gnum <= K)].groupby("nfl_id").agg(g_burst=("s_at_1s","median"), g_top=("play_max", lambda v: np.percentile(v,90)), n_go=("s_at_1s","size")).reset_index()
gb = pd.read_parquet("outputs/game_brakes.parquet"); h = gb[gb.route_ran=="HITCH"].merge(cr[["nfl_id","combine_weight"]], on="nfl_id")
h["brake"] = smf.ols("mean_decel ~ v_entry + depth_onset + combine_weight", h).fit().resid
h = h.merge(gorder[["nfl_id","game_id","gnum"]], on=["nfl_id","game_id"])
hb = h[h.gnum <= K].groupby("nfl_id").agg(g_brake=("brake","mean"), n_hitch=("brake","size")).reset_index()
T = (players[["nfl_id","display_name","draft_year","draft_overall_pick"]].merge(comb, on="nfl_id")
     .merge(go, on="nfl_id", how="left").merge(hb, on="nfl_id", how="left").merge(late, on="nfl_id", how="left"))
T.loc[T.n_go < 6, ["g_burst","g_top"]] = np.nan; T.loc[T.n_hitch < 4, "g_brake"] = np.nan
pct = lambda s, inv=False: (-s if inv else s).rank(pct=True) * 100
T["cmb_burst_pct"] = pct(T.ten_yd_split, inv=True); T["cmb_brake_pct"] = pct(T.cmb_brake)
T["g_burst_pct"] = pct(T.g_burst); T["g_brake_pct"] = pct(T.g_brake)
print("=== Validation: early (first 6 games) vs Combine, predicting rest-of-rookie-season production (>=60 late routes) ===")
V = T[T.late_routes >= 60]
for out in ["late_yprr","late_tprr","late_sep"]:
    for x, lab in [("g_burst","early game burst"),("ten_yd_split","combine 10-yd (inv)"),("forty","combine 40 (inv)"),("g_brake","early game brake"),("cmb_brake","combine brake")]:
        q = V.dropna(subset=[x,out]); r = spearmanr(q[x], q[out]); sgn = -1 if x in ("ten_yd_split","forty") else 1
        print(f"  {out:9s} <- {lab:20s} rho={sgn*r.statistic:+.3f} p={r.pvalue:.3f} n={len(q)}")
L = T[(T.draft_year==2025)].dropna(subset=["g_burst_pct","cmb_burst_pct"]).copy()
L["burst_gap"] = L.g_burst_pct - L.cmb_burst_pct; L["brake_gap"] = L.g_brake_pct - L.cmb_brake_pct
cols = ["display_name","draft_overall_pick","cmb_burst_pct","g_burst_pct","burst_gap","cmb_brake_pct","g_brake_pct","brake_gap","n_go","n_hitch","late_yprr"]
print(f"\n=== 2025 class leaderboard (n={len(L)}), sorted by game burst ===")
with pd.option_context("display.width", 250, "display.max_rows", 80): print(L.sort_values("g_burst_pct", ascending=False)[cols].round(1).to_string(index=False))
T.to_csv("outputs/leaderboard_all.csv", index=False)
