"""Design system: palette, typography, Plotly template, and CSS injection.

Single source of truth for the visual language of the dashboard. Import
``apply_theme(st)`` once at the top of app.py to register the Plotly
template, inject Google Fonts, and load the CSS.
"""
from __future__ import annotations

import plotly.graph_objects as go
import plotly.io as pio


# ---------------------------------------------------------------------------
# Palette
# ---------------------------------------------------------------------------

PALETTE = {
    # Surfaces
    "bg":            "#0E1116",   # page background
    "surface":       "#161B22",   # cards, sidebar
    "surface_2":     "#1F2630",   # hover / nested surface
    "border":        "#2A2F3A",   # subtle separators
    # Type
    "text":          "#E6E8EB",   # primary text
    "muted":         "#8B92A0",   # secondary text / captions
    "muted_2":       "#5A6170",   # gridlines / very low emphasis
    # Accents
    "accent":        "#F59E0B",   # primary highlight (amber)
    "accent_warm":   "#EF4444",   # severe / damage / death (red)
    "accent_cool":   "#38BDF8",   # cool secondary (sky)
    "accent_cold":   "#A78BFA",   # winter (violet)
    "accent_green":  "#22C55E",   # safe / no-damage encoding
}

# Categorical color sequence for event types. Stable, ordered so the most
# common types get the most distinct colors. Same event type -> same color
# everywhere in the app (we apply this manually per chart, not just via
# the template default sequence).
EVENT_COLORS: dict[str, str] = {
    "Thunderstorm Wind":       "#F59E0B",   # amber
    "Hail":                    "#38BDF8",   # sky
    "Flash Flood":             "#3B82F6",   # blue
    "Flood":                   "#1D4ED8",   # deep blue
    "Tornado":                 "#EF4444",   # red
    "High Wind":               "#FBBF24",   # gold
    "Strong Wind":             "#FCD34D",   # pale gold
    "Lightning":               "#FDE047",   # yellow
    "Heavy Snow":              "#A78BFA",   # violet
    "Winter Weather":          "#C4B5FD",   # pale violet
    "Winter Storm":            "#8B5CF6",   # deeper violet
    "Blizzard":                "#7C3AED",   # purple
    "Ice Storm":               "#E0E7FF",   # very pale lavender
    "Frost/Freeze":            "#93C5FD",   # pale blue
    "Cold/Wind Chill":         "#60A5FA",   # blue
    "Extreme Cold/Wind Chill": "#2563EB",   # strong blue
    "Excessive Heat":          "#F97316",   # orange
    "Heat":                    "#FB923C",   # pale orange
    "Drought":                 "#A16207",   # ochre
    "Wildfire":                "#DC2626",   # crimson
    "Dust Storm":              "#B45309",   # rust
    "Dense Fog":               "#94A3B8",   # slate
}

# Sequential ramp for damage / severity (low -> high). Custom amber->red
# so it carries semantic weight ("hotter = worse") without looking like
# default Plotly viridis.
SEVERITY_SCALE = [
    [0.00, "#1F2630"],
    [0.20, "#5A4419"],
    [0.45, "#A16207"],
    [0.70, "#F59E0B"],
    [0.90, "#EF4444"],
    [1.00, "#FCA5A5"],
]


# ---------------------------------------------------------------------------
# Typography
# ---------------------------------------------------------------------------

FONT_FAMILY = (
    "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif"
)

TYPE_SCALE = {
    "hero":     "48px",
    "section":  "28px",
    "sub":      "18px",
    "body":     "15px",
    "caption":  "13px",
}


# ---------------------------------------------------------------------------
# Plotly template
# ---------------------------------------------------------------------------

PLOTLY_TEMPLATE_NAME = "champaign_dark"


