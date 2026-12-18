import sys, polars as pl, numpy as np, statsmodels.formula.api as smf
from scipy.stats import spearmanr, pearsonr
D = sys.argv[1]
cr = (pl.read_csv(f"{D}/combine_results.csv", null_values="NA", infer_schema_length=10000)
      .filter(pl.col("combine_position")=="WR")
      .with_columns([pl.col(c).cast(pl.Float64, strict=False) for c in ["forty","ten_yd_split","three_cone","short_shuttle","vertical","broad_jump"]]))
cb = pl.read_parquet("outputs/combine_brakes.parquet").filter(pl.col("drill").is_in(["CURL_ROUTE_RIGHT","COMEBACK_ROUTE_RIGHT"]))
cb = cb.join(cr.select("nfl_id","combine_weight"), on="nfl_id")
METRIC = "mean_decel"
# drill-level residual given entry speed and weight, per drill
parts = []
for d, g in cb.group_by("drill"):
    pdf = g.to_pandas(); m = smf.ols(f"{METRIC} ~ v_entry + combine_weight", pdf).fit()
    pdf["res"] = m.resid; parts.append(pl.from_pandas(pdf)); print(d[0], "R2 entry+weight:", round(m.rsquared,3))
cb = pl.concat(parts)
per = cb.group_by("nfl_id","drill").agg(pl.col("res").mean()).pivot(on="drill", index="nfl_id", values="res")
both = per.drop_nulls()
r = spearmanr(both["CURL_ROUTE_RIGHT"], both["COMEBACK_ROUTE_RIGHT"])
print(f"\n[Reliability proxy] curl vs comeback braking residual: n={len(both)} spearman={r.statistic:.3f} p={r.pvalue:.3g}")
combine_brake = cb.group_by("nfl_id").agg(pl.col("res").mean().alias("cmb_brake"), pl.len().alias("cmb_n"))

gb = pl.read_parquet("outputs/game_brakes.parquet").filter(pl.col("route_ran")=="HITCH").join(cr.select("nfl_id","combine_weight"), on="nfl_id")
gdf = gb.to_pandas()
gm = smf.ols(f"{METRIC} ~ v_entry + combine_weight", gdf).fit(); print("\ngame hitch R2 entry+weight:", round(gm.rsquared,3))
gdf["gres"] = gm.resid; gb = pl.from_pandas(gdf)
# split-half reliability
gb = gb.with_columns((pl.int_range(pl.len()).over("nfl_id") % 2).alias("half"))
sh = gb.group_by("nfl_id","half").agg(pl.col("gres").mean()).pivot(on="half", index="nfl_id", values="gres").drop_nulls()
cnt = gb.group_by("nfl_id").len()
sh = sh.join(cnt, on="nfl_id").filter(pl.col("len")>=20)
rr = spearmanr(sh["0"], sh["1"]).statistic; print(f"[Game split-half] n={len(sh)} r={rr:.3f}  Spearman-Brown={2*rr/(1+rr):.3f}")
game_player = gb.group_by("nfl_id").agg(pl.col("gres").mean().alias("game_brake"), pl.len().alias("g_n"), pl.col("separation_at_pass_forward").mean().alias("sep"))
P = combine_brake.join(game_player, on="nfl_id").join(cr, on="nfl_id").filter(pl.col("g_n")>=15)
r1 = spearmanr(P["cmb_brake"], P["game_brake"]); print(f"\n[Link1] combine brake vs game brake: n={len(P)} spearman={r1.statistic:.3f} p={r1.pvalue:.3g}")
pdf = P.to_pandas()
print(smf.ols("game_brake ~ cmb_brake + forty + combine_weight", pdf.dropna(subset=["forty"])).fit().summary().tables[1])
# Link 2: per-snap separation ~ game brake residual + controls
s = gb.drop_nulls(["separation_at_pass_forward","cushion","throw_t","team_coverage_man_zone","gres","v_entry"]).to_pandas().reset_index(drop=True)
s["cushion"] = s["cushion"].astype(float); s["throw_t"] = s["throw_t"].astype(float)
m2 = smf.ols("separation_at_pass_forward ~ gres + v_entry + cushion + C(team_coverage_man_zone) + throw_t", s).fit(cov_type="cluster", cov_kwds={"groups": s["nfl_id"]})
print("\n[Link2] per-snap hitch separation, n=", len(s)); print(m2.summary().tables[1])
m2fe = smf.ols("separation_at_pass_forward ~ gres + v_entry + cushion + C(team_coverage_man_zone) + throw_t + C(nfl_id)", s).fit()
print("within-player gres coef:", round(m2fe.params["gres"],3), "t=", round(m2fe.tvalues["gres"],2))
r3 = spearmanr(P["cmb_brake"], P["sep"]); print(f"\n[Direct] combine brake vs player avg hitch separation: spearman={r3.statistic:.3f} p={r3.pvalue:.3g}")
for c in ["forty","ten_yd_split","three_cone","short_shuttle"]:
    q = P.drop_nulls([c]); rr = spearmanr(q[c], q["sep"]); rg = spearmanr(q[c], q["game_brake"])
    print(f"  {c}: n={len(q)} vs sep {rr.statistic:.3f} (p={rr.pvalue:.2g}) | vs game_brake {rg.statistic:.3f}")
P.write_parquet("outputs/player_table_v1.parquet")
