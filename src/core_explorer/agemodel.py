"""
core_explorer.agemodel
======================

Age model of the core, read from the user's file, in one of two forms:

- tie points: depth, age, and optionally the uncertainty of each age, the
  type of tie point (14C, LR04, biostratigraphy...) and an age range
  (min, max). Ages between tie points are interpolated linearly.
- a ready age model made with other software (e.g. Bacon, undatable):
  depth, median age, lower and upper age. It is used as given.

Uncertainty (optional) is propagated by Monte Carlo: each tie-point age is
drawn many times (normal with its sigma; uniform between min and max when
only a range is known; fixed when nothing is known), draws in which age
does not increase with depth are rejected, and every accepted draw is
interpolated linearly. Percentiles of the draws give the age range at each
depth, and the same draws, applied to a series, give the range of the
series on the age axis. The tie-point ages themselves give the central age
(linear interpolation), so the result is the user's model when no
uncertainty is given. Between tie points the sedimentation rate is taken as
constant in each draw; models that let it vary (Bacon, Bchron) can be
loaded as a ready model.

Fonte do dado: the user's age model file (CSV, TXT or XLSX).
Obtido em: per run (file name recorded in README and session.json).
Reproduzir: read_age_file + monte_carlo(seed=42) with the same settings.
"""

from __future__ import annotations

import warnings
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd

DEPTH_SCALE = {"mm": 0.1, "cm": 1.0, "m": 100.0}
N_DRAWS = 1000
SEED = 42
PCTL = (2.5, 16.0, 50.0, 84.0, 97.5)

NAMES = {
    "depth": ("depth", "depth_cm", "depth (cm)", "depth_m", "depth (m)", "depth_mm", "depth (mm)", "mcd", "cd",
              "composite depth", "composite_depth", "comp_depth"),
    "age": ("age", "age_ka", "age (ka)", "age_yr", "age (yr bp)", "age_bp", "cal age", "calibrated age"),
    "median": ("median", "median_age", "age_median", "p50", "50%"),
    "sigma": ("uncertainty", "sigma", "1sigma", "1 sigma", "2sigma", "2 sigma", "error", "err", "unc", "sd", "std",
              "age_error", "age error", "age_err", "±"),
    "type": ("type", "method", "kind", "tie point type", "tiepoint type", "dating", "source", "control"),
    "min_age": ("min", "min_age", "age_min", "minimum", "minimum age", "younger"),
    "max_age": ("max", "max_age", "age_max", "maximum", "maximum age", "older"),
    "lower": ("lower", "low", "lower_age", "age_lower", "p2.5", "2.5%", "min95", "lower95", "q2.5"),
    "upper": ("upper", "high", "upper_age", "age_upper", "p97.5", "97.5%", "max95", "upper95", "q97.5"),
}

TEMPLATE_TIEPOINTS = pd.DataFrame({
    "depth": [12.0, 85.5, 240.0, 610.0], "age": [3.1, 11.8, 24.6, 71.0], "uncertainty": [0.15, 0.4, 1.0, 4.0],
    "type": ["14C", "14C", "14C", "LR04"], "min": [np.nan] * 4, "max": [np.nan] * 4})
TEMPLATE_MODEL = pd.DataFrame({"depth": [0.0, 100.0, 200.0, 300.0], "median": [0.5, 12.0, 25.2, 38.9],
                               "lower": [0.2, 11.1, 23.0, 35.0], "upper": [0.9, 13.0, 27.5, 42.6]})
FORMAT_HELP = (
    "Tie points: columns depth, age; optional uncertainty (same unit as age; say if it is 1σ or 2σ), "
    "type (e.g. 14C, LR04, biostratigraphy) and min, max (an age range, used when there is no uncertainty). "
    "Ready model: columns depth, median (or age), lower, upper. A first row with names is recommended; "
    "without it, 2 columns are read as depth, age and 3 columns as depth, age, uncertainty.")