def _build_plotly_template() -> go.layout.Template:
    return go.layout.Template(
        layout=go.Layout(
            font=dict(family=FONT_FAMILY, color=PALETTE["text"], size=13),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            colorway=[
                PALETTE["accent"], PALETTE["accent_cool"], PALETTE["accent_warm"],
                PALETTE["accent_cold"], PALETTE["accent_green"], "#FBBF24",
                "#F97316", "#94A3B8",
            ],
            hoverlabel=dict(
                bgcolor=PALETTE["surface_2"],
                bordercolor=PALETTE["border"],
                font=dict(family=FONT_FAMILY, color=PALETTE["text"], size=12),
            ),
            margin=dict(l=10, r=10, t=40, b=10),
            xaxis=dict(
                showgrid=False,
                zeroline=False,
                linecolor=PALETTE["border"],
                tickcolor=PALETTE["border"],
                tickfont=dict(color=PALETTE["muted"], size=12),
                title=dict(font=dict(color=PALETTE["muted"], size=13)),
            ),
            yaxis=dict(
                showgrid=True,
                gridcolor=PALETTE["border"],
                gridwidth=1,
                zeroline=False,
                linecolor=PALETTE["border"],
                tickcolor=PALETTE["border"],
                tickfont=dict(color=PALETTE["muted"], size=12),
                title=dict(font=dict(color=PALETTE["muted"], size=13)),
            ),
            legend=dict(
                font=dict(color=PALETTE["muted"], size=12),
                bgcolor="rgba(0,0,0,0)",
                bordercolor="rgba(0,0,0,0)",
            ),
            colorscale=dict(sequential=SEVERITY_SCALE),
            title=dict(
                font=dict(family=FONT_FAMILY, color=PALETTE["text"], size=18),
                x=0.0, xanchor="left",
            ),
        )
    )


# ---------------------------------------------------------------------------
# CSS
# ---------------------------------------------------------------------------

def _build_css() -> str:
    p = PALETTE
    t = TYPE_SCALE
    return f"""
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

    html, body, [class*="css"], .stApp {{
        font-family: {FONT_FAMILY};
        color: {p['text']};
        background-color: {p['bg']};
    }}

    /* Hide only the chrome we don't want — never touch the sidebar
       toggle area or the entire header, otherwise users can lose the
       ability to re-open a collapsed sidebar. */
    #MainMenu {{ visibility: hidden; }}
    footer {{ visibility: hidden; }}
    header[data-testid="stHeader"] {{
        background: transparent;
    }}
    [data-testid="stDecoration"] {{ display: none; }}
    /* Hide the Deploy button across Streamlit versions (the data-testid
       has changed several times). All these target the deploy CTA only —
       the sidebar collapse/expand control lives in a separate container. */
    [data-testid="stDeployButton"],
    [data-testid="stAppDeployButton"],
    [data-testid="stToolbarActions"],
    [data-testid="stToolbarActionButton"] {{
        display: none !important;
    }}

    /* Tighten the default top padding so the hero sits high */
    .block-container {{
        padding-top: 2rem;
        padding-bottom: 4rem;
        max-width: 1200px;
    }}

    /* === Typography === */
    .hero-eyebrow {{
        font-size: 12px;
        font-weight: 600;
        letter-spacing: 0.18em;
        text-transform: uppercase;
        color: {p['accent']};
        margin: 0 0 0.6rem 0;
    }}
    .hero-eyebrow .dot {{
        display: inline-block;
        width: 6px;
        height: 6px;
        border-radius: 50%;
        background: {p['accent']};
        margin-right: 10px;
        vertical-align: middle;
        margin-bottom: 2px;
    }}
    .hero-title {{
        font-size: {t['hero']};
        font-weight: 700;
        line-height: 1.05;
        letter-spacing: -0.02em;
        color: {p['text']};
        margin: 0 0 0.4rem 0;
    }}
    .hero-subtitle {{
        font-size: {t['sub']};
        font-weight: 400;
        color: {p['muted']};
        margin: 0 0 2.5rem 0;
        line-height: 1.5;
    }}
    .section-header {{
        font-size: {t['section']};
        font-weight: 600;
        letter-spacing: -0.01em;
        color: {p['text']};
        margin: 3rem 0 0.25rem 0;
        padding-left: 14px;
        border-left: 3px solid {p['accent']};
        line-height: 1.2;
    }}
    .section-caption {{
        font-size: {t['body']};
        color: {p['muted']};
        margin: 0 0 1.25rem 14px;
        line-height: 1.55;
        max-width: 720px;
    }}
    .muted {{
        color: {p['muted']};
        font-size: {t['caption']};
        line-height: 1.55;
    }}
    .divider {{
        height: 1px;
        background: linear-gradient(to right, {p['border']} 0%, transparent 100%);
        margin: 2.5rem 0 1rem 0;
        border: 0;
    }}

    /* === KPI cards === */
    .kpi-row {{
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
        gap: 14px;
        margin-bottom: 0.5rem;
    }}
    .kpi-card {{
        background: {p['surface']};
        border: 1px solid {p['border']};
        border-radius: 10px;
        padding: 18px 20px;
        position: relative;
        overflow: hidden;
        transition: border-color 120ms ease;
    }}
    .kpi-card:hover {{
        border-color: {p['muted_2']};
    }}
    .kpi-card::before {{
        content: "";
        position: absolute;
        left: 0; top: 0; bottom: 0;
        width: 3px;
        background: {p['accent']};
        opacity: 0.85;
    }}
    .kpi-card.warm::before  {{ background: {p['accent_warm']}; }}
    .kpi-card.cool::before  {{ background: {p['accent_cool']}; }}
    .kpi-card.cold::before  {{ background: {p['accent_cold']}; }}

    .kpi-label {{
        font-size: 11px;
        font-weight: 500;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        color: {p['muted']};
        margin: 0 0 8px 0;
    }}
    .kpi-value {{
        font-size: 30px;
        font-weight: 700;
        line-height: 1.1;
        color: {p['text']};
        margin: 0;
        font-feature-settings: "tnum";
    }}
    .kpi-detail {{
        font-size: {t['caption']};
        color: {p['muted']};
        margin-top: 6px;
    }}

    /* === Tag chip === */
    .tag {{
        display: inline-block;
        font-size: 11px;
        font-weight: 600;
        letter-spacing: 0.04em;
        text-transform: uppercase;
        padding: 3px 9px;
        border-radius: 999px;
        background: {p['surface_2']};
        color: {p['muted']};
        border: 1px solid {p['border']};
        margin-right: 6px;
    }}
    .tag.amber  {{ color: {p['accent']};      border-color: {p['accent']}55;     background: {p['accent']}14; }}
    .tag.red    {{ color: {p['accent_warm']}; border-color: {p['accent_warm']}55; background: {p['accent_warm']}14; }}
    .tag.cool   {{ color: {p['accent_cool']}; border-color: {p['accent_cool']}55; background: {p['accent_cool']}14; }}
    .tag.cold   {{ color: {p['accent_cold']}; border-color: {p['accent_cold']}55; background: {p['accent_cold']}14; }}

    /* === Sidebar polish === */
    section[data-testid="stSidebar"] {{
        background-color: {p['surface']};
        border-right: 1px solid {p['border']};
    }}
    section[data-testid="stSidebar"] .stMarkdown,
    section[data-testid="stSidebar"] label {{
        color: {p['text']};
    }}

    /* Plotly chart container — remove default white card */
    [data-testid="stPlotlyChart"] > div {{
        background: transparent !important;
    }}
    """


