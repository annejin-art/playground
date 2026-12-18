# ---
# jupyter:
#   jupytext:
#     formats: ipynb,py:percent
#   kernelspec:
#     display_name: Python 3
#     language: python
#     name: python3
# ---

# %% [markdown]
# # Worth Four Games: What the Combine Sees in Receivers, and What It Misses
#
# NFL Big Data Bowl 2027 companion notebook. It reproduces every number, table and figure in the writeup
# from the raw competition files, in one pass.
#
# **Scope.** Wide receivers only (combine_position == WR). Game data is regular season only.
#
# **Three traits, measured the same way at the Combine and on Sundays**
#
# | Trait | Combine | Game |
# |---|---|---|
# | Top speed | max speed in the 40-yard dash (tracking) | 90th percentile of per-snap max speed on GO routes |
# | Burst | official 10-yard split (also: tracking speed 1.0 s after start) | median speed 1.0 s after the snap on GO routes |
# | Brakes | first major stop in the curl and comeback drills | first major stop on HITCH routes |
#
# A stop is the first time speed falls at least 40% below its running max (max at least 3 yd/s). The stop is
# scored by mean deceleration over the brake window, residualized on entry speed and body weight (plus route
# depth in games). Signed deceleration is derived from speed, because the provided `a` column is an unsigned
# magnitude.

# %%
import os, json, warnings
import numpy as np, pandas as pd, polars as pl
import statsmodels.formula.api as smf
from scipy.stats import spearmanr
import matplotlib; import matplotlib.pyplot as plt
warnings.filterwarnings("ignore")
RNG = np.random.default_rng(2027)

D = "/kaggle/input/nfl-big-data-bowl-2027"
if not os.path.exists(D):
    D = os.environ.get("BDB27_DATA", "../data/raw/nfl-big-data-bowl-2027")
FIG = "figures"; os.makedirs(FIG, exist_ok=True)
NUM = {}   # every number quoted in the writeup lands here

def rho(a, b):
    m = pd.concat([pd.Series(a), pd.Series(b)], axis=1).dropna()
    r = spearmanr(m.iloc[:, 0], m.iloc[:, 1])
    return float(r.statistic), float(r.pvalue), len(m)

def spearman_brown(r, k=2):
    return k * r / (1 + (k - 1) * r)

