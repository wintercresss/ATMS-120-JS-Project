"""Champaign Severe Weather Dashboard — single-page Streamlit app."""
from __future__ import annotations

import time
from datetime import date

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import pydeck as pdk
import streamlit as st

import components
import data
import theme

_render_start = time.perf_counter()

# ---------------------------------------------------------------------------
# Page config + theme
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="Champaign Severe Weather",
    page_icon=None,
    layout="wide",
    initial_sidebar_state="expanded",
)
theme.apply_theme(st)


# ---------------------------------------------------------------------------
# Load data once
# ---------------------------------------------------------------------------

raw = data.load_data()
date_min: date = raw["begin_datetime"].min().date()
date_max: date = raw["begin_datetime"].max().date()
all_event_types: list[str] = (
    data.events_by_type(raw)["event_type"].tolist()
)


# ---------------------------------------------------------------------------
# Sidebar filters
# ---------------------------------------------------------------------------

with st.sidebar:
    st.markdown(
        '<div class="section-header" style="margin-top:0;font-size:18px;border-left-width:3px;">Filters</div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<div class="muted" style="margin-bottom:1.25rem;">Every chart on the page reacts to these filters.</div>',
        unsafe_allow_html=True,
    )

    # Quick-range presets — anchored to the dataset's last day so they
    # always produce valid selections.
    st.markdown(
        '<div class="muted" style="margin-bottom:6px;font-size:11px;'
        'text-transform:uppercase;letter-spacing:0.08em;">Quick range</div>',
        unsafe_allow_html=True,
    )
    qc1, qc2, qc3, qc4 = st.columns(4)
    presets = [
        (qc1, "1y",   365),
        (qc2, "5y",   365 * 5),
        (qc3, "10y",  365 * 10),
        (qc4, "All",  None),
    ]
    for col, label, days in presets:
        if col.button(label, width="stretch", key=f"preset_{label}"):
            if days is None:
                start = date_min
            else:
                start = max(date_min, date_max - pd.Timedelta(days=days).to_pytimedelta())
            st.session_state["flt_dates"] = (start, date_max)
            st.rerun()

    sel_dates = st.date_input(
        "Date range",
        value=(date_min, date_max),
        min_value=date_min,
        max_value=date_max,
        key="flt_dates",
    )
    if isinstance(sel_dates, tuple) and len(sel_dates) == 2:
        d_start, d_end = sel_dates
    else:
        d_start, d_end = date_min, date_max
    # Defensive clamp — guarantees validity even if the picker hands back
    # values outside the dataset's bounds (some browser date pickers do).
    d_start = max(date_min, min(date_max, d_start))
    d_end = max(date_min, min(date_max, d_end))
    if d_start > d_end:
        d_start, d_end = d_end, d_start

    sel_types = st.multiselect(
        "Event types",
        options=all_event_types,
        default=all_event_types,
        key="flt_types",
    )
    if not sel_types:
        sel_types = all_event_types

    if st.button("Reset filters", type="secondary", width="stretch"):
        for k in ("flt_dates", "flt_types"):
            st.session_state.pop(k, None)
        st.rerun()

    st.markdown('<hr class="divider"/>', unsafe_allow_html=True)
    st.markdown(
        f'<div class="muted">Source: NOAA Storm Events Database<br>'
        f'Champaign County, IL · {date_min:%b %Y} – {date_max:%b %Y}</div>',
        unsafe_allow_html=True,
    )


# Apply filters
mask = (
    (raw["begin_datetime"].dt.date >= d_start)
    & (raw["begin_datetime"].dt.date <= d_end)
    & (raw["event_type"].isin(sel_types))
)
df = raw.loc[mask].reset_index(drop=True)

if df.empty:
    st.warning("No events match the current filters. Widen the date range or add event types.")
    st.stop()

kpi = data.kpi_summary(df)


# ===========================================================================
# 1. HERO
# ===========================================================================

years_span = (kpi["date_max"] - kpi["date_min"]).days / 365.25
theme.hero(
    st,
    "Two Decades of Severe Weather in Champaign County",
    f"NOAA Storm Events for Champaign County, Illinois · "
    f"{kpi['date_min'].strftime('%B %Y')} – {kpi['date_max'].strftime('%B %Y')}",
    eyebrow=f"Champaign County, IL  ·  {years_span:.0f} Years of Storm Reports",
)

