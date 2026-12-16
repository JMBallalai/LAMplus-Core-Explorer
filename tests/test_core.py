"""Unit and end-to-end tests of Phase A (steps 0-5).

Data: the synthetic example workbooks shipped with lamplus-Avaatech-QC
(tests/data/example_*_QC.xlsx), no real core data.
"""
import numpy as np
import openpyxl
import pandas as pd
import pytest
from conftest import DATA

from core_explorer import config as C
from core_explorer import masking as M
from core_explorer import pool as P
from core_explorer import sections as S
from core_explorer.integrity import has_blocking, run_integrity_check
from core_explorer.io import parse_element_columns, read_workbook, section_key
from core_explorer.pipeline import RunParams, run_phase_a


def test_section_key():
    assert section_key("dgl_1913_T3_S3A_4760 - 5680mm") == "T3-S3A"
    assert section_key("no section here") == "no section here"


def test_parse_element_columns():
    cols = ["Fe-Ka Area", "Fe-Ka AreaStd", "Fe-Ka Chi2", "K -Ka Area", "K -Ka AreaStd",
            "Ba-La Area", "Ba-La AreaStd ", "Rh-Ka-Coh Area", "Rh-Ka-Coh AreaStd"]
    el = parse_element_columns(cols)
    assert {"Fe", "K", "Ba_La", "Rh_Ka_Coh"} <= set(el)
    assert el["Ba_La"].error == "Ba-La AreaStd "


def test_clr_rows_sum_to_zero():
    x = pd.DataFrame(np.random.default_rng(0).uniform(1, 100, (50, 5)), columns=list("ABCDE"))
    assert np.allclose(P.clr(x).sum(axis=1), 0)


def test_composite_depth_top_base_scales_to_interval():
    pos = pd.DataFrame({"Section": ["A"] * 3 + ["B"] * 3, "Ruler_mm": [0, 450, 900, 0, 450, 900.0]})
    table = pd.DataFrame({"Order": [1, 2], "Section": ["A", "B"], "Top_mm": [0, 1000.0], "Base_mm": [1000, 1900.0],
                          "First_mm": np.nan, "Last_mm": np.nan, "Ruler_min_mm": [0, 0.0], "Ruler_max_mm": [900, 900.0], "Step_mm": [450, 450.0]})
    d = S.composite_depth(pos, table, "top_base")
    assert d.is_monotonic_increasing
    assert d.iloc[3] == pytest.approx(1000)


@pytest.mark.parametrize("name", ["example_single_energy_QC.xlsx", "example_three_energies_QC.xlsx"])
def test_masking_blanks_cells_and_keeps_rows(name):
    L = read_workbook(DATA / name)
    assert L.mode == "QC"
    assert not has_blocking(run_integrity_check(L))
    m = M.apply_qc_mask(L, "QF2+QF3")
    for label, sh in L.sheets.items():
        meas = sh.measurements()
        fr = m.frames[label]
        assert len(fr) == len(meas)                       # rows never removed
        flagged = meas[C.QF_COL].astype(str).str.strip().isin(["QF2", "QF3"])
        area_cols = [ec.area for ec in sh.elements.values()]
        assert fr.loc[flagged.to_numpy(), area_cols].isna().all().all()
        assert (fr.loc[flagged.to_numpy(), f"Mask_{label}"] != "").all()
        # the raw frame is untouched
        assert meas.loc[flagged, area_cols].notna().any().any() or not flagged.any()


def test_phase_a_end_to_end(tmp_path):
    p = RunParams(input_path=str(DATA / "example_three_energies_QC.xlsx"), core="TEST-1",
                  output_root=str(tmp_path), layout="ai_python")
    out = run_phase_a(p)
    run = out["run_dir"]
    assert "XRF-CS/TEST-1/analises/core_explorer_" in run.as_posix()
    wb = openpyxl.load_workbook(out["workbook"], read_only=True)
    assert wb.sheetnames == ["README", "Charts", "Section_Depths", "10kV (QF2+QF3 masked)", "30kV (QF2+QF3 masked)",
                             "50kV (QF2+QF3 masked)", "Compiled", "CLR",
                             "Ln_Ratios", "PCA_Input", "PCA_Results", "PCA_Scores", "_ChartData"]
    assert wb["_ChartData"].sheet_state == "hidden"
    clr_head = [c.value for c in next(wb["CLR"].iter_rows(max_row=1))]
    assert "Composite depth (cm)" in clr_head and all(h.startswith("clr(") for h in clr_head[3:])
    first_ratio = next(wb["Ln_Ratios"].iter_rows(min_row=2, max_row=2))[3].value
    assert str(first_ratio).startswith("=IF(") and "LN(Compiled!" in str(first_ratio)
    pngs = sorted((run / "figures").glob("*.png"))
    assert len(pngs) >= 10 and any(".summary." in f.name for f in pngs)
    assert all(f.name.startswith(out["workbook"].stem + "-") for f in pngs)
    assert (run / "notas.md").exists() and (run / "session.json").exists()
    assert list(run.glob("*_activity-log.txt"))
    # CLR rows of the PCA input sum to zero; ratios are pool-independent
    clr = out["pool_result"].clr[out["pool"]]
    assert np.allclose(clr.sum(axis=1), 0, atol=1e-9)
    # LAM+ default exclusions and doubtful lines stay out of the pool
    assert not {"Cl", "Co", "Cu", "Ag", "Te"} & set(out["pool"])
    # input file not modified
    assert read_workbook(DATA / "example_three_energies_QC.xlsx").md5 == out["loaded"].md5


def test_suspect_checks_flag_count_rate_and_voltage_inconsistency():
    """A line that follows Throughput and is inflated at one voltage is doubtful and not chosen there."""
    L = read_workbook(DATA / "example_three_energies_QC.xlsx")
    m = M.no_mask(L)
    sh = L.sheets["50kV"]
    fr = m.frames["50kV"]
    tp = next(c for c in fr.columns if str(c).strip().lower() == "throughput")
    fr[sh.elements["Zr"].area] = pd.to_numeric(fr[tp], errors="coerce") * 50.0   # Zr now tracks count rate, 50x inflated
    s = P.suspect_checks(L, m)
    assert ("Zr", "50kV") in s
    ch = P.voltage_choice(L, m, s)
    assert ch[(ch["element"] == "Zr") & ch["chosen"]]["voltage"].iloc[0] != "50kV"
    assert ("Ag", "50kV") in s                   # listed in config.SUSPECT_ELEMENTS


def test_section_flags_keep_resolution():
    L = read_workbook(DATA / "example_three_energies_QC.xlsx")
    t = S.suggest_section_table(L)
    user = pd.DataFrame({"Section": [t["Section"].iloc[0]], "Top_mm": [1000.0], "Base_mm": [1800.0]})
    t2 = S.apply_user_table(t, user, "test report")
    r = t2.iloc[0]
    assert r["Flags"] != "" and "set from test report" in r["Resolution"]
