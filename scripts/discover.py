"""Phase 0 data discovery — print a summary of the NOAA Storm Events CSV."""
from pathlib import Path
import csv
import io
import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parent.parent
CSV_PATHS = [
    PROJECT_DIR / "storm_data_search_results.csv",
    PROJECT_DIR / "storm_data_search_results_2023_to_2026.csv",
]

# NOAA's CSV occasionally has unquoted commas inside the SOURCE column
# (e.g. "AWOS,ASOS,MESONET,ETC"), producing rows with extra fields.
# We collapse those extras back into the SOURCE column.
SOURCE_COL_INDEX = 21


def _read_repaired_csv(path: Path) -> pd.DataFrame:
    with open(path, "r", encoding="utf-8", newline="") as fh:
        reader = csv.reader(fh)
        header = next(reader)
        n = len(header)
        fixed_rows = []
        repaired = 0
        for row in reader:
            if len(row) == n:
                fixed_rows.append(row)
            elif len(row) > n:
                extra = len(row) - n
                merged_source = ",".join(row[SOURCE_COL_INDEX : SOURCE_COL_INDEX + 1 + extra])
                row = row[:SOURCE_COL_INDEX] + [merged_source] + row[SOURCE_COL_INDEX + 1 + extra :]
                fixed_rows.append(row)
                repaired += 1
            else:
                # short row: skip
                pass
        print(f"[loader] repaired {repaired} row(s) with unquoted commas in SOURCE")
    buf = io.StringIO()
    csv.writer(buf).writerows([header, *fixed_rows])
    buf.seek(0)
    return pd.read_csv(buf, low_memory=False)


def _load_all() -> pd.DataFrame:
    frames = []
    for p in CSV_PATHS:
        if not p.exists():
            raise FileNotFoundError(f"missing CSV: {p}")
        sub = _read_repaired_csv(p)
        print(f"[loader] {p.name}: {len(sub):,} rows, {len(sub.columns)} cols")
        frames.append(sub)
    # Schema check: every file must have the same columns in the same order
    base_cols = list(frames[0].columns)
    for p, f in zip(CSV_PATHS[1:], frames[1:]):
        if list(f.columns) != base_cols:
            raise ValueError(f"column mismatch in {p.name}")
    df = pd.concat(frames, ignore_index=True)
    before = len(df)
    df = df.drop_duplicates(subset=["EVENT_ID"], keep="first").reset_index(drop=True)
    dropped = before - len(df)
    print(f"[loader] combined: {before:,} rows, deduped to {len(df):,} (dropped {dropped} duplicate EVENT_IDs)")
    return df


def main() -> None:
    df = _load_all()

    print("=" * 70)
    print(f"SOURCES: {', '.join(p.name for p in CSV_PATHS)}")
    print(f"TOTAL ROWS: {len(df):,}")
    print(f"TOTAL COLUMNS: {len(df.columns)}")
    print("=" * 70)

    print("\n--- COLUMNS & DTYPES ---")
    for col, dtype in df.dtypes.items():
        print(f"  {col:<28} {dtype}")

    print("\n--- NULL / BLANK COUNTS ---")
    blanks = df.apply(
        lambda s: s.isna().sum() + (s.astype(str).str.strip() == "").sum()
        if s.dtype == object
        else s.isna().sum()
    )
    for col, n in blanks.items():
        if n > 0:
            print(f"  {col:<28} {n:>5}  ({n/len(df):.1%})")

    print("\n--- UNIQUE EVENT_TYPE VALUES ---")
    et = df["EVENT_TYPE"].value_counts()
    for name, count in et.items():
        print(f"  {name:<32} {count:>5}")

    print("\n--- DATE RANGE ---")
    bd = pd.to_datetime(df["BEGIN_DATE"], format="%m/%d/%Y", errors="coerce")
    print(f"  BEGIN_DATE min: {bd.min().date()}")
    print(f"  BEGIN_DATE max: {bd.max().date()}")
    print(f"  Span:           {(bd.max() - bd.min()).days / 365.25:.1f} years")
    print(f"  Unparseable:    {bd.isna().sum()}")

    print("\n--- LAT/LON COVERAGE ---")
    lat = pd.to_numeric(df["BEGIN_LAT"], errors="coerce")
    lon = pd.to_numeric(df["BEGIN_LON"], errors="coerce")
    valid = lat.notna() & lon.notna() & (lat != 0) & (lon != 0)
    print(f"  Rows with valid BEGIN_LAT/LON: {valid.sum():,} / {len(df):,} ({valid.mean():.1%})")

    print("\n  Coverage by EVENT_TYPE:")
    cov = (
        df.assign(_has_ll=valid)
        .groupby("EVENT_TYPE")["_has_ll"]
        .agg(["sum", "count"])
    )
    cov["pct"] = cov["sum"] / cov["count"]
    cov = cov.sort_values("count", ascending=False)
    for et, row in cov.iterrows():
        print(f"    {et:<32} {int(row['sum']):>4} / {int(row['count']):>4}  ({row['pct']:.0%})")

    print("\n--- DAMAGE COLUMNS (numeric; no K/M parsing needed) ---")
    for c in ["DAMAGE_PROPERTY_NUM", "DAMAGE_CROPS_NUM"]:
        s = pd.to_numeric(df[c], errors="coerce")
        print(f"  {c:<22} sum=${s.sum():,.0f}  max=${s.max():,.0f}  nonzero={ (s>0).sum() }")

    print("\n--- CASUALTY COLUMNS ---")
    for c in ["DEATHS_DIRECT", "INJURIES_DIRECT", "DEATHS_INDIRECT", "INJURIES_INDIRECT"]:
        s = pd.to_numeric(df[c], errors="coerce")
        print(f"  {c:<22} total={int(s.sum())}  max={int(s.max())}")

    print("\n--- FIRST 5 ROWS (key cols) ---")
    show = ["BEGIN_DATE", "EVENT_TYPE", "MAGNITUDE", "TOR_F_SCALE",
            "DAMAGE_PROPERTY_NUM", "BEGIN_LAT", "BEGIN_LON"]
    print(df[show].head().to_string(index=False))

    print("\nDONE.")


if __name__ == "__main__":
    main()