def smooth(s, k=3):
    s = np.asarray(s, float)
    if len(s) < k: return s
    return np.convolve(np.pad(s, (k // 2, k // 2), mode="edge"), np.ones(k) / k, mode="valid")

def brake_event(s, min_entry=3.0, drop_frac=0.4):
    """First major stop in a 10 Hz speed trace. Returns dict or None."""
    s = smooth(s)
    if len(s) < 6: return None
    runmax, imax = -1.0, 0
    for i, v in enumerate(s):
        if v > runmax: runmax, imax = v, i
        if runmax >= min_entry and v <= runmax * (1 - drop_frac):
            j = i
            while j + 1 < len(s) and s[j + 1] < s[j]: j += 1
            T = (j - imax) * 0.1
            if T <= 0: return None
            dv = np.diff(s) / 0.1
            return dict(v_entry=s[imax], v_min=s[j], brake_time=T, mean_decel=(s[imax] - s[j]) / T,
                        peak_decel=float(-dv[imax:j].min()), onset_idx=imax, min_idx=j)
    return None

# %% [markdown]
# ## 1. Base tables

# %%
games = pd.read_csv(f"{D}/games.csv")
REG = set(games.loc[games.season_type == "REG", "game_id"])
players = pd.read_csv(f"{D}/players.csv", na_values="NA")
cr = pd.read_csv(f"{D}/combine_results.csv", na_values="NA")
wr = cr[cr.combine_position == "WR"].copy()
for c in ["forty", "ten_yd_split", "three_cone", "short_shuttle"]:
    wr[c] = pd.to_numeric(wr[c], errors="coerce")
WR = wr.nfl_id.tolist()

pp = (pl.scan_csv(f"{D}/player_play.csv", infer_schema_length=50000, null_values="NA")
      .filter(pl.col("route_ran").is_not_null() & pl.col("nfl_id").is_in(WR)
              & (pl.col("play_nullified_by_penalty") == "N") & pl.col("game_id").is_in(list(REG)))
      .select("game_id", "play_id", "nfl_id", "team_abbr", "route_ran", "lined_up_position", "target", "rec_yards",
              "separation_at_pass_forward", "cushion", "team_coverage_man_zone")
      .collect().to_pandas())
for c in ["target", "rec_yards", "separation_at_pass_forward", "cushion"]:
    pp[c] = pd.to_numeric(pp[c], errors="coerce")
pp = pp.merge(games[["game_id", "season", "week"]], on="game_id")
NUM["n_wr"] = len(wr); NUM["n_wr_three_cone"] = int(wr.three_cone.notna().sum())
NUM["n_reg_wr_routes"] = len(pp); NUM["games_non_reg"] = int((games.season_type != "REG").sum())
print(NUM)

# %% [markdown]
# ## 2. Combine features

# %%
ct = (pl.scan_csv(f"{D}/combine_tracking.csv", infer_schema_length=50000)
      .filter((pl.col("entity_type") == "PLAYER") & pl.col("nfl_id").is_in(WR)
              & pl.col("drill_name").is_in(["FORTY_YARD_DASH", "CURL_ROUTE_RIGHT", "COMEBACK_ROUTE_RIGHT"]))
      .select("nfl_id", "drill_name", "attempt", "time", "s").sort("nfl_id", "drill_name", "attempt", "time")
      .collect().to_pandas())

# 40-yard dash: top speed and speed 1.0 s after start, for several start thresholds (robustness)
rows = []
for (pid, att), g in ct[ct.drill_name == "FORTY_YARD_DASH"].groupby(["nfl_id", "attempt"]):
    s = g.s.to_numpy(); r = dict(nfl_id=pid, attempt=att, c_top=s.max())
    for th in (0.5, 1.0, 2.0):
        idx = np.argmax(s > th) if (s > th).any() else None
        r[f"c_burst_{th}"] = s[idx + 10] if idx is not None and idx + 10 < len(s) else np.nan
    rows.append(r)
c40 = pd.DataFrame(rows)

# curl and comeback drills: first major stop
rows = []
for (pid, drill, att), g in ct[ct.drill_name != "FORTY_YARD_DASH"].groupby(["nfl_id", "drill_name", "attempt"]):
    b = brake_event(g.s.to_numpy())
    if b: rows.append(dict(nfl_id=pid, drill=drill, attempt=att, **{k: v for k, v in b.items() if not k.endswith("idx")}))
cb = pd.DataFrame(rows).merge(wr[["nfl_id", "combine_weight"]], on="nfl_id")
cb["res"] = np.nan
for d, q in cb.groupby("drill"):
    cb.loc[q.index, "res"] = smf.ols("mean_decel ~ v_entry + combine_weight", q).fit().resid

comb = (wr[["nfl_id", "forty", "ten_yd_split", "combine_weight"]]
        .merge(c40.groupby("nfl_id").agg(c_top=("c_top", "max"), c_burst=("c_burst_0.5", "mean"),
                                         c_burst_1=("c_burst_1.0", "mean"), c_burst_2=("c_burst_2.0", "mean")).reset_index(),
               on="nfl_id", how="left")
        .merge(cb.groupby("nfl_id").res.mean().rename("c_brake").reset_index(), on="nfl_id", how="left"))
comb["c_10yd_fast"] = -comb.ten_yd_split          # higher = faster, so every Combine score points the same way

# Combine reliability of the score used: two 40 attempts; curl vs comeback for brakes
a2 = c40.sort_values(["nfl_id", "attempt"]).assign(k=lambda d: d.groupby("nfl_id").cumcount())
def two_trial(col):
    t = a2.pivot(index="nfl_id", columns="k", values=col)
    return rho(t[0], t[1])[0]
pv = cb.groupby(["nfl_id", "drill"]).res.mean().unstack()
REL_C = {"top": spearman_brown(two_trial("c_top")), "burst_tracking": spearman_brown(two_trial("c_burst_0.5")),
         "brakes": spearman_brown(rho(pv.iloc[:, 0], pv.iloc[:, 1])[0])}
NUM["combine_single_trial"] = {"top": two_trial("c_top"), "burst_tracking": two_trial("c_burst_0.5"),
                               "brakes_curl_vs_comeback": rho(pv.iloc[:, 0], pv.iloc[:, 1])[0]}
NUM["combine_reliability_of_score"] = REL_C
print(json.dumps(NUM["combine_single_trial"], indent=1), json.dumps(REL_C, indent=1))

# %% [markdown]
# ## 3. Game features (one pass over the tracking files)

# %%
STOP_ROUTES = ["HITCH", "OUT", "IN", "SLANT", "CORNER", "POST"]
keys = pl.from_pandas(pp[["game_id", "play_id", "nfl_id"]])
out = []
for yr in (2023, 2024, 2025):
    t = (pl.scan_csv(f"{D}/game_tracking_{yr}.csv", infer_schema_length=50000, null_values="NA")
         .join(keys.lazy(), on=["game_id", "play_id", "nfl_id"], how="semi")
         .select("game_id", "play_id", "nfl_id", "time", "s", "x", "y", "event")
         .sort("game_id", "play_id", "nfl_id", "time").collect().to_pandas())
    for (gid, pid, nid), f in t.groupby(["game_id", "play_id", "nfl_id"], sort=False):
        ev = f.event.tolist()
        if "ball_snap" not in ev: continue
        s, xs, ys = f.s.to_numpy(), f.x.to_numpy(), f.y.to_numpy(); i0 = ev.index("ball_snap")
        pf = next((i for i, e in enumerate(ev) if e in ("pass_forward", "pass_shovel")), None)
        w = s[i0:i0 + 41]
        r = dict(game_id=gid, play_id=pid, nfl_id=nid, play_max=w.max(),
                 s_at_1s=w[10] if len(w) > 10 else np.nan,
                 throw_t=(pf - i0) * 0.1 if pf is not None else np.nan)
        b = brake_event(s[i0:min(len(s), pf + 3) if pf is not None else i0 + 40])
        if b:
            r.update({k: v for k, v in b.items() if not k.endswith("idx")})
            r["depth_onset"] = abs(xs[i0 + b["onset_idx"]] - xs[i0]); r["lat_onset"] = abs(ys[i0 + b["onset_idx"]] - ys[i0])
            r["brake_onset_t"] = b["onset_idx"] * 0.1
        out.append(r)
    print(yr, len(out))
G = pd.DataFrame(out).merge(pp, on=["game_id", "play_id", "nfl_id"]).merge(wr[["nfl_id", "combine_weight"]], on="nfl_id")
G = G.sort_values(["nfl_id", "season", "week", "play_id"]).reset_index(drop=True)
go = G[G.route_ran == "GO"].dropna(subset=["play_max", "s_at_1s"]).copy()
hitch = G[(G.route_ran == "HITCH") & G.mean_decel.notna()].copy()
hitch["brake"] = smf.ols("mean_decel ~ v_entry + depth_onset + combine_weight", hitch).fit().resid
NUM["n_go_snaps"], NUM["n_hitch_stops"] = len(go), len(hitch)
print(NUM["n_go_snaps"], NUM["n_hitch_stops"])

# %% [markdown]
# ## 4. Player-level traits and game reliability

# %%
TRAIT = {  # name: (snap table, column, aggregator, min snaps, Combine column)
    "top":    (go, "play_max", lambda v: np.percentile(v, 90), 10, "c_top"),
    "burst":  (go, "s_at_1s", np.median, 10, "c_10yd_fast"),
    "brakes": (hitch, "brake", np.mean, 15, "c_brake"),
}
def player_trait(df, y, f, minn):
    n = df.groupby("nfl_id")[y].transform("size")
    return df[n >= minn].groupby("nfl_id")[y].agg(f)
def split_half(df, y, f, minn):
    d = df[df.groupby("nfl_id")[y].transform("size") >= minn].copy()
    d["half"] = d.groupby("nfl_id").cumcount() % 2
    t = d.groupby(["nfl_id", "half"])[y].agg(f).unstack().dropna()
    return spearman_brown(rho(t[0], t[1])[0]), len(t)
REL_G, GAME = {}, {}
for k, (df, y, f, mn, _) in TRAIT.items():
    REL_G[k], n = split_half(df, y, f, mn); GAME[k] = player_trait(df, y, f, mn)
NUM["game_reliability"] = REL_G
print(REL_G)

# %% [markdown]
# ## 5. Carryover: does the Combine see each trait? (Table 1, Fig 2)

# %%
cm = comb.set_index("nfl_id")
T1 = []
for k, (df, y, f, mn, cc) in TRAIT.items():
    r, p, n = rho(cm[cc], GAME[k])
    T1.append(dict(trait=k, combine_measure=cc, carryover=r, p=p, n=n, game_reliability=REL_G[k]))
# secondary Combine measures
for k, cc in [("burst", "c_burst"), ("burst", "c_burst_1"), ("burst", "c_burst_2"), ("top", "forty")]:
    r, p, n = rho(-cm[cc] if cc == "forty" else cm[cc], GAME[k])
    T1.append(dict(trait=k, combine_measure=cc, carryover=r, p=p, n=n, game_reliability=REL_G[k]))
T1 = pd.DataFrame(T1); NUM["carryover"] = T1.to_dict("records")
T1.round(3)

# %% [markdown]
# Robustness: the tracking burst measure gives the same answer whatever speed threshold marks the start
# (rows `c_burst`, `c_burst_1`, `c_burst_2`).

# %% [markdown]
# ## 6. Worth four games: early rookie data vs the Combine (Fig 3)

# %%
SNAP_COL = {"top": "play_max", "burst": "s_at_1s", "brakes": "brake"}
NS = [3, 5, 10, 15, 20, 30, 40, 60]
rows = []
for k, (df, y, f, mn, cc) in TRAIT.items():
    d = df.copy(); d["k"] = d.groupby("nfl_id").cumcount()
    d["gnum"] = d.groupby("nfl_id").game_id.transform(lambda v: pd.factorize(v)[0] + 1)
    tot = d.groupby("nfl_id").size()
    for N in NS:
        e_ids = tot[tot >= N + 20].index; q = d[d.nfl_id.isin(e_ids)]
        early = q[q.k < N].groupby("nfl_id")[y].mean(); late = q[q.k >= N].groupby("nfl_id")[y].mean()
        rows.append(dict(trait=k, N=N, games=q[q.k == N - 1].gnum.median(), players=len(early),
                         r_game=rho(early, late)[0], r_combine=rho(cm[cc].reindex(early.index), late)[0]))
STAB = pd.DataFrame(rows)
CROSS = {k: float(STAB[(STAB.trait == k) & (STAB.r_game > STAB.r_combine)].games.min()) for k in TRAIT}
NUM["stabilization"] = STAB.to_dict("records"); NUM["crossover_game"] = CROSS
print(CROSS); STAB.round(3)

# %% [markdown]
# ## 7. Counterfactual worlds (Fig 5)
#
# * **W1 placebo world.** Player identity is shuffled within route type, so no individual traits exist.
#   Our early-vs-late method must then find nothing.
# * **W2 infinite-reps world.** Carryover corrected for measurement noise on both sides.
# * **W3 thesis-false world.** Burst and brakes carry over as strongly as top speed does (true-score link),
#   measured with the Combine's actual reliability. How often would we see carryover as low as we did?
#   For burst, W2/W3 use the tracking burst measure because its reliability can be estimated
#   (the official 10-yard split records one value per player).

# %%
def early_late(df, y, N=10):
    d = df.copy(); d["k"] = d.groupby("nfl_id").cumcount(); d = d[d.groupby("nfl_id")[y].transform("size") >= N + 20]
    return rho(d[d.k < N].groupby("nfl_id")[y].mean(), d[d.k >= N].groupby("nfl_id")[y].mean())[0]
W1 = {}
for k, (df, y, f, mn, cc) in TRAIT.items():
    sims = []
    for _ in range(200):
        d = df.copy(); d[y] = RNG.permutation(d[y].values); sims.append(early_late(d, y))
    W1[k] = dict(real=early_late(df, y), placebo_lo=float(np.percentile(sims, 2.5)), placebo_hi=float(np.percentile(sims, 97.5)))
W2 = {}
pairs_w = {"top": ("c_top", REL_C["top"]), "burst": ("c_burst", REL_C["burst_tracking"]), "brakes": ("c_brake", REL_C["brakes"])}
for k, (cc, rc) in pairs_w.items():
    J = pd.concat([cm[cc], GAME[k]], axis=1, join="inner").dropna(); J.columns = ["c", "g"]
    r = rho(J.c, J.g)[0]; ceil = np.sqrt(rc * REL_G[k]); boots = []
    for _ in range(2000):
        s = J.sample(len(J), replace=True, random_state=int(RNG.integers(1e9))); boots.append(rho(s.c, s.g)[0] / ceil)
    W2[k] = dict(observed=r, n=len(J), ceiling=float(ceil), link=float(r / ceil),
                 ci_lo=float(np.percentile(boots, 2.5)), ci_hi=float(np.percentile(boots, 97.5)))
LINK = W2["top"]["link"]
def sim_world(n, rc, rg, link, reps):
    L = np.linalg.cholesky([[1, link], [link, 1]]); out = np.empty(reps)
    for i in range(reps):
        T = RNG.normal(size=(n, 2)) @ L.T
        c = np.sqrt(rc) * T[:, 0] + np.sqrt(1 - rc) * RNG.normal(size=n)
        g = np.sqrt(rg) * T[:, 1] + np.sqrt(1 - rg) * RNG.normal(size=n)
        out[i] = spearmanr(c, g).statistic
    return out
W3, W3_SIMS = {}, {}
for k in ["burst", "brakes"]:
    cc, rc = pairs_w[k]; n = W2[k]["n"]; obs = W2[k]["observed"]
    sims = sim_world(n, rc, REL_G[k], LINK, 10000); W3_SIMS[k] = (sims, obs)
    W3[k] = dict(link_assumed=LINK, expected=float(np.median(sims)), observed=obs, p_this_low=float((sims <= obs).mean()))
NUM["W1"], NUM["W2"], NUM["W3"] = W1, W2, W3
print(json.dumps({"W1": W1, "W2": W2, "W3": W3}, indent=1))

# %% [markdown]
# ## 8. Misread board: rookies' first six games vs the Combine (Table 2)
#
# Percentiles are computed on the same players for both sides, trait by trait. Names are listed only for
# well-sampled players. This is a board of traits, not of value.

# %%
K = 6
rk = pp.merge(players[["nfl_id", "display_name", "draft_year", "draft_overall_pick"]], on="nfl_id")
rk = rk[rk.season == rk.draft_year]
gorder = rk[["nfl_id", "game_id", "week"]].drop_duplicates().sort_values(["nfl_id", "week"])
gorder["gnum"] = gorder.groupby("nfl_id").cumcount() + 1
first = set(map(tuple, gorder.loc[gorder.gnum <= K, ["nfl_id", "game_id"]].values))
inK = lambda d: d[[(a, b) in first for a, b in zip(d.nfl_id, d.game_id)]]
early = pd.concat([inK(go).groupby("nfl_id").agg(top=("play_max", lambda v: np.percentile(v, 90)), burst=("s_at_1s", "median"), n_go=("s_at_1s", "size")),
                   inK(hitch).groupby("nfl_id").agg(brakes=("brake", "mean"), n_hitch=("brake", "size"))], axis=1)
early.loc[early.n_go < 6, ["top", "burst"]] = np.nan; early.loc[early.n_hitch.fillna(0) < 4, "brakes"] = np.nan
BOARD, SUMM = [], []
for k, (df, y, f, mn, cc) in TRAIT.items():
    q = pd.concat([cm[cc].rename("c"), early[k].rename("g"), early[["n_go", "n_hitch"]]], axis=1, join="inner").dropna(subset=["c", "g"])
    q["combine_pct"] = q.c.rank(pct=True) * 100; q["game_pct"] = q.g.rank(pct=True) * 100; q["gap"] = q.game_pct - q.combine_pct
    SUMM.append(dict(trait=k, players=len(q), share_off_by_30=float((q.gap.abs() > 30).mean()), random_expectation=0.49,
                     median_abs_gap=float(q.gap.abs().median())))
    BOARD.append(q.assign(trait=k).reset_index())
BOARD = pd.concat(BOARD).merge(players[["nfl_id", "display_name", "draft_year", "draft_overall_pick"]], on="nfl_id")
NUM["misread_summary"] = SUMM
print(pd.DataFrame(SUMM).round(3))
for k, col, mn in [("burst", "n_go", 15), ("brakes", "n_hitch", 8)]:
    q = BOARD[(BOARD.trait == k) & (BOARD[col] >= mn)]
    show = pd.concat([q.nlargest(4, "gap"), q.nsmallest(4, "gap")])[["display_name", "draft_year", "draft_overall_pick", "combine_pct", "game_pct", "gap"]]
    print(f"\n{k}: under-rated (top) and over-rated (bottom) by the Combine"); print(show.round(0).to_string(index=False))

# %% [markdown]
# ## 9. More sudden is not simply better (Fig 4)

# %%
H = hitch.dropna(subset=["separation_at_pass_forward", "cushion", "throw_t"])
H = H[H.team_coverage_man_zone.isin(["MAN_COVERAGE", "ZONE_COVERAGE"])].copy(); H["zone"] = (H.team_coverage_man_zone == "ZONE_COVERAGE").astype(int)
f_base = "separation_at_pass_forward ~ peak_decel + v_entry + cushion + throw_t + depth_onset + C(nfl_id)"
COV = {}
for z in (1, 0):
    m = smf.ols(f_base, H[H.zone == z]).fit(); COV["zone" if z else "man"] = dict(coef=m.params["peak_decel"], t=m.tvalues["peak_decel"], n=int(m.nobs))
mi = smf.ols(f_base.replace("peak_decel +", "peak_decel * zone +"), H).fit()
COV["interaction_t"] = float(mi.tvalues["peak_decel:zone"])
# habitual style from other snaps (leave-one-out, between players): reverse-causality check
for z in (1, 0):
    q = H[H.zone == z].copy(); g = q.groupby("nfl_id").peak_decel
    q["loo"] = (g.transform("sum") - q.peak_decel) / (g.transform("count") - 1); q = q[g.transform("count") >= 5]
    m = smf.ols("separation_at_pass_forward ~ loo + v_entry + cushion + throw_t + depth_onset", q).fit(cov_type="cluster", cov_kwds={"groups": q.nfl_id})
    COV[("zone" if z else "man") + "_habitual_t"] = float(m.tvalues["loo"])
# player trait vs overall separation, with role and team-season controls (QB is not identified in the data;
# team-season absorbs most of it)
S = G.dropna(subset=["separation_at_pass_forward"]).copy(); S["team_season"] = S.team_abbr + S.season.astype(str)
S["sep_res"] = smf.ols("separation_at_pass_forward ~ C(route_ran) + C(team_season)", S).fit().resid
role = S.groupby("nfl_id").agg(sep=("separation_at_pass_forward", "mean"), sep_res=("sep_res", "mean"),
                               slot=("lined_up_position", lambda v: np.mean(v == "SLOT_WR")),
                               deep=("route_ran", lambda v: np.mean(np.isin(v, ["GO", "POST", "CORNER"]))))
P = role.join(GAME["brakes"].rename("brake_trait"), how="inner").join(GAME["top"].rename("top"), how="left").dropna()
TR = {"n": len(P), "raw_rho": rho(P.brake_trait, P.sep)[0]}
for lab, f in [("role", "sep ~ brake_trait + slot + deep + top"), ("role_team_season", "sep_res ~ brake_trait + slot + deep + top")]:
    m = smf.ols(f, P).fit(); TR[lab + "_t"] = float(m.tvalues["brake_trait"])
NUM["coverage"], NUM["brake_trait_vs_separation"] = COV, TR
print(json.dumps(COV, indent=1, default=float), json.dumps(TR, indent=1))

# %% [markdown]
# ## 10. Figures

# %%
SURF, INK, INK2, GRID = "#ffffff", "#191919", "#666666", "#e6e6e6"
COL = {"top": "#257de0", "burst": "#f47230", "brakes": "#00b894"}     # fixed per trait in every figure
LAB = {"top": "Top speed", "burst": "Burst", "brakes": "Brakes"}
plt.rcParams.update({"figure.facecolor": SURF, "axes.facecolor": SURF, "axes.edgecolor": INK2, "axes.labelcolor": INK2,
    "xtick.color": INK2, "ytick.color": INK2, "text.color": INK, "font.size": 10, "axes.titlesize": 11, "axes.titleweight": "bold",
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True})
def save(fig, name): fig.savefig(f"{FIG}/{name}.png", dpi=200, bbox_inches="tight"); plt.show()

# Fig 1: one receiver, one skill, two settings
PID = 56042
s_c = ct[(ct.nfl_id == PID) & (ct.drill_name == "CURL_ROUTE_RIGHT")].pipe(lambda d: d[d.attempt == d.attempt.min()]).s.to_numpy()
hp = hitch[hitch.nfl_id == PID]; pick = hp.iloc[(hp.mean_decel - hp.mean_decel.median()).abs().argsort().iloc[0]]
yr = int(games.loc[games.game_id == pick.game_id, "season"].iloc[0])
f_ = (pl.scan_csv(f"{D}/game_tracking_{yr}.csv", infer_schema_length=50000, null_values="NA")
      .filter((pl.col("game_id") == int(pick.game_id)) & (pl.col("play_id") == int(pick.play_id)) & (pl.col("nfl_id") == PID))
      .sort("time").collect().to_pandas())
ev = f_.event.tolist(); i0 = ev.index("ball_snap"); pf = next((i for i, e in enumerate(ev) if e == "pass_forward"), i0 + 30)
s_g = f_.s.to_numpy()[i0:min(len(ev), pf + 8)]
name = players.loc[players.nfl_id == PID, "display_name"].iloc[0]
fig, axes = plt.subplots(1, 2, figsize=(10, 3.6), sharey=True)
for ax, s, title, tag, soff in [(axes[0], s_c, "At the Combine: curl route drill", "drill start", (8, -16)),
                                (axes[1], s_g, "On Sunday: hitch route", "snap", (12, 30))]:
    sm = smooth(s); b = brake_event(s); t = np.arange(len(s)) * 0.1; a_, z_ = b["onset_idx"] * 0.1, b["min_idx"] * 0.1
    ax.plot(t, sm, color=INK, lw=2); ax.axvspan(a_, z_, color=COL["brakes"], alpha=0.18, lw=0)
    ax.plot([a_, z_], [sm[b["onset_idx"]], sm[b["min_idx"]]], "o", color=COL["brakes"], ms=8, mec=SURF, mew=2)
    ax.annotate(f"entry {b['v_entry']:.1f} yd/s", (a_, sm[b["onset_idx"]]), xytext=(-8, 8), textcoords="offset points", ha="right", fontsize=9)
    ax.annotate(f"stop {b['v_min']:.1f} yd/s", (z_, sm[b["min_idx"]]), xytext=soff, textcoords="offset points", ha="left", fontsize=9,
                arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
    ax.text(z_ + 0.08, 7.55, f"← brake window: {b['brake_time']:.1f} s,\n   {b['mean_decel']:.1f} yd/s² average", ha="left", va="center", fontsize=9)
    ax.set_title(title, loc="left"); ax.set_xlabel(f"seconds since {tag}"); ax.set_xlim(-0.1, t[-1] + 0.9)
axes[0].set_ylabel("speed (yd/s)"); axes[0].set_ylim(0, 8.3)
fig.suptitle(f"One receiver, one skill, two settings ({name})", x=0.01, ha="left", fontsize=12, fontweight="bold", y=1.03)
save(fig, "fig1_anatomy")

# %%
# Fig 2: carryover
XL = {"top": "Combine 40: max speed", "burst": "Combine 10-yd split (faster →)", "brakes": "Combine curl/comeback: braking"}
YL = {"top": "Game GO routes: top speed", "burst": "Game GO routes: speed at 1 s", "brakes": "Game hitch routes: braking"}
fig, axes = plt.subplots(1, 3, figsize=(11, 3.7))
for ax, (k, (df, y, f, mn, cc)) in zip(axes, TRAIT.items()):
    m = pd.concat([cm[cc], GAME[k]], axis=1, join="inner").dropna(); r = rho(m.iloc[:, 0], m.iloc[:, 1])[0]
    ax.scatter(m.iloc[:, 0].rank(pct=True) * 100, m.iloc[:, 1].rank(pct=True) * 100, s=40, color=COL[k], edgecolor=SURF, linewidth=1.5, zorder=3)
    ax.plot([0, 100], [0, 100], color=INK2, lw=1, ls=(0, (3, 3)))
    ax.set(xlim=(0, 102), ylim=(0, 102), xticks=[0, 50, 100], yticks=[0, 50, 100])
    ax.set_title(f"{LAB[k]}: ρ = {r:+.2f}  (n = {len(m)})", loc="left")
    ax.set_xlabel(XL[k] + "\n(percentile)"); ax.set_ylabel(YL[k] + " (pct.)")
fig.suptitle("The Combine sees top speed. It does not see starting or stopping.", x=0.01, ha="left", fontsize=12, fontweight="bold", y=1.04)
fig.tight_layout(); save(fig, "fig2_carryover")

# %%
# Fig 3 (hero): worth four games
fig, axes = plt.subplots(1, 3, figsize=(11, 3.8), sharey=True)
for ax, k in zip(axes, TRAIT):
    q = STAB[STAB.trait == k].sort_values("games")
    ax.plot(q.games, q.r_game, color=COL[k], lw=2, marker="o", ms=7, mec=SURF, mew=2, zorder=3)
    ax.plot(q.games, q.r_combine, color=INK2, lw=2, ls=(0, (4, 3))); ax.axhline(0, color=INK2, lw=0.8)
    ax.text(q.games.iloc[-1], q.r_game.iloc[-1] + 0.05, "rookie game data", ha="right", fontsize=9)
    mid = q.iloc[len(q) // 2]; ax.text(mid.games, mid.r_combine + 0.05, "entire Combine", color=INK2, fontsize=9)
    ax.axvline(CROSS[k], color=COL[k], lw=1, alpha=0.5)
    ax.text(CROSS[k] + 0.2, -0.25, f"passes Combine\nby game {CROSS[k]:.0f}", fontsize=9, va="bottom")
    ax.set_title(LAB[k], loc="left"); ax.set_xlabel("rookie regular-season games played"); ax.set(ylim=(-0.32, 0.85), xlim=(0, 18))
axes[0].set_ylabel("predicts rest-of-career trait (ρ)")
fig.suptitle("Worth four games: for top speed, the Combine buys about four games. For burst and brakes, less than one.",
             x=0.01, ha="left", fontsize=12, fontweight="bold", y=1.04)
fig.tight_layout(); save(fig, "fig3_worth_four_games")

# %%
# Fig 4: separation vs braking intensity, man vs zone
H["bin"] = pd.qcut(H.peak_decel, 5, labels=False)
fig, ax = plt.subplots(figsize=(6.2, 3.8))
for z, col, lab in [(0, COL["top"], "vs man"), (1, COL["burst"], "vs zone")]:
    q = H[H.zone == z].groupby("bin").agg(x=("peak_decel", "median"), m=("separation_at_pass_forward", "mean"),
                                          se=("separation_at_pass_forward", lambda v: v.std() / np.sqrt(len(v))), n=("peak_decel", "size"))
    ax.fill_between(q.x, q.m - 1.96 * q.se, q.m + 1.96 * q.se, color=col, alpha=0.15, lw=0)
    ax.plot(q.x, q.m, color=col, lw=2, marker="o", ms=7, mec=SURF, mew=2)
    ax.text(q.x.iloc[-1] + 0.1, q.m.iloc[-1], f"{lab} (n={int(q.n.sum())})", va="center", fontsize=9)
ax.set_xlabel("peak deceleration on the stop (yd/s², quintile medians)"); ax.set_ylabel("separation at throw (yd)")
ax.set_title("Hitch routes vs zone: the hardest stops come with the least separation", loc="left")
ax.set_xlim(None, ax.get_xlim()[1] + 1.0); save(fig, "fig4_coverage")

# %%
# Fig 5: the thesis-false world
fig, axes = plt.subplots(1, 2, figsize=(10, 3.4), sharey=True)
for ax, k in zip(axes, ["burst", "brakes"]):
    sims, obs = W3_SIMS[k]; p = (sims <= obs).mean()
    ax.hist(sims, bins=50, color=COL[k], alpha=0.85, edgecolor=SURF, linewidth=0.5); ax.axvline(obs, color=INK, lw=2)
    ax.text(obs - 0.02, ax.get_ylim()[1] * 0.9, f"what we\nobserved\n{obs:+.2f}", ha="right", va="top", fontsize=9)
    ax.set_title(f"{LAB[k]}: P(result this low) " + ("< 0.001" if p < 0.001 else f"= {p:.3f}"), loc="left")
    ax.set_xlabel("Combine → game carryover (ρ), 10,000 simulated draft classes"); ax.set_xlim(-0.5, 0.9)
axes[0].set_ylabel("simulations")
fig.suptitle("If the Combine saw sudden as well as it sees speed, our burst result would almost never happen; our brakes result, about 1 in 20",
             x=0.01, ha="left", fontsize=12, fontweight="bold", y=1.05)
fig.tight_layout(); save(fig, "fig5_counterfactual")

# %% [markdown]
# ## 11. All quoted numbers

# %%
with open("numbers.json", "w") as fh: json.dump(NUM, fh, indent=1, default=float)
print(json.dumps({k: NUM[k] for k in ["combine_reliability_of_score", "game_reliability", "crossover_game", "W3", "misread_summary",
                                      "coverage", "brake_trait_vs_separation"]}, indent=1, default=float))