@dataclass
class AgeModel:
    kind: str                         # "tiepoints" | "model"
    points: pd.DataFrame              # depth_cm, age, sigma (1σ), type, min_age, max_age (tiepoints) | depth_cm, age, lower, upper
    file: str = ""
    depth_unit: str = "cm"
    age_unit: str = "ka"
    sigma_level: str = "1σ"
    interval: str = "95%"             # what lower/upper of a ready model mean
    notes: list = field(default_factory=list)
    draws: Optional[np.ndarray] = None   # accepted Monte Carlo draws of the tie-point ages (n x points)
    method: str = "linear"            # linear | monte_carlo | as_given
    acceptance: float = np.nan

    @property
    def has_uncertainty(self) -> bool:
        if self.kind == "model":
            return bool(self.points[["lower", "upper"]].notna().any().any())
        p = self.points
        return bool((p["sigma"].fillna(0) > 0).any() or (p["min_age"].notna() & p["max_age"].notna()).any())

    @property
    def types(self) -> list:
        return sorted(t for t in self.points.get("type", pd.Series(dtype=str)).dropna().unique() if str(t).strip())

    def display_table(self) -> pd.DataFrame:
        """Tie points (or the ready model) as given, with units in the titles."""
        p = self.points.copy()
        u = self.age_unit
        if self.kind == "model":
            return p.rename(columns={"depth_cm": "Depth (cm)", "age": f"Median age ({u})",
                                     "lower": f"Lower age ({u}, {self.interval})",
                                     "upper": f"Upper age ({u}, {self.interval})"})
        out = p.rename(columns={"depth_cm": "Depth (cm)", "age": f"Age ({u})", "sigma": f"Uncertainty 1σ ({u})",
                                "type": "Type", "min_age": f"Min age ({u})", "max_age": f"Max age ({u})",
                                "sigma_source": "Uncertainty from"})
        return out.dropna(axis=1, how="all")


def _pick(cols: dict, key: str) -> Optional[str]:
    for n in NAMES[key]:
        if n in cols:
            return cols[n]
    return None