# KPI row
deaths = kpi["deaths_total"]
inj = kpi["injuries_total"]
prop_str = components._money(kpi["damage_property"])
crop_str = components._money(kpi["damage_crops"])
theme.kpi_row(st, [
    ("Total Events",      f"{kpi['total_events']:,}",                  f"Across {len(df['event_type'].unique())} event types", ""),
    ("Total Damage",      components._money(kpi["damage_total"]),       f"{prop_str} property · {crop_str} crops",            "amber"),
    ("Casualties",        f"{kpi['casualties_total']}",                 f"{deaths} deaths · {inj} injuries",                   "warm"),
    ("Most Common",       kpi["most_common_event"],                     f"{(df['event_type']==kpi['most_common_event']).sum()} of {len(df):,} events", "cool"),
    ("Worst Year",        str(kpi["worst_year"]),                       f"{kpi['worst_year_count']} events recorded",          "cold"),
])


# ===========================================================================
# 2. EVENT-TYPE ANATOMY
# ===========================================================================

theme.section_header(
    st,
    "The Anatomy of a Champaign Storm",
    "What kind of severe weather actually hits Champaign County? "
    "Counts across the full date range, sorted by frequency.",
)

ebt = data.events_by_type(df)
fig = px.bar(
    ebt,
    x="count",
    y="event_type",
    orientation="h",
    color="event_type",
    color_discrete_map=theme.EVENT_COLORS,
    text="count",
)
fig.update_layout(
    showlegend=False,
    height=max(360, 26 * len(ebt) + 60),
    yaxis=dict(autorange="reversed", title=None),
    xaxis=dict(title="Number of recorded events", range=[0, ebt["count"].max() * 1.10]),
    margin=dict(l=10, r=30, t=20, b=40),
    uniformtext=dict(minsize=11, mode="show"),
)
fig.update_traces(
    textposition="outside",
    textfont=dict(color=theme.PALETTE["muted"], size=12, family=theme.FONT_FAMILY),
    cliponaxis=False,
    hovertemplate="<b>%{y}</b><br>%{x:,} events<extra></extra>",
)
st.plotly_chart(fig, width="stretch")


# ===========================================================================
# 3. TWO DECADES, YEAR BY YEAR
# ===========================================================================

theme.section_header(
    st,
    "Two Decades, Year by Year",
    "Every recorded event, stacked by category. Bars get taller in active "
    "convective seasons; thinner years aren't necessarily quiet — NOAA "
    "reporting practices have evolved over time.",
)

per_year = data.events_per_year(df)
# Order categories by overall frequency so the legend reads from common to rare.
cat_order = ebt["event_type"].tolist()
year_totals = per_year.groupby("year")["count"].sum()
avg_per_year = float(year_totals.mean())
fig = px.bar(
    per_year,
    x="year",
    y="count",
    color="event_type",
    category_orders={"event_type": cat_order},
    color_discrete_map=theme.EVENT_COLORS,
)
# Average reference line — gives the chart analytical weight at a glance.
fig.add_hline(
    y=avg_per_year,
    line_dash="dot",
    line_color=theme.PALETTE["muted"],
    line_width=1,
    annotation_text=f"Avg {avg_per_year:.0f}/yr",
    annotation_position="top right",
    annotation_font=dict(color=theme.PALETTE["muted"], size=11, family=theme.FONT_FAMILY),
    annotation_bgcolor="rgba(14,17,22,0.7)",
)
fig.update_layout(
    barmode="stack",
    height=460,
    xaxis=dict(title=None, dtick=2),
    yaxis=dict(title="Events per year"),
    legend=dict(orientation="h", y=-0.18, x=0, title=None),
    margin=dict(l=10, r=10, t=10, b=80),
)
fig.update_traces(hovertemplate="<b>%{x}</b><br>%{fullData.name}: %{y}<extra></extra>")
st.plotly_chart(fig, width="stretch")


# ===========================================================================
# 4. SEASONALITY
# ===========================================================================

theme.section_header(
    st,
    "When the Sky Turns",
    "Monthly intensity for the most common event types. The May–June "
    "convective peak is unmistakable — Champaign sits in a corridor where "
    "Gulf moisture meets continental air masses just as the jet stream is "
    "strengthening.",
)

heat = data.events_per_month_by_type(df, top_n=8)
month_labels = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
fig = go.Figure(
    go.Heatmap(
        z=heat.values,
        x=month_labels,
        y=heat.index.tolist(),
        colorscale=theme.SEVERITY_SCALE,
        showscale=True,
        colorbar=dict(
            title=dict(text="Events", font=dict(color=theme.PALETTE["muted"], size=12)),
            tickfont=dict(color=theme.PALETTE["muted"], size=11),
            outlinewidth=0,
            thickness=12,
            len=0.7,
        ),
        hovertemplate="<b>%{y}</b><br>%{x}: %{z} events<extra></extra>",
        xgap=2,
        ygap=2,
    )
)
fig.update_layout(
    height=380,
    yaxis=dict(autorange="reversed", title=None),
    xaxis=dict(title=None, side="top"),
    margin=dict(l=10, r=10, t=40, b=10),
)
st.plotly_chart(fig, width="stretch")


