"""
core_explorer.ui_style
======================

Look of the interface: LAM+ site tokens (lamplus.org: accent #0b5d4a,
background #f3f6f2, ink #1b2a2f, cards with radius 8 and a soft green
shadow, pill buttons) and the QC app's quality-flag bar. Plain HTML/CSS
injected into Streamlit; no data are read here.

Fonte do dado: not applicable (style).
Obtido em: lamplus.org CSS variables, read 2026-12-09.
Reproduzir: imported by app.py.
"""

from __future__ import annotations

import base64
import html
from functools import lru_cache
from pathlib import Path

from . import config as C
from .i18n import t

ASSETS = Path(__file__).resolve().parents[2] / "assets"

ACCENT, ACCENT_DARK, ACCENT_SOFT = "#0b5d4a", "#073a2f", "#d7f4e8"
BG, BORDER, INK, MUTED, PAPER = "#f3f6f2", "#d6e1db", "#1b2a2f", "#5e7075", "#ffffff"
SHADOW = "0 18px 45px rgba(9,48,39,.12)"
STATUS_COLORS = {"Good": "#1baf7a", "Marginal": "#eda100", "Reject": "#d03b3b"}
CODE_TAGS = {  # code -> (short text, background, ink)
    "SUSPECT": ("doubtful", "#fde7d9", "#9a3b0c"),
    "LAB_DEFAULT": ("lab default: out", "#eef1ef", "#4a5a5f"),
    "QUALITY": ("low quality", "#fbe3e3", "#8f2424"),
    "LOW_LOADING": ("low loading", "#fff3cd", "#7a5a00"),
    "NOT_SEDIMENT": ("instrument line", "#eef1ef", "#4a5a5f"),
    "OVERLAP": ("overlapped line", "#eef1ef", "#4a5a5f"),
}


@lru_cache(None)
def data_uri(name: str, mime: str = "image/png") -> str:
    return f"data:{mime};base64," + base64.b64encode((ASSETS / name).read_bytes()).decode()


@lru_cache(None)
def font_face() -> str:
    out = []
    for fam, file, weight in [("Montserrat", "Montserrat-ExtraBold.ttf", 800),
                              ("Montserrat", "Montserrat-SemiBold.ttf", 600)]:
        p = ASSETS / "fonts" / file
        if p.exists():
            b = base64.b64encode(p.read_bytes()).decode()
            out.append(f"@font-face{{font-family:'{fam}';src:url(data:font/ttf;base64,{b}) format('truetype');"
                       f"font-weight:{weight};font-display:swap;}}")
    return "\n".join(out)


