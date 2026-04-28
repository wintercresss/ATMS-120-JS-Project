"""Data pipeline for the Champaign Severe Weather dashboard.

Loads one or more NOAA Storm Events CSVs, repairs known formatting quirks,
parses dates and damage values, and exposes small derived-DataFrame helpers
for the chart sections.
"""
from __future__ import annotations

import csv
import io
from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd
import streamlit as st

PROJECT_DIR = Path(__file__).resolve().parent

# Default CSV inputs. Add more files here when extending the date range.
DEFAULT_CSVS: tuple[Path, ...] = (
    PROJECT_DIR / "storm_data_search_results.csv",
    PROJECT_DIR / "storm_data_search_results_2023_to_2026.csv",
)

# Required columns the rest of the app depends on. If any are missing we
# fail loud rather than silently producing nonsense charts.
REQUIRED_COLUMNS: tuple[str, ...] = (
    "EVENT_ID", "BEGIN_DATE", "BEGIN_TIME", "END_DATE", "END_TIME",
    "EVENT_TYPE", "MAGNITUDE", "TOR_F_SCALE",
    "DEATHS_DIRECT", "INJURIES_DIRECT", "DEATHS_INDIRECT", "INJURIES_INDIRECT",
    "DAMAGE_PROPERTY_NUM", "DAMAGE_CROPS_NUM",
    "BEGIN_LAT", "BEGIN_LON", "END_LAT", "END_LON",
    "EVENT_NARRATIVE", "EPISODE_NARRATIVE",
)

# NOAA's CSV occasionally has unquoted commas inside the SOURCE column
# (e.g. "AWOS,ASOS,MESONET,ETC"). Header position of SOURCE is index 21.
_SOURCE_COL_INDEX = 21


# ---------------------------------------------------------------------------
# Loading
# ---------------------------------------------------------------------------

def _read_repaired_csv(path: Path) -> pd.DataFrame:
    """Read one NOAA CSV, collapsing extra fields produced by unquoted commas
    inside the SOURCE column back into a single SOURCE value."""
    with open(path, "r", encoding="utf-8", newline="") as fh:
        reader = csv.reader(fh)
        header = next(reader)
        n = len(header)
        rows: list[list[str]] = []
        for row in reader:
            if len(row) == n:
                rows.append(row)
            elif len(row) > n:
                extra = len(row) - n
                merged = ",".join(row[_SOURCE_COL_INDEX : _SOURCE_COL_INDEX + 1 + extra])
                rows.append(
                    row[:_SOURCE_COL_INDEX] + [merged] + row[_SOURCE_COL_INDEX + 1 + extra :]
                )
            # short rows: skipped
    buf = io.StringIO()
    csv.writer(buf).writerows([header, *rows])
    buf.seek(0)
    return pd.read_csv(buf, low_memory=False)


def _parse_damage(series: pd.Series) -> pd.Series:
    """Parse a damage column to float dollars.

    Handles both already-numeric NOAA exports (DAMAGE_*_NUM) and the
    legacy K/M/B-suffixed string form, so we can re-ingest either flavor.
    """
    if pd.api.types.is_numeric_dtype(series):
        return series.astype(float).fillna(0.0)
    s = series.astype(str).str.strip().replace({"": "0", "nan": "0"})
    mult = pd.Series(1.0, index=s.index)
    last = s.str[-1].str.upper()
    mult = mult.mask(last == "K", 1e3).mask(last == "M", 1e6).mask(last == "B", 1e9)
    has_suffix = last.isin(["K", "M", "B"])
    nums = pd.to_numeric(s.where(~has_suffix, s.str[:-1]), errors="coerce").fillna(0.0)
    return (nums * mult).astype(float)


