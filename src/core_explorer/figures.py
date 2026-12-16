"""
core_explorer.figures
=====================

Static figures (PNG + SVG) in the LAM+ look, ready for exploration and for
talks or papers: a header with a kicker (figure number and step), a title,
a subtitle and the LAM+ rainbow rule, the LAM+ logo at the top right, and a
footer with the core, the source and the program version.

Colours: the user's palette (`library.plotting.paleo_style`, embedded copy
below when the library is not installed); QF colours are the QC app's.
Fonts: Montserrat (titles), Oswald (labels), Inter (text), bundled in
assets/fonts (SIL Open Font License); DejaVu Sans when they are missing.
Depth runs down the vertical axis, age along the horizontal axis.

Fonte do dado: tables produced by core_explorer steps 0-5.
Obtido em: per run.
Reproduzir: the plotting function named in the figure index of notas.md.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import font_manager
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import FancyBboxPatch, Rectangle
from matplotlib.ticker import FuncFormatter, MaxNLocator

from . import config as C

ASSETS = Path(__file__).resolve().parents[2] / "assets"

# ---------------------------------------------------------------------------
# Palette (paleo_style) and LAM+ identity
# ---------------------------------------------------------------------------
try:
    from library.plotting import paleo_style as _ps
    DEEP, PALE = dict(_ps.DEEP), dict(_ps.PALE)
    AXIS_TEXT, AXIS_SPINE, GRID = _ps.AXIS["text"], _ps.AXIS["spine"], _ps.AXIS["grid"]
except Exception:  # embedded copy of the same colours
    DEEP = {"terracota": "#C0392B", "ocre": "#C0772B", "verde_salvia": "#2BC076", "teal": "#2BC0C0",
            "azul_aco": "#2B70C0", "ameixa": "#5B2BC0", "mostarda": "#C0B62B", "musgo": "#49C02B",
            "indigo": "#2B35C0", "magenta": "#BD2BC0", "vinho_rosa": "#C02B65"}
    PALE = {"terracota": "#ECC4BF", "ocre": "#ECD6BF", "verde_salvia": "#BFECD6", "teal": "#BFECEC",
            "azul_aco": "#BFD4EC", "ameixa": "#CEBFEC", "mostarda": "#ECE9BF", "musgo": "#C8ECBF",
            "indigo": "#BFC2EC", "magenta": "#EBBFEC", "vinho_rosa": "#ECBFD1"}
    AXIS_TEXT, AXIS_SPINE, GRID = "#59514A", "#8C7E73", "#E4E0DD"

INK = "#1F2933"            # LAM+ navy (logo text)
MUTED = AXIS_SPINE
ZEBRA = "#FAF8F5"
RAINBOW = ["#5B3FA8", "#2E7DD1", "#2BA8A0", "#5DB847", "#F2C230", "#F07A2B", "#E04A3A"]
RAINBOW_CMAP = LinearSegmentedColormap.from_list("lamplus", RAINBOW)
_ORDER = ("azul_aco", "terracota", "verde_salvia", "ocre", "ameixa", "teal",
          "vinho_rosa", "mostarda", "indigo", "musgo", "magenta")
PALETTE = [DEEP[k] for k in _ORDER]
PALETTE_PALE = [PALE[k] for k in _ORDER]
VOLTAGE_KEYS = ("azul_aco", "ocre", "ameixa", "teal", "terracota")
DEPTH_LABEL = "Composite depth"
ORDER_LABEL = "Position in the record (by age)"
_RECORD = {"axis": "depth"}           # "order": a simple table with an age column only (no depth)


def set_record_axis(axis: str):
    """What the depth axis shows: 'depth' (composite depth, cm or m) or 'order' (position number of a table that
    has an age column but no depth). Called by Analysis.figures(), also in the worker processes."""
    _RECORD["axis"] = "order" if axis == "order" else "depth"


def _dlabel(unit: str) -> str:
    return ORDER_LABEL if _RECORD["axis"] == "order" else f"{DEPTH_LABEL} ({unit})"

TITLE_FONT, LABEL_FONT, TEXT_FONT = "Montserrat", "Oswald", "Inter"
_FONTS_READY = False


def setup_fonts():
    """Register the bundled fonts once; fall back silently to DejaVu Sans."""
    global _FONTS_READY, TITLE_FONT, LABEL_FONT, TEXT_FONT
    if _FONTS_READY:
        return
    import logging
    logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
    names = set()
    for f in sorted((ASSETS / "fonts").glob("*.[ot]tf")):
        try:
            font_manager.fontManager.addfont(str(f))
            names.add(font_manager.FontProperties(fname=str(f)).get_name())
        except Exception:
            pass
    TITLE_FONT = "Montserrat" if "Montserrat" in names else "DejaVu Sans"
    LABEL_FONT = "Oswald" if "Oswald" in names else "DejaVu Sans"
    TEXT_FONT = "Inter" if "Inter" in names else "DejaVu Sans"
    matplotlib.rcParams.update({
        "font.family": [TEXT_FONT, "DejaVu Sans"], "font.size": 8,
        "axes.edgecolor": AXIS_SPINE, "axes.labelcolor": AXIS_TEXT, "axes.linewidth": 0.6,
        "axes.labelsize": AXLABEL_PT, "xtick.color": AXIS_SPINE, "ytick.color": AXIS_SPINE,
        "xtick.labelcolor": AXIS_TEXT, "ytick.labelcolor": AXIS_TEXT,
        "xtick.labelsize": TICK_PT, "ytick.labelsize": TICK_PT, "xtick.major.size": 2.5, "ytick.major.size": 2.5,
        "xtick.major.width": 0.6, "ytick.major.width": 0.6, "grid.color": GRID, "grid.linewidth": 0.5,
        "svg.fonttype": "path", "figure.dpi": 100, "savefig.facecolor": "white",
        "axes.unicode_minus": True, "mathtext.fontset": "dejavuserif",
    })
    _FONTS_READY = True


def voltage_colors(labels) -> dict:
    """Deep and pale colour per voltage label, in voltage order."""
    out = {}
    for i, lab in enumerate(labels):
        k = VOLTAGE_KEYS[i % len(VOLTAGE_KEYS)]
        out[lab] = (DEEP[k], PALE[k])
    return out


# ---------------------------------------------------------------------------
# Frame: header and footer shared by every figure
# ---------------------------------------------------------------------------
@dataclass
class FigureInfo:
    core: str
    source: str = ""
    stamp: str = ""
    note: str = ""          # e.g. "QC mask QF2+QF3 · pool v1"


HEADER_IN, FOOTER_IN, SIDE_IN = 0.98, 0.34, 0.22
# one type scale for every figure (points at print size; a figure is never wider than PAGE_MAX_IN, and down-core
# figures not wider than DOWNCORE_MAX_IN, so that the text stays readable when the figure fills a screen column)
TICK_PT, AXLABEL_PT, PANEL_TITLE_PT, NOTE_PT = 9.0, 10.5, 11.5, 7.5
DOWNCORE_MAX_IN = 15.0
STACK_GUTTER_IN = 2.0          # left of each stacked panel: tick labels, then the panel name and note
STACK_LABEL_GAP_IN = 0.55      # from the axis to the right edge of the panel name (clears the tick labels)
MAX_PANELS_PER_ROW = 6
PAGE_MAX_IN = 17.0        # widest figure
MIN_DATA_AXIS_IN = 1.9    # data axis of a side-by-side panel never narrower (about 5 cm)
MIN_STACK_IN = 1.8        # data axis of a stacked panel never lower (about 4.5 cm)
_LOGO = None


def _logo():
    global _LOGO
    if _LOGO is None:
        try:
            _LOGO = plt.imread(str(ASSETS / "core_explorer_lockup.png"))
        except Exception:
            _LOGO = False
    return _LOGO


def save_png_svg(fig, png_path) -> None:
    """The files of a figure: PNG at 200 dpi and SVG (text kept as text paths for any computer)."""
    from pathlib import Path as _P
    png_path = _P(png_path)
    fig.savefig(png_path, dpi=200, bbox_inches="tight")
    fig.savefig(png_path.with_suffix(".svg"), bbox_inches="tight")
    plt.close(fig)


def new_figure(width_in: float, content_in: float, *, kicker: str, title: str, subtitle: str,
               info: FigureInfo, legend: Optional[list] = None):
    """A figure with the LAM+ header and footer; returns (fig, (left, bottom, right, top)) in figure fractions.

    `legend` is a list of (label, colour, kind) with kind "line", "thin", "dot" or "box",
    drawn on the right of the header.
    """
    setup_fonts()
    head = HEADER_IN + (0.24 if legend else 0.0)
    H = head + content_in + FOOTER_IN
    fig = plt.figure(figsize=(width_in, H))
    fx = lambda inch: inch / width_in
    fy = lambda inch: 1 - inch / H
    fig.text(fx(SIDE_IN), fy(0.25), kicker.upper(), fontfamily=LABEL_FONT, fontsize=8.5, color=MUTED,
             fontweight="semibold", va="baseline")
    fig.text(fx(SIDE_IN), fy(0.55), title, fontfamily=TITLE_FONT, fontsize=15, color=INK,
             fontweight="extra bold", va="baseline")
    fig.text(fx(SIDE_IN), fy(0.79), subtitle, fontfamily=TEXT_FONT, fontsize=8.8, color=AXIS_TEXT, va="baseline")
    rule = fig.add_axes([fx(SIDE_IN), fy(head - 0.08), 1 - fx(2 * SIDE_IN), 0.03 / H])
    rule.imshow(np.linspace(0, 1, 512)[None, :], aspect="auto", cmap=RAINBOW_CMAP, interpolation="bicubic")
    rule.set_axis_off()
    lg = _logo()
    if lg is not False:                     # Core Explorer horizontal lockup, top right
        lh = float(np.clip(0.04 * width_in, 0.5, 0.82))      # larger on wide figures
        lw = lh * lg.shape[1] / lg.shape[0]
        la = fig.add_axes([1 - fx(SIDE_IN + lw), fy(0.06 + lh), fx(lw), lh / H])
        la.imshow(lg)
        la.set_axis_off()
    if legend:
        handles = []
        for label, col, kind in legend:
            if kind == "dot":
                handles.append(Line2D([], [], ls="", marker="o", ms=5, color=col, label=label))
            elif kind == "box":
                handles.append(Line2D([], [], ls="", marker="s", ms=7, color=col, label=label))
            else:
                handles.append(Line2D([], [], lw=2.2 if kind == "line" else 1.0, color=col, label=label))
        fig.legend(handles=handles, loc="center left", bbox_to_anchor=(fx(SIDE_IN - 0.05), fy(0.99)),
                   ncol=len(handles), frameon=False, fontsize=7.8, handlelength=1.6, columnspacing=1.4,
                   handletextpad=0.5, borderaxespad=0, labelcolor=AXIS_TEXT)
    # footer
    fl = fig.add_axes([fx(SIDE_IN), FOOTER_IN * 0.82 / H, 1 - fx(2 * SIDE_IN), 0.001])
    fl.axhline(0, color=GRID, lw=0.8)
    fl.set_axis_off()
    left = f"{info.core}" + (f"  ·  {info.source}" if info.source else "") + (f"  ·  {info.note}" if info.note else "")
    fig.text(fx(SIDE_IN), FOOTER_IN * 0.3 / H, left, fontsize=6.8, color=MUTED, va="baseline")
    fig.text(1 - fx(SIDE_IN), FOOTER_IN * 0.3 / H, f"{C.APP_NAME} {C.VERSION}" + (f"  ·  {info.stamp}" if info.stamp else ""),
             fontsize=6.8, color=MUTED, va="baseline", ha="right")
    rect = (fx(SIDE_IN), (FOOTER_IN + 0.02) / H, 1 - fx(SIDE_IN), 1 - (head + 0.04) / H)
    return fig, rect


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _compact(x, _pos=None):
    a = abs(x)
    if a >= 1e6:
        return f"{x / 1e6:.3g}M"
    if a >= 1e4:
        return f"{x / 1e3:.3g}k"
    if a >= 1e3:
        return f"{x / 1e3:.3g}k"
    return f"{x:.3g}"


def _robust_limits(v: np.ndarray, q=(0.5, 99.5), factor=3.0):
    """Axis limits that keep a few extreme values from flattening a panel.

    Returns (lo, hi, n_off_scale) when the full range is more than `factor`
    times the 0.5-99.5 percentile range, otherwise None (full range kept).
    The values are not changed; only the axis is narrowed and the panel says
    how many points fall outside it.
    """
    f = v[np.isfinite(v)]
    if len(f) < 20:
        return None
    a, b = np.percentile(f, q)
    span = b - a
    if span <= 0 or (f.max() - f.min()) <= factor * span:
        return None
    lo, hi = a - 0.08 * span, b + 0.08 * span
    return lo, hi, int(((f < lo) | (f > hi)).sum())


def _spread_labels(pos: np.ndarray, min_dist=0.09, iters=200) -> np.ndarray:
    """Push overlapping label positions apart (simple repulsion)."""
    p = pos.copy()
    for _ in range(iters):
        moved = False
        for i in range(len(p)):
            for j in range(i + 1, len(p)):
                d = p[j] - p[i]
                dist = np.hypot(*d)
                if dist < min_dist:
                    step = (min_dist - dist) / 2 * (d / dist if dist > 1e-9 else np.array([0.0, 1.0]))
                    p[i] -= step
                    p[j] += step
                    moved = True
        if not moved:
            break
    return p


def running_median(v: pd.Series, window: int) -> pd.Series:
    if window is None or window < 3:
        return v
    return v.rolling(window, center=True, min_periods=max(2, window // 3)).median()


def _depth_scale(depth_cm: np.ndarray):
    """Metres for long records (> 10 m), centimetres otherwise; position numbers for an age-only table."""
    if _RECORD["axis"] == "order":
        return depth_cm, "no."
    if np.nanmax(depth_cm) > 1000:
        return depth_cm / 100.0, "m"
    return depth_cm, "cm"


def _style_axes(ax, zebra=False):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.set_facecolor(ZEBRA if zebra else "white")
    ax.set_axisbelow(True)


def _panel_head(ax, name: str, sub: str = "", vertical=True):
    import textwrap
    font = LABEL_FONT if name[:1].isupper() else TEXT_FONT
    size = PANEL_TITLE_PT + 1 if font == LABEL_FONT else PANEL_TITLE_PT - 1
    if name.startswith("ln("):          # serif "ln" so that it cannot be read as "In"
        name = r"$\ln$" + name[2:]
    if vertical:
        sub = textwrap.fill(sub, 22) if sub else ""
        nl = sub.count("\n") + 1 if sub else 0
        ax.text(0.5, 1.014 + 0.019 * nl, name, transform=ax.transAxes, ha="center", va="bottom",
                fontfamily=font, fontsize=size, fontweight="semibold" if font == LABEL_FONT else "bold", color=INK,
                clip_on=False)
        if sub:
            ax.text(0.5, 1.008, sub, transform=ax.transAxes, ha="center", va="bottom", fontsize=NOTE_PT - 0.5,
                    color=MUTED, clip_on=False, linespacing=1.15)
    else:
        # stacked panels: the name and its note sit in the gutter left of the tick labels (STACK_GUTTER_IN wide),
        # at a fixed distance from the axis, so that they never reach the panel of the column on the left
        from matplotlib.transforms import ScaledTranslation
        tr = ax.transAxes + ScaledTranslation(-STACK_LABEL_GAP_IN, 0, ax.figure.dpi_scale_trans)
        ax.text(0, 0.56 if sub else 0.5, name, transform=tr, ha="right", va="bottom" if sub else "center",
                fontfamily=font, fontsize=size - 1, fontweight="semibold" if font == LABEL_FONT else "bold",
                color=INK, clip_on=False)
        if sub:
            ax.text(0, 0.5, textwrap.fill(sub, 20), transform=tr, ha="right", va="top", fontsize=NOTE_PT - 0.5,
                    color=MUTED, clip_on=False, linespacing=1.15)


# ---------------------------------------------------------------------------
# Down-core panels (counts, CLR, ratios, PC scores)
# ---------------------------------------------------------------------------
def downcore_figure(depth_cm: pd.Series, values: pd.DataFrame, *, info: FigureInfo, kicker: str, title: str,
                    subtitle: str, colors: Optional[dict] = None, sublabels: Optional[dict] = None,
                    flags: Optional[pd.Series] = None, flag_colors: Optional[dict] = None,
                    smooth: int = 11, axis: str = "depth", age: Optional[pd.Series] = None, age_unit: str = "ka",
                    max_cols: int = 16, legend_extra: Optional[list] = None, compact: bool = True,
                    orient: Optional[str] = None, bands: Optional[dict] = None):
    """One panel per column of `values`; depth down the vertical axis (or age along x).

    `bands` {column: (positions, low, high)} shades a range behind a series
    (95 % range from the age-model uncertainty on the age axis).

    `orient` "vertical" (position down the y axis, panels side by side) or
    "horizontal" (position along x, panels stacked); default vertical for
    depth and horizontal for age. "Invert axes" in the interface flips it.

    Each panel shows the raw series as a thin pale line and its running
    median (`smooth` points, by depth order) as a strong line; `flags`
    colours flagged points with `flag_colors`. `colors` maps a column to
    (deep, pale); default cycles the palette.
    """
    setup_fonts()
    cols = list(values.columns)
    n = len(cols)
    colors = colors or {c: (PALETTE[i % len(PALETTE)], PALETTE_PALE[i % len(PALETTE)]) for i, c in enumerate(cols)}
    sublabels = sublabels or {}
    vertical = (axis == "depth") if orient is None else orient == "vertical"
    xs = (age if axis == "age" else depth_cm).to_numpy(float)
    order = np.argsort(xs, kind="stable")
    xs = xs[order]
    if axis == "depth":
        xs_plot, unit = _depth_scale(xs)
        pos_label = _dlabel(unit)
    else:
        xs_plot, pos_label = xs, f"Age ({age_unit})"
    if smooth and smooth >= 3:
        # never finer than ~1/300 of the record, or the thick line just repeats the noise at print size
        smooth = max(smooth, int(round(np.isfinite(xs).sum() / 300)))
        smooth += 1 - smooth % 2
    legend = [("raw (thin)", "#C9C2BB", "thin")]
    if smooth and smooth >= 3:
        step = np.nanmedian(np.diff(np.unique(xs[np.isfinite(xs)]))) if np.isfinite(xs).sum() > 2 else np.nan
        span = (f", about {smooth * step:.0f} cm" if axis == "depth" and np.isfinite(step) else "")
        legend.append((f"running median of {smooth} points{span} (thick)", INK, "line"))
    if flags is not None and flag_colors:
        legend += [(k, v, "dot") for k, v in flag_colors.items()]
    legend += legend_extra or []

    if bands:
        legend.append(("95 % range from the age-model uncertainty", "#9DB8AF", "box"))
    if vertical:
        # layout rule: the data axis (panel width) is never narrower than MIN_DATA_AXIS_IN at print size;
        # as many panels per row as fit in the page width, rows balanced
        per_row = max(1, min(max_cols, MAX_PANELS_PER_ROW,
                             int((DOWNCORE_MAX_IN - 1.2) // (MIN_DATA_AXIS_IN * 1.2))))
        rows = math.ceil(n / per_row)
        ncols = math.ceil(n / rows)
        panel_w = float(np.clip((DOWNCORE_MAX_IN - 1.6) / ncols / 1.2, MIN_DATA_AXIS_IN, 3.4))
        panel_h = {1: 8.6, 2: 7.0}.get(rows, 6.2)
        lines = max([len(__import__("textwrap").wrap(sublabels.get(c, ""), 22)) for c in cols] + [0])
        head_room = 0.42 + 0.13 * lines           # same wrap as _panel_head
        width = max(7.5, 0.9 + ncols * panel_w * 1.2 + 2 * SIDE_IN)
        content = rows * (panel_h + head_room + 0.3)
        fig, (l, b, r, t) = new_figure(width, content, kicker=kicker, title=title, subtitle=subtitle, info=info, legend=legend)
        left_pad = 0.6 / width
        H_ = fig.get_figheight()
        gs = fig.add_gridspec(rows, ncols, left=l + left_pad, right=r, bottom=b + 0.3 / H_,
                              top=t - head_room / H_, wspace=0.2, hspace=(head_room + 0.3) / panel_h)
    else:
        # stacked panels: the data axis (panel height) grows when there are few series
        ncols = 2 if n > 8 else 1
        rows = math.ceil(n / ncols)
        panel_h = float(np.clip(13.0 / rows, MIN_STACK_IN, 3.4))
        width = 15.0 if ncols == 2 else 12.0
        content = rows * (panel_h + 0.32) + 0.45
        fig, (l, b, r, t) = new_figure(width, content, kicker=kicker, title=title, subtitle=subtitle, info=info, legend=legend)
        left, right = l + STACK_GUTTER_IN / width, r - 0.1 / width
        w_ax = ((right - left) * width - (ncols - 1) * STACK_GUTTER_IN) / ncols
        gs = fig.add_gridspec(rows, ncols, left=left, right=right,
                              bottom=b + 0.4 / fig.get_figheight(), top=t, hspace=0.32 / panel_h,
                              wspace=STACK_GUTTER_IN / w_ax)
    axes = []
    share = None
    for i, c in enumerate(cols):
        cell = gs[i // ncols, i % ncols] if vertical else gs[i % rows, i // rows]
        ax = fig.add_subplot(cell, sharey=share if vertical else None, sharex=share if not vertical else None)
        share = share or ax
        axes.append(ax)
        deep, pale = colors.get(c, (PALETTE[0], PALETTE_PALE[0]))
        v = pd.Series(values[c].to_numpy(float)[order])
        sm = running_median(v, smooth) if smooth else None
        lim = _robust_limits(v.to_numpy())
        _style_axes(ax, zebra=(i % 2 == 1))
        if bands and c in bands and bands[c][1] is not None:
            bx, blo, bhi = bands[c]
            bx = np.asarray(bx, float) / (100 if axis == "depth" and unit == "m" else 1)
            if vertical:
                ax.fill_betweenx(bx, blo, bhi, color=pale, alpha=0.55, lw=0, zorder=0.5)
            else:
                ax.fill_between(bx, blo, bhi, color=pale, alpha=0.55, lw=0, zorder=0.5)
        if vertical:
            ax.plot(v, xs_plot, lw=0.45, color=pale, rasterized=True, solid_joinstyle="round")
            if sm is not None:
                ax.plot(sm, xs_plot, lw=1.05, color=deep, rasterized=True, solid_joinstyle="round")
        else:
            ax.plot(xs_plot, v, lw=0.45, color=pale, rasterized=True)
            if sm is not None:
                ax.plot(xs_plot, sm, lw=1.05, color=deep, rasterized=True)
        if flags is not None and flag_colors:
            f = flags.reindex(values.index).astype(str).to_numpy()[order]
            from matplotlib.transforms import blended_transform_factory as _blend
            for flag, col in flag_colors.items():
                hit = f == flag
                gone = hit & ~np.isfinite(v)              # value already removed in the file: tick on the position axis
                hit = hit & np.isfinite(v)
                if hit.any():
                    if vertical:
                        ax.scatter(v[hit], xs_plot[hit], s=3, color=col, lw=0, zorder=3, alpha=0.85, rasterized=True)
                    else:
                        ax.scatter(xs_plot[hit], v[hit], s=3, color=col, lw=0, zorder=3, alpha=0.85, rasterized=True)
                if gone.any():
                    if vertical:
                        ax.scatter(np.full(int(gone.sum()), 0.012), xs_plot[gone], marker="_", s=22, lw=0.9,
                                   color=col, zorder=4, transform=_blend(ax.transAxes, ax.transData), clip_on=False,
                                   rasterized=True)
                    else:
                        ax.scatter(xs_plot[gone], np.full(int(gone.sum()), 0.012), marker="|", s=22, lw=0.9,
                                   color=col, zorder=4, transform=_blend(ax.transData, ax.transAxes), clip_on=False,
                                   rasterized=True)
        if lim is not None:
            lo, hi, n_off = lim
            (ax.set_xlim if vertical else ax.set_ylim)(lo, hi)
            ax.text(0.97, 0.008 if vertical else 0.92, f"{n_off} off scale", transform=ax.transAxes, ha="right",
                    va="bottom" if vertical else "top", fontsize=NOTE_PT - 0.5, color=MUTED, style="italic", zorder=5,
                    bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))
        if vertical:
            ax.xaxis.set_major_locator(MaxNLocator(3, prune=None))
            if compact:
                ax.xaxis.set_major_formatter(FuncFormatter(_compact))
            ax.grid(True, axis="y", color=GRID, lw=0.5)
            ax.tick_params(axis="x", labelsize=TICK_PT, pad=1.5)
            _panel_head(ax, c, sublabels.get(c, ""))
            if i % ncols:
                ax.tick_params(axis="y", labelleft=False, length=0)
                ax.spines["left"].set_color(GRID)
            else:
                ax.set_ylabel(pos_label, fontsize=AXLABEL_PT, color=AXIS_TEXT, labelpad=6)
        else:
            ax.yaxis.set_major_locator(MaxNLocator(3))
            if compact:
                ax.yaxis.set_major_formatter(FuncFormatter(_compact))
            ax.grid(True, axis="x", color=GRID, lw=0.5)
            _panel_head(ax, c, sublabels.get(c, ""), vertical=False)
            last_in_col = (i % rows == rows - 1) or i == n - 1
            if not last_in_col:
                ax.tick_params(axis="x", labelbottom=False, length=0)
            else:
                ax.set_xlabel(pos_label)
                ax.tick_params(axis="x", labelbottom=True)
    if vertical:
        lo_ = min(0, np.nanmin(xs_plot)) if axis == "depth" else np.nanmin(xs_plot)
        axes[0].set_ylim(np.nanmax(xs_plot) * 1.005, lo_)
    return fig


# ---------------------------------------------------------------------------
# Visual summary
# ---------------------------------------------------------------------------
def _card(ax, x, y, w, h, value, label, color):
    ax.add_patch(Rectangle((x, y), w, h, fc="white", ec=GRID, lw=0.9, transform=ax.transAxes))
    ax.add_patch(Rectangle((x, y + h - 0.045), w, 0.045, fc=color, ec="none", transform=ax.transAxes))
    ax.text(x + 0.08 * w, y + h * 0.47, value, transform=ax.transAxes, fontfamily=TITLE_FONT,
            fontweight="extra bold", fontsize=19, color=INK, va="center")
    ax.text(x + 0.08 * w, y + h * 0.16, label, transform=ax.transAxes, fontsize=7.6, color=AXIS_TEXT, va="center")


CODE_SHORT = {"LAB_DEFAULT": "lab out", "NOT_SEDIMENT": "instrum.", "QUALITY": "quality", "SUSPECT": "doubtful",
              "OVERLAP": "overlap", "USER": "user", "LOW_LOADING": "low load", "DUPLICATE": "other kV", "": ""}


def periodic_table(ea, elements: pd.DataFrame, vcolors: dict, title: str = "Elements"):
    """Elements measured, in a periodic table: filled = in the PCA pool (colour = voltage read), grey with its
    code = measured and left out, faint = not measured. `elements`: element, voltage, in_pool, code, switch."""
    from . import lines as Lm
    ea.set_axis_off()
    el = elements.copy()
    el["sym"] = el["element"].map(Lm.symbol)
    el["Z"] = el["element"].map(Lm.z)
    el = el[el["Z"] < 999]
    by_sym = {}
    for _, r_ in el.sort_values("in_pool", ascending=False).iterrows():
        by_sym.setdefault(r_["sym"], []).append(r_)
    pos = {sym: Lm.position(int(rs[0]["Z"])) for sym, rs in by_sym.items()}
    rows_used = sorted({rc[0] for rc in pos.values()})
    main = [r for r in range(min(rows_used), max(r for r in rows_used if r <= 7) + 1)] if any(r <= 7 for r in rows_used) else []
    frows = [r for r in (8, 9) if r in rows_used]
    grid_rows = main + frows
    nrow = len(grid_rows) + (0.35 if frows else 0)
    ea.set_xlim(0, 18)
    ea.set_ylim(nrow + 1.25 + (0.9 if True else 0), 0)
    ea.set_aspect("equal", anchor="NW")
    ea.text(0, 0.05, title, fontfamily=LABEL_FONT, fontsize=11, fontweight="semibold", color=INK, va="top")
    ea.text(0, 0.55, "filled: in the PCA pool, colour = voltage read  ·  grey: measured, left out (code)  ·  "
                     "faint: not measured", fontsize=7, color=MUTED, va="top")
    t = Lm.table()
    sym_at = {Lm.position(int(zz)): sym for sym, zz in t["Z"].items()}
    for yi, row in enumerate(grid_rows):
        y = 1.2 + yi + (0.35 if row >= 8 else 0)
        for col in range(1, 19):
            sym = sym_at.get((row, col))
            if sym is None:
                continue
            x = col - 1
            rs = by_sym.get(sym)
            if rs is None:
                ea.add_patch(FancyBboxPatch((x + 0.05, y + 0.05), 0.9, 0.9, boxstyle="round,pad=0,rounding_size=0.08",
                                            fc="#F7F6F4", ec="#ECE9E5", lw=0.6))
                ea.text(x + 0.5, y + 0.52, sym, ha="center", va="center", fontsize=7, color="#C9C3BC")
                continue
            r0 = rs[0]
            deep, pale = vcolors.get(r0["voltage"], (PALETTE[0], PALETTE_PALE[0]))
            inpool = bool(r0["in_pool"])
            ea.add_patch(FancyBboxPatch((x + 0.05, y + 0.05), 0.9, 0.9, boxstyle="round,pad=0,rounding_size=0.08",
                                        fc=pale if inpool else "#ECEAE7", ec=deep if inpool else "#CFC9C2",
                                        lw=1.3 if inpool else 0.8))
            ea.text(x + 0.5, y + 0.42, sym, ha="center", va="center", fontfamily=LABEL_FONT, fontsize=10,
                    fontweight="semibold", color=INK if inpool else "#8F877F")
            star = "*" if str(r0.get("switch", "") or "") else ""
            low = (r0["voltage"] + star) if inpool else CODE_SHORT.get(str(r0.get("code", "") or ""), "")
            ea.text(x + 0.5, y + 0.8, low, ha="center", va="center", fontsize=5.0, color=deep if inpool else "#8F877F",
                    fontweight="bold" if star else "normal")
    notes = [f"* {r_['element']}: {r_['switch']}" for _, r_ in el.iterrows() if str(r_.get("switch", "") or "")]
    yb = nrow + 1.25
    if notes:
        import textwrap
        shown = [textwrap.shorten(n_, 118, placeholder=" …") for n_ in notes[:3]]
        if len(notes) > 3:
            shown.append(f"+{len(notes) - 3} more: see the ELEMENTS table of the workbook")
        ea.text(0, yb, "\n".join(shown), fontsize=7.5, color=INK, va="top", linespacing=1.3)
    handles = [Line2D([], [], ls="", marker="s", ms=7, color=vcolors[v][0], label=v) for v in vcolors]
    ea.legend(handles=handles, loc="upper right", bbox_to_anchor=(1.0, 1.02), ncol=len(handles), frameon=False,
              fontsize=7.5, handletextpad=0.3)


def summary_figure(overview: dict, qf_counts: Optional[pd.DataFrame], elements: pd.DataFrame, *, info: FigureInfo,
                   vcolors: dict, kicker="Summary", title=None):
    """Visual summary: key numbers, quality flags per voltage, and the element pool.

    overview: {"cards": [(value, label), ...]}; qf_counts: rows = voltages, columns = flags;
    elements: columns element, voltage, in_pool, code.
    """
    setup_fonts()
    width, content = 13.0, 7.0
    fig, (l, b, r, t) = new_figure(width, content, kicker=kicker, title=title or f"{info.core} at a glance",
                                   subtitle=overview.get("subtitle", ""), info=info)
    H = fig.get_figheight()
    # cards
    ca = fig.add_axes([l, t - 1.25 / H, r - l, 1.2 / H])
    ca.set_axis_off()
    cards = overview["cards"]
    gap = 0.012
    w = (1 - gap * (len(cards) - 1)) / len(cards)
    for i, (val, lab) in enumerate(cards):
        _card(ca, i * (w + gap), 0.02, w, 0.95, val, lab, RAINBOW[int(i * (len(RAINBOW) - 1) / max(1, len(cards) - 1))])
    # quality flags per voltage
    qa = fig.add_axes([l + 0.55 / width, b + 0.5 / H, 0.34 * (r - l), t - b - 2.3 / H])
    _style_axes(qa)
    if qf_counts is not None and len(qf_counts):
        order = [f for f in ["QF0", "QF1", "QF2", "QF3", "INDETERMINATE"] if f in qf_counts.columns]
        tot = qf_counts[order].sum(axis=1)
        left = np.zeros(len(qf_counts))
        ylab = list(qf_counts.index)
        for f in order:
            pct = (qf_counts[f] / tot * 100).to_numpy()
            qa.barh(ylab, pct, left=left, color=C.QF_COLORS[f], height=0.5, label=f, edgecolor="white", lw=0.6)
            for yi, (lx, p) in enumerate(zip(left, pct)):
                if p >= 6:
                    qa.text(lx + p / 2, yi, f"{p:.0f}%", ha="center", va="center", fontsize=7, color="white",
                            fontweight="semibold")
            left += pct
        qa.set_xlim(0, 100)
        qa.invert_yaxis()
        qa.set_xlabel("Positions (%)")
        qa.tick_params(axis="y", labelsize=9)
        qa.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=len(order), frameon=False, fontsize=7.2,
                  handlelength=1, columnspacing=1, borderaxespad=0.2)
        qa.grid(True, axis="x", color=GRID, lw=0.5)
        qa.set_title("Quality flags by voltage", loc="left", fontfamily=LABEL_FONT, fontsize=11, color=INK, pad=24)
    else:
        qa.set_axis_off()
        qa.text(0, 0.6, "Not QC-checked", fontfamily=TITLE_FONT, fontsize=16, color=C.QF_COLORS["QF3"], transform=qa.transAxes)
        qa.text(0, 0.45, "RAW workbook: no quality flags. Run lamplus-Avaatech-QC first\nfor masking of critical positions.",
                fontsize=8.5, color=AXIS_TEXT, transform=qa.transAxes, va="top")
    # elements in a periodic table
    ea = fig.add_axes([l + 0.42 * (r - l), b + 0.12 / H, 0.58 * (r - l), t - b - 1.55 / H])
    periodic_table(ea, elements, vcolors)
    return fig


# ---------------------------------------------------------------------------
# Sections and age model
# ---------------------------------------------------------------------------
def sections_figure(table: pd.DataFrame, extents: pd.DataFrame, *, info: FigureInfo, kicker: str):
    """The core as a column of sections on the composite scale; flagged sections outlined and explained."""
    import textwrap
    setup_fonts()
    t = table.sort_values("Order")
    ext = extents.copy()
    _, unit = _depth_scale(np.r_[ext["min"].to_numpy(float), ext["max"].to_numpy(float)] / 10)
    k = 100.0 if unit == "m" else 1.0
    legend = [("section", "#B08D66", "box"), ("flag resolved", C.QF_COLORS["QF1"], "box"),
              ("flag not resolved", C.QF_COLORS["QF3"], "box")]
    W_ = 10.0
    fig, (l, b, r, tp) = new_figure(W_, 8.4, kicker=kicker, title="Sections on the composite depth scale",
                                    subtitle=f"{len(t)} sections; top and base from the Spectrum names or the section table",
                                    info=info, legend=legend)
    H = fig.get_figheight()
    ax = fig.add_axes([l + 0.75 / W_, b + 0.1 / H, 1.5 / W_, tp - b - 0.15 / H])
    earth = ["#B08D66", "#8B6B4A", "#C9AB82", "#6F5741"]
    maxd = 0
    for i, (_, rr) in enumerate(t.iterrows()):
        sec = rr["Section"]
        if sec not in ext.index:
            continue
        lo, hi = ext.at[sec, "min"] / 10 / k, ext.at[sec, "max"] / 10 / k
        maxd = max(maxd, hi)
        ax.add_patch(Rectangle((0, lo), 1, hi - lo, fc=earth[i % len(earth)], ec="white", lw=0.4))
        if rr["Flags"]:
            col = C.QF_COLORS["QF1"] if rr.get("Resolution", "") else C.QF_COLORS["QF3"]
            ax.add_patch(Rectangle((0, lo), 1, hi - lo, fc="none", ec=col, lw=1.8, zorder=3))
            ax.annotate(sec, xy=(1.0, (lo + hi) / 2), xytext=(1.35, (lo + hi) / 2), fontsize=7.5,
                        fontweight="semibold", color=col, va="center", annotation_clip=False,
                        arrowprops=dict(arrowstyle="-", color=col, lw=0.7))
        else:
            ax.text(1.08, (lo + hi) / 2, sec, fontsize=5.6, color="#A39A91", va="center")
    ax.set_xlim(0, 1)
    ax.set_ylim(maxd * 1.01, 0)
    ax.set_xticks([])
    ax.set_ylabel(_dlabel(unit))
    for s_ in ("top", "right", "bottom"):
        ax.spines[s_].set_visible(False)
    tx = fig.add_axes([l + 3.6 / W_, b + 0.1 / H, r - l - 3.6 / W_, tp - b - 0.15 / H])
    tx.set_axis_off()
    flagged = t[t["Flags"] != ""]
    tx.text(0, 1, "Flagged sections" if len(flagged) else "No flagged section", fontfamily=LABEL_FONT, fontsize=12,
            fontweight="semibold", color=INK, va="top")
    y = 0.95
    for _, rr in flagged.iterrows():
        col = C.QF_COLORS["QF1"] if rr.get("Resolution", "") else C.QF_COLORS["QF3"]
        tx.text(0, y, rr["Section"], fontweight="bold", fontsize=9, color=col, va="top")
        body = textwrap.fill(rr["Flags"], 70) + "\n" + textwrap.fill(
            "→ " + (rr["Resolution"] if rr.get("Resolution", "") else "not resolved: give top and base in the section table"), 70)
        tx.text(0, y - 0.026, body, fontsize=7.8, color=AXIS_TEXT, va="top", linespacing=1.35)
        y -= 0.05 + 0.021 * (body.count("\n") + 1)
    return fig


TYPE_MARKERS = ["o", "s", "D", "^", "v", "P", "X", "*"]


def age_model_figure(am, record_depth_cm, *, info: FigureInfo, kicker: str, preview: bool = False):
    """Age-depth plot (tie points by type with their uncertainty, linear model, 68 % and 95 % ranges) and the
    sedimentation rate between tie points. `am` is an agemodel.AgeModel."""
    from . import agemodel as A
    setup_fonts()
    p = am.points
    d = p["depth_cm"].to_numpy(float)
    dd, unit = _depth_scale(d)
    k = 100.0 if unit == "m" else 1.0
    rec = np.asarray(record_depth_cm, float) if record_depth_cm is not None else np.array([np.nan])
    has_rec = np.isfinite(rec).any()
    u = am.age_unit
    if am.kind == "model":
        has_range = p[["lower", "upper"]].notna().any().any() if {"lower", "upper"} <= set(p.columns) else False
        sub = (f"Ready age model ({am.file}) used as given · shaded: {am.interval} range from the file" if has_range
               else f"Ages from {am.file}, used as given · no uncertainty in the file")
    elif am.method == "monte_carlo":
        sub = (f"{len(p)} tie points · linear between them · shaded: 68 % and 95 % ranges from "
               f"{len(am.draws)} Monte Carlo draws")
    else:
        sub = f"{len(p)} tie points · linear between them · no uncertainty used"
    if preview:
        sub = "Preview of the file as read · " + sub
    legend = [("age model", INK, "line")] + ([("XRF record", GRID, "box")] if has_rec else [])
    fig, (l, b, r, t) = new_figure(10.0, 6.4, kicker=kicker, title="Age model and sedimentation rate", subtitle=sub,
                                   info=info, legend=legend)
    gs = fig.add_gridspec(1, 2, left=l + 0.75 / 10, right=r, bottom=b + 0.5 / fig.get_figheight(), top=t,
                          width_ratios=[2.2, 1], wspace=0.08)
    ax1 = fig.add_subplot(gs[0])
    ax2 = fig.add_subplot(gs[1], sharey=ax1)
    if has_rec:
        ax1.axhspan(np.nanmin(rec) / k, np.nanmax(rec) / k, color=GRID, alpha=0.55, lw=0)
    g = A.grid(am, step_cm=max(0.5, (d.max() - d.min()) / 800))
    gd = g["Depth (cm)"].to_numpy(float) / k
    if "Age p2.5" in g:
        ax1.fill_betweenx(gd, g["Age p2.5"], g["Age p97.5"], color=PALETTE_PALE[0], alpha=0.8, lw=0, label="95 %")
        ax1.fill_betweenx(gd, g["Age p16"], g["Age p84"], color=PALETTE[0], alpha=0.35, lw=0, label="68 %")
    elif "Age lower" in g:
        ax1.fill_betweenx(gd, g["Age lower"], g["Age upper"], color=PALETTE_PALE[0], alpha=0.8, lw=0)
    ax1.plot(p["age"], dd, color=INK, lw=1.2, zorder=3)
    if am.kind == "tiepoints":
        types = am.types or [""]
        for i, ty in enumerate(types):
            sel = (p["type"] == ty) if ty else np.ones(len(p), bool)
            sel = np.asarray(sel, bool)
            col = PALETTE[(i + 1) % len(PALETTE)]
            sig = p.loc[sel, "sigma"].fillna(0).to_numpy(float)
            lo = p.loc[sel, "min_age"].to_numpy(float)
            hi = p.loc[sel, "max_age"].to_numpy(float)
            a = p.loc[sel, "age"].to_numpy(float)
            xerr = np.vstack([np.where(np.isfinite(lo) & (sig == 0), a - lo, 2 * sig),
                              np.where(np.isfinite(hi) & (sig == 0), hi - a, 2 * sig)])
            ax1.errorbar(a, dd[sel], xerr=np.nan_to_num(xerr), fmt=TYPE_MARKERS[i % len(TYPE_MARKERS)], ms=5.5,
                         color=col, mec="white", mew=0.6, ecolor=col, elinewidth=1.0, capsize=2, zorder=4,
                         label=ty or "tie points")
        ax1.legend(loc="lower left", frameon=False, fontsize=7.5, title="error bars: ±2σ or min-max",
                   title_fontsize=7)
    ax1.set_xlabel(f"Age ({u})")
    ax1.set_ylabel(_dlabel(unit))
    sr = A.sed_rate(am)
    ax2.stairs(sr["rate"].to_numpy(float), np.r_[sr["top_cm"].to_numpy(float), sr["base_cm"].iloc[-1]] / k,
               orientation="horizontal", color=PALETTE[0], lw=1.3, baseline=None)
    ax2.set_xlabel(f"Sedimentation rate (cm/{u})")
    ax2.tick_params(axis="y", labelleft=False)
    ax1.invert_yaxis()
    for ax in (ax1, ax2):
        _style_axes(ax)
        ax.grid(True, color=GRID, lw=0.5)
    if am.notes:
        import textwrap
        fig.text(l, b + 0.05 / fig.get_figheight(), textwrap.fill("Notes: " + "; ".join(am.notes), 170),
                 fontsize=6.8, color=MUTED, va="bottom")
    return fig


# ---------------------------------------------------------------------------
# PCA
# ---------------------------------------------------------------------------
def _place_labels(ax, tips: np.ndarray, names: list, font: str, size: float, weight: str, force: bool = False) -> bool:
    """Put one label beyond each arrow tip and push overlapping labels apart.

    Works on the drawn text boxes (display coordinates). Returns True when
    no two labels overlap; with force=False the labels are removed again
    when some still overlap, so that the caller can try shorter names.
    """
    fig = ax.figure
    renderer = fig.canvas.get_renderer()
    norm = np.hypot(tips[:, 0], tips[:, 1])[:, None]
    unit = tips / np.where(norm > 0, norm, 1)
    pos = tips + 0.07 * unit
    texts = [ax.text(x, y, n, fontfamily=font, fontsize=size, fontweight=weight, color=INK, ha="center", va="center",
                     zorder=6, bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.8))
             for (x, y), n in zip(pos, names)]
    inv = ax.transData.inverted()
    clean = False
    for _ in range(120):
        boxes = [t.get_window_extent(renderer).expanded(1.06, 1.12) for t in texts]
        moved = False
        for i in range(len(texts)):
            for j in range(i + 1, len(texts)):
                if boxes[i].overlaps(boxes[j]):
                    ci = np.array([(boxes[i].x0 + boxes[i].x1) / 2, (boxes[i].y0 + boxes[i].y1) / 2])
                    cj = np.array([(boxes[j].x0 + boxes[j].x1) / 2, (boxes[j].y0 + boxes[j].y1) / 2])
                    d = cj - ci
                    d = d / (np.hypot(*d) or 1) if np.hypot(*d) > 0.5 else np.array([0.0, 1.0])
                    step = 2.5 * d                      # pixels
                    for k, sgn in ((i, -1), (j, 1)):
                        px = ax.transData.transform(texts[k].get_position()) + sgn * step
                        x, y = inv.transform(px)
                        texts[k].set_position((float(np.clip(x, -1.12, 1.12)), float(np.clip(y, -1.12, 1.12))))
                    moved = True
        if not moved:
            clean = True
            break
    if clean or force:
        # a faint leader from the arrow tip when a label moved away from it
        for t, (x, y) in zip(texts, tips):
            lx, ly = t.get_position()
            if np.hypot(lx - x, ly - y) > 0.14:
                ax.plot([x, lx], [y, ly], color=MUTED, lw=0.5, alpha=0.7, zorder=5)
        return clean
    for t in texts:
        t.remove()
    return False


def biplot(ax, res: dict, color_values: Optional[np.ndarray] = None, max_points: int = 6000, pcs=(0, 1),
           clr_names: bool = True):
    sc = res["scores"].iloc[:, list(pcs)].to_numpy(float)
    ld = res["loadings"].iloc[:, list(pcs)]
    ev = np.asarray(res["explained_variance_ratio"]) * 100
    sel = np.arange(len(sc))
    if len(sel) > max_points:
        sel = np.sort(np.random.default_rng(0).choice(sel, max_points, replace=False))
    m = np.nanmax(np.abs(sc[sel])) or 1
    if color_values is not None:
        pts = ax.scatter(sc[sel, 0] / m, sc[sel, 1] / m, s=4, c=color_values[sel], cmap=RAINBOW_CMAP, alpha=0.55,
                         lw=0, rasterized=True)
    else:
        pts = ax.scatter(sc[sel, 0] / m, sc[sel, 1] / m, s=4, color="#B5B5B5", alpha=0.5, lw=0, rasterized=True)
    L = np.nanmax(np.abs(ld.to_numpy())) or 1
    tips = ld.to_numpy(float) / L * 0.9
    for x, y in tips:
        ax.annotate("", xy=(x, y), xytext=(0, 0),
                    arrowprops=dict(arrowstyle="-|>", color=INK, lw=0.9, mutation_scale=8, shrinkA=0, shrinkB=0))
    ax.set_xlim(-1.18, 1.18)
    ax.set_ylim(-1.18, 1.18)
    ax.set_aspect("equal")
    # element names as clr(X) when every name fits without overlapping; otherwise all plain (X)
    elements = list(ld.index)
    if clr_names:
        ok = _place_labels(ax, tips, [f"clr({e})" for e in elements], TEXT_FONT, 8.6, "bold")
        if not ok:
            _place_labels(ax, tips, elements, LABEL_FONT, 9.5, "semibold", force=True)
    else:
        _place_labels(ax, tips, elements, LABEL_FONT, 9.5, "semibold", force=True)
    ax.axhline(0, color=AXIS_SPINE, lw=0.5)
    ax.axvline(0, color=AXIS_SPINE, lw=0.5)
    ax.set_xlabel(f"PC{pcs[0] + 1}  ({ev[pcs[0]]:.1f}%)")
    ax.set_ylabel(f"PC{pcs[1] + 1}  ({ev[pcs[1]]:.1f}%)")
    _style_axes(ax)
    ax.grid(True, color=GRID, lw=0.5)
    return pts


def _depth_colorbar(fig, pts, cax_rect, depth_cm, label: Optional[str] = None):
    cax = fig.add_axes(cax_rect)
    cb = fig.colorbar(pts, cax=cax)
    _, unit = _depth_scale(np.asarray(depth_cm, float))
    cb.set_label(label or _dlabel(unit), color=AXIS_TEXT)
    if unit == "m" and not label:
        cb.ax.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v / 100:g}"))
    cb.outline.set_edgecolor(GRID)
    cb.ax.invert_yaxis()
    return cb


def pca_biplot_figure(res: dict, depth_cm: np.ndarray, *, info: FigureInfo, kicker: str, pcs=(0, 1),
                      color_by: str = "depth", age=None, age_unit: str = "ka"):
    """Biplot; points coloured by depth (default), by age, or not at all (colour only, never a PCA variable)."""
    setup_fonts()
    if color_by == "age" and (age is None or not np.isfinite(np.asarray(age, float)).any()):
        color_by = "depth"
    how = {"depth": "points coloured by depth", "age": "points coloured by age", "none": "points not coloured"}[color_by]
    fig, (l, b, r, t) = new_figure(8.4, 7.0, kicker=kicker, title=f"CLR PCA biplot: PC{pcs[0] + 1} and PC{pcs[1] + 1}",
                                   subtitle=f"{len(res['scores'])} positions · {len(res['loadings'])} elements · "
                                            f"PCA on the {res['scaling']} · {how}",
                                   info=info)
    H = fig.get_figheight()
    ax = fig.add_axes([l + 0.55 / 8.4, b + 0.42 / H, 6.55 / 8.4, 6.55 / H])
    cv = None if color_by == "none" else np.asarray(age if color_by == "age" else depth_cm, float)
    pts = biplot(ax, res, cv, pcs=pcs)
    if cv is not None:
        _depth_colorbar(fig, pts, [l + 7.3 / 8.4, b + 1.0 / H, 0.16 / 8.4, 5.0 / H], depth_cm,
                        label=f"Age ({age_unit})" if color_by == "age" else None)
    return fig


def raw_vs_clr_figure(cmp: dict, depth_cm: np.ndarray, *, info: FigureInfo, kicker: str):
    setup_fonts()
    fig, (l, b, r, t) = new_figure(13.4, 6.2, kicker=kicker, title="Why CLR: PCA on counts against PCA on CLR",
                                   subtitle="Counts are closed data: their PCA mixes dilution with real change. "
                                            "CLR removes the closure before the PCA.",
                                   info=info)
    H = fig.get_figheight()
    for i, (key, name) in enumerate([("raw", "Standardized counts"), ("clr", "Centred log-ratio (CLR)")]):
        ax = fig.add_axes([l + (0.6 + i * 6.2) / 13.4, b + 0.42 / H, 5.45 / 13.4, 5.45 / H])
        pts = biplot(ax, cmp[key], np.asarray(depth_cm, float), clr_names=(key == "clr"))
        ax.set_title(name, loc="left", fontfamily=LABEL_FONT, fontsize=11.5, color=INK, pad=6)
    _depth_colorbar(fig, pts, [l + 12.55 / 13.4, b + 1.0 / H, 0.14 / 13.4, 4.2 / H], depth_cm)
    return fig


def scree_figure(res: dict, *, info: FigureInfo, kicker: str):
    setup_fonts()
    vt = res["variance_table"]
    k = res["n_significant"]
    fig, (l, b, r, t) = new_figure(9.0, 4.4, kicker=kicker, title=f"{k} components pass parallel analysis",
                                   subtitle=f"Eigenvalues of the CLR PCA against the 95th percentile of random data "
                                            f"({C.PARALLEL_ANALYSIS_ITER} permutations)",
                                   info=info, legend=[("passes", PALETTE[0], "box"), ("does not pass", "#C9C2BB", "box"),
                                                      ("parallel analysis (95%)", PALETTE[1], "line")])
    H = fig.get_figheight()
    ax = fig.add_axes([l + 0.7 / 9, b + 0.5 / H, r - l - 0.8 / 9, t - b - 0.6 / H])
    x = np.arange(1, len(vt) + 1)
    ax.bar(x, vt["eigenvalue"], color=[PALETTE[0] if p else "#C9C2BB" for p in vt["passes_parallel"]], width=0.72)
    ax.plot(x, vt["parallel_threshold"], color=PALETTE[1], lw=1.3, marker="o", ms=3.5)
    cum = vt["explained_variance_pct"].cumsum()
    for xi, ev, pct, c in zip(x, vt["eigenvalue"], vt["explained_variance_pct"], cum):
        if pct >= 1:
            ax.text(xi, ev + 0.08, f"{pct:.0f}%", ha="center", va="bottom", fontsize=NOTE_PT, color=AXIS_TEXT)
    ax.text(k + 0.6, ax.get_ylim()[1] * 0.85, f"first {k} PCs: {cum.iloc[k - 1]:.0f}% of the variance",
            fontsize=AXLABEL_PT - 1, color=INK, fontweight="semibold")
    ax.set_xticks(x)
    if len(x) > 12:    # many components: numbers only, so the labels never run into each other
        ax.set_xticklabels([str(i) for i in x], fontsize=TICK_PT)
        ax.set_xlabel("Principal component")
    else:
        ax.set_xticklabels([f"PC{i}" for i in x], fontsize=TICK_PT)
    ax.set_ylabel("Eigenvalue")
    _style_axes(ax)
    ax.grid(True, axis="y", color=GRID, lw=0.5)
    return fig


def loadings_figure(res: dict, *, info: FigureInfo, kicker: str, n_pcs: Optional[int] = None):
    setup_fonts()
    k = n_pcs or max(2, res["n_significant"])
    ld = res["loadings"].iloc[:, :k]
    order = ld.iloc[:, 0].sort_values().index
    ld = ld.loc[order]
    ev = np.asarray(res["explained_variance_ratio"]) * 100
    width = max(7.5, 2.05 * k + 1.6)
    fig, (l, b, r, t) = new_figure(width, 0.24 * len(ld) + 0.9, kicker=kicker, title="Element loadings",
                                   subtitle=f"Loadings of each pool element on the first {k} components "
                                            f"(elements ordered by PC1)", info=info,
                                   legend=[("positive", PALETTE[0], "box"), ("negative", PALETTE[1], "box")])
    H = fig.get_figheight()
    gs = fig.add_gridspec(1, k, left=l + 0.65 / width, right=r, bottom=b + 0.45 / H, top=t - 0.3 / H, wspace=0.1)
    for i in range(k):
        ax = fig.add_subplot(gs[i])
        v = ld.iloc[:, i]
        ax.barh(range(len(v)), v, color=[PALETTE[0] if x >= 0 else PALETTE[1] for x in v], height=0.7)
        ax.axvline(0, color=AXIS_SPINE, lw=0.6)
        ax.set_xlim(-1.05 * np.abs(ld.to_numpy()).max(), 1.05 * np.abs(ld.to_numpy()).max())
        ax.set_yticks(range(len(v)))
        if i == 0:
            ax.set_yticklabels([f"clr({e})" for e in v.index], fontfamily=TEXT_FONT, fontsize=9, fontweight="bold",
                               color=INK)
        else:
            ax.tick_params(axis="y", labelleft=False, length=0)
        ax.set_title(f"{ld.columns[i]}  ·  {ev[i]:.1f}%", loc="center", fontfamily=LABEL_FONT, fontsize=11, color=INK, pad=6)
        _style_axes(ax, zebra=i % 2 == 1)
        ax.grid(True, axis="x", color=GRID, lw=0.5)
        ax.xaxis.set_major_locator(MaxNLocator(3))
    return fig


# ---------------------------------------------------------------------------
# Pool versions compared
# ---------------------------------------------------------------------------
def _readable(fn):
    """Comparison figures (step 7): bigger tick labels, axis titles, panel titles and annotations."""
    import functools

    @functools.wraps(fn)
    def inner(*a, **kw):
        fig = fn(*a, **kw)
        for ax in fig.axes:
            if not ax.get_visible() or not ax.axison:
                continue
            ax.tick_params(labelsize=12.5)
            ax.xaxis.label.set_size(13.5)
            ax.yaxis.label.set_size(13.5)
            for ttl in (ax.title, ax._left_title, ax._right_title):
                if ttl.get_text():
                    ttl.set_size(max(ttl.get_size(), 13.5))
            for txt in ax.texts:
                txt.set_size(max(txt.get_size() * 1.5, 10))
            leg = ax.get_legend()
            if leg is not None:
                for txt in leg.get_texts():
                    txt.set_size(max(txt.get_size(), 12))
        return fig
    return inner


@_readable
def compare_pools_figure(ha: dict, hb: dict, *, info: FigureInfo, kicker: str, n_pc: int = 2, axis: str = "depth"):
    """Two pool versions side by side: variance of each PC, loadings of PC1..PCn, and the PC scores against
    depth on the positions both versions share (signs of B aligned with A; r = correlation)."""
    from . import lines as Lm
    setup_fonts()
    va, vb = f"v{ha['version']}", f"v{hb['version']}"
    ca, cb = PALETTE[0], PALETTE[3]
    els = sorted(set(ha["pool"]) | set(hb["pool"]), key=Lm.order_key)
    sa, sb = ha["scores"], hb["scores"]
    keys = ["Section", "Section depth (mm)"]
    m = sa.merge(sb, on=keys, suffixes=(" A", " B"))
    flips, rs = [], []
    for k in range(1, n_pc + 1):
        c = f"PC{k} score"
        if f"{c} A" in m and f"{c} B" in m:
            r = np.corrcoef(m[f"{c} A"], m[f"{c} B"])[0, 1]
            flips.append(-1.0 if r < 0 else 1.0)
            rs.append(abs(r))
        else:
            flips.append(1.0)
            rs.append(np.nan)
    sub = (f"Pool {va}: {len(ha['pool'])} elements, {ha['n_pcs']} PCs  ·  pool {vb}: {len(hb['pool'])} elements, "
           f"{hb['n_pcs']} PCs  ·  {len(m):,} positions in both")
    legend = [(f"pool {va}", ca, "box"), (f"pool {vb}", cb, "box")]
    fig, (l, b, r, t) = new_figure(15.0, 10.6, kicker=kicker, title=f"Pool {va} and pool {vb} compared", subtitle=sub,
                                   info=info, legend=legend)
    H_ = fig.get_figheight()
    outer = fig.add_gridspec(2, 1, left=l + 0.75 / 15, right=r, bottom=b + 0.45 / H_, top=t - 0.35 / H_,
                             height_ratios=[1.25, 1], hspace=0.38)
    gs = outer[0].subgridspec(1, 1 + n_pc, wspace=0.42, width_ratios=[1.1] + [1] * n_pc)
    gs_b = outer[1].subgridspec(1, n_pc, wspace=0.18)
    # variance
    ax = fig.add_subplot(gs[0])
    k_max = max(len(ha["variance"]), len(hb["variance"]), 1)
    k_show = min(6, k_max)
    x = np.arange(k_show)
    for off, h, col in ((-0.2, ha, ca), (0.2, hb, cb)):
        v = h["variance"]["explained_variance_pct"].to_numpy()[:k_show]
        bars = ax.bar(x[:len(v)] + off, v, width=0.38, color=col, alpha=0.9)
        for i_, bar in enumerate(bars):
            if i_ >= h["n_pcs"]:
                bar.set_alpha(0.3)
    ax.set_xticks(x, [f"PC{i + 1}" for i in x])
    ax.set_ylabel("Explained variance (%)")
    ax.set_title("Variance of each PC (faded: not significant)", fontsize=PANEL_TITLE_PT - 1, color=INK, loc="left")
    _style_axes(ax)
    # loadings
    for k in range(n_pc):
        ax = fig.add_subplot(gs[1 + k])
        y = np.arange(len(els))
        la = ha["loadings"].reindex(els).iloc[:, k] if ha["loadings"].shape[1] > k else pd.Series(np.nan, index=els)
        lb = hb["loadings"].reindex(els).iloc[:, k] * flips[k] if hb["loadings"].shape[1] > k else pd.Series(np.nan, index=els)
        ax.barh(y - 0.2, la.to_numpy(float), height=0.38, color=ca)
        ax.barh(y + 0.2, lb.to_numpy(float), height=0.38, color=cb)
        ax.set_yticks(y, [f"clr({e})" + ("" if (e in ha["pool"]) == (e in hb["pool"])
                                          else f" · only {va if e in ha['pool'] else vb}") for e in els], fontsize=TICK_PT)
        ax.invert_yaxis()
        ax.axvline(0, color=AXIS_TEXT, lw=0.6)
        ax.set_title(f"PC{k + 1} loadings" + ("  (B sign flipped)" if flips[k] < 0 else ""), fontsize=PANEL_TITLE_PT - 1, color=INK,
                     loc="left")
        _style_axes(ax)
    # scores against depth (or age, on the age axis of each version)
    age_a = next((c for c in m.columns if c.startswith("Age (") and c.endswith(" A")), None)
    age_b = next((c for c in m.columns if c.startswith("Age (") and c.endswith(" B")), None)
    on_age = axis == "age" and age_a is not None
    xcol = age_a if on_age else "Composite depth (cm) A"
    ax0 = None
    for k in range(n_pc):
        ax = fig.add_subplot(gs_b[k], sharex=ax0)
        ax0 = ax0 or ax
        c = f"PC{k + 1} score"
        if f"{c} A" in m and f"{c} B" in m:
            mm = m.sort_values(xcol)
            d = mm[xcol].to_numpy(float)
            if on_age:
                dd, unit = d, None
            else:
                dd, unit = _depth_scale(d)
            win = max(11, len(mm) // 300)
            for col_, sgn, colr, is_b in ((f"{c} A", 1.0, ca, False), (f"{c} B", flips[k], cb, True)):
                y_ = mm[col_].to_numpy(float) * sgn
                x_ = dd
                if on_age and is_b and age_b is not None:      # B on its own age axis
                    o_ = np.argsort(mm[age_b].to_numpy(float), kind="stable")
                    x_, y_ = mm[age_b].to_numpy(float)[o_], y_[o_]
                v = pd.Series(y_).rolling(win, center=True, min_periods=3).median()
                ax.plot(x_, v, color=colr, lw=1.1)
            ax.set_xlabel(xcol[:-2] if on_age else _dlabel(unit))
            ax.set_title(f"PC{k + 1} scores against {'age' if on_age else 'depth'} (running median)  ·  "
                         f"r = {rs[k]:.2f}", fontsize=PANEL_TITLE_PT - 1, color=INK, loc="left")
        _style_axes(ax)
    return fig


def _res_from_history(h: dict, flips=None) -> dict:
    """A PCA result (scores, loadings, variance) rebuilt from the snapshot of a pool version."""
    sc_cols = [c for c in h["scores"].columns if c.startswith("PC") and c.endswith(" score")]
    sc = h["scores"][sc_cols].copy()
    sc.columns = [c[:-6] for c in sc_cols]
    ld = h["loadings"].copy()
    if flips is not None:
        for k, f in enumerate(flips):
            if k < sc.shape[1]:
                sc.iloc[:, k] *= f
            if k < ld.shape[1]:
                ld.iloc[:, k] *= f
    return {"scores": sc, "loadings": ld,
            "explained_variance_ratio": h["variance"]["explained_variance_pct"].to_numpy(float) / 100}


def compare_biplots_figure(ha: dict, hb: dict, *, info: FigureInfo, kicker: str, pcs=(0, 1), color_by: str = "depth"):
    """The biplots of two pool versions side by side, on the same PCs (signs of B aligned with A)."""
    setup_fonts()
    va, vb = f"v{ha['version']}", f"v{hb['version']}"
    k = max(pcs) + 1
    flips = _aligned_signs(ha, hb, k)
    ra, rb = _res_from_history(ha), _res_from_history(hb, flips)
    n_ok = min(ra["scores"].shape[1], rb["scores"].shape[1])
    pcs = tuple(p_ if p_ < n_ok else i for i, p_ in enumerate(pcs)) if n_ok >= 2 else (0, 1)
    age_col = next((c for c in ha["scores"].columns if c.startswith("Age (")), None)
    by_age = color_by == "age" and age_col is not None and age_col in hb["scores"]
    col = age_col if by_age else "Composite depth (cm)"
    sub = (f"PC{pcs[0] + 1} and PC{pcs[1] + 1}  ·  signs of {vb} aligned with {va}  ·  points coloured by "
           f"{'age' if by_age else 'depth'}")
    fig, (l, b, r, t) = new_figure(15.0, 7.4, kicker=kicker, title=f"Biplots of pool {va} and pool {vb}",
                                   subtitle=sub, info=info)
    H_ = fig.get_figheight()
    vals = np.r_[ha["scores"][col].to_numpy(float), hb["scores"][col].to_numpy(float)]
    pts = None
    for i, (h, res, v) in enumerate(((ha, ra, va), (hb, rb, vb))):
        ax = fig.add_axes([l + (0.6 + i * 6.85) / 15, b + 0.55 / H_, 6.0 / 15, 6.0 / H_])
        cv = h["scores"][col].to_numpy(float)
        pts = biplot(ax, res, cv, pcs=pcs)
        pts.set_clim(np.nanmin(vals), np.nanmax(vals))
        ax.tick_params(labelsize=TICK_PT + 1)                 # element labels keep their size (no overlap)
        ax.xaxis.label.set_size(AXLABEL_PT + 1)
        ax.yaxis.label.set_size(AXLABEL_PT + 1)
        ax.set_title(f"pool {v}  ·  {len(h['pool'])} elements  ·  {h['n_pcs']} significant PCs", loc="left",
                     fontfamily=LABEL_FONT, fontsize=PANEL_TITLE_PT, color=INK, pad=6)
    _depth_colorbar(fig, pts, [l + 13.85 / 15, b + 1.2 / H_, 0.14 / 15, 4.8 / H_], vals,
                    label=col if by_age else None)
    return fig


def _aligned_signs(ha: dict, hb: dict, n: int) -> list:
    """Sign of each PC of version B that best matches version A (scores on shared positions)."""
    keys = ["Section", "Section depth (mm)"]
    m = ha["scores"].merge(hb["scores"], on=keys, suffixes=(" A", " B"))
    out = []
    for k in range(1, n + 1):
        c = f"PC{k} score"
        if f"{c} A" in m and f"{c} B" in m and len(m) > 2:
            out.append(-1.0 if np.corrcoef(m[f"{c} A"], m[f"{c} B"])[0, 1] < 0 else 1.0)
        else:
            out.append(1.0)
    return out


@_readable
def loading_diff_figure(ha: dict, hb: dict, *, info: FigureInfo, kicker: str):
    """Loadings of version A, of version B (signs aligned) and B - A, for the PCs significant in either."""
    from . import lines as Lm
    setup_fonts()
    va, vb = f"v{ha['version']}", f"v{hb['version']}"
    k = max(1, min(4, max(ha["n_pcs"], hb["n_pcs"], 2)))
    els = sorted(set(ha["pool"]) | set(hb["pool"]), key=Lm.order_key)
    sg = _aligned_signs(ha, hb, k)
    pcs = [f"PC{i + 1}" for i in range(k)]
    la = ha["loadings"].reindex(index=els, columns=pcs)
    lb = hb["loadings"].reindex(index=els, columns=pcs) * np.array(sg)
    d = lb - la
    vmax = float(np.nanmax(np.abs(np.r_[la.to_numpy().ravel(), lb.to_numpy().ravel()]))) or 1.0
    h = max(4.2, 0.28 * len(els) + 1.4)
    fig, (l, b, r, t) = new_figure(12.5, h, kicker=kicker, title=f"Loadings of pool {va} and pool {vb}",
                                   subtitle=f"Signs of {vb} aligned with {va}; right: difference ({vb} minus {va}); "
                                            "blank = element not in that pool", info=info)
    H_ = fig.get_figheight()
    gs = fig.add_gridspec(1, 3, left=l + 0.9 / 12.5, right=r - 1.25 / 12.5, bottom=b + 0.35 / H_, top=t - 0.35 / H_,
                          wspace=0.12)
    cmap = matplotlib.colormaps["RdBu_r"].with_extremes(bad="#F1EFEC")
    ims = []
    for i, (mat, ttl) in enumerate(((la, f"pool {va}"), (lb, f"pool {vb}"), (d, f"{vb} − {va}"))):
        ax = fig.add_subplot(gs[i])
        im = ax.imshow(np.ma.masked_invalid(mat.to_numpy(float)), cmap=cmap, vmin=-vmax, vmax=vmax, aspect="auto")
        ims.append(im)
        ax.set_xticks(range(k), pcs)
        ax.set_yticks(range(len(els)), [f"clr({e})" for e in els] if i == 0 else [""] * len(els), fontsize=TICK_PT)
        ax.set_title(ttl, fontsize=PANEL_TITLE_PT - 1, color=INK, loc="left")
        for (yy, xx), v in np.ndenumerate(mat.to_numpy(float)):
            if np.isfinite(v):
                ax.text(xx, yy, f"{v:.2f}", ha="center", va="center", fontsize=6.3,
                        color="white" if abs(v) > 0.6 * vmax else INK)
        ax.tick_params(length=0)
        for s_ in ax.spines.values():
            s_.set_visible(False)
    cax = fig.add_axes([r - 0.95 / 12.5, b + 0.8 / H_, 0.14 / 12.5, (t - b) - 1.6 / H_])
    cb = fig.colorbar(ims[0], cax=cax)
    cb.set_label("loading", color=AXIS_TEXT)
    return fig


@_readable
def clr_compare_figure(ha: dict, hb: dict, *, info: FigureInfo, kicker: str, smooth: int = 11, axis: str = "depth"):
    """clr of the elements both versions share, against depth: the clr of an element changes when the pool
    changes (it is relative to the geometric mean of the pool)."""
    from . import lines as Lm
    setup_fonts()
    va, vb = f"v{ha['version']}", f"v{hb['version']}"
    ca, cb = PALETTE[0], PALETTE[3]
    common = sorted(set(ha["pool"]) & set(hb["pool"]), key=Lm.order_key)
    A_, B_ = ha["clr"], hb["clr"]
    n = max(1, len(common))
    per_row = max(1, min(MAX_PANELS_PER_ROW, int((DOWNCORE_MAX_IN - 1.2) // (MIN_DATA_AXIS_IN * 1.2))))
    rows = math.ceil(n / per_row)
    ncols = math.ceil(n / rows)
    panel_w = float(np.clip((DOWNCORE_MAX_IN - 1.6) / ncols / 1.2, MIN_DATA_AXIS_IN, 3.4))
    panel_h = {1: 8.0, 2: 6.8}.get(rows, 6.0)
    width = max(7.5, 0.9 + ncols * panel_w * 1.2 + 2 * SIDE_IN)
    fig, (l, b, r, t) = new_figure(width, rows * (panel_h + 1.15), kicker=kicker,
                                   title=f"clr of the shared elements in pool {va} and pool {vb}",
                                   subtitle=f"{len(common)} elements in both pools; running median of {smooth} points; "
                                            "shift = median clr(B) - clr(A): the pool's geometric mean changed; r = shape kept",
                                   info=info, legend=[(f"pool {va}", ca, "line"), (f"pool {vb}", cb, "line")])
    H_ = fig.get_figheight()
    gs = fig.add_gridspec(rows, ncols, left=l + 0.6 / width, right=r, bottom=b + 0.3 / H_, top=t - 0.45 / H_,
                          wspace=0.3, hspace=1.15 / panel_h)
    on_age = (axis == "age" and np.isfinite(A_["Age"].to_numpy(float)).any()
              and np.isfinite(B_["Age"].to_numpy(float)).any())
    if on_age:
        da, db, unit = A_["Age"].to_numpy(float), B_["Age"].to_numpy(float), None
        age_unit = (ha.get("age") or hb.get("age") or {}).get("unit", "ka")
    else:
        da, unit = _depth_scale(A_["Composite depth (cm)"].to_numpy(float))
        db, _ = _depth_scale(B_["Composite depth (cm)"].to_numpy(float))
    oa, ob = np.argsort(da), np.argsort(db)
    share = None
    for i, e in enumerate(common):
        ax = fig.add_subplot(gs[i // ncols, i % ncols], sharey=share)
        share = share or ax
        _style_axes(ax, zebra=(i % 2 == 1))
        for dd, o, frame, col in ((da, oa, A_, ca), (db, ob, B_, cb)):
            v = pd.Series(frame[e].to_numpy(float)[o]).rolling(smooth, center=True, min_periods=1).median()
            ax.plot(v, dd[o], color=col, lw=1.0)
        r_ = A_[["Section", "Section depth (mm)", e]].merge(B_[["Section", "Section depth (mm)", e]],
                                                            on=["Section", "Section depth (mm)"])
        off = float((r_[f"{e}_y"] - r_[f"{e}_x"]).median()) if len(r_) else np.nan
        rr = float(np.corrcoef(r_[f"{e}_x"], r_[f"{e}_y"])[0, 1]) if len(r_) > 2 else np.nan
        ax.set_title(f"clr({e})", fontsize=PANEL_TITLE_PT - 1, color=INK, pad=24)
        ax.text(0.5, 1.008, f"shift {off:+.2f}  ·  r {rr:.2f}", transform=ax.transAxes, ha="center", va="bottom",
                fontsize=NOTE_PT - 0.5, color=MUTED)
        if i % ncols:
            ax.tick_params(axis="y", labelleft=False)
        else:
            ax.set_ylabel(f"Age ({age_unit})" if on_age else _dlabel(unit))
    lo = np.nanmin(np.r_[da, db]) if on_age else min(0, np.nanmin(np.r_[da, db]))
    share.set_ylim(np.nanmax(np.r_[da, db]) * 1.005, lo)
    return fig


@_readable
def age_compare_figure(ha: dict, hb: dict, *, info: FigureInfo, kicker: str, smooth: int = 11):
    """Age models of two versions (age against depth, with their ranges) and PC1 scores on each age axis."""
    setup_fonts()
    va, vb = f"v{ha['version']}", f"v{hb['version']}"
    ca, cb = PALETTE[0], PALETTE[3]
    sa_, sb_ = ha.get("age"), hb.get("age")
    unit = (sa_ or sb_ or {}).get("unit", "ka")
    sub = f"{va}: {sa_['label'] if sa_ else 'no age model'}  ·  {vb}: {sb_['label'] if sb_ else 'no age model'}"
    fig, (l, b, r, t) = new_figure(14.0, 6.2, kicker=kicker, title=f"Age models of pool {va} and pool {vb}",
                                   subtitle=sub, info=info,
                                   legend=[(f"pool {va}", ca, "line"), (f"pool {vb}", cb, "line")])
    H_ = fig.get_figheight()
    gs = fig.add_gridspec(1, 2, left=l + 0.75 / 14, right=r, bottom=b + 0.5 / H_, top=t - 0.3 / H_,
                          width_ratios=[1, 1.6], wspace=0.22)
    ax = fig.add_subplot(gs[0])
    for s_, col in ((sa_, ca), (sb_, cb)):
        if not s_:
            continue
        g = s_["grid"]
        dd, du = _depth_scale(g["Depth (cm)"].to_numpy(float))
        if "Age p2.5" in g:
            ax.fill_betweenx(dd, g["Age p2.5"], g["Age p97.5"], color=col, alpha=0.15, lw=0)
        elif "Age lower" in g:
            ax.fill_betweenx(dd, g["Age lower"], g["Age upper"], color=col, alpha=0.15, lw=0)
        ax.plot(g["Age"], dd, color=col, lw=1.3)
        p = s_["points"]
        pd_, _ = _depth_scale(p["depth_cm"].to_numpy(float))
        ax.plot(p["age"], pd_, "o", ms=4, color=col, mec="white", mew=0.5)
        ax.set_ylabel(_dlabel(du))
    ax.invert_yaxis()
    ax.set_xlabel(f"Age ({unit})")
    ax.set_title("Age against depth (shaded: range when known)", fontsize=PANEL_TITLE_PT - 1, color=INK, loc="left")
    _style_axes(ax)
    ax2 = fig.add_subplot(gs[1])
    sg = _aligned_signs(ha, hb, 1)[0]
    for h, sgn, col in ((ha, 1.0, ca), (hb, sg, cb)):
        sc = h["scores"]
        acol = next((c for c in sc.columns if c.startswith("Age")), None)
        if acol is None or "PC1 score" not in sc:
            continue
        s = sc[[acol, "PC1 score"]].dropna().sort_values(acol)
        v = s["PC1 score"].rolling(smooth, center=True, min_periods=1).median() * sgn
        ax2.plot(s[acol], v, color=col, lw=1.0)
    ax2.set_xlabel(f"Age ({unit})")
    ax2.set_ylabel("PC1 score" + (f" ({vb} sign flipped)" if sg < 0 else ""))
    ax2.set_title("PC1 scores on the age axis of each version", fontsize=PANEL_TITLE_PT - 1, color=INK, loc="left")
    _style_axes(ax2)
    return fig