def css() -> str:
    return f"""<style>
{font_face()}
:root {{ --lam-accent:{ACCENT}; --lam-accent-dark:{ACCENT_DARK}; --lam-accent-soft:{ACCENT_SOFT};
        --lam-bg:{BG}; --lam-border:{BORDER}; --lam-ink:{INK}; --lam-muted:{MUTED}; --lam-paper:{PAPER}; }}
html, body, [class*="css"], .stApp {{ font-family: "Segoe UI", Inter, system-ui, -apple-system, sans-serif; color:{INK}; }}
.stApp {{ background:{BG}; }}
header[data-testid="stHeader"] {{ background:transparent; height:0; }}
.block-container {{ padding-top:0 !important; padding-bottom:3rem; max-width:1680px; }}
h1, h2, h3, h4 {{ font-family:"Montserrat","Segoe UI",sans-serif !important; color:{INK}; letter-spacing:-.01em; }}

/* top bar and header, as on lamplus.org: a Streamlit container (key topbar) that opens on hover */
.st-key-topbar {{ background:{ACCENT_DARK}; color:#e6f3ee; font-size:.78rem; letter-spacing:.04em;
              margin:0 -5rem 0 -5rem; padding:.4rem 5rem; gap:.7rem !important; align-items:center;
              transition:padding .28s ease; width:calc(100% + 10rem) !important; max-width:none !important; }}
.st-key-topbar {{ flex-wrap:nowrap !important; }}
.st-key-topbar > div:first-child {{ flex:1 1 auto; min-width:0; }}
.st-key-topbar > div:not(:first-child) {{ flex:0 0 auto; }}
.st-key-topbar [data-testid="stElementContainer"] {{ width:auto !important; }}
.st-key-topbar:hover {{ padding:.8rem 5rem; }}
.lam-topbar {{ display:flex; justify-content:space-between; align-items:center; gap:.8rem; }}
.lam-topbar .side {{ display:flex; align-items:center; gap:.9rem; }}
.lam-topbar a {{ color:#bfe6d6; text-decoration:none; }}
.lam-topbar .logo {{ display:inline-flex; align-items:center; background:#fff; border-radius:8px; max-width:0;
              max-height:0; padding:0; overflow:hidden; opacity:0; transition:all .28s ease; }}
.lam-topbar .logo img {{ height:62px; display:block; }}
.lam-topbar .logo.bare {{ background:transparent; }}
.lam-topbar .logo.bare img {{ height:54px; }}
.st-key-topbar:hover .lam-topbar .logo {{ max-width:260px; max-height:80px; padding:.3rem .55rem; opacity:1; }}
.st-key-topbar:hover .lam-topbar .logo.bare {{ padding:.3rem 0; }}
.lam-footbar {{ background:{ACCENT_DARK}; color:#e6f3ee; font-size:.8rem; line-height:1.5;
  margin:2.2rem -5rem -3rem -5rem; padding:.75rem 5rem; display:flex; justify-content:space-between;
  align-items:center; gap:1.2rem; flex-wrap:wrap; }}
.lam-footbar a {{ color:#fff; text-decoration:underline; text-underline-offset:2px; white-space:nowrap; }}
.lam-footbar .ver {{ color:#bfe6d6; font-size:.74rem; letter-spacing:.04em; white-space:nowrap; }}
.lam-topbar .names {{ display:flex; flex-direction:column; gap:.15rem; }}
.lam-topbar .purpose {{ max-height:0; overflow:hidden; opacity:0; font-size:.76rem; letter-spacing:0; color:#bfe6d6;
              transition:all .28s ease; }}
.lam-topbar .purpose a {{ color:#fff; text-decoration:underline; }}
.st-key-topbar:hover .lam-topbar .purpose {{ max-height:3rem; opacity:1; }}
.lam-topbar a.qc {{ border:1px solid rgba(230,243,238,.35); border-radius:999px; padding:.18rem .6rem; }}
.lam-topbar a.qc:hover {{ border-color:#e6f3ee; color:#fff; }}
.st-key-topbar button {{ background:transparent !important; color:#e6f3ee !important; border:1px solid rgba(230,243,238,.35)
              !important; min-height:1.75rem !important; padding:.1rem .6rem !important; font-size:.74rem !important;
              border-radius:999px !important; box-shadow:none !important; }}
.st-key-topbar button p {{ font-size:.74rem !important; }}
.st-key-topbar button:hover {{ border-color:#e6f3ee !important; }}
.st-key-topbar button[aria-checked="true"] {{ background:#e6f3ee !important; color:{ACCENT_DARK} !important;
              border-color:#e6f3ee !important; }}
.st-key-topbar [data-testid="stButtonGroup"] {{ gap:.25rem; }}
.lam-guide h3 {{ font-family:Montserrat, sans-serif; font-weight:800; margin:.1rem 0 .5rem 0; color:{INK}; }}
.lam-guide p, .lam-guide li {{ font-size:.92rem; line-height:1.5; color:{INK}; }}
.lam-guide .dots {{ display:flex; gap:.35rem; margin:.2rem 0 .8rem 0; }}
.lam-guide .dots i {{ width:26px; height:5px; border-radius:3px; background:{BORDER}; }}
.lam-guide .dots i.on {{ background:{ACCENT}; }}
.lam-guide .panes {{ display:grid; grid-template-columns:34% 1fr; gap:.6rem; margin:.7rem 0; }}
.lam-guide .pane {{ border:1px solid {BORDER}; border-radius:8px; padding:.55rem .7rem; background:#fff; font-size:.84rem; }}
.lam-guide .pane b {{ display:block; color:{ACCENT}; font-size:.74rem; letter-spacing:.08em; text-transform:uppercase;
              margin-bottom:.25rem; }}
.lam-guide .pane .msg {{ border-left:4px solid {ACCENT}; padding-left:.45rem; margin-bottom:.4rem; }}
.st-key-figlist {{ max-height:60vh; overflow-y:auto; padding:.1rem .2rem; min-width:min(560px, 80vw); }}
.st-key-figlist [role=radiogroup] {{ gap:.1rem !important; }}
.st-key-figlist [role=radiogroup] {{ width:100%; }}
.st-key-figlist [role=radiogroup] > div {{ margin:0; width:100%; }}
.lam-figgroup {{ font-size:.72rem; letter-spacing:.06em; text-transform:uppercase; color:{MUTED};
  margin-bottom:.2rem; }}
.lam-figdiv {{ border-top:1px solid #d9dedb; margin:.45rem 0 .25rem 0; padding-top:.3rem; font-size:.72rem;
  letter-spacing:.06em; text-transform:uppercase; color:{MUTED}; }}
.st-key-cmp_show button p, .st-key-x_ratios button p, .st-key-x_pcs button p {{ white-space:normal !important;
  overflow:visible !important; text-overflow:clip !important; text-align:left; }}
.st-key-cmp_show button, .st-key-x_ratios button {{ height:auto !important; min-height:2rem; }}
.st-key-wide label p {{ white-space:nowrap; }}
.lam-tools-head {{ margin:.7rem 0 .35rem 0; padding-top:.55rem; border-top:1px solid {BORDER};
  font-size:.72rem; letter-spacing:.08em; text-transform:uppercase; color:{MUTED}; }}
.lam-welcome li.tools-head {{ list-style:none; margin:.5rem 0 .2rem -1.1rem; padding-top:.35rem;
  border-top:1px solid {BORDER}; font-size:.78rem; text-transform:uppercase; letter-spacing:.06em; color:{MUTED}; }}
.lam-sub {{ font-size:.82rem; color:{MUTED}; margin:.3rem 0 .1rem 0; }}
.lam-pop {{ font-size:.86rem; line-height:1.45; max-width:420px; }}
.lam-tour-veil {{ position:fixed; inset:0; z-index:1000; }}
.st-key-tour-card {{ background:#fff; border-radius:14px; padding:1.1rem 1.25rem .9rem 1.25rem;
  box-shadow:0 18px 50px rgba(0,0,0,.35); border-top:5px solid {ACCENT}; }}
.lam-guide .kick {{ font-size:.72rem; letter-spacing:.1em; color:{MUTED}; text-transform:uppercase; }}
.lam-guide .qc {{ font-size:.85rem; word-break:break-all; background:{ACCENT_SOFT}; padding:.45rem .6rem;
  border-radius:8px; }}
.lam-guide ol {{ margin:.3rem 0 .4rem 0; padding-left:1.3rem; }}
.lam-guide ol li {{ margin:.12rem 0; }}
.lam-ul {{ margin:0; padding-left:1.1rem; }}
.lam-kinds {{ display:flex; flex-direction:column; gap:.35rem; margin:-.2rem 0 .4rem 0; }}
.lam-kinds .k {{ display:flex; gap:.55rem; align-items:flex-start; font-size:.82rem; line-height:1.3; }}
.lam-kinds .n {{ flex:0 0 auto; width:1.25rem; height:1.25rem; border-radius:50%; background:{ACCENT_SOFT};
              color:{ACCENT_DARK}; font-weight:700; font-size:.72rem; display:flex; align-items:center;
              justify-content:center; margin-top:.05rem; }}
.lam-kinds b {{ display:block; color:{INK}; font-weight:600; }}
.lam-kinds small {{ color:{MUTED}; font-size:.78rem; }}
.lam-ul li {{ font-size:.84rem; line-height:1.45; margin:.1rem 0; }}
.lam-header {{ display:flex; align-items:center; gap:1.4rem; padding:1.1rem 0 .9rem 0;
              border-bottom:1px solid {BORDER}; margin-bottom:1.1rem; }}
.lam-header img {{ height:62px; }}
.lam-header .titles {{ flex:1; }}
.lam-header .kicker {{ font-size:.72rem; font-weight:700; letter-spacing:.16em; color:{ACCENT}; text-transform:uppercase; }}
.lam-header .title {{ font-family:"Montserrat",sans-serif; font-weight:800; font-size:1.55rem; line-height:1.15; }}
.lam-header .sub {{ color:{MUTED}; font-size:.9rem; }}
.lam-rainbow {{ height:4px; border-radius:2px; margin-top:.45rem; width:220px;
               background:linear-gradient(90deg,#0b5d4a,#1baf7a,#8bc34a,#eda100,#eb6834,#d03b3b,#6a4c93,#2f6fb0); }}
.lam-chip {{ display:inline-flex; align-items:center; gap:.35rem; border:1px solid {BORDER}; background:{PAPER};
            border-radius:999px; padding:.22rem .7rem; font-size:.78rem; color:{INK}; margin:0 .25rem .25rem 0; white-space:nowrap; }}
.lam-chip b {{ color:{ACCENT}; }}
.lam-chip.warn {{ background:#fff3cd; border-color:#f0d58a; }}
.lam-chip.dark {{ background:{ACCENT}; color:#fff; border-color:{ACCENT}; }}
.lam-chip.dark b {{ color:#d7f4e8; }}

/* cards */
div[data-testid="stVerticalBlockBorderWrapper"]:has(> div > div > .lam-cardmark),
.st-key-card-nav, .st-key-card-step, .st-key-card-right {{
    background:{PAPER}; border:1px solid {BORDER} !important; border-radius:8px; box-shadow:{SHADOW}; }}
.st-key-card-nav, .st-key-card-step, .st-key-card-right {{ padding:1rem 1.1rem 1.1rem 1.1rem; }}
.lam-section {{ font-size:.7rem; font-weight:700; letter-spacing:.16em; text-transform:uppercase; color:{MUTED};
               margin:.2rem 0 .5rem 0; }}
.lam-steptitle {{ font-family:"Montserrat",sans-serif; font-weight:800; font-size:1.2rem; margin:0 0 .15rem 0; }}
.lam-stephelp {{ color:{MUTED}; font-size:.86rem; margin-bottom:.7rem; }}

/* never cut a label: wrap instead */
.stButton button p, .stDownloadButton button p, [data-testid="stWidgetLabel"] p, .stCheckbox label p {{
    white-space:normal !important; overflow:visible !important; text-overflow:clip !important; }}
.stButton > button, .stDownloadButton > button {{ height:auto; min-height:2.4rem; }}
/* message board */
.st-key-card-msg {{ background:{PAPER}; border:1px solid {BORDER} !important; border-left:5px solid {ACCENT} !important;
    border-radius:8px; box-shadow:{SHADOW}; padding:.7rem 1rem .8rem 1rem; margin-bottom:1rem; }}
.lam-msg {{ display:flex; gap:.55rem; align-items:flex-start; font-size:.86rem; margin:.25rem 0; line-height:1.35; }}
.lam-msg .ic {{ flex:0 0 1.35rem; height:1.35rem; border-radius:50%; display:flex; align-items:center; justify-content:center;
    font-size:.72rem; font-weight:700; color:#fff; }}
.lam-msg.info .ic {{ background:{ACCENT}; }} .lam-msg.warning .ic {{ background:#eda100; }}
.lam-msg.error .ic {{ background:#d03b3b; }} .lam-msg.next .ic {{ background:#2f6fb0; }}
.lam-msg.done .ic {{ background:#1baf7a; }}
.lam-pt {{ display:grid; grid-template-columns:repeat(18,minmax(0,1fr)); gap:3px; }}
.lam-pt .c {{ aspect-ratio:1/1; border-radius:5px; min-width:0; overflow:hidden; display:flex; flex-direction:column; align-items:center;
    justify-content:center; font-size:.74rem; font-weight:700; line-height:1; }}
.lam-pt .c small {{ font-size:.52rem; font-weight:500; margin-top:2px; }}
.lam-pt .gap {{ grid-column:1/-1; height:6px; }}
.lam-help {{ background:#f2faf6; border:1px solid {BORDER}; border-radius:8px; padding:.6rem .8rem; font-size:.84rem;
    color:{INK}; line-height:1.45; }}

/* pill buttons */
.stButton > button, .stDownloadButton > button, .stFormSubmitButton > button {{
    border-radius:999px !important; font-weight:600; border:1px solid {BORDER}; padding:.35rem 1.05rem; }}
.stButton > button[kind="primary"], .stDownloadButton > button[kind="primary"] {{
    background:{ACCENT}; border-color:{ACCENT}; color:#fff; }}
.stButton > button[kind="primary"]:hover {{ background:{ACCENT_DARK}; border-color:{ACCENT_DARK}; }}

/* step navigator: a compact list */
.st-key-card-nav {{ gap:.12rem !important; }}
.st-key-card-nav .stButton > button {{ width:100%; justify-content:flex-start !important; border-radius:8px !important;
    border:1px solid transparent; background:transparent; color:{INK}; padding:.2rem .7rem; min-height:2.05rem;
    font-weight:600; }}
.st-key-card-nav .stButton > button > div {{ justify-content:flex-start !important; width:100%; }}
.st-key-card-nav .stButton > button p {{ font-size:.9rem; }}
.st-key-card-nav .stButton > button:hover {{ background:{ACCENT_SOFT}; }}
.st-key-card-nav .stButton > button[kind="primary"] {{ background:{ACCENT}; color:#fff; }}
.st-key-card-nav .stButton > button:disabled {{ color:#9aa8ab; background:transparent; }}

/* element cards */
.st-key-elements div[data-testid="stVerticalBlockBorderWrapper"] {{ border-radius:8px; }}
.st-key-elements div[data-testid="stVerticalBlockBorderWrapper"] > div {{ gap:.35rem; }}
.st-key-elements [data-testid="stVerticalBlock"] {{ gap:.45rem; }}
.lam-el {{ display:flex; align-items:center; gap:.3rem; flex-wrap:wrap; font-size:.72rem; color:{MUTED}; line-height:1.25; }}
.lam-vhead {{ display:flex; align-items:center; gap:.45rem; font-weight:700; font-size:.85rem; margin:.7rem 0 .1rem 0; }}
.lam-vhead span:last-child {{ font-weight:400; color:{MUTED}; font-size:.78rem; }}
.st-key-elements [data-baseweb="select"] > div {{ min-height:1.9rem; padding-top:0; padding-bottom:0; font-size:.8rem; }}
.st-key-elements .stCheckbox {{ min-height:1.9rem; }}
.st-key-elements div[data-testid="stVerticalBlockBorderWrapper"] {{ min-height:92px; }}
.st-key-elements [data-baseweb="select"] > div > div {{ padding-left:.45rem; }}
.lam-dot {{ width:8px; height:8px; border-radius:50%; display:inline-block; }}
.lam-tag {{ white-space:nowrap; border-radius:999px; padding:.05rem .45rem; font-size:.68rem; font-weight:600; }}

/* KPI cards and QF bar */
.lam-kpis {{ display:grid; gap:.7rem; margin:.2rem 0 1rem 0; }}
.lam-kpi {{ background:{PAPER}; border:1px solid {BORDER}; border-radius:8px; padding:.7rem .9rem .6rem .9rem;
           border-top:4px solid {ACCENT}; }}
.lam-kpi .v {{ font-family:"Montserrat",sans-serif; font-weight:800; font-size:1.45rem; line-height:1.1; }}
.lam-kpi .l {{ color:{MUTED}; font-size:.78rem; line-height:1.2; }}
.lam-kpis.small .lam-kpi .v {{ font-size:1.15rem; }}
.lam-qfrow {{ display:grid; grid-template-columns:56px 1fr 70px; align-items:center; gap:.6rem; margin:.25rem 0; font-size:.8rem; }}
.lam-qfbar {{ display:flex; height:22px; border-radius:6px; overflow:hidden; border:1px solid rgba(128,128,128,.25); }}
.lam-qfbar div {{ display:flex; align-items:center; justify-content:center; color:#fff; font-size:.7rem; min-width:2px; }}
.lam-legend span {{ display:inline-flex; align-items:center; margin-right:14px; font-size:.75rem; color:{MUTED}; }}
.lam-legend i {{ width:10px; height:10px; border-radius:2px; display:inline-block; margin-right:5px; }}
.lam-attn {{ border-left:4px solid #eda100; background:#fffaf0; border-radius:6px; padding:.55rem .8rem; margin:.35rem 0;
            font-size:.84rem; }}
.lam-attn.info {{ border-left-color:{ACCENT}; background:#f2faf6; }}
.lam-attn.error {{ border-left-color:#d03b3b; background:#fdf1f1; }}
.lam-welcome {{ background:linear-gradient(135deg,{ACCENT_DARK},{ACCENT}); color:#fff; border-radius:8px; padding:1.6rem 1.8rem;
               box-shadow:{SHADOW}; }}
.lam-welcome h3 {{ color:#fff; margin:0 0 .4rem 0; }}
.lam-welcome ol {{ margin:.4rem 0 0 1.1rem; padding:0; line-height:1.7; }}
.lam-footer {{ color:{MUTED}; font-size:.75rem; border-top:1px solid {BORDER}; margin-top:2rem; padding-top:.7rem;
              display:flex; justify-content:space-between; }}
div[data-testid="stTabs"] button[role="tab"] p {{ font-weight:600; }}
div[data-testid="stTabs"] [data-baseweb="tab-highlight"] {{ background:{ACCENT}; }}
</style>"""


