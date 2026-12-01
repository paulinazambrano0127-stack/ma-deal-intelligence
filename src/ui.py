"""Visual system: monochrome, editorial layout. Black, white and greys only.

Fonts: Inter Tight (display and text) and JetBrains Mono (labels and numbers), loaded from Google Fonts.
"""

from __future__ import annotations

import html

import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

INK, CHARCOAL, GREY, SILVER, MIST, PAPER = "#0a0a0a", "#3f3f3f", "#8a8a8a", "#c9c9c9", "#efefef", "#ffffff"
SANS = "Inter Tight, Inter, Helvetica Neue, Arial, sans-serif"
MONO = "JetBrains Mono, IBM Plex Mono, Menlo, monospace"

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter+Tight:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;500&display=swap');

html, body, [class*="css"], .stApp, .stMarkdown, p, li, label, input, textarea, button {{
    font-family: {SANS} !important; color: {INK};
}}
.stApp {{ background: {PAPER}; }}
.block-container {{ padding-top: 2.2rem; max-width: 1280px; }}
h1, h2, h3, h4 {{ font-family: {SANS} !important; letter-spacing: -0.03em; font-weight: 600 !important; color: {INK}; }}
code {{ font-family: {MONO} !important; background: {MIST} !important; color: {INK} !important; }}

