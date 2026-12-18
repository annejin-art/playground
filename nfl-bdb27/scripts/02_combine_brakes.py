import sys, polars as pl, numpy as np
sys.path.insert(0, sys.argv[2]); from brake import brake_event
D = sys.argv[1]
DRILLS = ["CURL_ROUTE_RIGHT","COMEBACK_ROUTE_RIGHT","SPEED_OUT_ROUTE_LEFT","SPEED_OUT_LEFT","SLANT_ROUTE_LEFT","DAGGER_ROUTE_LEFT","POST_CORNER_ROUTE_RIGHT","GAUNTLET_DRILL"]
ct = (pl.scan_csv(f"{D}/combine_tracking.csv", infer_schema_length=50000)
      .filter((pl.col("entity_type")=="PLAYER") & pl.col("drill_name").is_in(DRILLS) & (pl.col("drill_type")=="SKILL_DRILLS_WR"))
      .select("nfl_id","drill_name","attempt","time","s").sort("nfl_id","drill_name","attempt","time").collect())
rows = []
for (pid, drill, att), g in ct.group_by(["nfl_id","drill_name","attempt"], maintain_order=True):
    ev = brake_event(g["s"].to_numpy())
    if ev: rows.append(dict(nfl_id=pid, drill=drill, attempt=att, **{k:v for k,v in ev.items() if not k.endswith("idx")}))
out = pl.DataFrame(rows); out.write_parquet(sys.argv[3])
print(out.group_by("drill").agg(pl.len(), pl.col("nfl_id").n_unique().alias("players"), *[pl.col(c).median().round(2) for c in ["v_entry","v_min","brake_time","mean_decel","peak_decel","speed_shed"]]).sort("drill"))
