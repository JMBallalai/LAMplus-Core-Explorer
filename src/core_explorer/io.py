"""
core_explorer.io
================

Step 0, reading: loads an Avaatech workbook (RAW export or the `*_QC.xlsx`
written by lamplus-Avaatech-QC), finds the voltage sheets, maps every
element column to a clean element id, and splits measurement rows (Rep0)
from replicate rows (Rep1, Rep2...). Nothing in the input is changed:
the original columns travel untouched in `ScanSheet.raw`.

Also read (1.0.0):
- Avaatech exports from other laboratories (e.g. LSCE) with extra sheets and a composite depth column before the
  Avaatech columns ("Core  Depth (cm)", increasing through the sheet, blank rows between sections) next to the
  section ruler (CoreDepth, restarting at each section); empty voltage sheets are skipped.
- Simple tables: depth and/or age, then the counts of some elements ("Fe", "Fe-Ka Area", "Média de Fe-Ka Area"),
  in one sheet or one sheet per voltage; no section, no QC, maybe no voltage. A helper column `Position_mm`
  (the depth in mm, or an age key) is added in memory to place the rows; it is not written to the outputs.

Fonte do dado: Avaatech XRF core scanner export (bAxil peak areas), LAM+ UFF.
Obtido em: per input file (recorded in the session metadata with its MD5).
Reproduzir: re-export from the Avaatech software, or rerun the QC app on the RAW file.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd

from . import config as C
from . import lines as L


@dataclass
class ElementColumns:
    """Columns of one element line in one voltage sheet."""
    element: str              # clean id: "Fe", "Ba_La", "Rh_Ka_Inc"
    symbol: str               # "Fe"
    line: str                 # "Ka", "La", "Ka_Inc"
    area: str                 # original column names
    error: Optional[str] = None
    chi2: Optional[str] = None


@dataclass
class ScanSheet:
    """One voltage sheet of the workbook."""
    sheet_name: str
    energy_kv: int
    raw: pd.DataFrame                         # every row, original columns, untouched
    elements: dict = field(default_factory=dict)   # element id -> ElementColumns
    depth_col: Optional[str] = None
    section_col: Optional[str] = None
    replicate_col: Optional[str] = None
    has_qc: bool = False
    file_depth_col: Optional[str] = None      # composite depth already in the file (hand-edited workbook)
    file_depth_unit: str = "cm"
    file_age_col: Optional[str] = None        # age already in the file
    file_age_factor: float = 1.0              # to ka
    simple: bool = False                      # simple table: depth/age + counts, no Avaatech columns
    est_error: bool = False                   # no AreaStd column: counting error estimated as sqrt(counts)
    voltage_known: bool = True                # False: the sheet does not say at which voltage it was read
    label_text: Optional[str] = None          # label when the voltage is unknown (the sheet name)
    unit_note: str = ""                       # how the depth unit was decided
    composite_rule: str = ""                  # "name" (Composite depth, MCD...) or "lab" (depth column that
                                              # increases through the sheet while the ruler restarts; e.g. LSCE)
    replicates_detected: bool = False         # no replicate column: repeated positions taken as replicates

    @property
    def label(self) -> str:
        return self.label_text or f"{self.energy_kv}kV"

    def measurements(self) -> pd.DataFrame:
        """Rep0 rows (or every row when there is no replicate column)."""
        if self.replicate_col and self.replicate_col in self.raw:
            rep = self.raw[self.replicate_col].astype(str).str.strip()
            return self.raw[rep.eq("Rep0") | rep.eq("") | rep.eq("nan")]
        return self.raw

    def replicates(self) -> pd.DataFrame:
        """Replicate rows (Rep1, Rep2...), empty when there are none."""
        if self.replicate_col and self.replicate_col in self.raw:
            rep = self.raw[self.replicate_col].astype(str).str.strip()
            return self.raw[rep.str.match(r"^Rep[1-9]")]
        return self.raw.iloc[0:0]


@dataclass
class LoadedInput:
    path: Path
    md5: str
    mode: str                                 # "QC" or "RAW"
    sheets: dict                              # label ("10kV") -> ScanSheet
    skipped_sheets: list
    replicate_source: Optional[Path] = None   # RAW file used only for replicates (QC mode)
    layout: str = "avaatech"                  # "avaatech" (RAW, QC, other labs) or "simple" (depth/age + counts)
    notes: list = field(default_factory=list) # (severity, text) found while reading

    @property
    def edited(self) -> bool:
        """Hand-edited workbook: a composite depth column was added by the user."""
        return all(sh.file_depth_col for sh in self.sheets.values())

    @property
    def has_file_age(self) -> bool:
        """An age column interpolated to every scanner position, added by hand (with or without a depth column)."""
        return all(sh.file_age_col for sh in self.sheets.values())

    @property
    def other_lab(self) -> bool:
        """Avaatech export of another laboratory with its composite depth column (e.g. LSCE)."""
        return self.layout == "avaatech" and self.edited and all(
            sh.composite_rule == "lab" for sh in self.sheets.values())

    def replicate_summary(self) -> str:
        """How many positions have replicates, e.g. '107 positions measured 3 times (Rep1, Rep2)'; '' if none."""
        parts = []
        for label, sh in self.sheets.items():
            reps = sh.replicates()
            if reps.empty:
                continue
            k = reps.groupby([reps[sh.section_col].astype(str) if sh.section_col else pd.Series("all", index=reps.index),
                              numeric(reps[sh.depth_col]).round(3)]).size()
            n_times = int(k.median()) + 1
            names = ", ".join(sorted(reps[sh.replicate_col].astype(str).str.strip().unique()))
            parts.append(f"{label}: {len(k)} positions measured {n_times} times ({names})")
        if not parts:
            return ""
        same = {p.split(": ", 1)[1] for p in parts}
        return next(iter(same)) if len(same) == 1 else "; ".join(parts)

    @property
    def voltage_known(self) -> bool:
        return all(sh.voltage_known for sh in self.sheets.values())

    @property
    def record_axis(self) -> str:
        """What places the rows of a simple table: 'depth', or 'age' when the table has only an age column."""
        return "depth" if self.edited or self.layout != "simple" else "age"

    @property
    def kind(self) -> str:
        """What the file is, in words: RAW, QC, one of them edited by hand, or a simple table."""
        if self.layout == "simple":
            what = ("depth and age" if self.edited and self.has_file_age else "depth" if self.edited else "age")
            return f"Simple table ({what} + counts)"
        if self.other_lab:
            return "RAW Avaatech, composite depth in the file"
        base = "LAM+ Core QC" if self.mode == "QC" else "RAW Avaatech"
        return f"{base} (edited)" if self.edited else base


def file_md5(path) -> str:
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_element_columns(columns) -> dict:
    """Map element ids to their Area / error / Chi2 columns.

    Accepts the Avaatech layout ("K -Ka Area", "Ba-La AreaStd ") and the
    older Xelerate layout ("K_Area", "K_DArea", "K_ChiSqr"). K-alpha lines
    get the bare symbol as id ("Fe"); other lines keep the line in the id
    ("Ba_La", "Rh_Ka_Coh") so they never merge with the K-alpha line.
    """
    found: dict = {}
    for col in columns:
        name = str(col)
        m = C.ELEMENT_COL_RE.match(name)
        if m:
            sym, line, extra, kind = m["sym"], m["line"], m["extra"], m["kind"]
            line_id = line + (extra.replace("-", "_") if extra else "")
            eid = sym if line_id == "Ka" else f"{sym}_{line_id}"
        else:
            m = C.XELERATE_COL_RE.match(name)
            if not m:
                continue
            sym, line_id, kind = m["sym"], "Ka", {"Area": "Area", "DArea": "AreaStd", "ChiSqr": "Chi2"}[m["kind"]]
            eid = sym
        ec = found.setdefault(eid, ElementColumns(element=eid, symbol=sym, line=line_id, area=""))
        if kind == "Area":
            ec.area = col
        elif kind == "AreaStd":
            ec.error = col
        else:
            ec.chi2 = col
    return {k: v for k, v in found.items() if v.area}


def _first_present(columns, candidates) -> Optional[str]:
    stripped = {str(c).strip(): c for c in columns}
    for cand in candidates:
        if cand in stripped:
            return stripped[cand]
    return None


def _engine() -> Optional[str]:
    """calamine reads .xlsx 10-20 times faster than openpyxl; openpyxl when it is not installed."""
    try:
        import python_calamine  # noqa: F401
        return "calamine"
    except ImportError:
        return None


DEPTH_NAME_RE = re.compile(r"depth|profundidade|profundidad|^prof\b|^mcd\b|^cd\b", re.I)


def _increasing(v: pd.Series) -> bool:
    """Non-decreasing through the sheet (blank cells ignored; equal values allowed, e.g. replicates)."""
    v = pd.to_numeric(v, errors="coerce").dropna()
    return len(v) > 2 and bool((np.diff(v.to_numpy(float)) >= 0).all()) and v.iloc[-1] > v.iloc[0]


def _restarts(v: pd.Series) -> bool:
    """The section ruler goes back to the top at least once (several sections in one sheet)."""
    v = pd.to_numeric(v, errors="coerce").dropna()
    return len(v) > 2 and bool((np.diff(v.to_numpy(float)) < 0).any())


def _unit_of(name: str, values) -> str:
    m = re.search(r"\((mm|cm|m)\)", name, re.I) or re.search(r"[\s_-](mm|cm|m)\s*$", name, re.I)
    if m:
        return m.group(1).lower()
    v = pd.to_numeric(values, errors="coerce").abs().max()
    return "m" if v <= 60 else ("cm" if v <= 6000 else "mm")


_LAST_RULE = {"rule": ""}


def _file_columns(df: pd.DataFrame, ruler_col: Optional[str], rows: Optional[pd.DataFrame] = None):
    """Composite depth and age columns added by hand: (depth col, unit, age col, factor to ka).

    Besides the names of config.FILE_DEPTH_RE, a column named like a depth ("Core  Depth (cm)", other
    laboratories) counts as a composite depth when it increases through the whole sheet while the section
    ruler starts again at each section."""
    dcol = acol = None
    unit, factor = "cm", 1.0
    rows = df if rows is None else rows
    for c in df.columns:
        name = str(c).strip()
        if (dcol is None and c != ruler_col and ruler_col is not None and DEPTH_NAME_RE.search(name)
                and not C.FILE_DEPTH_RE.search(name) and not re.search(r"position|age|idade|edad", name, re.I)
                and _increasing(rows[c]) and _restarts(rows[ruler_col])):
            dcol = c
            unit = _unit_of(name, rows[c])
            _LAST_RULE["rule"] = "lab"
            continue
        if dcol is None and c != ruler_col and C.FILE_DEPTH_RE.search(name):
            dcol = c
            m = re.search(r"\((mm|cm|m)\)", name, re.I)
            if m:
                unit = m.group(1).lower()
            else:
                v = pd.to_numeric(df[c], errors="coerce").abs().max()
                unit = "m" if v <= 60 else ("cm" if v <= 6000 else "mm")
        elif acol is None and C.FILE_AGE_RE.search(name):
            acol = c
            low = name.lower()
            factor = (1000.0 if re.search(r"\bma\b|myr", low) else
                      0.001 if re.search(r"\(\s*(yr|years?|a|cal\s*yr|yr\s*bp)\s*\)|\byears\b", low) else 1.0)
    return dcol, unit, acol, factor


POS_COL = "Position_mm"            # helper column of simple tables (never written to the outputs)
EST_SUFFIX = "[est. error]"        # sqrt(counts) error of a simple table (never written to the outputs)
SIMPLE_PREFIX_RE = re.compile(r"^\s*(m[ée]dia|average|mean|sum|soma|total|max|min|median|mediana)\s+(de|of)\s+", re.I)
SIMPLE_ELEMENT_RE = re.compile(
    r"^\s*(?P<sym>[A-Z][a-z]?)\s*(?:[-_]\s*(?P<line>[KLM][ab])(?P<extra>(?:[-_](?:inc|coh))?))?"
    r"\s*(?:[-_ ]?\s*\(?\s*(?:area|cps|counts?|contagens?|peak\s*area)\s*\)?)?\s*$", re.I)


def _has_data(df: pd.DataFrame, elements: dict) -> bool:
    """At least one element with a non-zero value (an empty voltage sheet holds only blanks or zeros)."""
    for ec in elements.values():
        v = pd.to_numeric(df[ec.area], errors="coerce")
        if (v.fillna(0) != 0).any():
            return True
    return False


def parse_simple_columns(columns, skip=()) -> dict:
    """Element columns of a simple table: 'Fe', 'Fe (cps)', 'Fe-Ka Area', 'Média de Fe-Ka Area', 'Rh-Ka-Inc'.
    Only real element symbols count; the first column of an element wins."""
    found = {}
    symbols = set(L.table().index)
    for col in columns:
        if col in skip:
            continue
        name = SIMPLE_PREFIX_RE.sub("", str(col)).strip()
        m = SIMPLE_ELEMENT_RE.match(name)
        if not m or m["sym"] not in symbols:
            continue
        line = (m["line"] or "Ka")
        line = line[0].upper() + line[1].lower()
        extra = (m["extra"] or "").strip("-_").capitalize()
        line_id = line + (f"_{extra}" if extra else "")
        eid = m["sym"] if line_id == "Ka" else f"{m['sym']}_{line_id}"
        if eid not in found:
            found[eid] = ElementColumns(element=eid, symbol=m["sym"], line=line_id, area=col)
    return found


REP_DETECTED = "Replicate Nr Count [detected]"


def _detect_replicates(sh: ScanSheet):
    """No 'Replicate Nr Count' column: rows that repeat the section and ruler position of the row just above are
    replicates (Rep1, Rep2...). A helper column is added in memory only (never written to the outputs)."""
    sec = sh.raw[sh.section_col].astype(str)
    pos = numeric(sh.raw[sh.depth_col]).round(3)
    same = (sec == sec.shift()) & (pos == pos.shift()) & pos.notna()
    if not same.any():
        return
    run = (~same).cumsum()
    nth = same.groupby(run).cumsum()
    sh.raw = sh.raw.assign(**{REP_DETECTED: ["Rep" + str(int(n)) for n in nth]})
    sh.replicate_col = REP_DETECTED
    sh.replicates_detected = True


def _simple_sheet(name: str, df: pd.DataFrame) -> Optional[ScanSheet]:
    """A simple table: a depth and/or age column, then element counts. None when the sheet is not one."""
    depth = next((c for c in df.columns if DEPTH_NAME_RE.search(str(c)) and not C.FILE_AGE_RE.search(str(c).strip())
                  and pd.to_numeric(df[c], errors="coerce").notna().sum() > 2), None)
    age = next((c for c in df.columns if c != depth and C.FILE_AGE_RE.search(str(c).strip())
                and pd.to_numeric(df[c], errors="coerce").notna().sum() > 2), None)
    if depth is None and age is None:
        return None
    elements = {k: v for k, v in parse_simple_columns(df.columns, skip=(depth, age)).items()
                if pd.to_numeric(df[v.area], errors="coerce").notna().sum() > 2}
    if len(elements) < 3:
        return None
    m = re.search(r"(\d+)\s*kv", name, re.I)
    sh = ScanSheet(sheet_name=name, energy_kv=int(m.group(1)) if m else 0, raw=df, elements=elements,
                   simple=True, est_error=True, voltage_known=bool(m),
                   label_text=None if m else (str(name).strip() or "Sheet"))
    if depth is not None:
        sh.file_depth_col, sh.file_depth_unit = depth, _unit_of(str(depth), df[depth])
    if age is not None:
        sh.file_age_col = age
        _, _, _, sh.file_age_factor = _file_columns(df[[age]], None)
    return sh


def _reconcile_units(sheets: dict, notes: list):
    """Simple tables: one depth unit for every sheet. When the headers disagree for the same depths (e.g.
    'Depth (cm)' in one sheet, 'Depth (m)' in the other), the unit that gives a scanning step closest to 1 cm
    is used, and the user is told."""
    with_depth = [sh for sh in sheets.values() if sh.file_depth_col]
    units = {sh.file_depth_unit for sh in with_depth}
    if len(units) < 2:
        return
    vals = pd.concat([pd.to_numeric(sh.raw[sh.file_depth_col], errors="coerce") for sh in with_depth]).dropna()
    step = float(np.median(np.diff(np.unique(vals.to_numpy(float))))) if vals.nunique() > 2 else np.nan
    factor = {"mm": 1.0, "cm": 10.0, "m": 1000.0}
    best = min(units, key=lambda u: abs(np.log10(max(step * factor[u], 1e-9) / 10.0))) if np.isfinite(step) else "cm"
    said = "; ".join(f"{sh.sheet_name}: {sh.file_depth_unit}" for sh in with_depth)
    for sh in with_depth:
        sh.file_depth_unit = best
        sh.unit_note = f"depth units differ between sheets ({said}); {best} used"
    notes.append(("warning", f"The depth columns of the sheets give different units ({said}) for the same values: "
                             f"{best} is used (scanning step {step * factor[best]:.2g} mm). Check the headers of the "
                             f"workbook if this is not right."))


def _add_positions(sheets: dict):
    """Simple tables: the helper column that places every row (depth in mm; age as a key when there is no depth)."""
    for sh in sheets.values():
        if sh.file_depth_col:
            v = pd.to_numeric(sh.raw[sh.file_depth_col], errors="coerce") * {"mm": 1.0, "cm": 10.0,
                                                                            "m": 1000.0}[sh.file_depth_unit]
        else:
            v = pd.to_numeric(sh.raw[sh.file_age_col], errors="coerce") * sh.file_age_factor * 1000.0
        sh.raw = sh.raw.assign(**{POS_COL: v.round(3)})
        sh.depth_col = POS_COL
        # no AreaStd in a simple table: Poisson counting error sqrt(counts) stands in (in memory only)
        est = {}
        for ec in sh.elements.values():
            col = f"{ec.area} {EST_SUFFIX}"
            est[col] = np.sqrt(pd.to_numeric(sh.raw[ec.area], errors="coerce").clip(lower=0))
            ec.error = col
        sh.raw = pd.concat([sh.raw, pd.DataFrame(est, index=sh.raw.index)], axis=1)


def helper_columns(columns) -> list:
    """Columns added in memory to a simple table (position, estimated errors): never written to the outputs."""
    return [c for c in columns if c in (POS_COL, REP_DETECTED) or str(c).endswith(EST_SUFFIX)]


def _order_notes(sheets: dict, notes: list):
    """Depth (or age) of a simple table should increase down to the base of the data."""
    for sh in sheets.values():
        col = sh.file_depth_col or sh.file_age_col
        v = pd.to_numeric(sh.raw[col], errors="coerce")
        blank = int(v.isna().sum())
        vv = v.dropna().to_numpy(float)
        back = int((np.diff(vv) < 0).sum())
        same = int((np.diff(vv) == 0).sum())
        what = "depth" if sh.file_depth_col else "age"
        if back:
            notes.append(("warning", f"{sh.sheet_name}: the {what} column goes back {back} times; the rows are placed "
                                     f"by their {what}, not by their order in the sheet"))
        if same:
            notes.append(("info", f"{sh.sheet_name}: {same} rows repeat the {what} of the row above; they are kept as "
                                  "one position (the first value is used)"))
        if blank:
            notes.append(("info", f"{sh.sheet_name}: {blank} rows without {what} are left out"))
        if not back and len(vv) > 2:
            d = np.diff(vv)
            med = float(np.median(d[d > 0])) if (d > 0).any() else np.nan
            gaps = int((d > 5 * med).sum()) if np.isfinite(med) else 0
            notes.append(("info", f"{sh.sheet_name}: {what} increases from {vv[0]:g} to {vv[-1]:g} "
                                  f"({len(vv)} rows" + (f"; {gaps} gaps wider than 5 steps" if gaps else "") + ")"))


def read_workbook(path, section_col: Optional[str] = None) -> LoadedInput:
    """Read the voltage sheets of an Avaatech or QC workbook (edited by hand or not, from this or another
    laboratory), or the sheets of a simple table (depth/age + element counts)."""
    path = Path(path)
    # every sheet in one read: the file is closed at once (not kept open, nor locked on Windows, while the app runs)
    frames = pd.read_excel(path, sheet_name=None, engine=_engine())
    sheet_names = list(frames)
    sheets, skipped, notes, simple = {}, [], [], {}
    for name, df in frames.items():
        m = C.ENERGY_SHEET_RE.match(name)
        df.columns = [str(c) for c in df.columns]
        df = df.loc[:, [c for c in df.columns if not (c.startswith("Unnamed:") and df[c].isna().all())]]
        df = df.dropna(how="all")
        if m:
            sh = ScanSheet(sheet_name=name, energy_kv=int(m.group(1)), raw=df)
            sh.elements = parse_element_columns(df.columns)
            sh.depth_col = _first_present(df.columns, C.DEPTH_COL_CANDIDATES)
            if sh.elements and sh.depth_col:
                if not _has_data(df, sh.elements):
                    skipped.append(name)
                    notes.append(("info", f"Sheet '{name}' has no data (only blanks or zeros): left out"))
                    continue
                sh.section_col = section_col if section_col in df.columns else _first_present(df.columns, C.SECTION_COL_CANDIDATES)
                sh.replicate_col = _first_present(df.columns, [C.REPLICATE_COL])
                sh.has_qc = C.QF_COL in df.columns
                if sh.replicate_col is None and sh.section_col:
                    _detect_replicates(sh)
                _LAST_RULE["rule"] = ""
                sh.file_depth_col, sh.file_depth_unit, sh.file_age_col, sh.file_age_factor = _file_columns(
                    df if not sh.replicates_detected else sh.raw, sh.depth_col, sh.measurements())
                sh.composite_rule = (_LAST_RULE["rule"] or "name") if sh.file_depth_col else ""
                sheets[sh.label] = sh
                continue
        ss = _simple_sheet(name, df)
        if ss is not None:
            label = ss.label
            while label in simple or label in sheets:
                label += "'"
                ss.label_text = label
            simple[label] = ss
        else:
            skipped.append(name)
    layout = "avaatech"
    if not sheets and simple:
        sheets, layout = simple, "simple"
        _reconcile_units(sheets, notes)
        _order_notes(sheets, notes)
        _add_positions(sheets)
    elif sheets and simple:
        skipped += [sh.sheet_name for sh in simple.values()]
    if not sheets:
        raise ValueError(f"No voltage sheet (named like '10kV') and no table of depth or age with element counts "
                         f"found in {path.name}; sheets: {sheet_names}")
    mode = "QC" if all(s.has_qc for s in sheets.values()) else "RAW"
    sheets = dict(sorted(sheets.items(), key=lambda kv: (kv[1].energy_kv or 999, kv[0])))
    return LoadedInput(path=path, md5=file_md5(path), mode=mode, sheets=sheets, skipped_sheets=skipped,
                       layout=layout, notes=notes)


def find_replicate_file(path) -> Optional[Path]:
    """A RAW workbook next to a QC workbook, by name: 'X_RAW QC.xlsx' or 'X_QC.xlsx' -> 'X.xlsx' or 'X_RAW.xlsx'."""
    path = Path(path)
    stem = path.stem
    base = re.sub(r"[ _-]*(raw)?[ _-]*qc$", "", stem, flags=re.I)
    if base == stem:
        return None
    for cand in (f"{base}.xlsx", f"{base}_RAW.xlsx", f"{base} RAW.xlsx", f"{base}_raw.xlsx"):
        q = path.with_name(cand)
        if q.exists() and q != path:
            return q
    return None


def attach_replicates(qc_input: LoadedInput, raw_input: LoadedInput) -> list:
    """QC mode: take the replicate rows (Rep1, Rep2...) from the RAW workbook.

    The QC export keeps only Rep0. Replicates are matched to their sheet by
    voltage. Returns a list of notices (sheets without a match).
    """
    notes = []
    for label, sh in qc_input.sheets.items():
        rsh = raw_input.sheets.get(label)
        if rsh is None:
            notes.append(f"{label}: no sheet with this voltage in the RAW file; no replicates")
            continue
        reps = rsh.replicates()
        if reps.empty:
            notes.append(f"{label}: the RAW file has no replicate rows")
            continue
        sh.raw = pd.concat([sh.raw, reps], ignore_index=True, sort=False)
        if sh.replicate_col is None:
            sh.replicate_col = rsh.replicate_col
    qc_input.replicate_source = raw_input.path
    return notes


def section_key(name: str) -> str:
    """Stable section key from a Spectrum name: 'dgl_1913_T3_S3A_4760 - 5680mm' -> 'T3-S3A'.

    The key ignores the depth interval written in the name, so a typo in the
    interval of one voltage does not split one section into two.
    """
    s = str(name)
    m = C.SECTION_KEY_RE.search(s)
    if m:
        return f"T{m['tube']}-S{m['sec']}"
    m = C.LAB_SECTION_RE.search(s.strip())           # 'MD23-3677Q-sec1', 'DGL-1914_sec12.1'
    if m:
        return f"sec{m['num']}"
    return s.strip()


def numeric(series: pd.Series) -> pd.Series:
    return pd.to_numeric(series, errors="coerce")


def element_frame(sheet: ScanSheet, rows: Optional[pd.DataFrame] = None, what: str = "area") -> pd.DataFrame:
    """Numeric table (rows x element ids) of areas, errors or Chi2 of one sheet."""
    rows = sheet.measurements() if rows is None else rows
    out = {}
    for eid, ec in sheet.elements.items():
        col = {"area": ec.area, "error": ec.error, "chi2": ec.chi2}[what]
        out[eid] = numeric(rows[col]) if col else pd.Series(np.nan, index=rows.index)
    return pd.DataFrame(out, index=rows.index)
