"""
core_explorer.sections
======================

Step 1, depth and age: builds the section table, the composite depth and
the interpolated age.

The section table has one row per section and can come from three places:
the depth interval written in the Spectrum name (suggested automatically and
checked), a table the user types or uploads (CSV/XLSX), or a Xelerate TD file
(CoreID, SectionID, StartID in mm). Four ways to turn the ruler position
(CoreDepth) into composite depth:

- ``top_base``: top and base of each section known; ruler stretched linearly
  so that the section length maps onto base - top (factor 1 when they agree).
- ``top_only``: composite = top + ruler.
- ``measured``: true depth of the first and last measurement known (as in the
  LAM+ technical reports); the ruler range maps linearly onto that interval.
- ``stack``: nothing known; sections are stacked end to end in order, each
  as long as its last position plus half a step (or a nominal length).

Fonte do dado: section names and CoreDepth of the Avaatech export; optional
user table or Xelerate TD file; optional age model file.
Obtido em: per run.
Reproduzir: build_section_table + composite_depth with the same table.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd

from . import config as C
from .io import LoadedInput, numeric, section_key

METHODS = ("top_base", "top_only", "measured", "stack", "file")
TABLE_COLUMNS = ["Order", "Scan", "Section", "Top_mm", "Base_mm", "First_mm", "Last_mm",
                 "Ruler_min_mm", "Ruler_max_mm", "Step_mm", "N_points", "Scans", "Use", "Source", "Names", "Flags",
                 "Resolution"]
USE_OPTIONS = ("latest", "first", "all")   # which measurement of a section measured more than once


def _natural_key(s: str):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", str(s))]


def parse_interval(name: str):
    """Top and base in mm from a name ending in '4760 - 5680mm'; (nan, nan) when absent."""
    m = C.SECTION_INTERVAL_RE.search(str(name).strip())
    if not m:
        return np.nan, np.nan
    return float(m["top"]), float(m["base"])


def scan_blocks(sections: pd.Series, ruler: pd.Series) -> pd.Series:
    """Measurement pass of every row, in file order (1, 2, ...).

    A new pass starts when the section changes or when the ruler goes back
    (the same section scanned again). A section with two passes was measured
    twice, e.g. rescanned after the QC and appended at the end of the file.
    """
    out, b, prev_s, prev_r = [], 0, object(), -np.inf
    for sec, r in zip(sections, ruler):
        if sec != prev_s or (np.isfinite(r) and r < prev_r - 1e-6):
            b += 1
            prev_r = -np.inf
        out.append(b)
        prev_s = sec
        if np.isfinite(r):
            prev_r = r
    return pd.Series(out, index=sections.index, dtype=int)


DATE_COLS = ("DateID", "Date", "Date/Time", "DateTime")
TIME_COLS = ("TimeID", "Time")


def _when(meas: pd.DataFrame) -> pd.Series:
    """Date and time each row was measured (DateID/TimeID of the Avaatech export), NaT when not given."""
    dcol = next((c for c in DATE_COLS if c in meas.columns), None)
    if dcol is None:
        return pd.Series(pd.NaT, index=meas.index)
    when = pd.to_datetime(meas[dcol].astype(str).where(meas[dcol].notna()), errors="coerce", dayfirst=False)
    tcol = next((c for c in TIME_COLS if c in meas.columns), None)
    if tcol is not None:
        t = pd.to_timedelta(meas[tcol].astype(str).where(meas[tcol].notna()), errors="coerce")
        when = when.dt.normalize() + t.fillna(pd.Timedelta(0)) if t.notna().any() else when
    return when


def positions(loaded: LoadedInput) -> pd.DataFrame:
    """Rep0 positions of every sheet: sheet, row index, section key, name, ruler (mm),
    Pass (measurement pass in file order) and Scan_of_section (1 = first time the section was measured)."""
    frames = []
    for label, sh in loaded.sheets.items():
        meas = sh.measurements()
        names = meas[sh.section_col].astype(str) if sh.section_col else pd.Series("all", index=meas.index)
        keys = names.map(section_key)
        ruler = numeric(meas[sh.depth_col])
        passes = scan_blocks(keys, ruler)
        fr = pd.DataFrame({"sheet": label, "row": meas.index, "Section": keys.values, "Name": names.values,
                           "Ruler_mm": ruler.values, "Pass": passes.values, "When": _when(meas).values})
        first_pass = fr.groupby(["Section", "Pass"], sort=False).size().reset_index()[["Section", "Pass"]]
        first_pass["Scan_of_section"] = first_pass.groupby("Section").cumcount() + 1
        fr = fr.merge(first_pass, on=["Section", "Pass"], how="left")
        frames.append(fr)
    return pd.concat(frames, ignore_index=True)


def scan_info(pos: pd.DataFrame) -> pd.DataFrame:
    """Per section: Scan (# of its first pass in the first sheet = order measured) and the passes of every time
    it was measured (first sheet)."""
    first = pos[pos["sheet"] == pos["sheet"].iloc[0]]
    passes = first.drop_duplicates(["Section", "Pass"]).sort_values("Pass")
    if "When" in first and first["When"].notna().any():
        # measurement order = date/time of the measurement (DateID/TimeID); file order breaks ties
        start = first.groupby("Pass")["When"].min()
        passes = passes.assign(_w=passes["Pass"].map(start)).sort_values(["_w", "Pass"], na_position="last")
    rank = {p: i + 1 for i, p in enumerate(passes["Pass"])}
    out = passes.groupby("Section", sort=False)["Pass"].agg(list).reset_index()
    out["Scan"] = out["Pass"].map(lambda ps: rank[ps[0]])
    out["Scan_numbers"] = out["Pass"].map(lambda ps: [rank[p] for p in ps])
    out["Scans"] = out["Pass"].map(len)
    return out.drop(columns="Pass")


def rescan_keep(pos: pd.DataFrame, use: dict) -> pd.Series:
    """True for the rows of the measurement to keep (use: section -> latest | first | all; default latest)."""
    n = pos.groupby(["sheet", "Section"])["Scan_of_section"].transform("max")
    choice = pos["Section"].map(lambda s: (use or {}).get(s, "latest"))
    keep = (n == 1) | choice.eq("all")
    keep |= choice.eq("latest") & (pos["Scan_of_section"] == n)
    keep |= choice.eq("first") & (pos["Scan_of_section"] == 1)
    return keep


def suggest_section_table(loaded: LoadedInput) -> pd.DataFrame:
    """One row per section with the interval read from its name, and checks."""
    pos = positions(loaded)
    info = scan_info(pos).set_index("Section")
    rows = []
    for key, g in pos.groupby("Section", sort=False):
        n_scans = int(info.at[key, "Scans"]) if key in info.index else 1
        nums = info.at[key, "Scan_numbers"] if key in info.index else []
        g = g[g["Scan_of_section"] == g["Scan_of_section"].max()] if n_scans > 1 else g
        names = sorted(g["Name"].unique())
        intervals = {n: parse_interval(n) for n in names}
        valid = {n: iv for n, iv in intervals.items()
                 if np.isfinite(iv[0]) and np.isfinite(iv[1]) and iv[1] > iv[0]}
        flags, resolution = [], ""
        if len(names) > 1:
            by_name = g.groupby("Name", sort=False)["sheet"].agg(lambda v: "/".join(dict.fromkeys(v)))
            flags.append("name differs between voltages (" + "; ".join(f"{v}: {nm}" for nm, v in by_name.items())
                         + ")")
        r_max = g["Ruler_mm"].max()
        if valid:
            # prefer the interval whose length best matches the scanned ruler length
            best = min(valid.items(), key=lambda kv: abs((kv[1][1] - kv[1][0]) - r_max))
            top, base = best[1]
            if len(set(valid.values())) > 1:
                flags.append("interval differs between voltages")
            if flags:
                resolution = f"interval {top:.0f}-{base:.0f} mm used (the name whose interval matches the scanned length)"
        else:
            top, base = (intervals[names[0]] if names else (np.nan, np.nan))
            if np.isfinite(top) and np.isfinite(base) and base <= top:
                flags.append("base <= top in name")
            elif not np.isfinite(top):
                flags.append("no interval in name")
            top, base = np.nan, np.nan
        steps = g.sort_values("Ruler_mm")["Ruler_mm"].diff()
        step = float(steps[steps > 0].median()) if (steps > 0).any() else np.nan
        if np.isfinite(top) and np.isfinite(base) and (base - top) + 1e-9 < r_max:
            flags.append("interval shorter than scanned length")
        if n_scans > 1:
            flags.append(f"measured {n_scans} times (scans {', '.join('#' + str(n) for n in nums)})")
            resolution = "; ".join(filter(None, [resolution, f"latest measurement used (scan #{nums[-1]})"]))
        rows.append({"Scan": int(info.at[key, "Scan"]) if key in info.index else np.nan, "Scans": n_scans,
                     "Use": "latest" if n_scans > 1 else "", "Section": key, "Top_mm": top, "Base_mm": base, "First_mm": np.nan, "Last_mm": np.nan,
                     "Ruler_min_mm": g["Ruler_mm"].min(), "Ruler_max_mm": r_max, "Step_mm": step,
                     "N_points": int(g.groupby("sheet").size().max()), "Source": "name" if np.isfinite(top) else "",
                     "Names": " | ".join(names), "Flags": "; ".join(flags),
                     "Resolution": resolution})
    table = pd.DataFrame(rows)
    table = _from_composite_column(loaded, pos, table)
    table = order_sections(table)
    return check_section_table(table)


def _from_composite_column(loaded: LoadedInput, pos: pd.DataFrame, table: pd.DataFrame) -> pd.DataFrame:
    """Workbook with a composite depth column next to the sections (e.g. LSCE): sections without an interval in
    their name take as top and base the composite depth of their first and last data point."""
    if loaded.layout == "simple" or not loaded.edited or not len(table):
        return table
    f = {"mm": 1.0, "cm": 10.0, "m": 1000.0}
    vals = []
    for label, sh in loaded.sheets.items():
        if not sh.file_depth_col:
            continue
        sub = pos[pos["sheet"] == label]
        v = numeric(sh.raw.loc[sub["row"], sh.file_depth_col]) * f.get(sh.file_depth_unit, 10.0)
        vals.append(pd.DataFrame({"Section": sub["Section"].values, "mm": v.values}))
    if not vals:
        return table
    ext = pd.concat(vals).groupby("Section")["mm"].agg(["min", "max"])
    fill = table["Top_mm"].isna() & table["Section"].isin(ext.index)
    if not fill.any():                       # nothing to fill (pandas >= 3.1 refuses even an empty mixed-dtype set)
        return table
    table = table.astype({"Top_mm": float, "Base_mm": float})
    table.loc[fill, "Top_mm"] = table.loc[fill, "Section"].map(ext["min"]).round(1)
    table.loc[fill, "Base_mm"] = table.loc[fill, "Section"].map(ext["max"]).round(1)
    table.loc[fill, "Source"] = "composite column"
    table.loc[fill, "Flags"] = table.loc[fill, "Flags"].map(
        lambda x: "; ".join(f for f in str(x).split("; ") if f and f != "no interval in name"))
    return table


def order_sections(table: pd.DataFrame) -> pd.DataFrame:
    """Core order: by top depth when known; sections without a top follow in the order they were measured
    (scan #), or by name when the scan order is unknown."""
    t = table.copy()
    for col, default in (("Scan", np.nan), ("Scans", 1), ("Use", "")):
        if col not in t:
            t[col] = default
    t["_nat"] = t["Section"].map(_natural_key)
    t["_top"] = t["Top_mm"].where(t["Top_mm"].notna(), t["First_mm"])
    known = t[t["_top"].notna()].sort_values("_top")
    unknown = t[t["_top"].isna()]
    unknown = unknown.sort_values("Scan") if unknown["Scan"].notna().all() else unknown.sort_values("_nat")
    t = pd.concat([known, unknown]).drop(columns=["_nat", "_top"])
    t = t.drop(columns=["Order"], errors="ignore")
    t.insert(0, "Order", range(1, len(t) + 1))
    return t.reset_index(drop=True)[TABLE_COLUMNS]


def check_section_table(table: pd.DataFrame) -> pd.DataFrame:
    """Add overlap and duplicate-interval flags between consecutive sections."""
    t = table.copy()
    flags = [set(filter(None, str(f).split("; "))) if isinstance(f, str) else set() for f in t["Flags"]]
    for f in flags:
        f.discard("nan")
        for stale in [x for x in f if x.startswith("overlaps") or x.startswith("same interval")]:
            f.discard(stale)
    top = t["Top_mm"].where(t["Top_mm"].notna(), t["First_mm"]).to_numpy(float)
    base = t["Base_mm"].where(t["Base_mm"].notna(), t["Last_mm"]).to_numpy(float)
    for i in range(len(t)):
        for j in range(i + 1, len(t)):
            if not (np.isfinite(top[i]) and np.isfinite(top[j])):
                continue
            if top[i] == top[j] and base[i] == base[j]:
                flags[i].add(f"same interval as {t.at[j, 'Section']}")
                flags[j].add(f"same interval as {t.at[i, 'Section']}")
            elif np.isfinite(base[i]) and top[j] < base[i] - 1e-9 and top[j] >= top[i]:
                flags[i].add(f"overlaps {t.at[j, 'Section']}")
                flags[j].add(f"overlaps {t.at[i, 'Section']}")
    t["Flags"] = ["; ".join(sorted(f)) for f in flags]
    return t


def read_section_file(path) -> pd.DataFrame:
    """Read a user section table (CSV/XLSX) or a Xelerate TD file.

    Recognized columns (case-insensitive): Section | SectionID, Top_mm | StartID,
    Base_mm, First_mm, Last_mm. A TD file gives StartID (top, mm) per SectionID.
    """
    p = Path(path)
    df = pd.read_excel(p) if p.suffix.lower() in (".xlsx", ".xls") else pd.read_csv(p, sep=None, engine="python")
    low = {c.lower().strip(): c for c in df.columns}
    pick = lambda *names: next((low[n] for n in names if n in low), None)
    out = pd.DataFrame({
        "Section": df[pick("section", "sectionid")].astype(str),
        "Top_mm": numeric(df[pick("top_mm", "startid", "top")]) if pick("top_mm", "startid", "top") else np.nan,
        "Base_mm": numeric(df[pick("base_mm", "base")]) if pick("base_mm", "base") else np.nan,
        "First_mm": numeric(df[pick("first_mm", "first")]) if pick("first_mm", "first") else np.nan,
        "Last_mm": numeric(df[pick("last_mm", "last")]) if pick("last_mm", "last") else np.nan,
    })
    if pick("order", "core order"):
        out["Order"] = numeric(df[pick("order", "core order")])
    if pick("use"):
        out["Use"] = df[pick("use")].astype(str).str.strip().str.lower().where(lambda x: x.isin(USE_OPTIONS), "")
    return out


def set_order(table: pd.DataFrame, order: list) -> pd.DataFrame:
    """Core order given by the user (list of sections, top first); sections not listed keep their place after them."""
    t = table.copy()
    rank = {sec: i for i, sec in enumerate(order)}
    t["_r"] = t["Section"].map(lambda s_: rank.get(s_, len(rank) + 1e-3 * t.loc[t["Section"] == s_, "Order"].iloc[0]))
    t = t.sort_values("_r", kind="stable").drop(columns="_r")
    t["Order"] = range(1, len(t) + 1)
    return check_section_table(t.reset_index(drop=True))


def section_template(table: pd.DataFrame) -> pd.DataFrame:
    """The table the user can edit outside the app and load back (read_section_file)."""
    cols = ["Order", "Scan", "Section", "Top_mm", "Base_mm", "Use"]
    return table[[c for c in cols if c in table]].copy()


def apply_user_table(suggested: pd.DataFrame, user: pd.DataFrame, source: str = "user") -> pd.DataFrame:
    """Overwrite the suggested intervals with the user's, section by section."""
    t = suggested.set_index("Section")
    u = user.copy()
    u["Section"] = u["Section"].map(lambda s: section_key(s) if "_T" in str(s) else str(s).replace("_", "-"))
    for _, r in u.iterrows():
        if r["Section"] not in t.index:
            continue
        for col in ["Top_mm", "Base_mm", "First_mm", "Last_mm"]:
            if col in u.columns:          # a column the user gave overrides, blank included
                t.at[r["Section"], col] = float(r[col]) if pd.notna(r[col]) else np.nan
        if "Use" in u.columns and r["Use"] in USE_OPTIONS and t.at[r["Section"], "Scans"] > 1:
            t.at[r["Section"], "Use"] = r["Use"]
        t.at[r["Section"], "Source"] = source
    t = t.reset_index()
    given = t["Section"].isin(set(u["Section"]))
    if "Resolution" not in t:
        t["Resolution"] = ""
    vals = {r["Section"]: r for _, r in u.iterrows()}

    def _res(sec):
        r = vals[sec]
        parts = [f"{c.replace('_mm', '').lower()} {float(r[c]):.0f} mm" for c in ["Top_mm", "Base_mm", "First_mm", "Last_mm"]
                 if c in u.columns and pd.notna(r[c])]
        return f"{', '.join(parts)} set from {source}"
    t.loc[given, "Resolution"] = t.loc[given, "Section"].map(_res)
    t.loc[given & (t["Flags"].fillna("") == ""), "Flags"] = "interval set by the user"
    t["Flags"] = t["Flags"].fillna("").map(lambda f: "; ".join(x for x in str(f).split("; ")
                                                                if x and not x.startswith(("overlaps", "same interval",
                                                                                           "interval shorter"))))
    short = (t["Base_mm"] - t["Top_mm"]) + 1e-9 < t["Ruler_max_mm"]
    t.loc[short, "Flags"] = t.loc[short, "Flags"].map(lambda f: "; ".join(filter(None, [f, "interval shorter than scanned length"])))
    return check_section_table(order_sections(t))


def composite_depth(pos: pd.DataFrame, table: pd.DataFrame, method: str,
                    nominal_length_mm: Optional[float] = None) -> pd.Series:
    """Composite depth in mm for every row of `pos` (columns Section, Ruler_mm)."""
    if method not in METHODS:
        raise ValueError(f"method must be one of {METHODS}")
    if method == "file":                      # hand-edited workbook: the composite depth is in the file
        return pd.Series(pos["File_depth_mm"].to_numpy(float), index=pos.index)
    t = table.set_index("Section")
    out = pd.Series(np.nan, index=pos.index, dtype=float)
    if method == "stack":
        top = 0.0
        tops = {}
        for _, r in table.sort_values("Order").iterrows():
            tops[r["Section"]] = top
            length = nominal_length_mm or (r["Ruler_max_mm"] + 0.5 * (r["Step_mm"] if np.isfinite(r["Step_mm"]) else 0))
            top += length
        return pos["Section"].map(tops) + pos["Ruler_mm"]
    groups = dict(tuple(pos.groupby("Section")))
    prev_end = 0.0
    for key in table.sort_values("Order")["Section"]:
        if key not in groups:
            continue
        g = groups[key]
        r = t.loc[key]
        ruler = g["Ruler_mm"]
        if method == "measured":
            # first and last measured points given by the user; otherwise they sit at the top and the base
            first = r["First_mm"] if np.isfinite(r["First_mm"]) else r["Top_mm"]
            last = r["Last_mm"] if np.isfinite(r["Last_mm"]) else r["Base_mm"]
        anchor = first if method == "measured" else r["Top_mm"]
        if not np.isfinite(anchor):
            # nothing known for this section: assume continuity with the one above
            d = prev_end + ruler
        elif method == "top_only":
            d = r["Top_mm"] + ruler
        elif method == "top_base":
            span = r["Base_mm"] - r["Top_mm"]
            length = nominal_length_mm or span
            # base unknown for this section: fall back to top + ruler (factor 1)
            factor = span / length if np.isfinite(span) and length and np.isfinite(length) else 1.0
            d = r["Top_mm"] + ruler * factor
        else:  # measured
            span = r["Ruler_max_mm"] - r["Ruler_min_mm"]
            factor = (last - first) / span if span and np.isfinite(last) else 1.0
            d = first + (ruler - r["Ruler_min_mm"]) * factor
        out[g.index] = d
        step = r["Step_mm"] if np.isfinite(r["Step_mm"]) else 0.0
        prev_end = float(np.nanmax(d)) + 0.5 * step
    return out


def depth_breaks(depth_by_section: pd.DataFrame, table: pd.DataFrame) -> pd.DataFrame:
    """Where composite depth fails to increase from one section to the next.

    `depth_by_section` has columns Section and Composite_mm. Returns one row
    per break: the two sections, the end of the first and start of the next.
    """
    ext = depth_by_section.groupby("Section")["Composite_mm"].agg(["min", "max"])
    order = [s for s in table.sort_values("Order")["Section"] if s in ext.index]
    rows = []
    for a, b in zip(order[:-1], order[1:]):
        if ext.at[b, "min"] <= ext.at[a, "max"]:
            rows.append({"section": a, "next_section": b, "end_mm": ext.at[a, "max"], "next_start_mm": ext.at[b, "min"],
                         "overlap_mm": ext.at[a, "max"] - ext.at[b, "min"]})
    return pd.DataFrame(rows, columns=["section", "next_section", "end_mm", "next_start_mm", "overlap_mm"])


def edge_mask(pos: pd.DataFrame, table: pd.DataFrame, trim_cm: float) -> pd.Series:
    """True for points closer than `trim_cm` to their section's top (ruler 0) or base."""
    if not trim_cm:
        return pd.Series(False, index=pos.index)
    trim = trim_cm * 10.0
    length = (table.set_index("Section")["Base_mm"] - table.set_index("Section")["Top_mm"])
    sec_len = pos["Section"].map(length)
    near_top = pos["Ruler_mm"] < trim
    near_base = sec_len.notna() & (pos["Ruler_mm"] > sec_len - trim)
    return near_top | near_base


# ---------------------------------------------------------------------------
# Age model
# ---------------------------------------------------------------------------
def read_age_model(path) -> pd.DataFrame:
    """Two numeric columns, depth then age (.txt, .csv, .xlsx). Header optional."""
    p = Path(path)
    if p.suffix.lower() in (".xlsx", ".xls"):
        df = pd.read_excel(p, header=None)
    else:
        df = pd.read_csv(p, sep=None, engine="python", header=None)
    num = df.apply(pd.to_numeric, errors="coerce")
    num = num.loc[:, num.notna().sum() > 0].dropna(how="any")
    if num.shape[1] < 2:
        raise ValueError("The age model needs two numeric columns: depth and age")
    out = num.iloc[:, :2].copy()
    out.columns = ["depth", "age"]
    return out.reset_index(drop=True)


def check_age_model(model: pd.DataFrame) -> list:
    notes = []
    if not model["depth"].is_monotonic_increasing:
        notes.append("Age model depths are not in increasing order; they were sorted")
    m = model.sort_values("depth")
    if (m["age"].diff() < 0).any():
        notes.append("Age decreases with depth somewhere in the model (age reversal)")
    return notes


def interpolate_age(depth_cm: pd.Series, model: pd.DataFrame, model_depth_unit: str = "cm") -> tuple:
    """Linear interpolation of age on composite depth; blank outside the model.

    Returns (age Series, notice text or "").
    """
    scale = {"mm": 0.1, "cm": 1.0, "m": 100.0}[model_depth_unit]
    m = model.sort_values("depth")
    md = m["depth"].to_numpy(float) * scale
    ma = m["age"].to_numpy(float)
    d = depth_cm.to_numpy(float)
    age = np.interp(d, md, ma, left=np.nan, right=np.nan)
    age[~np.isfinite(d)] = np.nan
    outside = np.isfinite(d) & ~np.isfinite(age)
    note = ""
    if outside.any():
        dd = d[np.isfinite(d)]
        note = (f"Record spans {dd.min():.1f}-{dd.max():.1f} cm; age model covers {md.min():.1f}-{md.max():.1f} cm; "
                f"{int(outside.sum())} points ({d[outside].min():.1f}-{d[outside].max():.1f} cm) have no age")
    return pd.Series(age, index=depth_cm.index), note


def find_age_column(columns) -> Optional[str]:
    stripped = {str(c).strip(): c for c in columns}
    for cand in C.AGE_COL_CANDIDATES:
        if cand in stripped:
            return stripped[cand]
    return None
