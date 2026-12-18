"""How many early-career routes until game data predicts a WR's rest-of-career trait better than the combine?"""
import polars as pl, pandas as pd, numpy as np, statsmodels.formula.api as smf
from scipy.stats import spearmanr
D = "data/raw/nfl-big-data-bowl-2027"
cr = pl.read_csv(f"{D}/combine_results.csv", null_values="NA", infer_schema_length=10000).filter(pl.col("combine_position")=="WR").with_columns(
    [pl.col(c).cast(pl.Float64, strict=False) for c in ["forty","ten_yd_split"]]).to_pandas()
# combine features
cb = pd.read_parquet("outputs/combine_brakes.parquet"); cb = cb[cb.drill.isin(["CURL_ROUTE_RIGHT","COMEBACK_ROUTE_RIGHT"])].merge(cr[["nfl_id","combine_weight"]], on="nfl_id")
cb["res"] = np.nan
for d, q in cb.groupby("drill"): cb.loc[q.index, "res"] = smf.ols("mean_decel ~ v_entry + combine_weight", q).fit().resid
cmb = cb.groupby("nfl_id").res.mean().rename("cmb_brake").reset_index()
c40 = pd.read_csv("outputs/carryover_speed.csv")[["nfl_id","c_max","c_1s"]]
comb = cr[["nfl_id","forty","ten_yd_split","combine_weight"]].merge(cmb, on="nfl_id", how="left").merge(c40, on="nfl_id", how="left")
# game per-route traits, chronological
sp = pd.read_parquet("outputs/game_speed.parquet"); go = sp[sp.route_ran=="GO"][["nfl_id","game_id","play_id","play_max","s_at_1s"]].dropna()
gb = pd.read_parquet("outputs/game_brakes.parquet"); h = gb[gb.route_ran=="HITCH"].merge(cr[["nfl_id","combine_weight"]], on="nfl_id")
h["brake"] = smf.ols("mean_decel ~ v_entry + depth_onset + combine_weight", h).fit().resid
TRAITS = {"top speed": (go, "play_max", "c_max", +1), "burst (1s)": (go, "s_at_1s", "ten_yd_split", -1), "brakes": (h, "brake", "cmb_brake", +1)}
NS = [3, 5, 10, 15, 20, 30, 40, 60]
rows = []
for name, (df, y, cfeat, sign) in TRAITS.items():
    df = df.sort_values(["nfl_id","game_id","play_id"]).copy(); df["k"] = df.groupby("nfl_id").cumcount()
    tot = df.groupby("nfl_id").size()
    games_to = df.assign(g=df.groupby("nfl_id").game_id.transform(lambda v: pd.factorize(v)[0] + 1))
    for N in NS:
        elig = tot[tot >= N + 20].index                     # need >=20 holdout routes
        d = df[df.nfl_id.isin(elig)]
        early = d[d.k < N].groupby("nfl_id")[y].mean(); late = d[d.k >= N].groupby("nfl_id")[y].mean()
        r_game = spearmanr(early, late.loc[early.index]).statistic
        cm = comb.set_index("nfl_id")[cfeat].reindex(early.index).dropna()
        r_comb = sign * spearmanr(cm, late.loc[cm.index]).statistic if len(cm) > 10 else np.nan
        gN = games_to[(games_to.nfl_id.isin(elig)) & (games_to.k == N - 1)].g.median()
        rows.append(dict(trait=name, N_routes=N, games_median=gN, players=len(early), r_early_game=round(r_game,3), r_combine=round(r_comb,3), n_combine=len(cm)))
R = pd.DataFrame(rows); print(R.to_string(index=False)); R.to_csv("outputs/stabilization.csv", index=False)
# routes per game for context
for name, (df, y, _, _) in TRAITS.items():
    pg = df.groupby(["nfl_id","game_id"]).size().groupby("nfl_id").mean(); print(f"{name}: median {pg.median():.1f} such routes per game played")
