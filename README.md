# Champaign Severe Weather Dashboard

A single-page Streamlit dashboard exploring nearly two decades (March 2006 –
January 2026) of severe weather in Champaign County, Illinois, sourced from
the [NOAA Storm Events Database](https://www.ncdc.noaa.gov/stormevents/).

Built as a self-defined James Scholar project for ATMS 120 (Severe and
Hazardous Weather) at the University of Illinois Urbana-Champaign.

## What's in it

- **Hero overview** with KPI cards (total events, total damage, casualties,
  most common event type, worst year)
- **Event-type anatomy** — what kind of severe weather Champaign actually gets
- **Year-by-year stacked bars** with an average reference line
- **Monthly seasonality heatmap** of the top event types
- **Geographic map** (pydeck on a CARTO dark basemap), points sized by
  property damage on a log scale, colored by event type
- **"Worst on Record"** standout cards with full `EVENT_NARRATIVE` pull-quotes
- **Sidebar filters** — date range with quick-range presets, event-type
  multiselect

## Running it

```sh
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS/Linux
pip install -r requirements.txt
streamlit run app.py
```

Then open <http://localhost:8501>.

## Project layout

```
app.py             Single-page Streamlit app, all sections
data.py            CSV loading, parsing, derived helpers (cached)
theme.py           Palette, typography, Plotly template, CSS
components.py      Standout cards, map legend, extra CSS
.streamlit/        Streamlit theme config
scripts/           One-off discovery + smoke-test scripts
```

## Data

Two NOAA Storm Events CSVs are committed in the repo root, covering
2006-03-12 through 2026-01-01 (653 events total). The loader concatenates
them, dedupes on `EVENT_ID`, and repairs a known NOAA quirk where unquoted
commas inside the `SOURCE` column produce malformed rows.

## Notes on interpretation

- Year-over-year trends partly reflect changes in NOAA reporting practices,
  not pure climate signal.
- Roughly 18% of events (winter weather, drought, excessive heat, etc.)
  have no point coordinates and don't appear on the map.
- Damage is not adjusted for inflation. Tornado intensity uses Fujita
  (F-scale) before February 2007 and Enhanced Fujita (EF-scale) after.
