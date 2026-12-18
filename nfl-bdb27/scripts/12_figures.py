"""Static figures for the writeup (light surface, validated slots 1-3, direct labels)."""
import sys, polars as pl, pandas as pd, numpy as np, statsmodels.formula.api as smf
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from scipy.stats import spearmanr
sys.path.insert(0, "scripts"); from brake import brake_event, smooth
D = "data/raw/nfl-big-data-bowl-2027"; OUT = "figures"
SURF, INK, INK2, GRID = "#ffffff", "#191919", "#666666", "#e6e6e6"
COL = {"top speed": "#257de0", "burst": "#f47230", "brakes": "#00b894"}
LABEL = {"top speed": "Top speed", "burst": "Burst", "brakes": "Brakes"}
plt.rcParams.update({"figure.facecolor": SURF, "axes.facecolor": SURF, "axes.edgecolor": INK2, "axes.labelcolor": INK2,
    "xtick.color": INK2, "ytick.color": INK2, "text.color": INK, "font.size": 10, "axes.titlesize": 11, "axes.titleweight": "bold",
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True})
def save(fig, name): fig.savefig(f"{OUT}/{name}.png", dpi=200, bbox_inches="tight"); plt.close(fig); print("saved", name)
cr = pd.read_csv(f"{D}/combine_results.csv", na_values="NA"); cr = cr[cr.combine_position=="WR"]

# ---------- Fig 1: anatomy of a stop, Combine curl vs game hitch (same player) ----------
PID, NAME = 56042, "Puka Nacua"
ct = (pl.scan_csv(f"{D}/combine_tracking.csv", infer_schema_length=50000)
      .filter((pl.col("nfl_id")==PID) & (pl.col("drill_name")=="CURL_ROUTE_RIGHT") & (pl.col("entity_type")=="PLAYER")).sort("attempt","time").collect())
s_c = ct.filter(pl.col("attempt")==ct["attempt"][0])["s"].to_numpy()
gb = pd.read_parquet("outputs/game_brakes.parquet"); hp = gb[(gb.nfl_id==PID)&(gb.route_ran=="HITCH")]
pick = hp.iloc[(hp.mean_decel - hp.mean_decel.median()).abs().argsort().iloc[0]]
yr = 2023 if str(pick.game_id).startswith("2023") or str(pick.game_id).startswith("20240") else 2024
frames = None
for y in (2023, 2024, 2025):
    f = (pl.scan_csv(f"{D}/game_tracking_{y}.csv", infer_schema_length=50000, null_values="NA")
         .filter((pl.col("game_id")==int(pick.game_id)) & (pl.col("play_id")==int(pick.play_id)) & (pl.col("nfl_id")==PID)).sort("time").collect())
    if len(f): frames = f; break