# ---------------------------------------------------------------------------
# Public entry points
# ---------------------------------------------------------------------------

def register_plotly_template() -> None:
    pio.templates[PLOTLY_TEMPLATE_NAME] = _build_plotly_template()
    pio.templates.default = PLOTLY_TEMPLATE_NAME


def apply_theme(st) -> None:
    """Inject CSS and register the Plotly template. Call once at app start."""
    from components import EXTRA_CSS
    register_plotly_template()
    st.markdown(f"<style>{_build_css()}{EXTRA_CSS}</style>", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Component helpers (small HTML snippets so app.py stays readable)
# ---------------------------------------------------------------------------

def hero(st, title: str, subtitle: str, eyebrow: str = "") -> None:
    eyebrow_html = (
        f'<div class="hero-eyebrow"><span class="dot"></span>{eyebrow}</div>'
        if eyebrow
        else ""
    )
    st.markdown(
        f'{eyebrow_html}'
        f'<div class="hero-title">{title}</div>'
        f'<div class="hero-subtitle">{subtitle}</div>',
        unsafe_allow_html=True,
    )


def section_header(st, title: str, caption: str = "") -> None:
    st.markdown(f'<div class="section-header">{title}</div>', unsafe_allow_html=True)
    if caption:
        st.markdown(f'<div class="section-caption">{caption}</div>', unsafe_allow_html=True)


def kpi_card_html(label: str, value: str, detail: str = "", variant: str = "") -> str:
    cls = f"kpi-card {variant}".strip()
    detail_html = f'<div class="kpi-detail">{detail}</div>' if detail else ""
    return (
        f'<div class="{cls}">'
        f'<div class="kpi-label">{label}</div>'
        f'<div class="kpi-value">{value}</div>'
        f'{detail_html}'
        f'</div>'
    )


def kpi_row(st, cards: list[tuple[str, str, str, str]]) -> None:
    """``cards`` = list of (label, value, detail, variant)."""
    inner = "".join(kpi_card_html(*c) for c in cards)
    st.markdown(f'<div class="kpi-row">{inner}</div>', unsafe_allow_html=True)


def tag(text: str, color: str = "") -> str:
    cls = f"tag {color}".strip()
    return f'<span class="{cls}">{text}</span>'