# ===========================================================================
# 5. WHERE IT HITS
# ===========================================================================

theme.section_header(
    st,
    "Where It Hits",
    "Each dot is a single event with known coordinates. Marker size scales "
    "with property damage (log-weighted so smaller events stay visible); "
    "color encodes event type. Area-wide events like winter storms and "
    "drought have no point location and aren't shown.",
)

geo = df[df["has_location"]].copy()
if not geo.empty:
    # Sizing model:
    #   - $0 events stay at the base radius (350 m).
    #   - Damaged events use log10($) mapped onto a wider radius range so the
    #     gap between $30K, $1M, and $60M is visually obvious.
    #   - We anchor the scale at $1K (log10 = 3) and $100M (log10 = 8) so the
    #     curve uses the full output range instead of compressing into one decade.
    dmg = geo["damage_total"].clip(lower=0).astype(float)
    BASE = 350.0
    SPAN = 4800.0  # max additional radius on top of BASE
    LOG_MIN, LOG_MAX = 3.0, 8.0  # $1K -> $100M
    log_d = np.log10(dmg.where(dmg > 0))  # NaN where dmg == 0
    norm = ((log_d - LOG_MIN) / (LOG_MAX - LOG_MIN)).clip(lower=0.0, upper=1.0)
    # Stronger power curve so the top tier pulls noticeably away from mid-tier.
    scaled = norm.pow(1.8) * SPAN
    geo["radius"] = (BASE + scaled.fillna(0.0)).astype(float)
    # Convert hex colors -> RGBA tuples for pydeck
    def hex_to_rgba(hx: str, a: int = 200) -> list[int]:
        hx = hx.lstrip("#")
        return [int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16), a]

    geo["fill_color"] = geo["event_type"].map(
        lambda e: hex_to_rgba(theme.EVENT_COLORS.get(e, "#F59E0B"), 200)
    )

    geo["damage_str"] = geo["damage_total"].apply(
        lambda x: components._money(x) if x > 0 else "—"
    )
    geo["date_str"] = geo["begin_datetime"].dt.strftime("%b %d, %Y")

    layer = pdk.Layer(
        "ScatterplotLayer",
        data=geo[["begin_lat", "begin_lon", "radius", "fill_color",
                  "event_type", "damage_str", "date_str", "magnitude",
                  "tor_scale", "casualties_total"]],
        get_position=["begin_lon", "begin_lat"],
        get_radius="radius",
        get_fill_color="fill_color",
        pickable=True,
        opacity=0.75,
        stroked=True,
        get_line_color=[20, 24, 30, 200],
        line_width_min_pixels=0.5,
    )

    view = pdk.ViewState(
        latitude=float(geo["begin_lat"].mean()),
        longitude=float(geo["begin_lon"].mean()),
        zoom=9.0,
        pitch=0,
    )

    deck = pdk.Deck(
        layers=[layer],
        initial_view_state=view,
        map_style="dark",
        tooltip={
            "html": (
                "<div style='font-family:Inter,sans-serif;font-size:12px;"
                "color:#E6E8EB;background:#161B22;border:1px solid #2A2F3A;"
                "border-radius:6px;padding:8px 10px;'>"
                "<div style='font-weight:600;font-size:13px;'>{event_type}</div>"
                "<div style='color:#8B92A0;margin-bottom:4px;'>{date_str}</div>"
                "<div>Damage: <b>{damage_str}</b></div>"
                "<div>Casualties: <b>{casualties_total}</b></div>"
                "</div>"
            ),
            "style": {"backgroundColor": "transparent"},
        },
    )
    st.pydeck_chart(deck, width="stretch")

    # Color legend — only types actually plotted, in frequency order.
    legend_types = (
        geo["event_type"].value_counts().index.tolist()
    )
    legend_items = [
        (t, theme.EVENT_COLORS.get(t, "#F59E0B")) for t in legend_types
    ]
    st.markdown(components.map_legend_html(legend_items), unsafe_allow_html=True)

    n_geo = len(geo)
    n_total = len(df)
    st.markdown(
        f'<div class="muted" style="margin-top:0.5rem;">'
        f'Showing {n_geo:,} of {n_total:,} events with valid coordinates '
        f'({n_geo/n_total:.0%}). Area-wide events without point locations are excluded.'
        f'</div>',
        unsafe_allow_html=True,
    )
