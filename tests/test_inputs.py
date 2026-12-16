"""
Fonte: LAM+ Core Explorer 0.5.5 — tests of the accepted input workbooks (simple tables and other laboratories).
Obtido em: synthetic workbooks written by the tests (no real data in the repository).
Reproduzir: python -m pytest tests/test_inputs.py -q
"""
import numpy as np
import pandas as pd
import pytest

from conftest import DATA  # noqa: F401  (puts src on the path)
from core_explorer.analysis import Analysis, RunParams
from core_explorer.io import POS_COL, parse_simple_columns, read_workbook, section_key

RNG = np.random.default_rng(7)
ELEMS10 = ["Al", "Si", "K", "Ca", "Ti", "Fe"]
ELEMS30 = ["Fe", "Rb", "Sr", "Zr", "Br"]


def _counts(n, base):
    trend = np.sin(np.linspace(0, 6, n))
    return np.round(base * (1.2 + 0.4 * trend + 0.05 * RNG.standard_normal(n)))


def _write(path, sheets: dict):
    with pd.ExcelWriter(path) as xw:
        for name, df in sheets.items():
            df.to_excel(xw, sheet_name=name, index=False)
    return path


def _simple_frame(depth_header, n=300, elements=ELEMS10, style="bare", age=False):
    depth = np.round(np.arange(n) * 0.01 + 0.04, 2)
    data = {depth_header: depth} if depth_header else {}
    if age:
        data["Age (ka)"] = np.round(depth * 12.5, 3)
    for i, e in enumerate(elements):
        col = {"bare": e, "avg": f"Média de {e}-Ka Area", "area": f"{e}-Ka Area"}[style]
        data[col] = _counts(n, 2000 + 500 * i)
    return pd.DataFrame(data)


def _run(path, tmp_path, **kw):
    an = Analysis(RunParams(input_path=str(path), core="TEST-IN", output_root=str(tmp_path), **kw))
    return an, an.run_all()


def test_lenient_element_names():
    cols = ["Depth (cm)", "Fe", "Média de Mn-Ka Area", "Y -Ka", "Rh-Ka-Inc Area", "Pb-La", "Ti (cps)", "Notes", "Xx"]
    assert list(parse_simple_columns(cols)) == ["Fe", "Mn", "Y", "Rh_Ka_Inc", "Pb_La", "Ti"]


def test_lab_section_names():
    assert section_key("MD23-3677Q-sec1") == "sec1"
    assert section_key("DGL-1914_sec12.1") == "sec12.1"
    assert section_key("dgl_1913_T3_S3A_4760 - 5680mm") == "T3-S3A"


def test_simple_depth_two_voltage_sheets(tmp_path):
    """Depth + counts, one sheet per voltage; headers disagree on the unit (as in a real workbook)."""
    f = _write(tmp_path / "simple.xlsx", {"10kv": _simple_frame("Depth (cm)"),
                                          "30kv": _simple_frame("Depth (m)", elements=ELEMS30, style="avg")})
    lo = read_workbook(f)
    assert lo.layout == "simple" and lo.edited and not lo.has_file_age
    assert list(lo.sheets) == ["10kV", "30kV"] and lo.voltage_known
    assert {sh.file_depth_unit for sh in lo.sheets.values()} == {"m"}          # step of 1 cm wins
    assert any("different units" in t for _, t in lo.notes)
    an, r = _run(f, tmp_path)
    assert an.p.depth_method == "file" and an.p.edge_trim_cm == 0
    assert np.isclose(an.pos["Composite_mm"].min(), 40) and np.isclose(an.pos["Composite_mm"].max(), 3030)
    assert an.mres.choice == "none" and 3 in an.done and len(an.pool) >= 4
    x = pd.read_excel(r["workbook"], sheet_name=None, nrows=1)
    assert "Section_Depths" not in x
    for s in x:
        cols = [str(c) for c in x[s].columns]
        assert POS_COL not in cols and not any("est. error" in c for c in cols)


def test_simple_one_sheet_unknown_voltage(tmp_path):
    """One sheet with every element and no voltage anywhere."""
    df = _simple_frame("Profundidade (cm)", elements=ELEMS10 + ["Rb", "Sr", "Zr"])
    df["Profundidade (cm)"] = np.round(df["Profundidade (cm)"] * 100, 1)
    f = _write(tmp_path / "one.xlsx", {"Dados": df})
    lo = read_workbook(f)
    assert list(lo.sheets) == ["Dados"] and not lo.voltage_known
    an, _ = _run(f, tmp_path)
    assert set(an.pool) <= set(ELEMS10 + ["Rb", "Sr", "Zr"])
    assert any("No information on the voltage" in i["message"] for i in an.ses.issues)


def test_simple_age_only(tmp_path):
    df = _simple_frame(None, age=True)
    f = _write(tmp_path / "age.xlsx", {"10kV": df})
    lo = read_workbook(f)
    assert lo.layout == "simple" and not lo.edited and lo.has_file_age and lo.record_axis == "age"
    an, _ = _run(f, tmp_path)
    assert an.age_model is not None
    assert np.isclose(np.nanmax(an.pos["Age"]), df["Age (ka)"].max(), rtol=1e-6)
    assert an.pos["Composite_mm"].is_monotonic_increasing


