"""Reusable Streamlit UI primitives + the shared visual system.

Everything that makes the dashboard read like one deliberate deliverable —
the CSS theme, KPI tiles, chart styling, and the insight/recommendation
callouts — lives here so app.py stays a thin wiring layer.
"""

import html

import plotly.graph_objects as go
import streamlit as st

from src import config

# Config passed to every st.plotly_chart call: kill the modebar/logo so charts
# look like finished report exhibits, not editable notebooks.
PLOTLY_CONFIG = {"displayModeBar": False, "responsive": True}


# --------------------------------------------------------------------------- #
# Theme
# --------------------------------------------------------------------------- #
def inject_theme() -> None:
    """Inject the global CSS. Call once at the top of the app."""
    st.markdown(
        f"""
        <style>
        :root {{
            --ink: {config.INK};
            --navy: {config.NAVY};
            --primary: {config.PRIMARY};
            --pos: {config.POSITIVE};
            --neg: {config.NEGATIVE};
            --warn: {config.WARNING};
            --muted: {config.MUTED};
            --grid: {config.GRID};
            --border: {config.BORDER};
            --card: {config.CARD};
            --bg: {config.BG};
        }}
        html, body, [class*="css"] {{ font-family: {config.FONT_FAMILY}; }}
        .stApp {{ background: var(--bg); }}
        .block-container {{ padding-top: 2.2rem; padding-bottom: 3rem; max-width: 1500px; }}
        #MainMenu, footer, header [data-testid="stToolbar"] {{ visibility: hidden; }}

        h1, h2, h3, h4 {{ color: var(--ink); font-weight: 700; letter-spacing: -0.01em; }}
        .stApp p, .stApp li, .stApp label {{ color: #22303C; }}

        /* Masthead */
        .masthead {{
            display:flex; justify-content:space-between; align-items:flex-end;
            border-bottom: 2px solid var(--ink); padding-bottom: 12px; margin-bottom: 6px;
        }}
        .masthead .title {{ font-size: 1.7rem; font-weight: 800; color: var(--ink);
            letter-spacing:-0.02em; line-height:1.1; }}
        .masthead .subtitle {{ font-size: 0.9rem; color: var(--muted); margin-top:2px; }}
        .masthead .meta {{ text-align:right; font-size:0.72rem; color: var(--muted);
            text-transform:uppercase; letter-spacing:0.08em; line-height:1.5; }}
        .masthead .meta b {{ color: var(--ink); }}

        /* Section header */
        .sec {{ margin: 26px 0 6px 0; }}
        .sec .eyebrow {{ font-size:0.7rem; font-weight:700; text-transform:uppercase;
            letter-spacing:0.12em; color: var(--primary); }}
        .sec .h {{ font-size:1.28rem; font-weight:750; color:var(--ink); margin-top:1px; }}
        .sec .sub {{ font-size:0.9rem; color:#5B6B7A; margin-top:2px; }}

        /* KPI tiles */
        .kpi {{
            background: var(--card); border:1px solid var(--border); border-radius:12px;
            padding:14px 16px 13px; height:100%;
            box-shadow: 0 1px 2px rgba(15,31,51,0.04), 0 1px 1px rgba(15,31,51,0.03);
        }}
        .kpi .lab {{ font-size:0.72rem; font-weight:650; text-transform:uppercase;
            letter-spacing:0.06em; color: var(--muted); }}
        .kpi .val {{ font-size:1.72rem; font-weight:780; color: var(--ink);
            font-variant-numeric: tabular-nums; line-height:1.15; margin-top:2px; }}
        .kpi .row {{ display:flex; align-items:center; gap:8px; margin-top:4px; }}
        .kpi .chip {{ font-size:0.76rem; font-weight:700; padding:1px 7px; border-radius:20px;
            font-variant-numeric: tabular-nums; }}
        .kpi .chip.pos {{ color: var(--pos); background: rgba(14,159,110,0.12); }}
        .kpi .chip.neg {{ color: var(--neg); background: rgba(224,36,36,0.10); }}
        .kpi .chip.flat {{ color: var(--muted); background: rgba(100,116,139,0.12); }}
        .kpi .ctx {{ font-size:0.75rem; color:#6B7A88; }}
        .kpi.accent {{ border-top:3px solid var(--primary); }}
        .kpi.pos-accent {{ border-top:3px solid var(--pos); }}
        .kpi.neg-accent {{ border-top:3px solid var(--neg); }}

        /* Insight / recommendation callouts */
        .insight {{ border:1px solid var(--border); border-left:4px solid var(--primary);
            background: var(--card); border-radius:8px; padding:11px 14px; margin:6px 0 4px; }}
        .insight.good {{ border-left-color: var(--pos); }}
        .insight.warn {{ border-left-color: var(--warn); }}
        .insight.bad {{ border-left-color: var(--neg); }}
        .insight .find {{ font-size:0.92rem; color: var(--ink); }}
        .insight .find b {{ color: var(--ink); }}
        .insight .act {{ font-size:0.84rem; color:#5B6B7A; margin-top:4px; }}
        .insight .act b {{ color: var(--ink); }}

        /* Read-list (executive summary bullets) */
        .readlist {{ background:var(--card); border:1px solid var(--border); border-radius:12px;
            padding:6px 4px; }}
        .readlist .item {{ display:flex; gap:12px; padding:11px 16px;
            border-bottom:1px solid var(--grid); }}
        .readlist .item:last-child {{ border-bottom:none; }}
        .readlist .dot {{ flex:0 0 8px; width:8px; height:8px; border-radius:50%; margin-top:6px; }}
        .readlist .txt {{ font-size:0.92rem; color:#2A3742; }}
        .readlist .txt b {{ color: var(--ink); }}

        /* Definition list (methodology / data dictionary) */
        .defs {{ background:var(--card); border:1px solid var(--border); border-radius:12px;
            padding:2px 4px; }}
        .defs .d {{ padding:11px 16px; border-bottom:1px solid var(--grid); }}
        .defs .d:last-child {{ border-bottom:none; }}
        .defs .t {{ font-size:0.85rem; font-weight:700; color:var(--ink); }}
        .defs .t code {{ background:#F1F5F9; border-radius:4px; padding:1px 5px;
            font-size:0.8rem; color:#334155; }}
        .defs .x {{ font-size:0.85rem; color:#5B6B7A; margin-top:3px; line-height:1.5; }}

        /* Sidebar */
        section[data-testid="stSidebar"] {{ background:#FFFFFF;
            border-right:1px solid var(--border); }}
        section[data-testid="stSidebar"] .block-container {{ padding-top:1.4rem; }}

        /* Dataframe polish */
        [data-testid="stDataFrame"] {{ border:1px solid var(--border); border-radius:10px; }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def masthead(
    title: str,
    subtitle: str,
    as_of: str,
    rows: str,
    source: str = "Udacity A/B test",
    unit: str = "users analyzed",
) -> None:
    """Render the dashboard masthead.

    `source` and `unit` are parameterized because this component is shared
    across all portfolio projects (P1=Superstore, P2=Online Retail,
    P3=Udacity A/B, P4=IBM HR, P5=geospatial). Defaults to P3's labels.
    """
    st.markdown(
        f"""
        <div class="masthead">
          <div>
            <div class="title">{html.escape(title)}</div>
            <div class="subtitle">{html.escape(subtitle)}</div>
          </div>
          <div class="meta">Source · {html.escape(source)}<br>{rows} {html.escape(unit)}<br>
            Data as of <b>{as_of}</b></div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def section_header(title: str, subtitle: str | None = None, eyebrow: str | None = None) -> None:
    eb = f'<div class="eyebrow">{html.escape(eyebrow)}</div>' if eyebrow else ""
    sub = f'<div class="sub">{html.escape(subtitle)}</div>' if subtitle else ""
    st.markdown(
        f'<div class="sec">{eb}<div class="h">{html.escape(title)}</div>{sub}</div>',
        unsafe_allow_html=True,
    )


# --------------------------------------------------------------------------- #
# KPI tiles
# --------------------------------------------------------------------------- #
def _chip(delta: str | None, good: str) -> str:
    """good: 'up' (green when +), 'down' (green when -), or 'none'."""
    if not delta:
        return ""
    cls = "flat"
    if good != "none":
        is_pos = delta.strip().startswith("+") or (
            not delta.strip().startswith("-") and any(c.isdigit() for c in delta)
        )
        favorable = is_pos if good == "up" else not is_pos
        cls = "pos" if favorable else "neg"
    arrow = "▲" if delta.strip().startswith("+") else ("▼" if delta.strip().startswith("-") else "")
    return f'<span class="chip {cls}">{arrow} {html.escape(delta.strip())}</span>'


def kpi_tile(
    label: str,
    value: str,
    delta: str | None = None,
    delta_good: str = "up",
    context: str | None = None,
    accent: str | None = None,
) -> str:
    """Return HTML for one KPI tile. accent in {None,'accent','pos-accent','neg-accent'}."""
    acc = f" {accent}" if accent else ""
    chip = _chip(delta, delta_good)
    ctx = f'<span class="ctx">{html.escape(context)}</span>' if context else ""
    row = (
        f'<div class="row">{chip}{ctx}</div>' if (chip or ctx) else '<div class="row">&nbsp;</div>'
    )
    return (
        f'<div class="kpi{acc}"><div class="lab">{html.escape(label)}</div>'
        f'<div class="val">{html.escape(value)}</div>{row}</div>'
    )


def kpi_band(tiles: list[dict]) -> None:
    """Render a row of KPI tiles. Each dict maps to kpi_tile kwargs."""
    cols = st.columns(len(tiles), gap="small")
    for col, t in zip(cols, tiles):
        with col:
            st.markdown(kpi_tile(**t), unsafe_allow_html=True)


# --------------------------------------------------------------------------- #
# Insight / recommendation callouts
# --------------------------------------------------------------------------- #
def insight(finding: str, action: str | None = None, tone: str = "info") -> None:
    """A finding + optional 'so what / do this' line. tone: info|good|warn|bad.

    `finding` and `action` may contain **bold** markdown-style spans, which we
    convert to <b> after escaping.
    """

    def fmt(t: str) -> str:
        t = html.escape(t)
        while "**" in t:
            t = t.replace("**", "<b>", 1).replace("**", "</b>", 1)
        return t

    act = f'<div class="act"><b>Do →</b> {fmt(action)}</div>' if action else ""
    st.markdown(
        f'<div class="insight {tone}"><div class="find">{fmt(finding)}</div>{act}</div>',
        unsafe_allow_html=True,
    )


def def_list(items: list[tuple[str, str]]) -> None:
    """Definition rows: list of (term, explanation). Supports **bold** and `code`."""

    def fmt(t: str) -> str:
        t = html.escape(t)
        while "**" in t:
            t = t.replace("**", "<b>", 1).replace("**", "</b>", 1)
        while "`" in t:
            t = t.replace("`", "<code>", 1).replace("`", "</code>", 1)
        return t

    rows = "".join(
        f'<div class="d"><div class="t">{fmt(term)}</div>' f'<div class="x">{fmt(desc)}</div></div>'
        for term, desc in items
    )
    st.markdown(f'<div class="defs">{rows}</div>', unsafe_allow_html=True)


def read_list(items: list[tuple[str, str]]) -> None:
    """Executive 'read' block: list of (tone, text) where tone sets the dot color."""
    colors = {
        "good": config.POSITIVE,
        "bad": config.NEGATIVE,
        "warn": config.WARNING,
        "info": config.PRIMARY,
    }

    def fmt(t: str) -> str:
        t = html.escape(t)
        while "**" in t:
            t = t.replace("**", "<b>", 1).replace("**", "</b>", 1)
        return t

    rows = "".join(
        f'<div class="item"><div class="dot" style="background:{colors.get(tone, config.PRIMARY)}">'
        f'</div><div class="txt">{fmt(text)}</div></div>'
        for tone, text in items
    )
    st.markdown(f'<div class="readlist">{rows}</div>', unsafe_allow_html=True)


# --------------------------------------------------------------------------- #
# Chart styling — one template applied to every figure
# --------------------------------------------------------------------------- #
def style_fig(
    fig: go.Figure,
    height: int = 360,
    money_y: bool = False,
    pct_y: bool = False,
    show_legend: bool = False,
) -> go.Figure:
    """Apply the shared visual template to a Plotly figure and return it."""
    fig.update_layout(
        height=height,
        margin=dict(l=8, r=12, t=18, b=8),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=config.FONT_FAMILY, size=13, color=config.INK),
        showlegend=show_legend,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            x=0,
            bgcolor="rgba(0,0,0,0)",
            font=dict(size=12, color=config.NEUTRAL),
        ),
        hoverlabel=dict(
            bgcolor="white",
            bordercolor=config.BORDER,
            font=dict(family=config.FONT_FAMILY, size=12, color=config.INK),
        ),
        hovermode="x unified",
    )
    fig.update_xaxes(
        showgrid=False,
        showline=True,
        linecolor=config.GRID,
        linewidth=1,
        ticks="outside",
        tickcolor=config.GRID,
        ticklen=4,
        tickfont=dict(size=11.5, color=config.NEUTRAL),
        title_font=dict(size=12, color=config.NEUTRAL),
    )
    fig.update_yaxes(
        showgrid=True,
        gridcolor=config.GRID,
        gridwidth=1,
        zeroline=True,
        zerolinecolor=config.BORDER,
        zerolinewidth=1,
        showline=False,
        tickfont=dict(size=11.5, color=config.NEUTRAL),
        title_font=dict(size=12, color=config.NEUTRAL),
    )
    if money_y:
        fig.update_yaxes(tickprefix="$", tickformat=",.0f")
    if pct_y:
        fig.update_yaxes(tickformat=".0%")
    return fig


# --------------------------------------------------------------------------- #
# Back-compat thin wrappers (older callers / any external references)
# --------------------------------------------------------------------------- #
def kpi_card(label: str, value: str, delta: str | None = None, delta_good: str = "up") -> None:
    st.markdown(kpi_tile(label, value, delta=delta, delta_good=delta_good), unsafe_allow_html=True)


def kpi_row(items: list[dict]) -> None:
    kpi_band(
        [
            {
                "label": i["label"],
                "value": i["value"],
                "delta": i.get("delta"),
                "delta_good": i.get("delta_good", "up"),
            }
            for i in items
        ]
    )


def insight_callout(text: str) -> None:
    insight(text)