def _build_datetime(date_col: pd.Series, time_col: pd.Series) -> pd.Series:
    """Combine MM/DD/YYYY date + HHMM-style time into a single datetime."""
    times = pd.to_numeric(time_col, errors="coerce").fillna(0).astype(int).clip(0, 2359)
    hh = (times // 100).clip(0, 23)
    mm = (times % 100).clip(0, 59)
    base = pd.to_datetime(date_col, format="%m/%d/%Y", errors="coerce")
    return base + pd.to_timedelta(hh, unit="h") + pd.to_timedelta(mm, unit="m")


@st.cache_data(show_spinner=False)
def load_data(csv_paths: tuple[str, ...] | None = None) -> pd.DataFrame:
    """Load and clean the combined Champaign storm-events dataset."""
    paths: Iterable[Path] = (
        [Path(p) for p in csv_paths] if csv_paths else list(DEFAULT_CSVS)
    )

    frames: list[pd.DataFrame] = []
    for p in paths:
        if not p.exists():
            raise FileNotFoundError(f"Missing input CSV: {p}")
        frames.append(_read_repaired_csv(p))

    base_cols = list(frames[0].columns)
    for p, f in zip(list(paths)[1:], frames[1:]):
        if list(f.columns) != base_cols:
            raise ValueError(f"Column schema mismatch in {Path(p).name}")

    df = pd.concat(frames, ignore_index=True)

    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"NOAA CSV missing required columns: {missing}")

    df = df.drop_duplicates(subset=["EVENT_ID"], keep="first").reset_index(drop=True)

    # Datetimes
    df["begin_datetime"] = _build_datetime(df["BEGIN_DATE"], df["BEGIN_TIME"])
    df["end_datetime"] = _build_datetime(df["END_DATE"], df["END_TIME"])
    if df["begin_datetime"].isna().any():
        n_bad = int(df["begin_datetime"].isna().sum())
        raise ValueError(f"{n_bad} rows have unparseable BEGIN_DATE/BEGIN_TIME")
    df["year"] = df["begin_datetime"].dt.year
    df["month"] = df["begin_datetime"].dt.month
    df["month_name"] = df["begin_datetime"].dt.month_name().str[:3]

    # Damage
    df["damage_property"] = _parse_damage(df["DAMAGE_PROPERTY_NUM"])
    df["damage_crops"] = _parse_damage(df["DAMAGE_CROPS_NUM"])
    df["damage_total"] = df["damage_property"] + df["damage_crops"]

    # Casualties
    for c in ("DEATHS_DIRECT", "INJURIES_DIRECT", "DEATHS_INDIRECT", "INJURIES_INDIRECT"):
        df[c.lower()] = pd.to_numeric(df[c], errors="coerce").fillna(0).astype(int)
    df["deaths_total"] = df["deaths_direct"] + df["deaths_indirect"]
    df["injuries_total"] = df["injuries_direct"] + df["injuries_indirect"]
    df["casualties_total"] = df["deaths_total"] + df["injuries_total"]

    # Geo
    for c in ("BEGIN_LAT", "BEGIN_LON", "END_LAT", "END_LON"):
        df[c.lower()] = pd.to_numeric(df[c], errors="coerce")
    df["has_location"] = (
        df["begin_lat"].notna() & df["begin_lon"].notna()
        & (df["begin_lat"] != 0) & (df["begin_lon"] != 0)
    )

    # Magnitude (numeric for hail size in inches / wind speed in kt-or-mph;
    # blank for non-applicable event types)
    df["magnitude"] = pd.to_numeric(df["MAGNITUDE"], errors="coerce")

    # Tornado scale: keep raw string ("F2", "EF1", etc.) and a numeric rank
    df["tor_scale"] = df["TOR_F_SCALE"].astype(str).str.strip().replace({"": np.nan, "nan": np.nan})
    df["tor_scale_num"] = (
        df["tor_scale"].str.extract(r"(\d)", expand=False).astype(float)
    )

    df["event_type"] = df["EVENT_TYPE"].astype(str).str.strip()
    df["narrative"] = df["EVENT_NARRATIVE"].astype(str).str.strip().replace({"nan": ""})
    df["episode_narrative"] = (
        df["EPISODE_NARRATIVE"].astype(str).str.strip().replace({"nan": ""})
    )

    return df


