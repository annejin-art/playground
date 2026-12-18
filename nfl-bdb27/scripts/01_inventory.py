import sys, polars as pl
D = sys.argv[1]
pp = pl.scan_csv(f"{D}/player_play.csv", infer_schema_length=50000)
print("player_play columns:", pp.collect_schema().names())
s = pp.head(300000).collect()
for c in s.columns:
    if s[c].dtype == pl.String and s[c].n_unique() <= 40:
        print(f"  {c}: {sorted(map(str, s[c].unique().to_list()))[:40]}")
pl_ = pl.read_csv(f"{D}/players.csv", infer_schema_length=10000)
print("players:", pl_.columns); print(pl_.head(3))
ct = pl.scan_csv(f"{D}/combine_tracking.csv", infer_schema_length=50000)
cr = pl.read_csv(f"{D}/combine_results.csv", null_values="NA", infer_schema_length=10000).select("nfl_id","combine_position")
reps = (ct.filter(pl.col("entity_type")=="PLAYER")
        .group_by("drill_type","drill_name","nfl_id","attempt").agg(pl.len().alias("frames"))
        .collect().join(cr, on="nfl_id", how="left"))
summ = (reps.group_by("combine_position","drill_type","drill_name")
        .agg(pl.col("nfl_id").n_unique().alias("players"), pl.len().alias("reps"), pl.col("frames").median().alias("med_frames"))
        .sort("combine_position","drill_type","drill_name"))
with pl.Config(tbl_rows=300, tbl_width_chars=200, fmt_str_lengths=60):
    print(summ)
# game tracking: who is in it?
g = pl.scan_csv(f"{D}/game_tracking_2025.csv", infer_schema_length=50000)
gp = g.select(pl.col("nfl_id").n_unique().alias("players"), pl.struct("game_id","play_id").n_unique().alias("plays")).collect()
print("game_tracking_2025:", gp)
per_play = g.group_by("game_id","play_id").agg(pl.col("nfl_id").n_unique().alias("n")).collect()
print("players per play in tracking:", per_play["n"].describe())