def esc(x) -> str:
    return html.escape(str(x))


GITHUB_SVG = ('<svg viewBox="0 0 16 16" width="13" height="13" aria-hidden="true" style="vertical-align:-2px;'
              'margin-right:.3rem;fill:currentColor"><path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07'
              '.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52'
              '-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95'
              ' 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27'
              ' 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25'
              '.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.013 8.013 0 0016 8c0-4.42-3.58-8-8-8z"/></svg>')


def topbar_left() -> str:
    """Left of the green bar: UFF logo in white (shown when the bar opens) and the names."""
    uff = (f'<span class="logo bare"><img src="{data_uri("uff_logo_white.png")}" alt="UFF"/></span>'
           if (ASSETS / "uff_logo_white.png").exists() else "")
    return (f'<div class="lam-topbar"><span class="side">{uff}<span>Universidade Federal '
            f'Fluminense &nbsp;·&nbsp; {esc(t("LAM+ Laboratory"))}</span></span></div>')


def footbar() -> str:
    """Green bar at the foot of the page: what Core Explorer reads, with the LAM+ Core QC link."""
    msg = esc(t("Core Explorer reads the Avaatech workbook: the RAW export works, but run the RAW data through "
                "LAM+ Core QC first for the best result."))
    return (f'<div class="lam-footbar"><span>{msg} <a href="{C.QC_URL}" target="_blank">{GITHUB_SVG}'
            f'github.com/lam-plus/lamplus-Avaatech-QC</a></span>'
            f'<span class="ver">LAM+ XRF-CS Core Explorer {C.VERSION}</span></div>')


