"""Trait-only misread board: rookies 2023-2025, first 6 regular-season games vs Combine.
Percentiles are computed within the same set of players for both sides, per trait."""
import pandas as pd, numpy as np, statsmodels.formula.api as smf
D = "data/raw/nfl-big-data-bowl-2027"; K = 6
T = pd.read_csv("outputs/leaderboard_all.csv")          # from 09: early-game traits + combine metrics
c40 = pd.read_csv("outputs/carryover_speed.csv")[["nfl_id","c_max"]]
# recompute early top speed with the same rules as 09 (g_top already there), attach combine tracking max
T = T.merge(c40, on="nfl_id", how="left")
TRAITS = {"top speed": ("c_max", False, "g_top"), "burst": ("ten_yd_split", True, "g_burst"), "brakes": ("cmb_brake", False, "g_brake")}
rows, summ = [], []
for name, (cc, inv, gc) in TRAITS.items():
    q = T.dropna(subset=[cc, gc]).copy()
    q["combine_pct"] = ((-q[cc]) if inv else q[cc]).rank(pct=True)*100
    q["game_pct"] = q[gc].rank(pct=True)*100
    q["gap"] = q.game_pct - q.combine_pct
    summ.append(dict(trait=name, players=len(q), median_abs_gap=round(q.gap.abs().median(),1), share_gap_over_30=round((q.gap.abs()>30).mean()*100,1),
                     spearman=round(q[["combine_pct","game_pct"]].corr(method="spearman").iloc[0,1],2)))
    q["trait"] = name; rows.append(q)
S = pd.DataFrame(summ); print("=== How badly does the Combine misplace rookies? (first 6 games, 2023-2025 classes) ==="); print(S.to_string(index=False))
B = pd.concat(rows)
cols = ["trait","display_name","draft_year","draft_overall_pick","combine_pct","game_pct","gap","n_go","n_hitch"]
for name in ["burst","brakes"]:
    q = B[B.trait==name]
    print(f"\n--- {name}: Combine UNDER-rated (game >> combine) ---"); print(q.nlargest(6,"gap")[cols].round(0).to_string(index=False))
    print(f"--- {name}: Combine OVER-rated (combine >> game) ---"); print(q.nsmallest(6,"gap")[cols].round(0).to_string(index=False))
B[cols].to_csv("outputs/misread_board.csv", index=False); S.to_csv("outputs/misread_summary.csv", index=False)