/* Sidebar */
[data-testid="stSidebar"] {{ background: {INK}; border-right: none; }}
[data-testid="stSidebar"] * {{ color: {PAPER} !important; }}
[data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3 {{
    font-family: {MONO} !important; font-size: 0.72rem !important; text-transform: uppercase;
    letter-spacing: 0.14em; font-weight: 500 !important; color: {SILVER} !important; margin-top: 1.4rem;
}}
[data-testid="stSidebar"] [data-baseweb="select"] > div {{ background: #1c1c1c; border: 1px solid #333; border-radius: 0; }}
[data-testid="stSidebar"] [data-baseweb="tag"] {{ background: {PAPER} !important; border-radius: 0; }}
[data-testid="stSidebar"] [data-baseweb="tag"] * {{ color: {INK} !important; }}
[data-testid="stSidebar"] .stButton button {{ background: transparent; border: 1px solid {PAPER}; border-radius: 0; }}

/* Buttons */
.stButton button, .stDownloadButton button, .stFormSubmitButton button {{
    border-radius: 0 !important; border: 1px solid {INK} !important; font-family: {MONO} !important;
    text-transform: uppercase; letter-spacing: 0.08em; font-size: 0.75rem !important;
}}
.stFormSubmitButton button, .stDownloadButton button:hover, .stButton button:hover {{
    background: {INK} !important; color: {PAPER} !important;
}}
.stFormSubmitButton button p, .stDownloadButton button:hover p, .stButton button:hover p {{ color: {PAPER} !important; }}

/* Inputs */
[data-baseweb="input"], [data-baseweb="select"] > div {{ border-radius: 0 !important; }}
[data-testid="stForm"] {{ border: 1px solid {INK}; border-radius: 0; padding: 1.6rem; }}

/* Tabs */
[data-testid="stTabs"] [role="tablist"] {{ gap: 0; border-bottom: 1px solid {INK}; }}
[data-testid="stTabs"] [role="tab"] {{
    font-family: {MONO} !important; text-transform: uppercase; letter-spacing: 0.1em; font-size: 0.72rem;
    padding: 0.7rem 1.1rem; color: {GREY};
}}
[data-testid="stTabs"] [role="tab"] p {{ font-family: {MONO} !important; font-size: 0.72rem; }}
[data-testid="stTabs"] [role="tab"][aria-selected="true"] {{ background: {INK}; color: {PAPER}; }}
[data-testid="stTabs"] [role="tab"][aria-selected="true"] p {{ color: {PAPER} !important; }}
[data-baseweb="tab-highlight"], [data-baseweb="tab-border"] {{ display: none; }}

/* Metrics */
[data-testid="stMetric"] {{ border-top: 1px solid {INK}; padding-top: 0.6rem; }}
[data-testid="stMetricLabel"] p {{ font-family: {MONO} !important; text-transform: uppercase; letter-spacing: 0.1em;
    font-size: 0.68rem !important; color: {GREY} !important; }}
[data-testid="stMetricValue"] {{ font-weight: 300; letter-spacing: -0.03em; }}

/* Expanders, alerts, dataframes */
[data-testid="stExpander"] details {{ border-radius: 0; border: 1px solid {SILVER}; }}
[data-testid="stAlert"] {{ border-radius: 0; background: {MIST}; color: {INK}; }}
[data-testid="stDataFrame"] {{ border: 1px solid {SILVER}; }}
[data-testid="stSlider"] [role="slider"] {{ background: {INK}; border-radius: 0; }}
.stCaption, [data-testid="stCaptionContainer"] {{ color: {GREY} !important; }}

/* Custom components */
[class^="m-"], [class*=" m-"], [class^="m-"] *, [class*=" m-"] * {{ font-family: {SANS}; }}
.m-eyebrow, .m-eyebrow * {{ font-family: {MONO} !important; }}
.m-eyebrow {{ font-family: {MONO}; text-transform: uppercase; letter-spacing: 0.16em; font-size: 0.7rem; color: {GREY}; }}
.m-hero {{ position: relative; padding: 2.6rem 2.4rem 2.2rem; background: {INK}; color: {PAPER}; overflow: hidden;
    margin-bottom: 1.6rem; }}
.m-hero::after {{ content: ""; position: absolute; inset: 0; pointer-events: none; opacity: 0.18;
    background-image: radial-gradient({PAPER} 1px, transparent 1px); background-size: 18px 18px;
    mask-image: linear-gradient(120deg, transparent 35%, black 100%);
    -webkit-mask-image: linear-gradient(120deg, transparent 35%, black 100%); }}
.m-hero .m-eyebrow {{ color: {SILVER}; }}
.m-hero h1 {{ padding: 0 !important; color: {PAPER} !important; font-size: 3.1rem; line-height: 1.02; margin: 0.7rem 0 0.9rem;
    font-weight: 600 !important; max-width: 860px; }}
.m-hero p {{ color: {SILVER}; max-width: 680px; font-size: 1.02rem; margin: 0; }}
.m-hero .m-tags {{ margin-top: 1.4rem; display: flex; gap: 0.5rem; flex-wrap: wrap; position: relative; z-index: 1; }}
.m-tag, .m-tag * {{ font-family: {MONO} !important; }}
.m-tag {{ font-family: {MONO}; font-size: 0.68rem; letter-spacing: 0.08em; text-transform: uppercase;
    border: 1px solid #444; padding: 0.3rem 0.6rem; color: {PAPER}; }}

.m-kpis {{ display: grid; grid-template-columns: repeat(6, 1fr); border: 1px solid {INK}; margin-bottom: 1.6rem; }}
.m-kpi {{ padding: 1.1rem 1.1rem 1rem; border-right: 1px solid {INK}; }}
.m-kpi:last-child {{ border-right: none; background: {INK}; }}
.m-kpi:last-child .m-kpi-value, .m-kpi:last-child .m-kpi-note {{ color: {PAPER}; }}
.m-kpi-label, .m-kpi-label * {{ font-family: {MONO} !important; }}
.m-kpi-label {{ font-family: {MONO}; font-size: 0.64rem; letter-spacing: 0.12em; text-transform: uppercase; color: {GREY}; }}
.m-kpi-value {{ font-size: 2.3rem; font-weight: 300; letter-spacing: -0.04em; line-height: 1.1; margin-top: 0.5rem; color: {INK}; }}
.m-kpi-note, .m-kpi-note * {{ font-family: {MONO} !important; }}
.m-kpi-note {{ font-family: {MONO}; font-size: 0.66rem; color: {GREY}; margin-top: 0.3rem; }}

.m-section {{ display: flex; align-items: baseline; gap: 1rem; border-bottom: 1px solid {INK};
    padding-bottom: 0.5rem; margin: 2.2rem 0 1rem; }}
.m-section .m-num, .m-section .m-num * {{ font-family: {MONO} !important; }}
.m-section .m-num {{ font-family: {MONO}; font-size: 0.72rem; color: {GREY}; }}
.m-section h3 {{ margin: 0 !important; padding: 0 !important; font-size: 1.45rem; }}
.m-section .m-sub {{ margin-left: auto; font-size: 0.85rem; color: {GREY}; }}

.m-insights {{ display: grid; grid-template-columns: repeat(2, 1fr); gap: 0; border: 1px solid {INK}; }}
.m-insight {{ padding: 1.1rem 1.2rem; border-bottom: 1px solid {SILVER}; border-right: 1px solid {SILVER};
    display: grid; grid-template-columns: 2.4rem 1fr; gap: 0.4rem; }}
.m-insight .m-n, .m-insight .m-n * {{ font-family: {MONO} !important; }}
.m-insight .m-n {{ font-family: {MONO}; font-size: 0.72rem; color: {GREY}; padding-top: 0.15rem; }}
.m-insight .m-t {{ font-size: 0.93rem; line-height: 1.45; }}
.m-insight .m-k, .m-insight .m-k * {{ font-family: {MONO} !important; }}
.m-insight .m-k {{ font-family: {MONO}; font-size: 0.62rem; text-transform: uppercase; letter-spacing: 0.12em;
    color: {GREY}; display: block; margin-bottom: 0.25rem; }}

.m-cards {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 1rem; margin: 0.4rem 0 1.4rem; }}
.m-card {{ border: 1px solid {INK}; padding: 1.2rem 1.2rem 1rem; position: relative; background: {PAPER}; }}
.m-card.dark {{ background: {INK}; }}
.m-card.dark * {{ color: {PAPER} !important; }}
.m-card .m-rank, .m-card .m-rank * {{ font-family: {MONO} !important; }}
.m-card .m-rank {{ font-family: {MONO}; font-size: 0.68rem; color: {GREY}; }}
.m-card .m-score {{ position: absolute; top: 0.9rem; right: 1.1rem; font-size: 2.6rem; font-weight: 300;
    letter-spacing: -0.05em; line-height: 1; }}
.m-card .m-name {{ font-size: 1.2rem; font-weight: 600; margin-top: 1.4rem; letter-spacing: -0.02em; }}
.m-card .m-meta, .m-card .m-meta * {{ font-family: {MONO} !important; }}
.m-card .m-meta {{ font-family: {MONO}; font-size: 0.66rem; text-transform: uppercase; letter-spacing: 0.08em;
    color: {GREY}; margin: 0.2rem 0 0.9rem; }}
.m-bar {{ display: grid; grid-template-columns: 5.6rem 1fr 2.6rem; align-items: center; gap: 0.5rem;
    font-family: {MONO}; font-size: 0.64rem; margin: 0.28rem 0; color: {GREY}; }}
.m-track {{ height: 6px; background: {MIST}; }}
.m-card.dark .m-track {{ background: #2a2a2a; }}
.m-fill {{ height: 6px; background: {INK}; }}
.m-card.dark .m-fill {{ background: {PAPER}; }}
.m-flag {{ font-size: 0.8rem; margin-top: 0.8rem; padding-top: 0.6rem; border-top: 1px dashed {SILVER}; }}

.m-login {{ display: grid; grid-template-columns: 1.25fr 1fr; gap: 2.4rem; align-items: stretch; }}
.m-footer {{ margin-top: 3rem; padding-top: 1rem; border-top: 1px solid {INK}; display: flex;
    justify-content: space-between; font-family: {MONO}; font-size: 0.66rem; color: {GREY};
    text-transform: uppercase; letter-spacing: 0.1em; }}
@media (max-width: 900px) {{
  .m-kpis {{ grid-template-columns: repeat(2, 1fr); }}
  .m-insights, .m-cards {{ grid-template-columns: 1fr; }}
  .m-hero h1 {{ font-size: 2.2rem; }}
}}
</style>
"""


def inject() -> None:
    st.markdown(CSS, unsafe_allow_html=True)
    _register_plotly_template()


def _esc(text) -> str:
    return html.escape(str(text))


def hero(eyebrow: str, title: str, subtitle: str, tags: list[str]) -> None:
    tag_html = "".join(f'<span class="m-tag">{_esc(t)}</span>' for t in tags)
    st.markdown(f'<div class="m-hero"><div class="m-eyebrow">{_esc(eyebrow)}</div><h1>{_esc(title)}</h1>'
                f'<p>{_esc(subtitle)}</p><div class="m-tags">{tag_html}</div></div>', unsafe_allow_html=True)


def kpi_grid(items: list[tuple[str, str, str]]) -> None:
    """items = [(label, value, note), ...]; the last item is highlighted in black."""
    cells = "".join(f'<div class="m-kpi"><div class="m-kpi-label">{_esc(l)}</div>'
                    f'<div class="m-kpi-value">{_esc(v)}</div><div class="m-kpi-note">{_esc(n)}</div></div>'
                    for l, v, n in items)
    st.markdown(f'<div class="m-kpis">{cells}</div>', unsafe_allow_html=True)


def section(number: str, title: str, sub: str = "") -> None:
    st.markdown(f'<div class="m-section"><span class="m-num">{_esc(number)}</span><h3>{_esc(title)}</h3>'
                f'<span class="m-sub">{_esc(sub)}</span></div>', unsafe_allow_html=True)


def insight_grid(groups: list[tuple[str, list[str]]]) -> None:
    """Numbered insight cells. groups = [(category, [text, ...]), ...]."""
    cells, n = [], 1
    for category, lines in groups:
        for line in lines:
            cells.append(f'<div class="m-insight"><span class="m-n">{n:02d}</span><span class="m-t">'
                         f'<span class="m-k">{_esc(category)}</span>{_esc(line)}</span></div>')
            n += 1
    st.markdown(f'<div class="m-insights">{"".join(cells)}</div>', unsafe_allow_html=True)


def deal_cards(rows) -> None:
    """Top opportunity cards with component bars. `rows` = enriched target rows (max 3)."""
    cards = []
    for i, r in enumerate(rows):
        fit = (r["strategic_fit"] - 1) / 4 * 100
        quality = min(max(r["rule_of_40"] / 60 * 100, 0), 100)
        value = min(max((50 - r["price_gap_pct"]) / 80 * 100, 0), 100)
        risk = (5 - r["risk_score"]) / 4 * 100
        bars = "".join(
            f'<div class="m-bar"><span>{label}</span><div class="m-track"><div class="m-fill" '
            f'style="width:{pct:.0f}%"></div></div><span>{pct:.0f}</span></div>'
            for label, pct in [("Fit", fit), ("Quality", quality), ("Valuation", value), ("Low risk", risk)])
        flag = r["red_flags"][0] if r["red_flags"] else "No quantitative red flags"
        cards.append(
            f'<div class="m-card{" dark" if i == 0 else ""}"><div class="m-rank">#{i + 1:02d} / {_esc(r["stage"])}</div>'
            f'<div class="m-score">{r["attractiveness"]:.0f}</div><div class="m-name">{_esc(r["company"])}</div>'
            f'<div class="m-meta">{_esc(r["sector"])} · ${r["revenue_ltm_musd"]:.0f}m rev · '
            f'{r["revenue_growth_pct"]:.0f}% growth</div>{bars}<div class="m-flag">{_esc(flag)}</div></div>')
    st.markdown(f'<div class="m-cards">{"".join(cards)}</div>', unsafe_allow_html=True)


def footer(left: str, right: str) -> None:
    st.markdown(f'<div class="m-footer"><span>{_esc(left)}</span><span>{_esc(right)}</span></div>',
                unsafe_allow_html=True)


def _register_plotly_template() -> None:
    if "mono" in pio.templates:
        return
    pio.templates["mono"] = go.layout.Template(layout=go.Layout(
        font={"family": SANS, "color": INK, "size": 12},
        title={"font": {"family": SANS, "size": 15, "color": INK}, "x": 0, "xanchor": "left"},
        paper_bgcolor=PAPER, plot_bgcolor=PAPER,
        colorway=[INK, GREY, SILVER, CHARCOAL, MIST],
        xaxis={"gridcolor": MIST, "linecolor": INK, "zerolinecolor": SILVER, "ticks": "outside",
               "tickcolor": INK, "tickfont": {"family": MONO, "size": 10, "color": GREY}},
        yaxis={"gridcolor": MIST, "linecolor": INK, "zerolinecolor": SILVER,
               "tickfont": {"family": MONO, "size": 10, "color": GREY}},
        legend={"font": {"family": MONO, "size": 10}, "title": {"text": ""}},
        hoverlabel={"bgcolor": INK, "font": {"color": PAPER, "family": MONO}},
        margin={"l": 10, "r": 10, "t": 50, "b": 10},
        bargap=0.35,
    ))
    pio.templates.default = "mono"