def topbar_right() -> str:
    lam = f'<span class="logo"><img src="{data_uri("lamplus_logo.png")}" alt="LAM+"/></span>'
    qc = (f'<a class="qc" href="{C.QC_URL}" target="_blank" title="{esc(t("Run the RAW data through LAM+ Core QC first"))}">'
          f'{GITHUB_SVG}LAM+ Core QC</a>')
    return (f'<div class="lam-topbar"><span class="side">{qc}<a href="https://lamplus.org/en/" target="_blank">'
            f'lamplus.org</a>{lam}</span></div>')


def header(chips: list) -> str:
    chip_html = "".join(chips)
    return (f'<div class="lam-header"><img src="{data_uri("core_explorer_lockup.png")}" alt="LAM+ Core Explorer"/>'
            f'<div class="titles"><div class="kicker">{esc(t("XRF-CS · part II after LAM+ Core QC"))}</div>'
            f'<div class="title">Core Explorer</div>'
            f'<div class="sub">{esc(t("Composite depth, QC masking, element pool, CLR PCA and ratios, step by step"))}</div>'
            f'<div class="lam-rainbow"></div></div><div style="text-align:right;max-width:46%">{chip_html}</div></div>')


def chip(label: str, value: str = "", kind: str = "") -> str:
    v = f" <b>{esc(value)}</b>" if value != "" else ""
    return f'<span class="lam-chip {kind}">{esc(label)}{v}</span>'