def test_simple_depth_and_age_decreasing_rows(tmp_path):
    df = _simple_frame("Depth (cm)", age=True)
    df = pd.concat([df.iloc[150:], df.iloc[:150]])                    # rows out of order
    f = _write(tmp_path / "both.xlsx", {"10kV": df})
    lo = read_workbook(f)
    assert lo.edited and lo.has_file_age
    assert any("goes back" in t for _, t in lo.notes)
    an, _ = _run(f, tmp_path)
    assert an.age_model is not None and 4 in an.done


def _lsce_sheet(kv, sections=3, n=60, empty=False, rep_col=True):
    rows = []
    comp = 1.0
    for s in range(1, sections + 1):
        for i in range(n):
            r = {"Core  Depth (cm)": comp, "Comment": "", "Spectrum": f"TESTCORE-sec{s}", "CoreID": 0,
                 "SectionID": 0, "CoreDepth": 5.0 + 10 * i, "DateID": f"2024-01-{10 + (sections - s):02d}",
                 "Replicate Nr Count": "Rep0"}
            for j, e in enumerate(ELEMS10 if kv == 10 else ELEMS30):
                a = 0.0 if empty else float(_counts(1, 2000 + 300 * j)[0])
                r[f"{e}-Ka Area"] = a
                r[f"{e}-Ka AreaStd"] = 0.0 if empty else np.sqrt(abs(a)) + 5
            rows.append(r)
            if i % 10 == 9 and not empty:                                # Rep1 and Rep2 right after the Rep0
                for k in (1, 2):
                    rr = dict(r, **{"Replicate Nr Count": f"Rep{k}"})
                    for e in (ELEMS10 if kv == 10 else ELEMS30):
                        rr[f"{e}-Ka Area"] = r[f"{e}-Ka Area"] * (1 + 0.02 * RNG.standard_normal())
                    rows.append(rr)
            comp += 1.0
        rows.append({k: np.nan for k in rows[-1]})                       # blank row between sections
        comp += 4.0
    df = pd.DataFrame(rows)
    return df if rep_col else df.drop(columns="Replicate Nr Count")


def test_other_lab_workbook(tmp_path):
    """LSCE layout: extra sheets, composite column first, section ruler restarting, secN names, empty 50 kV."""
    f = _write(tmp_path / "lsce.xlsx", {"RATIOS": pd.DataFrame({"a": [1, 2]}), "10 kV": _lsce_sheet(10),
                                        "30 kV": _lsce_sheet(30), "50 kV": _lsce_sheet(50, empty=True)})
    lo = read_workbook(f)
    assert lo.layout == "avaatech" and lo.edited and list(lo.sheets) == ["10kV", "30kV"]
    sh = lo.sheets["10kV"]
    assert sh.file_depth_col == "Core  Depth (cm)" and sh.depth_col == "CoreDepth" and sh.file_depth_unit == "cm"
    assert "50 kV" in lo.skipped_sheets and "RATIOS" in lo.skipped_sheets
    an, _ = _run(f, tmp_path, depth_method="file")
    t = an.table.set_index("Section")
    assert list(an.table["Section"]) == ["sec1", "sec2", "sec3"]
    # measured last-to-first by date: the scan order follows DateID, not the file
    assert list(t.loc[["sec1", "sec2", "sec3"], "Scan"]) == [3, 2, 1]
    assert (t["Source"] == "composite column").all()
    assert np.isclose(an.pos["Composite_mm"].min(), 10) and np.isclose(an.pos["Composite_mm"].max(), 1880)
    assert 4 in an.done
    # replicates of the file: counted, used for the RSD and the replicate scaling
    assert lo.other_lab and lo.replicate_summary() == "18 positions measured 3 times (Rep1, Rep2)"
    assert any(i["message"].startswith("Replicates in the file: 18 positions") for i in an.ses.issues)
    assert an.rsd.notna().sum() >= 5 and (an.rsd.dropna() < 10).all()


def test_other_lab_replicates_without_column(tmp_path):
    """No 'Replicate Nr Count' column: repeated positions right after a measurement are taken as replicates."""
    f = _write(tmp_path / "lsce_norep.xlsx", {"10 kV": _lsce_sheet(10, rep_col=False),
                                              "30 kV": _lsce_sheet(30, rep_col=False)})
    lo = read_workbook(f)
    assert all(sh.replicates_detected for sh in lo.sheets.values())
    assert lo.replicate_summary() == "18 positions measured 3 times (Rep1, Rep2)"
    assert len(lo.sheets["10kV"].measurements()) == 180
    an, r = _run(f, tmp_path, depth_method="file", pca_scaling="replicate")
    assert not an.check["issue"].str.contains("uplicat").any()
    assert an.rsd.notna().sum() >= 5
    x = pd.read_excel(r["workbook"], sheet_name=None, nrows=1)
    for s_ in x:
        assert not any("[detected]" in str(c) for c in x[s_].columns)
