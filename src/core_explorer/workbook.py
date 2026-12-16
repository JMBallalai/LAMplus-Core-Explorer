"""
core_explorer.workbook
======================

Step 5, the processed workbook: easy to open, plot and change outside the
program. Original columns of the voltage sheets are never altered; masked
cells are empty with a grey fill; rows of flagged sections have a soft
amber fill (red when the flag is not resolved). Column titles carry units.
Ln_Ratios holds Excel formulas on the Compiled counts, so a change in
Compiled flows into the ratios. The Charts sheet holds native Excel charts
built from depth-binned means (hidden sheet _ChartData), light enough to
open quickly.

Written with xlsxwriter in constant-memory mode (rows in order), 3-4 times
faster than openpyxl for the ~3 million cells of a full core.

Fonte do dado: tables of core_explorer steps 0-4.
Obtido em: per run.
Reproduzir: write_workbook(...) from the same session.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd
import xlsxwriter

from . import config as C

NAVY = "#1F2933"
MUTED = "#59514A"
FLAG_FILL = "#FFF2CC"         # soft amber: flagged section, flag resolved
FLAG_OPEN_FILL = "#FADBD8"    # soft red: flag not resolved
GREEN_FILL = "#E8F4EC"        # element in the pool
MASK_FILL = "#" + C.MASKED_FILL.lstrip("#")
LABEL_FILL = "#F5F2EC"
ATTN_FILL = "#FFF2CC"
BOX = "#D9D4CE"
THIN = "#E4E0DD"
ACCENTS = ["#5B3FA8", "#2E7DD1", "#2BA8A0", "#5DB847", "#F2C230", "#F07A2B", "#E04A3A"]
CHART_COLORS = ["#2B70C0", "#C0392B", "#2BA88C", "#C0772B", "#5B2BC0", "#2B9CC0", "#C02B65", "#A89B2B", "#2B35C0",
                "#49A02B", "#BD2BC0"]
_GRID, _GRID_W = 14, 12.5      # README grid: 14 columns of equal width


class _Formats:
    """One xlsxwriter format per set of properties (xlsxwriter needs one object per distinct style)."""

    def __init__(self, wb):
        self.wb, self.cache = wb, {}

    def __call__(self, **props):
        key = tuple(sorted(props.items()))
        if key not in self.cache:
            self.cache[key] = self.wb.add_format(dict(props)) if props else None
        return self.cache[key]


def _book(path) -> tuple:
    wb = xlsxwriter.Workbook(str(path), {"constant_memory": True, "nan_inf_to_errors": True,
                                         "strings_to_numbers": False, "strings_to_formulas": False,
                                         "strings_to_urls": False})
    return wb, _Formats(wb)


def _clean(df: pd.DataFrame) -> list:
    """Rows as lists, with blanks (None) for NaN/NaT and plain Python types."""
    d = df.copy()
    for c in d.columns:
        if pd.api.types.is_datetime64_any_dtype(d[c]):
            d[c] = d[c].dt.strftime("%Y-%m-%d %H:%M").where(d[c].notna(), None)
        elif pd.api.types.is_bool_dtype(d[c]):
            d[c] = d[c].astype(object)
    vals = d.astype(object).where(d.notna(), None).to_numpy().tolist()
    return [[(None if isinstance(v, float) and not math.isfinite(v) else
              (v.item() if isinstance(v, np.generic) else v)) for v in row] for row in vals]


def write_df(ws, fmt: _Formats, df: pd.DataFrame, index: bool = False, start_row: int = 0, widths: bool = True,
             number_formats: Optional[dict] = None, row_fills: Optional[dict] = None,
             cell_fills: Optional[dict] = None, header_height: float = 30, freeze: bool = True):
    """Header + rows. row_fills {df position: colour}; cell_fills {(df position, column name): colour} win over the
    row fill; number_formats {column: Excel format}. Rows are written in order (constant-memory mode)."""
    d = df.reset_index() if index else df
    cols = [str(c) for c in d.columns]
    head = fmt(bold=True, font_color="#FFFFFF", bg_color=NAVY, text_wrap=True, valign="vcenter", align="center")
    ws.set_row(start_row, header_height)
    ws.write_row(start_row, 0, cols, head)
    if widths:
        for j, c in enumerate(cols):
            ws.set_column(j, j, max(10, min(30, len(c) + 3)))
    nf = {cols.index(str(c)): f for c, f in (number_formats or {}).items() if str(c) in cols}
    row_fills = row_fills or {}
    by_row: dict = {}
    for (i, c), colour in (cell_fills or {}).items():
        if str(c) in cols:
            by_row.setdefault(i, {})[cols.index(str(c))] = colour
    for i, row in enumerate(_clean(d)):
        r = start_row + 1 + i
        rf, cf = row_fills.get(i), by_row.get(i)
        if rf is None and cf is None and not nf:
            ws.write_row(r, 0, row)
            continue
        for j, v in enumerate(row):
            colour = (cf or {}).get(j, rf)
            props = {}
            if colour:
                props["bg_color"] = colour
            if j in nf:
                props["num_format"] = nf[j]
            f = fmt(**props)
            if v is None:
                if f is not None:
                    ws.write_blank(r, j, None, f)
            else:
                ws.write(r, j, v, f)
    if freeze and start_row == 0:
        ws.freeze_panes(1, 0)
    return start_row + 1 + len(d)


# ---------------------------------------------------------------------------
# README: one column of titled blocks, top to bottom (rows written in order)
# ---------------------------------------------------------------------------
def _rows_needed(text, width_cols):
    t = "" if text is None else str(text)
    chars = max(1.0, width_cols * _GRID_W * 1.15)
    return max(1, sum(max(1, math.ceil(len(line) / chars)) for line in t.split("\n")))


def _spans(df, width):
    if "spans" in df.attrs:
        sp = list(df.attrs["spans"])
        sp[-1] += max(0, width - sum(sp))
        return sp
    n = len(df.columns)
    if n == 2:
        return [3, width - 3]
    if n == 3 and width >= 6:
        return [2, 3, width - 5]
    base = [1] * n
    base[-1] += max(0, width - n)
    return base


class _Readme:
    """Writes README blocks row after row."""

    def __init__(self, ws, fmt):
        self.ws, self.fmt, self.r = ws, fmt, 0

    def _seg(self, r, c0, c1, value, props, last_row=False, first_col=False, last_col=False):
        p = dict(props)
        p.setdefault("valign", "top")
        if first_col:
            p["left"], p["left_color"] = 1, BOX
        if last_col:
            p["right"], p["right_color"] = 1, BOX
        if last_row:
            p["bottom"], p["bottom_color"] = 1, BOX
        f = self.fmt(**p)
        v = None if (isinstance(value, float) and not math.isfinite(value)) else value
        if isinstance(v, np.generic):
            v = v.item()
        if c1 > c0:
            self.ws.merge_range(r, c0, r, c1, "" if v is None else v, f)
        elif v is None:
            self.ws.write_blank(r, c0, None, f)
        else:
            self.ws.write(r, c0, v, f)

    def title(self, title, subtitle, logo=None):
        ws, f = self.ws, self.fmt
        ws.set_row(0, 30)
        ws.merge_range(0, 0, 0, 9, title, f(bold=True, font_size=18, font_color=NAVY, valign="vcenter"))
        if logo and Path(logo).exists():
            try:
                from PIL import Image
                with Image.open(logo) as im:
                    w, h = im.size
                sc = 52 / h
                ws.insert_image(0, 11, str(logo), {"x_scale": sc, "y_scale": sc, "object_position": 3})
            except Exception:  # noqa: BLE001
                pass
        ws.merge_range(1, 0, 1, 9, subtitle, f(italic=True, font_size=10, font_color=MUTED))
        ws.set_row(2, 4)
        for k in range(_GRID):
            ws.write_blank(2, k, None, f(bg_color=ACCENTS[int(k * (len(ACCENTS) - 1) / (_GRID - 1))]))
        self.r = 4

    def kpis(self, kp):
        if not kp:
            return
        ws, f, r = self.ws, self.fmt, self.r
        kp = kp[:7]
        ws.set_row(r, 4)
        for i, _ in enumerate(kp):
            acc = ACCENTS[int(i * (len(ACCENTS) - 1) / max(1, len(kp) - 1))]
            ws.merge_range(r, 2 * i, r, 2 * i + 1, "", f(bg_color=acc))
        ws.set_row(r + 1, 30)
        for i, (val, _) in enumerate(kp):
            self._seg(r + 1, 2 * i, 2 * i + 1, val, {"bold": True, "font_size": 18, "font_color": NAVY,
                                                     "valign": "vcenter", "indent": 1}, first_col=True, last_col=True)
        ws.set_row(r + 2, 28)
        for i, (_, lab) in enumerate(kp):
            self._seg(r + 2, 2 * i, 2 * i + 1, lab, {"font_size": 9, "font_color": MUTED, "text_wrap": True,
                                                     "indent": 1}, first_col=True, last_col=True, last_row=True)
        self.r = r + 4

    def block(self, title, kind, content, accent=NAVY):
        ws, f = self.ws, self.fmt
        c0, c1 = 0, _GRID - 1
        ws.set_row(self.r, 20)
        ws.merge_range(self.r, c0, self.r, c1, title, f(bold=True, font_color="#FFFFFF", font_size=11,
                                                       bg_color=accent, valign="vcenter", indent=1))
        self.r += 1
        if kind == "kv":
            n = len(content)
            for i, (k, v) in enumerate(content):
                last = i == n - 1
                ws.set_row(self.r, 15 * max(_rows_needed(v, c1 - c0 - 2), _rows_needed(k, 3)))
                self._seg(self.r, c0, c0 + 2, k, {"bold": True, "font_color": NAVY, "bg_color": LABEL_FILL,
                                                  "text_wrap": True, "indent": 1}, last, first_col=True)
                self._seg(self.r, c0 + 3, c1, v, {"text_wrap": True}, last, last_col=True)
                self.r += 1
        elif kind == "list":
            n = len(content)
            for i, item in enumerate(content):
                ws.set_row(self.r, 15 * _rows_needed(item, c1 - c0 + 1))
                self._seg(self.r, c0, c1, f"•  {item}", {"text_wrap": True, "indent": 1, "bg_color": ATTN_FILL},
                          i == n - 1, first_col=True, last_col=True)
                self.r += 1
        elif kind == "table":
            df = content
            spans = _spans(df, c1 - c0 + 1)
            starts = [c0 + sum(spans[:i]) for i in range(len(spans))]
            ws.set_row(self.r, 15 * max(_rows_needed(c, sp * 0.75) for c, sp in zip(df.columns, spans)))
            for j, col in enumerate(df.columns):
                self._seg(self.r, starts[j], starts[j] + spans[j] - 1, str(col),
                          {"bold": True, "font_color": NAVY, "bg_color": LABEL_FILL, "text_wrap": True,
                           "valign": "vcenter"}, first_col=j == 0, last_col=j == len(spans) - 1)
            self.r += 1
            fills = df.attrs.get("row_fills", {})
            rows = list(df.itertuples(index=False, name=None))
            for i, row in enumerate(rows):
                need = 1
                for j, v in enumerate(row):
                    shown = f"{v:.1f}" if isinstance(v, (float, np.floating)) else v
                    need = max(need, _rows_needed(shown, spans[j]))
                ws.set_row(self.r, 15 * need)
                last = i == len(rows) - 1
                for j, v in enumerate(row):
                    props = {"text_wrap": True, "bottom": 1, "bottom_color": THIN}
                    if isinstance(v, (float, np.floating)) and j > 0:
                        props["num_format"] = "0.0"
                    if fills.get(i):
                        props["bg_color"] = fills[i]
                    self._seg(self.r, starts[j], starts[j] + spans[j] - 1, v, props, last,
                              first_col=j == 0, last_col=j == len(spans) - 1)
                self.r += 1
        self.r += 1


def _write_readme(ws, fmt, readme: dict):
    """readme: title, subtitle, logo, kpis [(value, label)], blocks [(title, kind, content[, accent])]."""
    for k in range(_GRID):
        ws.set_column(k, k, _GRID_W)
    ws.hide_gridlines(2)
    ws.set_landscape()
    ws.fit_to_pages(1, 0)
    rd = _Readme(ws, fmt)
    rd.title(readme["title"], readme["subtitle"], readme.get("logo"))
    rd.kpis(readme.get("kpis", []))
    for b in readme.get("blocks", []):
        rd.block(*b)


# ---------------------------------------------------------------------------
# Native charts
# ---------------------------------------------------------------------------
def _nice(lo, hi, n=4):
    span = hi - lo
    if not np.isfinite(span) or span <= 0:
        return lo - 1, hi + 1, 1
    raw = span / n
    mag = 10 ** math.floor(math.log10(raw))
    step = min((m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw), default=raw)
    return math.floor(lo / step) * step, math.ceil(hi / step) * step, step


def _axis(title, lo=None, hi=None, step=None, fmt="General", grid=True, **extra):
    a = {"name": title, "name_font": {"size": 8, "bold": False, "color": MUTED},
         "num_font": {"size": 8, "color": MUTED}, "num_format": fmt,
         "line": {"color": "#8C7E73", "width": 0.75}, "major_tick_mark": "outside",
         "major_gridlines": {"visible": grid, "line": {"color": "#E4E0DD", "width": 0.5}}}
    if lo is not None:
        a.update(min=lo, max=hi)
    if step:
        a["major_unit"] = step
    a.update(extra)
    return a


def _scatter(wb, title, size_pt=11):
    ch = wb.add_chart({"type": "scatter", "subtype": "straight"})
    ch.set_title({"name": title, "name_font": {"size": size_pt, "bold": True, "color": NAVY}})
    ch.set_legend({"none": True})
    ch.set_chartarea({"border": {"none": True}})
    return ch


def depth_chart(wb, sheet: str, value_col: int, depth_col: int, n: int, name: str, depth_range, value_range,
                color, depth_title: str, value_title: str):
    """Value along x, depth down the y axis (rows 1..n of `sheet`, 0-based columns)."""
    ch = _scatter(wb, name)
    ch.add_series({"categories": [sheet, 1, value_col, n, value_col], "values": [sheet, 1, depth_col, n, depth_col],
                   "line": {"color": color, "width": 1.25}, "marker": {"type": "none"}})
    dlo, dhi, dstep = _nice(*depth_range, n=8)
    vlo, vhi, vstep = _nice(*value_range, n=3)
    ch.set_y_axis(_axis(depth_title, 0, dhi, dstep, "0", reverse=True, crossing="max"))
    ch.set_x_axis(_axis(value_title, vlo, vhi, vstep, "0.0" if vstep < 1 else "0", grid=False))
    ch.set_size({"width": 235, "height": 625})
    return ch


def age_chart(wb, sheet: str, value_col: int, age_col: int, n: int, name: str, age_range, value_range, color,
              age_title):
    ch = _scatter(wb, name, 10)
    ch.add_series({"categories": [sheet, 1, age_col, n, age_col], "values": [sheet, 1, value_col, n, value_col],
                   "line": {"color": color, "width": 1.25}, "marker": {"type": "none"}})
    alo, ahi, astep = _nice(*age_range, n=10)
    vlo, vhi, vstep = _nice(*value_range, n=3)
    ch.set_x_axis(_axis(age_title, max(0, alo), ahi, astep, "0", grid=False))
    ch.set_y_axis(_axis(name, vlo, vhi, vstep, "0.0" if vstep < 1 else "0"))
    ch.set_size({"width": 910, "height": 175})
    return ch


def chart_data(meta: pd.DataFrame, series: pd.DataFrame, max_points: int = 600) -> tuple:
    """Means of `series` in depth bins, so that each chart has at most `max_points` points.

    Returns (table, bin size in cm). Depth (cm) and Age (when present) are
    the bin means; empty bins are dropped.
    """
    d = meta["Composite_depth_cm"].to_numpy(float)
    span = np.nanmax(d) - np.nanmin(d)
    bin_cm = next((b for b in (0.5, 1, 2, 5, 10, 20, 50, 100) if span / b <= max_points), 200)
    key = np.floor(d / bin_cm)
    df = pd.concat([meta.reset_index(drop=True), series.reset_index(drop=True)], axis=1)
    df["_bin"] = key
    out = df.groupby("_bin").mean(numeric_only=True).reset_index(drop=True)
    return out, bin_cm


def _charts_sheet(wb, fmt, ws, data: pd.DataFrame, bin_cm: float, groups: list, has_age: bool, age_unit: str):
    """groups: [(group title, [column names])]; one row of depth charts per group, then age charts."""
    ws.hide_gridlines(2)
    ws.write(0, 0, "Charts", fmt(bold=True, font_size=16, font_color=NAVY))
    ws.write(1, 0, f"Native Excel charts of {bin_cm:g}-cm depth-bin means (hidden sheet _ChartData). "
                   "Full-resolution values are in Ln_Ratios and PCA_Scores.", fmt(italic=True, font_color=MUTED))
    cols = list(data.columns)
    n = len(data)
    dcol = cols.index("Composite depth (cm)")
    drange = (float(np.nanmin(data["Composite depth (cm)"])), float(np.nanmax(data["Composite depth (cm)"])))
    row, k = 3, 0
    title_f = fmt(bold=True, font_size=12, font_color=NAVY)
    for gtitle, names in groups:
        ws.write(row, 0, gtitle, title_f)
        row += 1
        for i, name in enumerate(names):
            v = data[name].to_numpy(float)
            vr = (float(np.nanmin(v)), float(np.nanmax(v)))
            ws.insert_chart(row, i * 4, depth_chart(wb, "_ChartData", cols.index(name), dcol, n, name, drange, vr,
                                                    CHART_COLORS[k % len(CHART_COLORS)], "Composite depth (cm)", name))
            k += 1
        row += 34
    if has_age:
        acol = cols.index(f"Age ({age_unit})")
        arange = (float(np.nanmin(data[f"Age ({age_unit})"])), float(np.nanmax(data[f"Age ({age_unit})"])))
        ws.write(row, 0, "Against age", title_f)
        row += 1
        k = 0
        for _, names in groups:
            for name in names:
                v = data[name].to_numpy(float)
                vr = (float(np.nanmin(v)), float(np.nanmax(v)))
                ws.insert_chart(row, 0, age_chart(wb, "_ChartData", cols.index(name), acol, n, name, arange, vr,
                                                  CHART_COLORS[k % len(CHART_COLORS)], f"Age ({age_unit})"))
                row += 10
                k += 1


# ---------------------------------------------------------------------------
# Workbook
# ---------------------------------------------------------------------------
def voltage_sheet_name(label: str, mask_choice: str, qc: bool) -> str:
    """'10kV (QF2+QF3 masked)', '10kV (QF3 masked)', '10kV (not masked)' or '10kV (not QC-checked)'."""
    if not qc:
        return f"{label} (not QC-checked)"
    if mask_choice in ("", "none", None):
        return f"{label} (not masked)"
    return f"{label} ({mask_choice} masked)"[:31]


def write_workbook(path, *, readme: dict, section_table: Optional[pd.DataFrame], age_model: Optional[pd.DataFrame],
                   voltage_frames: dict, masked_cells: dict, flagged_rows: dict, compiled: pd.DataFrame,
                   compiled_flag_rows: dict, element_columns: dict, clr: pd.DataFrame, ratio_frame: pd.DataFrame,
                   ratio_defs: list, pca_input: pd.DataFrame, pca_variance: pd.DataFrame, pca_loadings: pd.DataFrame,
                   pca_scores: pd.DataFrame, chart_table: pd.DataFrame, chart_bin_cm: float, chart_groups: list,
                   age_unit: str = "ka", sheet_names: Optional[dict] = None) -> Path:
    """Write the workbook.

    flagged_rows / compiled_flag_rows: {sheet label or "Compiled": {dataframe position: colour}}.
    element_columns: {element: column title in Compiled}; ratio_defs: [(title, numerator, denominator)].
    ratio_frame: the position columns of Ln_Ratios (same rows and order as Compiled).
    sheet_names: {voltage label: sheet name} (default: the label).
    """
    path = Path(path)
    wb, fmt = _book(path)
    sheet_names = sheet_names or {}
    ws = wb.add_worksheet("README")
    _write_readme(ws, fmt, readme)

    has_age = f"Age ({age_unit})" in chart_table and chart_table[f"Age ({age_unit})"].notna().any()
    _charts_sheet(wb, fmt, wb.add_worksheet("Charts"), chart_table, chart_bin_cm, chart_groups, has_age, age_unit)

    st = section_table
    if st is not None:                 # a simple table (depth/age + counts) has no sections
        wss = wb.add_worksheet("Section_Depths")
        fills = {i: (FLAG_FILL if r["Resolution"] else FLAG_OPEN_FILL) for i, (_, r) in enumerate(st.iterrows())
                 if r["Flags"]}
        write_df(wss, fmt, st, row_fills=fills)
        for name, w in (("Names in the file", 60), ("Flags", 40), ("Resolution", 70)):
            if name in st.columns:
                j = list(st.columns).index(name)
                wss.set_column(j, j, w)

    if age_model is not None:
        write_df(wb.add_worksheet("Age_Model"), fmt, age_model)

    for label, fr in voltage_frames.items():
        wsv = wb.add_worksheet(sheet_names.get(label, label))
        pos = {idx: i for i, idx in enumerate(fr.index)}
        cells = {(pos[idx], col): MASK_FILL for idx, col in masked_cells.get(label, []) if idx in pos}
        write_df(wsv, fmt, fr, widths=False, row_fills=flagged_rows.get(label, {}), cell_fills=cells)

    write_df(wb.add_worksheet("Compiled"), fmt, compiled, row_fills=compiled_flag_rows)
    ccols = list(compiled.columns)

    write_df(wb.add_worksheet("CLR"), fmt, clr,
             number_formats={c: "0.000" for c in clr.columns if str(c).startswith("clr(")})

    wsr = wb.add_worksheet("Ln_Ratios")
    base = ratio_frame
    head = fmt(bold=True, font_color="#FFFFFF", bg_color=NAVY, text_wrap=True, valign="vcenter", align="center")
    titles = [str(c) for c in base.columns] + [t for t, *_ in ratio_defs]
    wsr.set_row(0, 30)
    wsr.write_row(0, 0, titles, head)
    for j, c in enumerate(titles):
        wsr.set_column(j, j, max(10, min(30, len(c) + 3)))
    wsr.freeze_panes(1, 0)
    from xlsxwriter.utility import xl_col_to_name
    refs = [(xl_col_to_name(ccols.index(element_columns[a])), xl_col_to_name(ccols.index(element_columns[b])))
            for _, a, b in ratio_defs]
    f3 = fmt(num_format="0.000")
    start = len(base.columns)
    for i, row in enumerate(_clean(base)):
        r = i + 1
        wsr.write_row(r, 0, row)
        xr = r + 1                                   # Excel row number
        for j, (ca, cb) in enumerate(refs):
            wsr.write_formula(r, start + j, f'=IF(AND(N(Compiled!{ca}{xr})>0,N(Compiled!{cb}{xr})>0),'
                                            f'LN(Compiled!{ca}{xr}/Compiled!{cb}{xr}),"")', f3)

    write_df(wb.add_worksheet("PCA_Input"), fmt, pca_input,
             number_formats={c: "0.000" for c in pca_input.columns if str(c).startswith("clr(")})
    wsp = wb.add_worksheet("PCA_Results")
    t12 = fmt(bold=True, font_size=12, font_color=NAVY)
    wsp.write(0, 0, "Explained variance", t12)
    end = write_df(wsp, fmt, pca_variance, start_row=1, freeze=False)
    wsp.write(end + 2, 0, "Loadings (pool elements on each component)", t12)
    write_df(wsp, fmt, pca_loadings, index=True, start_row=end + 3, widths=False, freeze=False,
             number_formats={c: "0.000" for c in pca_loadings.columns})
    write_df(wb.add_worksheet("PCA_Scores"), fmt, pca_scores,
             number_formats={c: "0.000" for c in pca_scores.columns if str(c).endswith("score")})

    wsd = wb.add_worksheet("_ChartData")
    write_df(wsd, fmt, chart_table)
    wsd.hide()
    wb.close()
    return path


SHEET_DESCRIPTIONS = [
    ("README", "This page: what each sheet holds, then input, depth and age, pool and PCA, elements, choices, "
               "data check, figures and issues."),
    ("Charts", "Native Excel charts of the main ratios and PC scores against depth (and age), from depth-bin means."),
    ("Section_Depths", "Top and base (mm) of each section used for the composite depth; first and last data point of "
                       "each section; flagged rows in amber (red when the flag is not resolved), with how each flag "
                       "was resolved."),
    ("Age_Model", "The age model as read (tie points, or the ready model); full tables in the age-model workbook."),
    ("<kV>", "One sheet per voltage: Rep0 measurement rows after masking, original Avaatech columns unchanged, plus "
             "composite depth, age, the mask that blanked the row and the section flag. Masked cells are empty and "
             "grey; rows of flagged sections are amber."),
    ("Compiled", "One row per position, all voltages together, each element at its chosen voltage (counts)."),
    ("CLR", "Centred log-ratio of the pool elements, clr(X) = ln(X / geometric mean of the pool), for the positions "
            "where every pool element has a positive count."),
    ("Ln_Ratios", "ln(a/b) of the main ratios as Excel formulas on the Compiled counts; blank where a count is "
                  "missing or <= 0. Equal to clr(a) - clr(b), but independent of the pool."),
    ("PCA_Input", "The matrix that enters the PCA: the CLR values standardized to z-scores (correlation PCA, "
                  "default) or only centred (covariance PCA)."),
    ("PCA_Results", "Explained variance, parallel-analysis threshold and North's rule per component; loadings."),
    ("PCA_Scores", "Score of each position on each component, with depth and age."),
]


def sheet_description_table(voltage_sheets: list, has_age: bool, sections: bool = True) -> pd.DataFrame:
    rows = []
    for k, v in SHEET_DESCRIPTIONS:
        if (k == "Age_Model" and not has_age) or (k == "Section_Depths" and not sections):
            continue
        rows.append({"Sheet": ", ".join(voltage_sheets) if k == "<kV>" else k, "What it holds": v})
    return pd.DataFrame(rows)


def write_age_workbook(path, *, tie_points: pd.DataFrame, grid: pd.DataFrame, xrf: pd.DataFrame, record: tuple,
                       title: str, method: str, notes: list, references: dict, age_unit: str = "ka"):
    """Age model on its own: README, Tie_Points (with a chart of age and sedimentation rate against depth),
    Grid_0.5cm, XRF_Resolution. Every sheet has the sedimentation rate."""
    wb, fmt = _book(path)
    ws = wb.add_worksheet("README")
    rows = [(title, ""), ("", ""), ("Method", method),
            ("Record", f"XRF record {record[0]:.1f}-{record[1]:.1f} cm composite depth; ages blank outside the model"),
            ("Tie_Points", "the file as read: depth in cm, ages and uncertainties in the age unit; uncertainty as 1σ; "
                           "sedimentation rate from each tie point to the next; chart of the model and of the rate"),
            ("Grid_0.5cm", "the model every 0.5 cm within the tie points (central age, ranges when computed, "
                           "sedimentation rate)"),
            ("XRF_Resolution", "the age and the sedimentation rate at every XRF position (section, section depth, "
                               "composite depth)"),
            ("Columns", "Age = linear model through the given ages; Age p2.5 / p97.5 = 95 % range, p16 / p84 = 68 % "
                        "range (Monte Carlo); Age lower / upper = range given in a ready model; Sedimentation rate "
                        f"(cm/{age_unit}) = depth difference / age difference between two tie points (constant "
                        "between them)")]
    rows += [("Note", n) for n in notes]
    rows += [("Reference", v) for v in references.values()]
    ws.set_column(0, 0, 18)
    ws.set_column(1, 1, 110)
    for i, (k, v) in enumerate(rows):
        ws.set_row(i, max(15, 15 * (len(str(v)) // 95 + 1)))
        ws.write(i, 0, k, fmt(bold=True, font_color="#0B5D4A" if i else "#1B2A2F", font_size=14 if i == 0 else 10))
        ws.write(i, 1, v, fmt(text_wrap=True, valign="top"))

    def _nf(df):
        return {c: ("0.0" if "depth" in str(c).lower() else "0.00") for c in df.columns
                if pd.api.types.is_float_dtype(df[c])}

    wst = wb.add_worksheet("Tie_Points")
    write_df(wst, fmt, tie_points, number_formats=_nf(tie_points))
    # charts read Grid_0.5cm (written next): age and sedimentation rate against depth
    gcols = list(grid.columns)
    n = len(grid)
    dcol = gcols.index("Composite depth (cm)")
    acol = gcols.index(f"Age ({age_unit})")
    rate_t = f"Sedimentation rate (cm/{age_unit})"
    if n > 1:
        d = grid["Composite depth (cm)"].to_numpy(float)
        a = grid[f"Age ({age_unit})"].to_numpy(float)
        ch = _scatter(wb, "Age model")
        for lo_c, hi_c in (("Age p2.5", "Age p97.5"), ("Age lower", "Age upper")):
            for c in (lo_c, hi_c):
                ct = f"{c} ({age_unit})"
                if ct in gcols:
                    ch.add_series({"categories": ["Grid_0.5cm", 1, dcol, n, dcol],
                                   "values": ["Grid_0.5cm", 1, gcols.index(ct), n, gcols.index(ct)],
                                   "line": {"color": "#9CC3B4", "width": 0.75, "dash_type": "dash"},
                                   "marker": {"type": "none"}})
        ch.add_series({"categories": ["Grid_0.5cm", 1, dcol, n, dcol], "values": ["Grid_0.5cm", 1, acol, n, acol],
                       "line": {"color": "#0B5D4A", "width": 1.75}, "marker": {"type": "none"}})
        tcols = list(tie_points.columns)
        td = next((c for c in tcols if c.lower().startswith("depth")), None)
        ta = next((c for c in tcols if c.lower().startswith("age")), None)
        if td and ta:
            ch.add_series({"categories": ["Tie_Points", 1, tcols.index(td), len(tie_points), tcols.index(td)],
                           "values": ["Tie_Points", 1, tcols.index(ta), len(tie_points), tcols.index(ta)],
                           "line": {"none": True},
                           "marker": {"type": "circle", "size": 6, "fill": {"color": "#C0392B"},
                                      "border": {"color": "#FFFFFF"}}})
        dlo, dhi, dstep = _nice(float(np.nanmin(d)), float(np.nanmax(d)), 8)
        alo, ahi, astep = _nice(float(np.nanmin(a)), float(np.nanmax(a)), 5)
        ch.set_x_axis(_axis("Composite depth (cm)", dlo, dhi, dstep, "0", grid=False))
        ch.set_y_axis(_axis(f"Age ({age_unit})", alo, ahi, astep, "0"))
        ch.set_size({"width": 620, "height": 340})
        wst.insert_chart(1, len(tcols) + 1, ch)
        if rate_t in gcols:
            r = grid[rate_t].to_numpy(float)
            rc = gcols.index(rate_t)
            ch2 = _scatter(wb, "Sedimentation rate")
            ch2.add_series({"categories": ["Grid_0.5cm", 1, dcol, n, dcol], "values": ["Grid_0.5cm", 1, rc, n, rc],
                            "line": {"color": "#C0772B", "width": 1.5}, "marker": {"type": "none"}})
            ok = r[np.isfinite(r)]
            if len(ok):
                rlo, rhi, rstep = _nice(0, float(ok.max()), 4)
                ch2.set_y_axis(_axis(rate_t, 0, rhi, rstep, "0.0" if rstep < 1 else "0"))
            ch2.set_x_axis(_axis("Composite depth (cm)", dlo, dhi, dstep, "0", grid=False))
            ch2.set_size({"width": 620, "height": 260})
            wst.insert_chart(19, len(tcols) + 1, ch2)
    write_df(wb.add_worksheet("Grid_0.5cm"), fmt, grid, number_formats=_nf(grid))
    write_df(wb.add_worksheet("XRF_Resolution"), fmt, xrf, number_formats=_nf(xrf))
    wb.close()
    return Path(path)