else:
    st.markdown('<div class="muted">No geolocated events match the current filters.</div>',
                unsafe_allow_html=True)


# ===========================================================================
# 6. HALL OF FAME
# ===========================================================================

theme.section_header(
    st,
    "Worst on Record",
    "Headline events from the past two decades — the ones that became "
    "Champaign weather lore.",
)

stand = data.standout_events(df)
cards: list[str] = []

if stand["biggest_tornado"] is not None:
    e = stand["biggest_tornado"]
    cards.append(components.standout_card(
        "Strongest Tornado",
        e,
        headline=f"{e.get('tor_scale','?')} Tornado",
        subline=components._money(e["damage_total"]) + f" · {int(e['casualties_total'])} casualties",
        variant="warm",
    ))

if stand["largest_hail"] is not None:
    e = stand["largest_hail"]
    mag = e.get("magnitude")
    headline = f'{mag:.2f}" Hail' if pd.notna(mag) else "Largest Hail"
    cards.append(components.standout_card(
        "Largest Hail",
        e,
        headline=headline,
        subline=("softball-sized" if mag and mag >= 4.0 else
                 "baseball-sized" if mag and mag >= 2.75 else
                 "golf-ball-sized" if mag and mag >= 1.75 else "—"),
        variant="cool",
    ))

if stand["costliest_flood"] is not None:
    e = stand["costliest_flood"]
    cards.append(components.standout_card(
        "Costliest Flood",
        e,
        headline=f"{e['event_type']} · {components._money(e['damage_total'])}",
        subline=f"{int(e['casualties_total'])} casualties",
        variant="amber",
    ))

if stand["deadliest"] is not None:
    e = stand["deadliest"]
    cards.append(components.standout_card(
        "Most Casualties",
        e,
        headline=f"{int(e['casualties_total'])} casualties · {e['event_type']}",
        subline=f"{int(e['deaths_total'])} deaths · {int(e['injuries_total'])} injuries",
        variant="warm",
    ))

if stand["costliest_overall"] is not None:
    e = stand["costliest_overall"]
    # Skip if it duplicates one of the above
    already = {
        (stand["biggest_tornado"]["EVENT_ID"] if stand["biggest_tornado"] is not None else None),
        (stand["costliest_flood"]["EVENT_ID"]  if stand["costliest_flood"]  is not None else None),
    }
    if e["EVENT_ID"] not in already:
        cards.append(components.standout_card(
            "Costliest Event",
            e,
            headline=f"{e['event_type']} · {components._money(e['damage_total'])}",
            subline="Property + crop damage combined",
            variant="cold",
        ))

st.markdown(components.standout_grid(cards), unsafe_allow_html=True)


# ===========================================================================
# 7. METHODOLOGY
# ===========================================================================

st.markdown('<hr class="divider"/>', unsafe_allow_html=True)
methodology_html = (
    '<div class="methodology">'
    '<h4>Methodology &amp; Notes</h4>'
    '<div class="body">'
    '<b>Source.</b> NOAA National Centers for Environmental Information, '
    '<a href="https://www.ncdc.noaa.gov/stormevents/" target="_blank">Storm Events Database</a>. '
    f'Filtered to Champaign County, Illinois, {date_min:%B %Y} through {date_max:%B %Y} '
    f'({(date_max.toordinal()-date_min.toordinal())/365.25:.1f} years).'
    '<br><br>'
    '<b>Columns used.</b> EVENT_TYPE, BEGIN_DATE/TIME, MAGNITUDE, TOR_F_SCALE, '
    'DAMAGE_PROPERTY_NUM, DAMAGE_CROPS_NUM, DEATHS/INJURIES (direct &amp; indirect), '
    'BEGIN_LAT/LON, EVENT_NARRATIVE.'
    '<br><br>'
    '<b>Limitations.</b> NOAA reporting practices have evolved — apparent year-over-year '
    'trends partly reflect changes in observation networks and reporting standards, not '
    'pure climate signal. Roughly 18% of events (mostly area-wide categories like '
    'winter weather, drought, and excessive heat) have no point coordinates and do not '
    'appear on the map. Events without recorded property damage are drawn at the minimum '
    'marker size on the map. Damage figures are not adjusted for inflation. Tornado '
    'intensity uses Fujita (F-scale) for events before February 2007 and Enhanced Fujita '
    '(EF-scale) after.'
    '</div></div>'
)
st.markdown(methodology_html, unsafe_allow_html=True)

_render_ms = (time.perf_counter() - _render_start) * 1000
print(f"[render] {_render_ms:.0f} ms (filtered rows: {len(df)})")
