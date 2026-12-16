"""
core_explorer.pool
==================

Step 3, element pool: merges the voltages into one compiled table (one row
per position, one voltage per element for the whole core), scores every
element line, applies the zero/negative rule, and builds the PCA input set
(depths where every pool element has a positive value) and its CLR.

Fonte do dado: masked Rep0 rows (core_explorer.masking) and replicate rows.
Obtido em: per run.
Reproduzir: build_compiled + element_quality + build_pca_input with the same choices.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

import numpy as np
import pandas as pd

from . import config as C
from . import lines as L
from .io import LoadedInput, numeric, section_key
from .masking import MaskResult

ZERO_RULES = ("drop", "half_min")


def _keyed(sh, frame: pd.DataFrame) -> pd.DataFrame:
    keys = frame[sh.section_col].astype(str).map(section_key) if sh.section_col else pd.Series("all", index=frame.index)
    out = pd.DataFrame({"Section": keys.values, "Ruler_mm": numeric(frame[sh.depth_col]).round(3).values}, index=frame.index)
    return out


def _throughput(fr: pd.DataFrame) -> Optional[pd.Series]:
    for c in fr.columns:
        if str(c).strip().lower() == "throughput":
            return numeric(fr[c])
    return None


def suspect_checks(loaded: LoadedInput, masked: MaskResult) -> dict:
    """Reasons that make an element line doubtful, keyed by (element, voltage label).

    Two data checks (thresholds in config.SUSPECT_RULES) plus the listed
    elements of config.SUSPECT_ELEMENTS. Nothing is removed here: the
    reasons feed the voltage choice and the element table.
    """
    R = C.SUSPECT_RULES
    reasons: dict = {}
    med = {}
    for label, sh in loaded.sheets.items():
        fr = masked.frames[label]
        tp = _throughput(fr)
        for eid, ec in sh.elements.items():
            a = numeric(fr[ec.area])
            med[(eid, label)] = float(a[a > 0].median()) if (a > 0).any() else np.nan
            if tp is not None:
                ok = a.notna() & tp.notna()
                if ok.sum() > 20:
                    rho = a[ok].rank().corr(tp[ok].rank())
                    if abs(rho) >= R["throughput_rho"] and eid.split("_")[0] not in C.NOT_SEDIMENT_SYMBOLS:
                        reasons.setdefault((eid, label), []).append(
                            f"follows the total count rate at {label} (Spearman rho with Throughput {rho:.2f})")
            if eid in C.SUSPECT_ELEMENTS:
                reasons.setdefault((eid, label), []).append(C.SUSPECT_ELEMENTS[eid])
    labels = list(loaded.sheets)
    for i, va in enumerate(labels):
        for vb in labels[i + 1:]:
            shared = [e for e in loaded.sheets[va].elements if e in loaded.sheets[vb].elements
                      and np.isfinite(med.get((e, va), np.nan)) and np.isfinite(med.get((e, vb), np.nan))
                      and med[(e, va)] > 0]
            if len(shared) < R["min_shared_elements"]:
                continue
            ratio = {e: med[(e, vb)] / med[(e, va)] for e in shared}
            kva, kvb = loaded.sheets[va].energy_kv, loaded.sheets[vb].energy_kv

            def at_table(e, kv):
                """The voltage of the NIOZ/Avaatech table for this line: never doubtful by the ratio test (a light
                element gives far more counts at a low voltage; that is the physics, not an artefact)."""
                ref = C.VOLTAGE_TABLE.get(L.symbol(e)) if L.line_of(e) == "Ka" else None
                return ref is not None and round(float(kv)) == round(float(ref))
            for e in shared:
                typical = np.median([ratio[o] for o in shared if o != e])
                f = ratio[e] / typical
                if f > R["voltage_ratio_factor"] and not at_table(e, kvb):
                    reasons.setdefault((e, vb), []).append(
                        f"{f:.0f}x more counts at {vb} than expected from {va} (other elements: {typical:.2f}x)")
                elif f < 1 / R["voltage_ratio_factor"] and not at_table(e, kva):
                    reasons.setdefault((e, va), []).append(
                        f"{1 / f:.0f}x more counts at {va} than expected from {vb} (other elements: {typical:.2f}x)")
    return reasons


def _method_note(eid: str) -> str:
    """Known limits of the method and K/L line overlaps (information; nothing is removed)."""
    sym = L.symbol(eid)
    notes = [C.METHOD_NOTES.get(sym, "")]
    for k_el, l_els in C.KL_OVERLAPS:
        ls = [x.strip() for x in l_els.split(",")]
        if sym == k_el and L.line_of(eid) == "Ka":
            notes.append(f"Kα {L.energy(sym, 'Ka'):.3f} keV overlaps the Lα line of " + " and ".join(
                f"{x} ({L.energy(x, 'La'):.3f} keV)" for x in ls) + f" ({C.VOLTAGE_TABLE_SOURCE})")
        if sym in ls and (L.line_of(eid) == "La" or L.z(sym) > 56):
            notes.append(f"Lα {L.energy(sym, 'La'):.3f} keV overlaps {k_el} Kα ({L.energy(k_el, 'Ka'):.3f} keV) "
                         f"({C.VOLTAGE_TABLE_SOURCE})")
    return "; ".join(n for n in notes if n)


def voltage_choice(loaded: LoadedInput, masked: MaskResult, suspects: Optional[dict] = None,
                   overrides: Optional[dict] = None) -> pd.DataFrame:
    """Element x voltage table with median relative counting error.

    The voltage of the NIOZ/Avaatech table (config.VOLTAGE_TABLE) is the default whenever the element was
    read at that voltage; otherwise the voltage with the lowest error among the lines that are not doubtful
    (suspect_checks); when every voltage is doubtful the lowest error wins and the element keeps its SUSPECT
    note. The other voltages stay available in step 3.
    `overrides` {element: voltage label} replaces the suggestion (user choice);
    column `suggested` keeps the automatic pick.
    """
    suspects = suspect_checks(loaded, masked) if suspects is None else suspects
    rows = []
    for label, sh in loaded.sheets.items():
        fr = masked.frames[label]
        for eid, ec in sh.elements.items():
            a = numeric(fr[ec.area])
            e = numeric(fr[ec.error]) if ec.error else pd.Series(np.nan, index=fr.index)
            rel = (e / a.where(a > 0)).median() * 100
            rows.append({"element": eid, "voltage": label, "kV": sh.energy_kv,
                         "median_counts": float(a.median()), "median_rel_err_pct": float(rel),
                         "suspect": "; ".join(suspects.get((eid, label), []))})
    t = pd.DataFrame(rows)
    t["chosen"] = False
    t["lowest_error"] = False
    t["by_table"] = False
    for eid, g in t.groupby("element"):
        clean = g[g["suspect"] == ""]
        pick = clean if len(clean) else g
        best = pick["median_rel_err_pct"].fillna(np.inf).idxmin()
        t.loc[best, "lowest_error"] = True
        # the voltage of the NIOZ/Avaatech table for the element (whatever line the file gives) is the default
        # whenever the file has the element at that voltage with a usable error; a doubtful note stays visible
        kv = C.VOLTAGE_TABLE.get(L.symbol(eid))
        table_rows = g[(g["kV"].astype(float).round() == kv) & np.isfinite(g["median_rel_err_pct"])] if kv \
            else g.iloc[0:0]
        if len(table_rows):
            best = table_rows.index[0]
            t.loc[best, "by_table"] = True
        t.loc[best, "chosen"] = True
    t["suggested"] = t["chosen"]
    for eid, lab in (overrides or {}).items():
        rows = t["element"] == eid
        if (rows & (t["voltage"] == lab)).any():
            t.loc[rows, "chosen"] = t.loc[rows, "voltage"] == lab
    t["measured_at"] = t.groupby("element")["voltage"].transform(lambda s: ", ".join(s))
    return t.sort_values(["kV", "element"]).reset_index(drop=True)


def build_compiled(loaded: LoadedInput, masked: MaskResult, choice: pd.DataFrame,
                   depth: pd.DataFrame) -> tuple:
    """One row per position (section, ruler) with every element at its chosen voltage.

    `depth` has Section, Ruler_mm, Composite_mm and optionally Age. Returns
    (compiled counts, compiled errors, compiled chi2, per-voltage mask columns).
    """
    chosen = choice[choice["chosen"]].set_index("element")["voltage"].to_dict()
    pos_frames, area_parts, err_parts, chi_parts, mask_parts = [], [], [], [], []
    for label, sh in loaded.sheets.items():
        fr = masked.frames[label]
        fr = fr[fr[f"Mask_{label}"] != "RESCAN"]       # the measurement of a rescanned section not used
        k = _keyed(sh, fr)
        idx = pd.MultiIndex.from_frame(k)
        mask_parts.append(pd.Series(fr[f"Mask_{label}"].values, index=idx, name=f"Mask_{label}"))
        pos_frames.append(k)
        mine = [eid for eid, v in chosen.items() if v == label and eid in sh.elements]
        for eid in mine:
            ec = sh.elements[eid]
            area_parts.append(pd.Series(numeric(fr[ec.area]).values, index=idx, name=eid))
            err_parts.append(pd.Series(numeric(fr[ec.error]).values if ec.error else np.nan, index=idx, name=eid))
            chi_parts.append(pd.Series(numeric(fr[ec.chi2]).values if ec.chi2 else np.nan, index=idx, name=eid))
    allpos = pd.concat(pos_frames).drop_duplicates()
    index = pd.MultiIndex.from_frame(allpos)

    def assemble(parts):
        return pd.concat([p[~p.index.duplicated()].reindex(index) for p in parts], axis=1) if parts else pd.DataFrame(index=index)

    areas, errs, chis = assemble(area_parts), assemble(err_parts), assemble(chi_parts)
    masks = assemble(mask_parts).fillna("")
    d = depth.copy()
    d["Ruler_mm"] = d["Ruler_mm"].round(3)
    d = d.drop_duplicates(["Section", "Ruler_mm"]).set_index(["Section", "Ruler_mm"])
    meta = pd.DataFrame(index=index)
    meta["Composite_depth_cm"] = d["Composite_mm"].reindex(index).values / 10.0
    if "Age" in d:
        meta["Age"] = d["Age"].reindex(index).values
    order = meta["Composite_depth_cm"].sort_values(kind="stable").index
    return (meta.loc[order], areas.loc[order], errs.loc[order], chis.loc[order], masks.loc[order])


def replicate_rsd(loaded: LoadedInput, choice: pd.DataFrame, masked: MaskResult) -> pd.Series:
    """Median replicate RSD (%) per element at its chosen voltage; NaN without replicates."""
    chosen = choice[choice["chosen"]].set_index("element")["voltage"].to_dict()
    out = {}
    for eid, label in chosen.items():
        sh = loaded.sheets[label]
        reps = sh.replicates()
        if reps.empty or eid not in sh.elements:
            out[eid] = np.nan
            continue
        base = masked.frames[label]
        both = pd.concat([base, reps], sort=False)
        k = _keyed(sh, both)
        bad = masked.masked_keys.get(label, set())
        a = numeric(both[sh.elements[eid].area])
        df = pd.DataFrame({"key": list(zip(k["Section"], k["Ruler_mm"])), "a": a.values})
        reps_keys = set(zip(_keyed(sh, reps)["Section"], _keyed(sh, reps)["Ruler_mm"]))
        df = df[df["key"].isin(reps_keys) & ~df["key"].isin(bad)]
        g = df.groupby("key")["a"]
        rsd = (g.std(ddof=1) / g.mean().where(g.mean() > 0) * 100)
        out[eid] = float(rsd.median()) if rsd.notna().any() else np.nan
    return pd.Series(out)


def element_quality(areas: pd.DataFrame, errs: pd.DataFrame, chis: pd.DataFrame,
                    choice: pd.DataFrame, rsd: Optional[pd.Series] = None) -> pd.DataFrame:
    """Quality table of every element line, with status and a suggested exclusion code."""
    Q = C.QUALITY
    rows = []
    for eid in areas.columns:
        a, e = areas[eid], errs[eid]
        valid = a.notna()
        rel = float((e / a.where(a > 0)).median() * 100)
        nonpos = float((a[valid] <= 0).mean() * 100) if valid.any() else np.nan
        snr = float(a.std() / e.median()) if e.median() and np.isfinite(e.median()) and e.median() > 0 else np.nan
        sym = eid.split("_")[0]
        if rel <= Q["good_max_rel_err_pct"] and nonpos <= Q["good_max_nonpositive_pct"]:
            status = "Good"
        elif rel <= Q["marginal_max_rel_err_pct"] and nonpos <= Q["marginal_max_nonpositive_pct"]:
            status = "Marginal"
        else:
            status = "Reject"
        code, note = "", ""
        if sym in C.NOT_SEDIMENT_SYMBOLS:
            code, note = "NOT_SEDIMENT", C.EXCLUSION_CODES["NOT_SEDIMENT"]
        elif eid in C.OVERLAP_NOTES and (eid.split("_")[0] in areas.columns):
            code, note = "OVERLAP", C.OVERLAP_NOTES[eid]
        g = choice[choice["element"] == eid]
        sus = "; ".join(x for x in g.loc[g["chosen"], "suspect"] if x) if "suspect" in g else ""
        if code:
            pass
        elif sus:
            code, note = "SUSPECT", sus
        elif eid in C.DEFAULT_EXCLUDED:
            code, note = "LAB_DEFAULT", C.DEFAULT_EXCLUDED[eid]
        elif status == "Reject":
            code, note = "QUALITY", f"median relative error {rel:.1f}%, counts <= 0 {nonpos:.1f}%"
        unchosen_bad = g[~g["chosen"] & (g["suspect"] != "")] if "suspect" in g else g.iloc[0:0]
        user_pick = g[g["chosen"] & ~g["suggested"]] if "suggested" in g else g.iloc[0:0]
        switched = "; ".join(f"read at {', '.join(g.loc[g['chosen'], 'voltage'])} because {r_['voltage']} is doubtful: "
                             f"{r_['suspect']}" for _, r_ in unchosen_bad.iterrows() if not len(user_pick))
        tab = g[g["chosen"] & g["by_table"] & ~g["lowest_error"]] if "by_table" in g else g.iloc[0:0]
        if len(tab) and not len(user_pick) and len(g) > 1:
            low = g.loc[g["lowest_error"], "voltage"].iloc[0]
            switched = "; ".join(filter(None, [switched, f"read at {tab['voltage'].iloc[0]} as in the "
                                               f"{C.VOLTAGE_TABLE_SOURCE} (lowest counting error at {low})"]))
        if len(user_pick):
            switched = (f"read at {user_pick['voltage'].iloc[0]}: chosen by the user "
                        f"(suggested {', '.join(g.loc[g['suggested'], 'voltage'])})")
        rows.append({
            "Z": L.z(eid), "line": L.label(eid), "method_note": _method_note(eid),
            "voltage_note": switched,
            "element": eid, "voltage": ", ".join(g.loc[g["chosen"], "voltage"]),
            "measured_at": g["measured_at"].iloc[0] if len(g) else "",
            "n_values": int(valid.sum()), "median_counts": float(a.median()),
            "median_rel_err_pct": rel, "pct_counts_le0": nonpos, "signal_to_noise": snr,
            "median_chi2": float(chis[eid].median()), "replicate_rsd_pct": float(rsd.get(eid, np.nan)) if rsd is not None else np.nan,
            "status": status, "suggested_code": code, "note": note,
            "in_pool_default": code == "" and status == "Good",
        })
    # the unchosen voltage of an element measured twice
    for _, r in choice[~choice["chosen"]].iterrows():
        rows.append({"Z": L.z(r["element"]), "line": L.label(r["element"]), "method_note": "",
                     "voltage_note": "", "element": f"{r['element']} ({r['voltage']})", "voltage": r["voltage"],
                     "measured_at": r["measured_at"], "n_values": np.nan, "median_counts": r["median_counts"],
                     "median_rel_err_pct": r["median_rel_err_pct"], "pct_counts_le0": np.nan,
                     "signal_to_noise": np.nan, "median_chi2": np.nan, "replicate_rsd_pct": np.nan,
                     "status": "", "suggested_code": "DUPLICATE",
                     "note": C.EXCLUSION_CODES["DUPLICATE"] + (f"; this voltage is doubtful: {r['suspect']}"
                                                                if r.get("suspect") else ""),
                     "in_pool_default": False})
    out = pd.DataFrame(rows)
    out["_dup"] = out["suggested_code"].eq("DUPLICATE")
    out = out.sort_values(["Z", "_dup", "element"], kind="stable").drop(columns="_dup")
    return out.reset_index(drop=True)


@dataclass
class PoolResult:
    pool: list
    zero_rule: str
    pca_input: pd.DataFrame          # counts after the zero rule, complete cases, with depth/age
    clr: pd.DataFrame                # CLR of pca_input's elements, same index, with depth/age
    n_positions: int
    n_left_out: int
    left_out_by_element: pd.Series = field(default=None)


def apply_zero_rule(areas: pd.DataFrame, pool: list, rule: str) -> pd.DataFrame:
    if rule not in ZERO_RULES:
        raise ValueError(f"zero rule must be one of {ZERO_RULES}")
    x = areas[pool].copy()
    for c in pool:
        bad = x[c] <= 0
        if rule == "drop":
            x.loc[bad, c] = np.nan
        else:
            pos = x[c][x[c] > 0]
            x.loc[bad, c] = 0.5 * pos.min() if len(pos) else np.nan
    return x


def clr(x: pd.DataFrame) -> pd.DataFrame:
    lv = np.log(x.to_numpy(float))
    return pd.DataFrame(lv - lv.mean(axis=1, keepdims=True), index=x.index, columns=x.columns)


def build_pca_input(meta: pd.DataFrame, areas: pd.DataFrame, pool: list, rule: str = "drop") -> PoolResult:
    if len(pool) < 3:
        raise ValueError("The pool needs at least 3 elements")
    x = apply_zero_rule(areas, pool, rule)
    complete = x.notna().all(axis=1)
    left_by = x.isna().sum().sort_values(ascending=False)
    xin = x[complete]
    c = clr(xin)
    pin = pd.concat([meta.loc[xin.index], xin], axis=1)
    cin = pd.concat([meta.loc[xin.index], c], axis=1)
    return PoolResult(pool=list(pool), zero_rule=rule, pca_input=pin, clr=cin,
                      n_positions=len(x), n_left_out=int((~complete).sum()), left_out_by_element=left_by)
