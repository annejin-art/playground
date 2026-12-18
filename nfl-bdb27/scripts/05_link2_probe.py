import polars as pl, numpy as np, statsmodels.formula.api as smf
cr = pl.read_csv("data/raw/nfl-big-data-bowl-2027/combine_results.csv", null_values="NA", infer_schema_length=10000).select("nfl_id","combine_weight")
gb = (pl.read_parquet("outputs/game_brakes.parquet").filter(pl.col("route_ran")=="HITCH").join(cr, on="nfl_id")
      .with_columns(stop_to_throw=pl.col("throw_t") - (pl.col("brake_onset_t") + pl.col("brake_time")))
      .drop_nulls(["separation_at_pass_forward","cushion","throw_t","team_coverage_man_zone"]))
s = gb.to_pandas().reset_index(drop=True); s["cushion"]=s.cushion.astype(float)
print("n", len(s)); print(s[["mean_decel","peak_decel","brake_time","speed_shed","v_min","v_entry","stop_to_throw","cushion","separation_at_pass_forward"]].corr(method="spearman").round(2))
base = "separation_at_pass_forward ~ {x} + v_entry + cushion + throw_t + C(nfl_id)"
for cov in ["MAN_COVERAGE","ZONE_COVERAGE"]:
    q = s[s.team_coverage_man_zone==cov]
    for x in ["mean_decel","peak_decel","brake_time","v_min","speed_shed"]:
        m = smf.ols(base.format(x=x), q).fit(); print(f"{cov[:4]} n={len(q)} {x:11s} coef={m.params[x]:+.3f} t={m.tvalues[x]:+.2f}")
m = smf.ols("separation_at_pass_forward ~ mean_decel + stop_to_throw + v_entry + cushion + throw_t + C(nfl_id)", s).fit()
print("with stop_to_throw:", {k: (round(m.params[k],3), round(m.tvalues[k],2)) for k in ["mean_decel","stop_to_throw"]})
# binned picture: separation by stop_to_throw
s["stt_bin"] = pl.Series(s.stop_to_throw).cut([-0.5,0,0.5,1.0], labels=["<-0.5","-0.5-0","0-0.5","0.5-1",">1"]).to_numpy()
print(s.groupby(["team_coverage_man_zone","stt_bin"]).separation_at_pass_forward.agg(["count","mean"]).round(2))
print("\n--- robustness (zone) ---")
z = s[s.team_coverage_man_zone=="ZONE_COVERAGE"].copy()
for lab, q in [("all", z), ("targeted", z[z.target.astype(float)==1]), ("outside WR", z[z.lined_up_position=="WR"]), ("slot", z[z.lined_up_position=="SLOT_WR"]), ("cushion<=5", z[z.cushion<=5]), ("cushion>5", z[z.cushion>5])]:
    m = smf.ols(base.format(x="peak_decel"), q).fit(); print(f"{lab:11s} n={len(q):5d} peak_decel coef={m.params['peak_decel']:+.3f} t={m.tvalues['peak_decel']:+.2f}")
m = smf.ols("separation_at_pass_forward ~ peak_decel*C(team_coverage_man_zone) + v_entry + cushion + throw_t + C(nfl_id)", s).fit()
k=[c for c in m.params.index if ":" in c][0]; print("interaction man/zone:", round(m.params[k],3), "t=", round(m.tvalues[k],2))
