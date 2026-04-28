"""Reusable UI components for dashboard sections."""
from __future__ import annotations

import html

import pandas as pd

import theme


def _esc(x: object) -> str:
    return html.escape(str(x))


def _money(x: float) -> str:
    if x >= 1e9:
        return f"${x/1e9:.2f}B"
    if x >= 1e6:
        return f"${x/1e6:.1f}M"
    if x >= 1e3:
        return f"${x/1e3:.0f}K"
    return f"${x:,.0f}"


def standout_card(
    title: str,
    event: pd.Series,
    *,
    headline: str,
    subline: str,
    variant: str = "amber",
) -> str:
    """Render a 'Hall of Fame' card with a narrative pull-quote."""
    def _str(v) -> str:
        if v is None or (isinstance(v, float) and pd.isna(v)):
            return ""
        return str(v).strip()

    narrative = _str(event.get("narrative"))
    if not narrative:
        narrative = _str(event.get("episode_narrative"))
    try:
        d = pd.to_datetime(event["begin_datetime"])
        date = f"{d.strftime('%B')} {d.day}, {d.year}"
    except Exception:
        date = str(event["begin_datetime"])

    narr_html = (
        f'<div class="standout-narrative">{_esc(narrative)}</div>'
        if narrative
        else '<div class="standout-narrative muted-italic">No narrative recorded.</div>'
    )

    return (
        f'<div class="standout-card {variant}">'
        f'<div class="standout-eyebrow">{_esc(title)}</div>'
        f'<div class="standout-headline">{_esc(headline)}</div>'
        f'<div class="standout-subline">{_esc(subline)} · {_esc(date)}</div>'
        f'{narr_html}'
        f'</div>'
    )


def standout_grid(cards_html: list[str]) -> str:
    inner = "".join(cards_html)
    return f'<div class="standout-grid">{inner}</div>'


def map_legend_html(items: list[tuple[str, str]]) -> str:
    """``items`` = list of (event_type_label, hex_color)."""
    chips = "".join(
        f'<span class="item"><span class="swatch" style="background:{_esc(color)};"></span>{_esc(label)}</span>'
        for label, color in items
    )
    return f'<div class="map-legend">{chips}</div>'


# Extra CSS appended to theme.py via a helper so app.py can inject in one go.
EXTRA_CSS = """
.standout-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
    gap: 16px;
    margin-top: 0.5rem;
}
.standout-card {
    background: #161B22;
    border: 1px solid #2A2F3A;
    border-radius: 10px;
    padding: 22px 24px;
    position: relative;
    overflow: hidden;
}
.standout-card::before {
    content: "";
    position: absolute;
    left: 0; top: 0; bottom: 0;
    width: 3px;
    background: #F59E0B;
}
.standout-card.warm::before { background: #EF4444; }
.standout-card.cool::before { background: #38BDF8; }
.standout-card.cold::before { background: #A78BFA; }
.standout-eyebrow {
    font-size: 11px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.1em;
    color: #8B92A0;
    margin: 0 0 10px 0;
}
.standout-headline {
    font-size: 22px;
    font-weight: 700;
    line-height: 1.2;
    color: #E6E8EB;
    margin: 0 0 4px 0;
    letter-spacing: -0.01em;
}
.standout-subline {
    font-size: 13px;
    color: #8B92A0;
    margin: 0 0 14px 0;
}
.standout-narrative {
    font-size: 14px;
    color: #C9CDD4;
    line-height: 1.6;
    border-top: 1px solid #2A2F3A;
    padding-top: 14px;
}
.muted-italic {
    color: #5A6170;
    font-style: italic;
}

/* Map color legend */
.map-legend {
    display: flex;
    flex-wrap: wrap;
    gap: 8px 14px;
    margin: 10px 0 0 0;
    padding: 10px 12px;
    background: #11151B;
    border: 1px solid #2A2F3A;
    border-radius: 8px;
    font-size: 12px;
    color: #C9CDD4;
}
.map-legend .item {
    display: inline-flex;
    align-items: center;
    gap: 6px;
}
.map-legend .swatch {
    width: 10px;
    height: 10px;
    border-radius: 50%;
    display: inline-block;
}

/* Methodology footer */
.methodology {
    background: #11151B;
    border: 1px solid #2A2F3A;
    border-radius: 10px;
    padding: 18px 22px;
    margin-top: 1rem;
}
.methodology h4 {
    font-size: 11px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: #8B92A0;
    margin: 0 0 8px 0;
}
.methodology .body {
    font-size: 13px;
    color: #8B92A0;
    line-height: 1.65;
}
.methodology a { color: #F59E0B; text-decoration: none; }
.methodology a:hover { text-decoration: underline; }
"""