ev = frames["event"].to_list(); i0 = ev.index("ball_snap"); pf = next((i for i,e in enumerate(ev) if e=="pass_forward"), i0+30)
s_g = frames["s"].to_numpy()[i0:min(len(ev), pf+8)]
fig, axes = plt.subplots(1, 2, figsize=(10, 3.6), sharey=True)
for ax, s, title, tag, soff in [(axes[0], s_c, "At the Combine: curl route drill", "drill start", (8, -16)), (axes[1], s_g, "On Sunday: hitch route", "snap", (12, 30))]:
    sm = smooth(s); b = brake_event(s); t = np.arange(len(s))*0.1
    ax.plot(t, sm, color=INK, lw=2)
    a, z = b["onset_idx"]*0.1, b["min_idx"]*0.1
    ax.axvspan(a, z, color=COL["brakes"], alpha=0.18, lw=0)
    ax.plot([a, z], [sm[b["onset_idx"]], sm[b["min_idx"]]], "o", color=COL["brakes"], ms=8, mec=SURF, mew=2)
    ax.annotate(f"entry {b['v_entry']:.1f} yd/s", (a, sm[b["onset_idx"]]), xytext=(-8, 8), textcoords="offset points", ha="right", color=INK, fontsize=9)
    ax.annotate(f"stop {b['v_min']:.1f} yd/s", (z, sm[b["min_idx"]]), xytext=soff, textcoords="offset points", ha="left", color=INK, fontsize=9,
                arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
    ax.set_xlim(-0.1, t[-1] + 0.9)
    ax.text(z + 0.08, 7.55, f"← brake window: {b['brake_time']:.1f} s,\n   {b['mean_decel']:.1f} yd/s² average", ha="left", va="center", fontsize=9, color=INK)
    ax.set_title(title, loc="left"); ax.set_xlabel(f"seconds since {tag}")
axes[0].set_ylabel("speed (yd/s)"); axes[0].set_ylim(0, 8.3)
fig.suptitle(f"One receiver, one skill, two settings ({NAME})", x=0.01, ha="left", fontsize=12, fontweight="bold", y=1.03)
save(fig, "fig1_anatomy")

# ---------- Fig 2: carryover scatter, three traits ----------
C = pd.read_csv("outputs/carryover_speed.csv")
cb = pd.read_parquet("outputs/combine_brakes.parquet"); cb = cb[cb.drill.isin(["CURL_ROUTE_RIGHT","COMEBACK_ROUTE_RIGHT"])].merge(cr[["nfl_id","combine_weight"]], on="nfl_id")
cb["res"] = np.nan
for d, q in cb.groupby("drill"): cb.loc[q.index,"res"] = smf.ols("mean_decel ~ v_entry + combine_weight", q).fit().resid
h = gb[gb.route_ran=="HITCH"].merge(cr[["nfl_id","combine_weight"]], on="nfl_id")
h["brake"] = smf.ols("mean_decel ~ v_entry + depth_onset + combine_weight", h).fit().resid
hp_ = h.groupby("nfl_id").brake.agg(["mean","size"]); hp_ = hp_[hp_["size"]>=15]["mean"]
B = pd.concat([cb.groupby("nfl_id").res.mean().rename("c"), hp_.rename("g")], axis=1).dropna()
pairs = {"top speed": (C.c_max, C.g_max, "Combine 40: max speed", "Game GO routes: top speed"),
         "burst": (-C.ten_yd_split, C.g_1s, "Combine 10-yd split (faster →)", "Game GO routes: speed at 1 s"),
         "brakes": (B.c, B.g, "Combine curl/comeback: braking", "Game hitch routes: braking")}
fig, axes = plt.subplots(1, 3, figsize=(11, 3.7))
for ax, (k, (x, y, xl, yl)) in zip(axes, pairs.items()):
    m = pd.concat([x, y], axis=1).dropna(); px, py = m.iloc[:,0].rank(pct=True)*100, m.iloc[:,1].rank(pct=True)*100
    r = spearmanr(m.iloc[:,0], m.iloc[:,1]).statistic
    ax.scatter(px, py, s=40, color=COL[k], edgecolor=SURF, linewidth=1.5, zorder=3)
    ax.plot([0,100],[0,100], color=INK2, lw=1, ls=(0,(3,3)), zorder=2)
    ax.set_xlim(0,102); ax.set_ylim(0,102); ax.set_xticks([0,50,100]); ax.set_yticks([0,50,100])
    ax.set_title(f"{LABEL[k]}: ρ = {r:+.2f}  (n = {len(m)})", loc="left", color=INK)
    ax.set_xlabel(xl + "\n(percentile)"); ax.set_ylabel(yl + " (pct.)" if k=="top speed" else "")
    if k != "top speed": ax.set_ylabel(yl + " (pct.)")
fig.suptitle("The Combine sees top speed. It does not see starting or stopping.", x=0.01, ha="left", fontsize=12, fontweight="bold", y=1.04)
fig.tight_layout(); save(fig, "fig2_carryover")

# ---------- Fig 3 (hero): worth four games ----------
S = pd.read_csv("outputs/stabilization.csv")
fig, axes = plt.subplots(1, 3, figsize=(11, 3.8), sharey=True)
for ax, k in zip(axes, ["top speed","burst (1s)","brakes"]):
    key = "burst" if k.startswith("burst") else k; q = S[S.trait==k].sort_values("games_median")
    ax.plot(q.games_median, q.r_early_game, color=COL[key], lw=2, marker="o", ms=7, mec=SURF, mew=2, zorder=3)
    ax.plot(q.games_median, q.r_combine, color=INK2, lw=2, ls=(0,(4,3)), zorder=2)
    ax.axhline(0, color=INK2, lw=0.8)
    xe = q.games_median.iloc[-1]
    ax.text(xe, q.r_early_game.iloc[-1]+0.05, "rookie game data", color=INK, ha="right", fontsize=9)
    mid = q.iloc[len(q)//2]; ax.text(mid.games_median, mid.r_combine + 0.05, "entire Combine", color=INK2, ha="left", fontsize=9)
    cross = q[q.r_early_game > q.r_combine].games_median.min()
    ax.axvline(cross, color=COL[key], lw=1, alpha=0.5)
    ax.text(cross+0.2, -0.25, f"passes Combine\nby game {cross:.0f}", color=INK, fontsize=9, va="bottom")
    ax.set_title(LABEL[key], loc="left"); ax.set_xlabel("rookie regular-season games played")
    ax.set_ylim(-0.32, 0.85); ax.set_xlim(0, 18)
axes[0].set_ylabel("predicts rest-of-career trait (ρ)")
fig.suptitle("Worth four games: for top speed, the Combine buys about four games. For burst and brakes, less than one.",
             x=0.01, ha="left", fontsize=12, fontweight="bold", y=1.04)
fig.tight_layout(); save(fig, "fig3_worth_four_games")

# ---------- Fig 4: separation vs braking, man vs zone ----------
g = gb[(gb.route_ran=="HITCH")].dropna(subset=["separation_at_pass_forward","team_coverage_man_zone","cushion","throw_t"]).copy()
g = g[g.team_coverage_man_zone.isin(["MAN_COVERAGE","ZONE_COVERAGE"])]
g["bin"] = pd.qcut(g.peak_decel, 5, labels=False)
fig, ax = plt.subplots(figsize=(6.2, 3.8))
for cov, col, lab in [("MAN_COVERAGE", COL["top speed"], "vs man"), ("ZONE_COVERAGE", COL["burst"], "vs zone")]:
    q = g[g.team_coverage_man_zone==cov].groupby("bin").agg(x=("peak_decel","median"), m=("separation_at_pass_forward","mean"),
            se=("separation_at_pass_forward", lambda v: v.std()/np.sqrt(len(v))), n=("peak_decel","size"))
    ax.fill_between(q.x, q.m-1.96*q.se, q.m+1.96*q.se, color=col, alpha=0.15, lw=0)
    ax.plot(q.x, q.m, color=col, lw=2, marker="o", ms=7, mec=SURF, mew=2)
    ax.text(q.x.iloc[-1]+0.1, q.m.iloc[-1], f"{lab} (n={int(q.n.sum())})", color=INK, va="center", fontsize=9)
ax.set_xlabel("peak deceleration on the stop (yd/s², quintile medians)"); ax.set_ylabel("separation at throw (yd)")
ax.set_title("Hitch routes vs zone: the hardest stops come with the least separation", loc="left")
ax.set_xlim(None, ax.get_xlim()[1]+1.0)
save(fig, "fig4_coverage")

# ---------- Fig 5: thesis-false world ----------
rng = np.random.default_rng(2027); LINK = 0.66
P = {"burst": (0.50, 0.83, 65, -0.03), "brakes": (0.29, 0.60, 57, 0.03)}
fig, axes = plt.subplots(1, 2, figsize=(10, 3.4), sharey=True)
for ax, (k, (rc, rg, n, obs)) in zip(axes, P.items()):
    L = np.linalg.cholesky([[1,LINK],[LINK,1]]); sims = []
    for _ in range(10000):
        T = rng.normal(size=(n,2)) @ L.T
        c = np.sqrt(rc)*T[:,0] + np.sqrt(1-rc)*rng.normal(size=n); gg = np.sqrt(rg)*T[:,1] + np.sqrt(1-rg)*rng.normal(size=n)
        sims.append(spearmanr(c, gg).statistic)
    sims = np.array(sims); p = (sims <= obs).mean()
    ax.hist(sims, bins=50, color=COL[k], alpha=0.85, edgecolor=SURF, linewidth=0.5)
    ax.axvline(obs, color=INK, lw=2)
    ax.text(obs-0.02, ax.get_ylim()[1]*0.9, f"what we\nobserved\n{obs:+.2f}", ha="right", va="top", fontsize=9, color=INK)
    ax.set_title(f"{LABEL[k]}: P(result this low) < 0.001" if p < 0.001 else f"{LABEL[k]}: P(result this low) = {p:.3f}", loc="left")
    ax.set_xlabel("Combine → game carryover (ρ), 10,000 simulated draft classes"); ax.set_xlim(-0.5, 0.9)
axes[0].set_ylabel("simulations")
fig.suptitle("A world where the Combine could see sudden (as well as it sees speed): our data would almost never happen there",
             x=0.01, ha="left", fontsize=12, fontweight="bold", y=1.05)
fig.tight_layout(); save(fig, "fig5_counterfactual")