def read_age_file(path, depth_unit: str = "cm", age_unit: str = "ka", sigma_level: str = "1σ",
                  interval: str = "95%") -> AgeModel:
    p = Path(path)
    read = (lambda h: pd.read_excel(p, header=h)) if p.suffix.lower() in (".xlsx", ".xls") else \
        (lambda h: pd.read_csv(p, sep=None, engine="python", header=h))
    raw = read(None)
    first = pd.to_numeric(raw.iloc[0], errors="coerce")
    has_header = first.isna().sum() >= max(1, raw.shape[1] // 2)
    if has_header:
        df = read(0)
        cols = {str(c).strip().lower(): c for c in df.columns}
    else:
        df = raw
        n = df.apply(pd.to_numeric, errors="coerce").notna().sum().gt(0).sum()
        names = ["depth", "age", "uncertainty"][:min(3, n)]
        df = df.iloc[:, :len(names)]
        df.columns = names
        cols = {c: c for c in names}
    notes = []
    c_depth = _pick(cols, "depth") or df.columns[0]
    c_age = _pick(cols, "age") or _pick(cols, "median")
    c_low, c_up = _pick(cols, "lower"), _pick(cols, "upper")
    if c_age is None:
        c_age = df.columns[1]
    num = lambda c: pd.to_numeric(df[c], errors="coerce") if c is not None else pd.Series(np.nan, index=df.index)
    depth_cm = num(c_depth) * DEPTH_SCALE[depth_unit]
    c_sigma = _pick(cols, "sigma")
    if c_low and c_up and not c_sigma:
        pts = pd.DataFrame({"depth_cm": depth_cm, "age": num(c_age), "lower": num(c_low), "upper": num(c_up)})
        kind = "model"
    else:
        sigma = num(c_sigma)
        if c_sigma and ("2" in str(c_sigma) or sigma_level == "2σ"):
            sigma = sigma / 2.0
            notes.append("uncertainty read as 2σ and halved to 1σ")
        pts = pd.DataFrame({"depth_cm": depth_cm, "age": num(c_age), "sigma": sigma,
                            "type": df[_pick(cols, "type")].astype(str).str.strip().replace({"nan": ""})
                            if _pick(cols, "type") else "",
                            "min_age": num(_pick(cols, "min_age")), "max_age": num(_pick(cols, "max_age"))})
        pts["sigma_source"] = np.where(pts["sigma"].fillna(0) > 0, "file", "")
        kind = "tiepoints"
    bad = pts["depth_cm"].isna() | pts["age"].isna()
    if bad.any():
        notes.append(f"{int(bad.sum())} rows without a number in depth or age were skipped")
    pts = pts[~bad]
    if not pts["depth_cm"].is_monotonic_increasing:
        notes.append("depths were not in increasing order; they were sorted")
    pts = pts.sort_values("depth_cm", kind="stable").reset_index(drop=True)
    if (pts["age"].diff() < 0).any():
        where = pts.loc[pts["age"].diff() < 0, "depth_cm"].round(1).tolist()
        notes.append(f"age decreases with depth at {', '.join(map(str, where))} cm (age reversal)")
    if len(pts) < 2:
        raise ValueError("The age model needs at least two rows with depth and age")
    return AgeModel(kind=kind, points=pts, file=p.name, depth_unit=depth_unit, age_unit=age_unit,
                    sigma_level=sigma_level, interval=interval, notes=notes)


def fill_uncertainty(am: AgeModel, by_type: Optional[dict] = None, others: float = 0.0) -> AgeModel:
    """Give an uncertainty (1σ) to the tie points that have none: by type first, then one value for the rest.
    0 keeps a point exact."""
    if am.kind != "tiepoints":
        return am
    p = am.points.copy()
    p["sigma"] = p["sigma"].where(p["sigma_source"] == "file")
    p.loc[p["sigma_source"] != "file", "sigma_source"] = ""
    has_range = p["min_age"].notna() & p["max_age"].notna()
    for t, v in (by_type or {}).items():
        hit = (p["type"] == t) & p["sigma"].isna() & ~has_range & (float(v or 0) > 0)
        p.loc[hit, "sigma"], p.loc[hit, "sigma_source"] = float(v or 0), f"set for type {t}"
    hit = p["sigma"].isna() & ~has_range & (float(others or 0) > 0)
    p.loc[hit, "sigma"], p.loc[hit, "sigma_source"] = float(others or 0), "set for points without one"
    p.loc[has_range & p["sigma"].isna(), "sigma_source"] = "age range (min-max)"
    am.points = p
    return am


def monte_carlo(am: AgeModel, n: int = N_DRAWS, seed: int = SEED) -> AgeModel:
    """Draw the tie-point ages; keep the draws in which age increases with depth."""
    p = am.points
    rng = np.random.default_rng(seed)
    age = p["age"].to_numpy(float)
    sig = p["sigma"].fillna(0).to_numpy(float)
    lo, hi = p["min_age"].to_numpy(float), p["max_age"].to_numpy(float)
    uni = np.isfinite(lo) & np.isfinite(hi) & (sig <= 0)
    kept, tried = [], 0
    while sum(len(k) for k in kept) < n and tried < 50 * n:
        m = n
        d = np.repeat(age[None, :], m, axis=0)
        d += rng.standard_normal((m, len(age))) * sig[None, :]
        if uni.any():
            d[:, uni] = rng.uniform(lo[uni], hi[uni], size=(m, uni.sum()))
        ok = np.all(np.diff(d, axis=1) >= 0, axis=1)
        kept.append(d[ok])
        tried += m
    draws = np.vstack(kept)[:n] if kept else np.empty((0, len(age)))
    am.draws, am.acceptance = draws, (len(np.vstack(kept)) / tried if tried else np.nan)
    am.method = "monte_carlo"
    if len(draws) < n:
        am.notes.append(f"only {len(draws)} of {n} draws keep age increasing with depth "
                        f"({am.acceptance:.1%} accepted): the uncertainties are large compared with the spacing "
                        "of the tie points, or there is an age reversal")
    elif am.acceptance < 0.2:
        am.notes.append(f"{am.acceptance:.0%} of the draws kept age increasing with depth; "
                        "tie points close together with large uncertainties")
    return am


def age_at(am: AgeModel, depth_cm) -> pd.DataFrame:
    """Central age and, when known, its range at each depth (blank outside the model)."""
    d = np.asarray(depth_cm, float)
    p = am.points
    x = p["depth_cm"].to_numpy(float)
    f = lambda y: np.interp(d, x, np.asarray(y, float), left=np.nan, right=np.nan)
    out = pd.DataFrame({"Age": f(p["age"])})
    if am.kind == "model":
        out["Age lower"], out["Age upper"] = f(p["lower"]), f(p["upper"])
    elif am.draws is not None and len(am.draws):
        reals = np.vstack([f(r) for r in am.draws])          # draws x depths
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            q = np.nanpercentile(reals, PCTL, axis=0)
        for k, v in zip(PCTL, q):
            out[f"Age p{k:g}"] = v
    out.loc[~np.isfinite(d), :] = np.nan
    return out


def realizations(am: AgeModel, depth_cm, k: int = 200) -> Optional[np.ndarray]:
    """Ages of `k` draws at the given depths (k x n), or None without Monte Carlo."""
    if am.kind != "tiepoints" or am.draws is None or not len(am.draws):
        return None
    d = np.asarray(depth_cm, float)
    x = am.points["depth_cm"].to_numpy(float)
    step = max(1, len(am.draws) // k)
    return np.vstack([np.interp(d, x, r, left=np.nan, right=np.nan) for r in am.draws[::step][:k]])


def grid(am: AgeModel, step_cm: float = 0.5, depth_range=None) -> pd.DataFrame:
    x = am.points["depth_cm"]
    lo, hi = (x.min(), x.max()) if depth_range is None else depth_range
    lo = max(lo, x.min())
    hi = min(hi, x.max())
    d = np.arange(np.ceil(lo / step_cm) * step_cm, hi + 1e-9, step_cm)
    return pd.concat([pd.DataFrame({"Depth (cm)": d}), age_at(am, d)], axis=1)


def sed_rate(am: AgeModel) -> pd.DataFrame:
    p = am.points
    dd, da = np.diff(p["depth_cm"].to_numpy(float)), np.diff(p["age"].to_numpy(float))
    rate = np.where(da > 0, dd / np.where(da > 0, da, 1), np.nan)
    return pd.DataFrame({"top_cm": p["depth_cm"].to_numpy()[:-1], "base_cm": p["depth_cm"].to_numpy()[1:],
                         "rate": rate})


def series_band(age_reals: np.ndarray, values, grid_age: np.ndarray, smooth: int = 11) -> tuple:
    """2.5 and 97.5 percentiles of a series placed on the age axis by each draw."""
    v = pd.Series(np.asarray(values, float))
    if smooth and smooth > 1:
        v = v.rolling(smooth, center=True, min_periods=max(1, smooth // 3)).median()
    v = v.to_numpy()
    out = []
    for a in age_reals:
        ok = np.isfinite(a) & np.isfinite(v)
        if ok.sum() < 3:
            continue
        o = np.argsort(a[ok])
        out.append(np.interp(grid_age, a[ok][o], v[ok][o], left=np.nan, right=np.nan))
    if not out:
        return None, None
    arr = np.vstack(out)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        lo, hi = np.nanpercentile(arr, [2.5, 97.5], axis=0)
    return lo, hi


def method_text(am: AgeModel) -> str:
    """Plain-language description of what was done, for README, notas.md and the interface."""
    u = am.age_unit
    if am.kind == "model":
        return (f"Ready age model from {am.file} used as given: median age interpolated linearly between its rows; "
                f"the lower and upper ages ({am.interval} range as given in the file) are interpolated the same way. "
                "Nothing is recalculated.")
    p = am.points
    n_sig = int((p["sigma"].fillna(0) > 0).sum())
    n_rng = int((p["sigma"].isna() & p["min_age"].notna() & p["max_age"].notna()).sum())
    base = (f"{len(p)} tie points from {am.file}; age interpolated linearly between them (blank outside); "
            f"sedimentation rate constant between two tie points.")
    if am.method != "monte_carlo":
        return base + " No uncertainty was used: the age at each depth is exact as far as the model goes."
    return (base + f" Uncertainty by Monte Carlo: {len(am.draws)} draws (seed {SEED}); each age drawn from a normal "
            f"distribution with its 1σ ({n_sig} points), uniformly between min and max ({n_rng} points), or kept "
            f"fixed ({len(p) - n_sig - n_rng} points without uncertainty); draws in which age does not increase "
            f"with depth are rejected ({am.acceptance:.0%} accepted). At each depth the 2.5, 16, 50, 84 and 97.5 "
            f"percentiles of the draws give the 68 % and 95 % age ranges ({u}). The central age is the linear "
            "model through the tie-point ages. On the age axis, each series is placed on the ages of 200 draws "
            "and the 95 % range of the result is shaded.")
