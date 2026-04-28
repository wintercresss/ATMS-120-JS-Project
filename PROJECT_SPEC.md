# ATMS 120 — Champaign Severe Weather Dashboard
## Build Spec for Claude Code

---

## Context

You're helping a CS undergrad at UIUC build a self-defined James Scholar project for ATMS 120 (Severe and Hazardous Weather). The deliverable is a 10-minute presentation, screen-recorded, showcasing a dashboard of Champaign County, IL severe weather events over the past ~20 years, sourced from the NOAA Storm Events Database. The CSV is already in this folder.

The audience is a meteorology professor who appreciates good visualizations but isn't a developer. The dashboard will run live during the screen recording.

The user is on **Windows**. Use Windows-friendly commands (`.venv\Scripts\activate`, backslashes in PowerShell, `pathlib.Path` in Python).

---

## Quality Bar

**This needs to look like a real product, not a class assignment.** Specifically:

- A coherent design system: one font family, one palette, consistent spacing, intentional hierarchy
- Custom Plotly template applied to every chart — never default Plotly colors
- Real KPI cards built with custom CSS, not raw `st.metric` defaults
- Typography that feels designed: distinct sizes for hero/section/body/caption, muted secondary text, generous line height
- Color used meaningfully (severity ramps, category encoding) — not decoratively
- No emoji-as-decoration, no clutter, no clip-art weather icons

If a section looks like generic Streamlit out of the box, that's a bug. Fix it before moving on.

---

## Tech Stack

- **Python 3.11+** in a `.venv`
- **Streamlit** as the app framework (single page, scrollable layout)
- **Plotly** for all charts
- **Pandas** for data wrangling
- **pydeck** for the geographic map (better dark-mode story than Plotly mapbox for this use case — but make the call yourself once you see the lat/lon coverage)
- **Custom CSS** injected via `st.markdown(unsafe_allow_html=True)` — this is non-negotiable for the polish bar

**Avoid** `streamlit-extras` and similar component libraries. They tend to make things look more generic, not less. Build your own components with HTML + CSS where the defaults aren't enough.

---

## Phases

Work through these in order. **Stop after each phase, run the app, summarize what you built, and ask the user before moving on.** No barreling through.

### Phase 0 — Setup & Data Discovery

