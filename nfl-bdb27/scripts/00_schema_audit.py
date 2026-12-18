"""Schema audit: print columns, dtypes, row counts, sample rows, and
low-cardinality value lists for every CSV in the data directory."""
import sys, pathlib, polars as pl

data_dir = pathlib.Path(sys.argv[1])
pl.Config.set_tbl_cols(40); pl.Config.set_tbl_width_chars(250); pl.Config.set_fmt_str_lengths(40)
for f in sorted(data_dir.glob("*.csv")):
    lf = pl.scan_csv(f, infer_schema_length=20000)
    schema = lf.collect_schema()
    n = lf.select(pl.len()).collect().item()
    print(f"\n===== {f.name}  rows={n:,}  cols={len(schema)}")
    print(lf.head(3).collect())
    sample = lf.head(200_000).collect()
    for c, t in schema.items():
        if t == pl.String:
            u = sample[c].n_unique()
            if u <= 40:
                print(f"  {c}: {sorted(map(str, sample[c].unique().to_list()))}")
