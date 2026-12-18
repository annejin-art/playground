import sys, polars as pl, numpy as np
sys.path.insert(0, sys.argv[2]); from brake import brake_event
D = sys.argv[1]; ROUTES = sys.argv[4].split(",")
cr = pl.read_csv(f"{D}/combine_results.csv", null_values="NA", infer_schema_length=10000)
wr = cr.filter(pl.col("combine_position")=="WR")["nfl_id"]
pp = (pl.scan_csv(f"{D}/player_play.csv", infer_schema_length=50000, null_values="NA")
      .filter(pl.col("route_ran").is_in(ROUTES) & pl.col("nfl_id").is_in(wr.implode()) & (pl.col("play_nullified_by_penalty")=="N") & pl.col("game_id").is_in(pl.read_csv(f"{D}/games.csv").filter(pl.col("season_type")=="REG")["game_id"].implode()))
      .select("game_id","play_id","nfl_id","route_ran","separation_at_pass_forward","cushion","team_coverage_man_zone","target","pass_result","rec_yards","yards_after_catch","down","yards_to_go","receiver_alignment","lined_up_position","dropback_duration")
      .collect())
keys = pp.select("game_id","play_id","nfl_id")
rows = []
for yr in (2023, 2024, 2025):
    g = (pl.scan_csv(f"{D}/game_tracking_{yr}.csv", infer_schema_length=50000, null_values="NA")
         .join(keys.lazy(), on=["game_id","play_id","nfl_id"], how="semi")
         .select("game_id","play_id","nfl_id","time","s","x","y","event").sort("game_id","play_id","nfl_id","time").collect())
    for (gid, pid, nid), f in g.group_by(["game_id","play_id","nfl_id"], maintain_order=True):
        ev = f["event"].to_list(); s = f["s"].to_numpy(); xs = f["x"].to_numpy(); ys = f["y"].to_numpy()
        if "ball_snap" not in ev: continue
        i0 = ev.index("ball_snap")
        pf = next((i for i, e in enumerate(ev) if e in ("pass_forward","pass_shovel")), None)
        i1 = min(len(s), (pf + 3) if pf is not None else i0 + 40)
        b = brake_event(s[i0:i1])
        if b:
            rows.append(dict(game_id=gid, play_id=pid, nfl_id=nid, season=yr,
                             brake_onset_t=b["onset_idx"]*0.1, depth_onset=float(abs(xs[i0+b["onset_idx"]]-xs[i0])), lat_onset=float(abs(ys[i0+b["onset_idx"]]-ys[i0])), depth_stop=float(abs(xs[i0+b["min_idx"]]-xs[i0])), throw_t=(pf - i0)*0.1 if pf is not None else None,
                             **{k:v for k,v in b.items() if not k.endswith("idx")}))
    print(yr, len(rows), flush=True)
out = pl.DataFrame(rows).join(pp, on=["game_id","play_id","nfl_id"], how="left")
out.write_parquet(sys.argv[3])
print(out.group_by("route_ran").agg(pl.len(), pl.col("nfl_id").n_unique().alias("players"), *[pl.col(c).median().round(2) for c in ["v_entry","brake_time","mean_decel","peak_decel","speed_shed","separation_at_pass_forward"]]))
print("routes in pp:", pp.group_by("route_ran").len())