# ---------------------------------------------------------------------------
# Derived helpers — each returns a small DataFrame ready to plot
# ---------------------------------------------------------------------------

def events_per_year(df: pd.DataFrame) -> pd.DataFrame:
    """Wide-form: rows = year, columns = event_type, values = count."""
    g = df.groupby(["year", "event_type"]).size().reset_index(name="count")
    return g


def events_per_year_wide(df: pd.DataFrame) -> pd.DataFrame:
    g = events_per_year(df)
    return (
        g.pivot(index="year", columns="event_type", values="count")
        .fillna(0)
        .astype(int)
        .sort_index()
    )


def events_by_type(df: pd.DataFrame) -> pd.DataFrame:
    """Long-form counts per event_type, sorted descending."""
    return (
        df.groupby("event_type")
        .size()
        .reset_index(name="count")
        .sort_values("count", ascending=False)
        .reset_index(drop=True)
    )


def events_per_month_by_type(df: pd.DataFrame, top_n: int = 8) -> pd.DataFrame:
    """Heatmap-ready: rows = top-N event types, columns = month (1..12)."""
    top = events_by_type(df).head(top_n)["event_type"].tolist()
    sub = df[df["event_type"].isin(top)]
    pivot = (
        sub.groupby(["event_type", "month"])
        .size()
        .unstack(fill_value=0)
        .reindex(index=top, columns=range(1, 13), fill_value=0)
    )
    return pivot


def top_events_by_damage(df: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    return (
        df.sort_values("damage_total", ascending=False)
        .head(n)
        .loc[:, [
            "begin_datetime", "event_type", "damage_property", "damage_crops",
            "damage_total", "narrative", "begin_lat", "begin_lon",
        ]]
        .reset_index(drop=True)
    )


def worst_year(df: pd.DataFrame) -> tuple[int, int]:
    """Return (year, event_count) for the year with the most events."""
    by_year = df.groupby("year").size()
    if by_year.empty:
        return (0, 0)
    y = int(by_year.idxmax())
    return (y, int(by_year.max()))


def kpi_summary(df: pd.DataFrame) -> dict:
    et = events_by_type(df)
    most_common = et.iloc[0]["event_type"] if not et.empty else "—"
    wy_year, wy_count = worst_year(df)
    return {
        "total_events": int(len(df)),
        "deaths_total": int(df["deaths_total"].sum()),
        "injuries_total": int(df["injuries_total"].sum()),
        "casualties_total": int(df["casualties_total"].sum()),
        "damage_property": float(df["damage_property"].sum()),
        "damage_crops": float(df["damage_crops"].sum()),
        "damage_total": float(df["damage_total"].sum()),
        "most_common_event": most_common,
        "worst_year": wy_year,
        "worst_year_count": wy_count,
        "date_min": df["begin_datetime"].min(),
        "date_max": df["begin_datetime"].max(),
    }


def standout_events(df: pd.DataFrame) -> dict[str, pd.Series | None]:
    """Pick a handful of headline events for the 'Hall of Fame' section."""

    def _argmax(sub: pd.DataFrame, col: str) -> pd.Series | None:
        sub = sub[sub[col].notna() & (sub[col] > 0)]
        if sub.empty:
            return None
        return sub.loc[sub[col].idxmax()]

    tornadoes = df[df["event_type"] == "Tornado"]
    hail = df[df["event_type"] == "Hail"]
    floods = df[df["event_type"].isin(["Flash Flood", "Flood"])]

    return {
        "biggest_tornado": _argmax(tornadoes, "tor_scale_num"),
        "largest_hail": _argmax(hail, "magnitude"),
        "costliest_flood": _argmax(floods, "damage_total"),
        "costliest_overall": _argmax(df, "damage_total"),
        "deadliest": _argmax(df, "casualties_total"),
    }