def kpis(cards: list, per_row: int | None = None, small: bool = False) -> str:
    """Key-number cards in balanced rows (one row up to 7 cards, otherwise two equal rows)."""
    n = len(cards)
    if per_row is None:
        per_row = n if n <= 7 else -(-n // 2)
    else:
        rows = -(-n // per_row)
        per_row = -(-n // rows)
    cls = "lam-kpis small" if small else "lam-kpis"
    return f'<div class="{cls}" style="grid-template-columns:repeat({max(1, per_row)},minmax(0,1fr))">' + "".join(
        f'<div class="lam-kpi"><div class="v">{esc(v)}</div><div class="l">{esc(t(l))}</div></div>' for v, l in cards) + "</div>"


def qf_bars(qf_counts) -> str:
    """One QC-app style bar per voltage (QF0-QF3, INDETERMINATE)."""
    rows = []
    for lab, r in qf_counts.iterrows():
        total = sum(int(r.get(k, 0)) for k in C.QF_COLORS)
        seg = []
        for k, col in C.QF_COLORS.items():
            n = int(r.get(k, 0))
            if n:
                pct = n / total * 100
                seg.append(f'<div title="{k}: {n} ({pct:.1f}%)" style="flex:{pct} 0 0%;background:{col}">'
                           f'{n if pct >= 7 else ""}</div>')
        rows.append(f'<div class="lam-qfrow"><b>{esc(lab)}</b><div class="lam-qfbar">{"".join(seg)}</div>'
                    f'<span style="color:{MUTED}">{total:,} {esc(t("pos."))}</span></div>')
    legend = "".join(f'<span><i style="background:{c}"></i>{k}</span>' for k, c in C.QF_COLORS.items())
    return "".join(rows) + f'<div class="lam-legend" style="margin:.3rem 0 0 66px">{legend}</div>'


def pool_chips(rows, vcol: dict) -> str:
    """Element chips coloured by voltage; rows: (element, voltage, in_pool, note)."""
    out = []
    for e, v, ip, note in rows:
        deep = vcol.get(v, (ACCENT, ACCENT_SOFT))[0]
        style = (f"background:{deep};color:#fff;border-color:{deep}" if ip
                 else f"background:#fff;color:{MUTED};border-style:dashed")
        star = " *" if note else ""
        out.append(f'<span class="lam-chip" title="{esc(note)}" style="{style}">{esc(e)}{star}'
                   f'<span style="opacity:.75;font-size:.68rem">{esc(v)}</span></span>')
    legend = "".join(f'<span><i style="background:{c[0]}"></i>{esc(v)}</span>' for v, c in vcol.items())
    return "".join(out) + f'<div class="lam-legend" style="margin-top:.3rem">{legend}<span>{esc(t("* voltage or user note"))}</span></div>'


def attention(items: list) -> str:
    return "".join(f'<div class="lam-attn {esc(sev)}">{esc(t(msg))}</div>' for sev, msg in items)


def element_line(voltage: str, vdeep: str, err: float, status: str, codes: list, why: str = "",
                 show_voltage: bool = True) -> str:
    dot = STATUS_COLORS.get(status, "#888780")
    err_txt = f"{err:.1f}%" if err == err else t("no error")
    tags = "".join(f'<span class="lam-tag" style="background:{CODE_TAGS[c][1]};color:{CODE_TAGS[c][2]}">'
                   f'{esc(t(CODE_TAGS[c][0]))}</span>' for c in codes if c in CODE_TAGS)
    volt = (f'<span class="lam-dot" style="background:{vdeep}"></span>{esc(voltage)}<span>·</span>'
            if show_voltage else "")
    return (f'<div class="lam-el" title="{esc(why)}">{volt}<span title="{esc(t("median counting error"))}">{err_txt}</span>'
            f'<span>·</span><span class="lam-dot" style="background:{dot}"></span>{esc(t(status))}</div>'
            + (f'<div class="lam-el" style="margin-top:.2rem">{tags}</div>' if tags else ""))


def welcome() -> str:
    steps = [("Load and check", "read the file, check it, keep the raw data unchanged"),
             ("Depth and age", "join the sections into a composite depth; optional age model"),
             ("QC masking", "blank the flagged positions (QF2 and QF3 by default)"),
             ("Element pool", "tick the elements and choose the voltage of each"),
             ("CLR PCA", "components, loadings; refine the pool and run again (pool v2, v3…)"),
             ("Export workbook and figures", "choose, per pool version, what to write; one folder per version")]
    tools = [("Manual exploration", "plot any element, clr, ratio or PC; never changes the pool"),
             ("Compare versions", "put pool versions side by side")]
    li = "".join(f"<li><b>{esc(t(a))}</b>: {esc(t(b))}</li>" for a, b in steps)
    li += ('<li class="tools-head">' + esc(t("Optional tools, any time after step 4")) + "</li>"
           + "".join(f'<li value="{6 + i}"><b>{esc(t(a))}</b>: {esc(t(b))}</li>' for i, (a, b) in enumerate(tools)))
    return (f'<div class="lam-welcome"><h3>{esc(t("Explore one core, one step at a time"))}</h3>'
            f'<div>{esc(t("Load the Avaatech workbook (preferably the output of LAM+ Core QC). Each step shows its result on this side before you move on; nothing is written until step 5."))}</div>'
            f'<ol start="0">{li}</ol></div>')


def footer() -> str:
    return (f'<div class="lam-footer"><span>{C.APP_NAME} {C.VERSION} · LAM+ · Universidade Federal Fluminense</span>'
            f'<span>{esc(t("Raw data are never changed · results go to the run folder you choose"))}</span></div>')


def periodic_cells(elements: list) -> list:
    """elements: dicts with symbol, state ('pool' | 'out' | 'on' | 'off' | 'disabled'), color, sub, title."""
    from . import lines as Lm
    by = {e["symbol"]: e for e in elements}
    t = Lm.table()
    cells = {}
    for sym, z in t["Z"].items():
        r, c = Lm.position(int(z))
        cells[(r, c)] = (sym, by.get(sym))
    rows_used = sorted({Lm.position(int(t.at[s, "Z"]))[0] for s in by if s in t.index})
    if not rows_used:
        return []
    main = list(range(min(r for r in rows_used if r <= 7) if any(r <= 7 for r in rows_used) else 3,
                      max([r for r in rows_used if r <= 7] or [6]) + 1))
    return [(r, [cells.get((r, c)) for c in range(1, 19)]) for r in main + [r for r in (8, 9) if r in rows_used]]


def periodic_html(elements: list, clickable: bool = False) -> str:
    out, prev = [], None
    for r, row in periodic_cells(elements):
        if r >= 8 and (prev is None or prev < 8):
            out.append('<div class="gap"></div>')
        prev = r
        for cell in row:
            if cell is None:
                out.append("<div></div>")
                continue
            sym, e = cell
            if e is None:
                out.append(f'<div class="c" style="background:#f7f6f4;color:#cfc9c2;font-weight:500">{sym}</div>')
                continue
            st_, col = e.get("state", "off"), e.get("color", ACCENT)
            style = {
                "pool": f"background:{col};color:#fff;box-shadow:inset 0 0 0 1px {col}",
                "on": f"background:{col};color:#fff;box-shadow:0 0 0 2px #1b2a2f inset",
                "out": "background:#ecebe8;color:#8f877f;box-shadow:inset 0 0 0 1px #d6d1cb",
                "off": f"background:#fff;color:{col};box-shadow:inset 0 0 0 1.5px {col}",
                "disabled": "background:#f1f0ee;color:#b9b2aa;box-shadow:inset 0 0 0 1px #e2ded9",
            }[st_]
            click = f' data-sym="{esc(sym)}"' if clickable and st_ != "disabled" else ""
            cursor = "cursor:pointer;" if click else ""
            sub = f"<small>{esc(e.get('sub', ''))}</small>" if e.get("sub") else ""
            out.append(f'<div class="c" title="{esc(e.get("title", sym))}" style="{style};{cursor}"{click}>'
                       f'{esc(sym)}{sub}</div>')
    return '<div class="lam-pt">' + "".join(out) + "</div>"


PT_CSS = """
.lam-pt { display:grid; grid-template-columns:repeat(18,minmax(0,1fr)); gap:3px; font-family:"Segoe UI",Inter,sans-serif; }
.lam-pt .c { aspect-ratio:1/1; border-radius:6px; min-width:0; overflow:hidden; display:flex; flex-direction:column; align-items:center;
  justify-content:center; font-size:14px; font-weight:700; line-height:1; user-select:none; transition:transform .08s; }
.lam-pt .c[data-sym]:hover { transform:scale(1.12); z-index:2; }
.lam-pt .c small { font-size:9px; font-weight:500; margin-top:3px; }
.lam-pt .gap { grid-column:1/-1; height:6px; }
"""
SEP_JS = """
export default function(component) {
  const { data } = component;
  window.__lamSep = data;                   // the latest marker; one observer for the whole page
  const mark = () => {
    const d = window.__lamSep;
    if (!d) return;
    document.querySelectorAll('[role="listbox"] [role="option"]').forEach(li => {
      const txt = (li.textContent || '').trim();
      const on = txt.startsWith(d.first);
      if (on && !li.dataset.lamSep) {
        li.dataset.lamSep = '1';
        li.style.borderTop = '2px solid #cfd6d2';
        li.style.position = 'relative';
        const tag = document.createElement('div');
        tag.className = 'lam-sep-tag';
        tag.textContent = d.label;
        tag.style.cssText = 'position:absolute;right:12px;top:2px;font-size:10px;letter-spacing:.06em;' +
          'text-transform:uppercase;color:#8a978f;pointer-events:none;white-space:nowrap';
        li.appendChild(tag);
      } else if (!on && li.dataset.lamSep) {
        delete li.dataset.lamSep;
        li.style.borderTop = '';
        li.querySelectorAll('.lam-sep-tag').forEach(x => x.remove());
      }
    });
  };
  if (!window.__lamSepObs) {
    window.__lamSepObs = new MutationObserver(mark);
    window.__lamSepObs.observe(document.body, { childList: true, subtree: true });
  }
  mark();
}
"""

TOUR_JS = """
export default function(component) {
  const { data } = component;
  const t = data && data.target;
  if (!t) { window.scrollTo({ top: 0, behavior: 'smooth' }); return; }
  const el = document.querySelector('.st-key-' + t);
  if (el) el.scrollIntoView({ block: t === 'topbar' ? 'start' : 'center', behavior: 'smooth' });
}
"""

PT_JS = """
export default function(component) {
  const { data, setTriggerValue, parentElement } = component;
  let root = parentElement.querySelector('.pt-root');
  if (!root) { root = document.createElement('div'); root.className = 'pt-root'; parentElement.appendChild(root); }
  root.innerHTML = (data && data.html) || '';
  root.querySelectorAll('[data-sym]').forEach((el) => {
    el.onclick = () => setTriggerValue('toggle', el.getAttribute('data-sym'));
  });
}
"""


def messages_html(items: list) -> str:
    icon = {"info": "i", "warning": "!", "error": "×", "next": "→", "done": "✓"}
    return "".join(f'<div class="lam-msg {sev}"><span class="ic">{icon.get(sev, "i")}</span><span>{t(msg)}</span></div>'
                   for sev, msg in items)
