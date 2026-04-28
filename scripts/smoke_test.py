"""Phase 1 smoke test — exercise every helper in data.py and print results."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import data as d  # noqa: E402


def main() -> None:
    df = d.load_data()
    print(f"Loaded: {len(df):,} rows, {len(df.columns)} cols")
    print(f"begin_datetime: {df['begin_datetime'].min()} -> {df['begin_datetime'].max()}")
    print()

    print("--- KPI SUMMARY ---")
    for k, v in d.kpi_summary(df).items():
        if isinstance(v, float):
            print(f"  {k:<22} ${v:,.0f}")
        else:
            print(f"  {k:<22} {v}")
    print()

    print("--- EVENTS BY TYPE (top 10) ---")
    print(d.events_by_type(df).head(10).to_string(index=False))
    print()

    print("--- EVENTS PER YEAR (wide, head) ---")
    wide = d.events_per_year_wide(df)
    print(wide.iloc[:, :5].head().to_string())
    print(f"  shape: {wide.shape}")
    print()

    print("--- MONTH × TOP-8 EVENT TYPES ---")
    print(d.events_per_month_by_type(df).to_string())
    print()

    print("--- TOP 5 EVENTS BY DAMAGE ---")
    top = d.top_events_by_damage(df, 5)
    for _, r in top.iterrows():
        print(f"  {r['begin_datetime'].date()}  {r['event_type']:<18}"
              f" ${r['damage_total']:>14,.0f}")
    print()

    print("--- STANDOUT EVENTS ---")
    for k, v in d.standout_events(df).items():
        if v is None:
            print(f"  {k:<20} (none)")
        else:
            extras = []
            if "tor_scale" in v.index and isinstance(v.get("tor_scale"), str):
                extras.append(f"scale={v['tor_scale']}")
            if "magnitude" in v.index and v.get("magnitude") == v.get("magnitude"):
                extras.append(f"mag={v['magnitude']}")
            extras.append(f"$={v['damage_total']:,.0f}")
            extras.append(f"casualties={int(v['casualties_total'])}")
            print(f"  {k:<20} {v['begin_datetime'].date()}  "
                  f"{v['event_type']:<18}  {', '.join(extras)}")

    print("\nOK")


if __name__ == "__main__":
    main()