1. Create `.venv`, `requirements.txt`, `.gitignore`, and a basic project skeleton.
2. Locate the NOAA CSV in the project folder (don't ask for the filename — find it).
3. Read the first 30 rows. Print:
   - Column names and dtypes
   - Null counts per column
   - Unique values for `EVENT_TYPE`
   - Date range (min/max of `BEGIN_DATE_TIME` or equivalent)
   - Total row count
   - Lat/lon coverage (% of rows with valid `BEGIN_LAT` / `BEGIN_LON`)
4. Flag known NOAA quirks before doing anything else:
   - `DAMAGE_PROPERTY` and `DAMAGE_CROPS` are strings with K/M/B suffixes — need parsing
   - Date columns may need explicit parsing
   - Lat/lon often missing for non-spatial event types (e.g. some flood/heat events)
5. Show the user the summary and **confirm the data looks right** before proceeding.

### Phase 1 — Data Pipeline

Build a `data.py` module:
- `load_data()` reads the CSV with appropriate dtypes, parses K/M-suffixed damage strings into floats, constructs proper `begin_datetime` / `end_datetime` columns. Cached with `@st.cache_data`.
- A small set of derived helpers: events per year, events per month, top events by damage, etc. These should return DataFrames ready to plot.
- Defensive: if a column is missing or unexpected, fail loud with a clear error.

### Phase 2 — Design System

**Before building any dashboard sections, lock in the look and feel.**

1. **Palette.** Default direction: dark mode. Deep charcoal/navy background (`#0E1116` or similar), off-white text (`#E6E8EB`), muted secondary (`#8B92A0`), one warm accent for highlights/severity (`#F59E0B` amber or `#EF4444` red). Sequential ramp for damage/severity (e.g. viridis-inferno-ish, but customized). If you want to propose a light theme instead, do it — but pick one and commit.
2. **Typography.** Inter or IBM Plex Sans from Google Fonts. Load via `<link>` injected into `st.markdown`. Set up size scale: hero (48px), section (28px), subsection (18px), body (15px), caption (13px).
3. **Custom Plotly template.** Define once, register as default. Background transparent, axis lines muted, gridlines very faint, font matching the app, color sequence using your palette.
4. **`.streamlit/config.toml`** with matching theme colors so any default Streamlit chrome lines up.
5. **Reusable CSS classes** for: `.kpi-card`, `.section-header`, `.muted`, `.divider`, `.tag`. Inject all CSS once at the top of `app.py`.
6. **Show the user a "design system preview"** — a temporary section at the top of the app that renders one of each component (KPI card, section header, sample chart, sample tag) so they can sign off on the visual direction before you build real content.

### Phase 3 — Dashboard Sections

Build these as sections on a **single scrollable page**. No multi-page nav — it kills the screen-recording flow. Each section should feel intentional, with an evocative header and a one-line subtitle/caption explaining what the user is looking at.

1. **Hero / Overview**
   - Title: something like "Two Decades of Severe Weather in Champaign County"
   - Subtitle with the actual date range from the data
   - Row of 4–5 KPI cards: Total events, Total deaths + injuries (combined or separate), Total property damage ($), Most common event type, Worst single year
2. **Event-Type Anatomy**
   - Horizontal bar chart: events by type, sorted by frequency
   - The "what kind of weather does Champaign get" answer
3. **Two Decades, Year by Year**
   - Stacked area or stacked bar: events per year by category
   - Caption acknowledging that NOAA reporting practices have changed over time — this isn't pure climate signal
4. **Seasonality**
   - Heatmap: rows = event types (top 6–8), columns = months, cell = count
   - Champaign should show a clear May/June convective peak — that's the story
5. **Where It Hits**
   - Geographic map of events with valid lat/lon
   - Size = damage (or magnitude where applicable), color = event type
   - Dark map style matching the theme. pydeck `ScatterplotLayer` over a CARTO dark basemap is a solid default
6. **Hall of Fame** (or "Worst on Record")
   - 3–4 cards highlighting standout events: biggest tornado (by EF/F-scale or width), largest hail, costliest flood, deadliest event
   - Pull `EVENT_NARRATIVE` text into each card — these narratives are often vivid and turn statistics into stories. This section is what makes the project feel human.
7. **Methodology footer**
   - Data source link, date range, columns used, known limitations (especially reporting bias over time, missing lat/lon for some types). Small, muted, but present.

**Sidebar filters:** date range slider, event-type multiselect. Every chart reacts. Default = all data, all types.

### Phase 4 — Polish Pass

Once everything works:
1. Walk every section. Ask yourself: "does this look intentional?"
2. Tighten section headers. Evocative > descriptive. "Two Decades, Year by Year" beats "Annual Event Counts."
3. Verify color consistency across charts — same event type should be the same color everywhere.
4. Check readability at 1080p (recording resolution).
5. Confirm load time is <3 seconds on a warm cache. Profile if not.
6. Add a subtle touch where it lands — a vertical accent bar on section headers, a hover detail on the map, a small tag chip on KPI cards. Don't force it; one good detail per section beats five mediocre ones.

---

## What "Done" Looks Like

`streamlit run app.py` opens a single-page dashboard that:
- Loads in under 3 seconds
- Scrolls through 6–7 polished sections
- Looks like something you'd see in a data-journalism piece or a designer's portfolio
- Tells a clear story about severe weather in Champaign County
- Has zero generic-Streamlit smells

The user should be able to screen-record it scrolling through the sections, narrating the story for ~10 minutes, without ever feeling like they're showing off a Jupyter notebook.

---

## Anti-Goals

Things to **not** do:
- Don't add a login/auth layer
- Don't add export-to-PDF or "share" buttons
- Don't write tests beyond basic data assertions
- Don't add a database — the CSV is the source of truth
- Don't over-modularize. 3–5 Python files is the right size. `app.py`, `data.py`, `theme.py`, maybe `components.py`. Not a `src/` package with 15 files.
- Don't ask the user to install anything beyond what's in `requirements.txt`
- Don't add features the user didn't ask for during iteration

---

## First Thing to Do

When you read this doc, your first response should be a short summary of how you understand the project, plus Phase 0 kicked off — i.e. you've already located the CSV and are showing the user the data discovery output. Don't ask permission to start; just start at Phase 0.
