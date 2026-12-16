"""Step-by-step analysis, the refine-pool loop and the interface (Streamlit AppTest).

Fonte do dado: tests/data/example_three_energies_QC.xlsx (synthetic QC output).
Obtido em: shipped with the repository.
Reproduzir: python -m pytest -q tests
"""

import openpyxl
import pytest

from conftest import DATA, ROOT
from core_explorer.analysis import NOT_OFFERED, Analysis, RunParams

EXAMPLE = str(DATA / "example_three_energies_QC.xlsx")


@pytest.fixture()
def an(tmp_path):
    a = Analysis(RunParams(input_path=EXAMPLE, core="TEST-1", output_root=str(tmp_path)))
    assert a.step0()
    a.step1()
    a.step2()
    a.step3_candidates()
    return a


def test_pool_options(an):
    t = an.element_table()
    suggested, sensible = set(an.suggested_pool()), set(an.sensible_pool())
    assert suggested <= sensible
    codes = dict(zip(t["element"], t["suggested_code"]))
    # "include all" leaves out instrument lines, overlapped and doubtful lines, and the lab default exclusions
    assert not any(codes[e] in NOT_OFFERED | {"SUSPECT", "LAB_DEFAULT"} for e in sensible)
    assert not ({"Na", "Mg", "Cl", "Co", "Cu", "Ag", "Te"} & sensible)
    every = set(an.all_pool())
    assert sensible <= every and not any(e.startswith(("Rh", "Ar")) for e in every)
    assert list(t["Z"]) == sorted(t["Z"])                      # atomic-number order
    assert not any(e.startswith(("Rh", "Ar")) for e in sensible)


def test_refine_loop_and_user_voltage(an, tmp_path):
    an.step3_pool()
    an.step4()
    v1 = list(an.pool)
    t = an.element_table()
    multi = t[t["voltages"].map(len) > 1].iloc[0]
    other = [v for v in multi["voltages"] if v != multi["voltage"]][0]
    extra = next(e for e in an.sensible_pool() if e not in v1) if set(an.sensible_pool()) - set(v1) else None
    an.step3_candidates({multi["element"]: other})
    pool = v1 + ([extra] if extra else [])
    an.step3_pool(pool)
    an.step4()
    assert an.ses.pool_version == 2
    assert [h["version"] for h in an.history] == [1, 2]
    q = an.quality.set_index("element")
    assert q.loc[multi["element"], "voltage"] == other
    assert "chosen by the user" in q.loc[multi["element"], "voltage_note"]
    if extra:
        assert an.history[-1]["added"] == [extra]
        assert any("added to the pool by the user" in i["message"] for i in an.ses.issues)
    out = an.export()
    assert out["workbook"].name.endswith("_pool-v2.xlsx")
    ws = openpyxl.load_workbook(out["workbook"], read_only=True)["README"]
    text = " ".join(str(c) for row in ws.iter_rows(values_only=True) for c in row if c)
    assert "POOL VERSIONS OF THIS SESSION" in text and "pool v1" in text and "pool v2" in text
    assert "Bertrand" in text and text.index("SHEETS IN THIS WORKBOOK") < text.index("1 · INPUT")


def test_invert_axes_figure(an):
    an.step3_pool()
    an.step4()
    figs = {f[0]: f for f in an.figures()}
    fig = figs["Fig 3.1"][4]("Figure 3.1", orient="horizontal")
    assert len(fig.axes) >= len(an.pool)


def test_interface_runs_to_export(tmp_path, monkeypatch):
    monkeypatch.setenv("LAMPLUS_CE_PREFS", str(tmp_path / "prefs.json"))
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(ROOT / "src" / "core_explorer" / "app.py"), default_timeout=300)
    at.run()

    def press(label):
        hits = [b for b in at.button if b.label == label] or [b for b in at.button if b.label.startswith(label)]
        assert hits, (label, [b.label for b in at.button])
        hits[0].click().run()
        assert not at.exception, [e.value for e in at.exception]

    at.text_input(key="path_in").set_value(EXAMPLE)
    at.text_input(key="core").set_value("TEST-1")
    press("Load and check")
    press("Build composite depth")
    press("Apply mask")
    assert sum(c.value for c in at.checkbox) >= 3
    press("Include all reliable")
    press("Run CLR PCA")
    assert at.session_state["step"] == 4
    assert at.button(key="nav7").disabled                         # one version only
    press("Refine pool")
    press("Suggested")
    press("Run CLR PCA")
    assert not at.button(key="nav7").disabled
    at.button(key="nav7").click().run()
    assert not at.exception, [e.value for e in at.exception]
    at.session_state["out_root"] = str(tmp_path)
    press("Save the selection")
    saved = list(tmp_path.rglob("compare_v1-v2_*"))
    assert saved and list(saved[0].rglob("*.png")) and list(saved[0].glob("*.xlsx"))
    assert list(saved[0].rglob("*72.biplots.png"))                 # biplots side by side
    at.button(key="nav6").click().run()
    assert not at.exception
    at.session_state["x_kind"] = "PCs"
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    at.session_state["x_versions"] = [1, 2]
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    at.button(key="x_save").click().run()
    assert not at.exception
    ex = list(tmp_path.rglob("exploration_*"))
    assert ex and list(ex[0].glob("*pcs*.png")) and list(ex[0].glob("*.xlsx"))
    at.button(key="nav5").click().run()
    at.text_input(key="out_root").set_value(str(tmp_path)).run()
    press("Write the selection")
    assert list(tmp_path.rglob("*.xlsx")) and (tmp_path / "prefs.json").exists()


def _rescan_copy(tmp_path):
    import pandas as pd
    xl = pd.read_excel(EXAMPLE, sheet_name=None)
    out = tmp_path / "rescan.xlsx"
    with pd.ExcelWriter(out) as w:
        for name, df in xl.items():
            col = next((c for c in df.columns if "Spectrum" in str(c)), None)
            if col is not None:
                sec = df[col].astype(str).iloc[0]
                df = pd.concat([df, df[df[col].astype(str) == sec]], ignore_index=True)
            df.to_excel(w, sheet_name=name, index=False)
    return str(out)


def test_rescan_detected_and_masked(tmp_path):
    a = Analysis(RunParams(input_path=_rescan_copy(tmp_path), core="R", output_root=str(tmp_path)))
    assert a.step0()
    assert any("measured 2 times" in i["message"] for i in a.ses.issues)
    a.step1()
    row = a.table[a.table["Scans"] > 1].iloc[0]
    assert row["Use"] == "latest" and "measured 2 times" in row["Flags"]
    a.step2()
    masks = [v for lab in a.labels for v in a.mres.frames[lab][f"Mask_{lab}"]]
    assert "RESCAN" in masks
    a.step3_candidates()
    assert not a.meta.index.duplicated().any()              # one row per position in Compiled


def test_age_model_monte_carlo(tmp_path):
    import pandas as pd
    from core_explorer import agemodel as AM
    f = tmp_path / "age.csv"
    pd.DataFrame({"depth": [0, 30, 60, 90], "age": [0, 5, 12, 20], "uncertainty": [0, 0.5, "", ""],
                  "type": ["top", "14C", "LR04", "LR04"]}).to_csv(f, index=False)
    a = Analysis(RunParams(input_path=EXAMPLE, core="T", output_root=str(tmp_path), age_model_path=str(f),
                           age_type_sigma={"LR04": 2.0}))
    a.step0()
    a.step1()
    am = a.age_model
    assert am.method == "monte_carlo" and len(am.draws) == AM.N_DRAWS
    assert (am.points.loc[am.points["type"] == "LR04", "sigma"] == 2.0).all()
    assert {"Age p2.5", "Age p97.5"} <= set(a.age_cols)
    a.step2(); a.step3_candidates(); a.step3_pool(); a.step4()
    labels = [f[0] for f in a.figures()]
    assert labels.index("Fig 5.2") < labels.index("Fig 5.3")
    assert [f[1] for f in a.figures() if f[0] == "Fig 5.2"] == ["clr-age"]
    assert a.age_bands(a.rat, a.meta["Composite_depth_cm"])
    out = a.export()
    wb = openpyxl.load_workbook(next(out["run_dir"].glob("*age-model.xlsx")), read_only=True)
    assert wb.sheetnames == ["README", "Tie_Points", "Grid_0.5cm", "XRF_Resolution"]
    assert out["run_dir"].name.startswith("pool-v1_")


def test_compare_versions_figures(an):
    from core_explorer import figures as F
    an.step3_pool()
    an.step4()
    an.p.pca_scaling = "covariance"
    an.step3_candidates()
    an.step3_pool()
    an.step4()
    ha, hb = an.history
    assert ha["settings"]["PCA scaling"] != hb["settings"]["PCA scaling"]
    assert ha["settings"]["Pool"] == hb["settings"]["Pool"]
    for fn in (F.compare_pools_figure, F.loading_diff_figure, F.clr_compare_figure, F.age_compare_figure):
        fig = fn(ha, hb, info=an.info, kicker="Figure 7.x")
        assert fig.axes


def test_translations_templates_and_html():
    from core_explorer import i18n as I
    from core_explorer.translations import TR
    for k, (pt, es) in TR.items():                     # every placeholder kept in both languages
        import re
        names = set(re.findall(r"\{(\w+)\}", k))
        assert set(re.findall(r"\{(\w+)\}", pt)) == names, k
        assert set(re.findall(r"\{(\w+)\}", es)) == names, k
    assert I.t("Running for 12 s", "pt") == "Rodando há 12 s"
    assert I.t("3  ·  Element pool", "es") == "3  ·  Pool de elementos"
    assert I.t("Read as tie points: 7 rows, 0.0-6100.0 cm.", "pt").startswith("Lido como pontos de amarração")
    assert I.t("no translation here", "pt") == "no translation here"
    I_lang = I.lang
    I.lang = lambda: "pt"
    try:
        h = I.t_html('<div class="lam-section">Steps</div><div><span>Read <b>X.xlsx</b>: 3 voltages, QC workbook.</span></div>')
        assert "Etapas" in h and "Lido <b>X.xlsx</b>: 3 voltagens" in h
    finally:
        I.lang = I_lang


def test_interface_in_portuguese_and_biplot_axes(tmp_path):
    import os
    from streamlit.testing.v1 import AppTest
    os.environ["LAMPLUS_CE_PREFS"] = str(tmp_path / "prefs.json")
    at = AppTest.from_file(str(ROOT / "src" / "core_explorer" / "app.py"), default_timeout=300)
    at.run()
    at.session_state["lang"] = "pt"
    at.run()
    assert any(b.label.startswith("Carregar e verificar") for b in at.button)
    at.text_input(key="path_in").set_value(str(DATA / "example_three_energies_QC.xlsx"))
    at.text_input(key="core").set_value("T")
    for label in ["Carregar e verificar", "Montar a profundidade composta", "Aplicar a máscara", "Rodar CLR PCA"]:
        hit = [b for b in at.button if b.label.startswith(label)]
        assert hit, (label, [b.label for b in at.button])
        hit[0].click().run()
        assert not at.exception, [e.value for e in at.exception]
    an = at.session_state["an"]
    assert {"Data_top_cm", "Data_base_cm"} <= set(an.table.columns)
    assert an.table["Data_base_cm"].gt(an.table["Data_top_cm"]).all()
    an.p.biplot_pcs = (0, 2) if an.vt.shape[0] > 2 else (0, 1)
    figs = {f[0]: f for f in an.figures()}
    assert figs["Fig 4.1"][2].startswith("CLR PCA biplot PC1-PC")
    figs["Fig 4.1"][4]("Figure 4.1")


def _edited_copy(tmp_path):
    """The example QC workbook edited by hand: QF2/QF3 rows removed, composite depth and age columns added."""
    import pandas as pd
    xl = pd.read_excel(EXAMPLE, sheet_name=None)
    out = tmp_path / "edited.xlsx"
    with pd.ExcelWriter(out) as w:
        for name, df in xl.items():
            if "QualityFlag" in df.columns and name.endswith("kV"):
                df = df[~df["QualityFlag"].isin(["QF2", "QF3"])].copy()
                df["Composite depth (cm)"] = df["X Position-mm"] / 10 + 100.0
                df["Age (ka)"] = df["Composite depth (cm)"] * 2.0
            df.to_excel(w, sheet_name=name, index=False)
    return str(out)


def test_hand_edited_workbook(tmp_path):
    src = _edited_copy(tmp_path)
    a = Analysis(RunParams(input_path=src, core="TEST-ED", output_root=str(tmp_path), depth_method="file"))
    assert a.step0()
    assert a.loaded.edited and a.loaded.has_file_age and "edited" in a.loaded.kind
    a.step1()
    a.step2()
    a.step3_candidates()
    d = a.meta["Composite_depth_cm"]
    assert abs(d.min() - (100 + 14.03)) < 0.01             # depth taken from the file, not rebuilt
    assert a.age_model is not None and abs(a.meta["Age"].iloc[0] - 2 * d.iloc[0]) < 0.01
    a.step3_pool()
    a.step4()
    out = a.export_versions({a.ses.pool_version: {"workbook": True, "figures": ["Fig 4.2"]}})
    run = out[0]["run_dir"]
    assert list(run.glob("*.xlsx")) and len(list((run / "figures").glob("*.png"))) == 1


def test_blanked_flags_and_real_depth(tmp_path):
    """DGL-1905 style: QF2/QF3 values emptied (rows kept), 'Real depth (m)' and 'Age (ka)' interpolated by hand."""
    import numpy as np
    import pandas as pd
    xl = pd.read_excel(EXAMPLE, sheet_name=None)
    out = tmp_path / "blanked.xlsx"
    with pd.ExcelWriter(out) as w:
        for name, df in xl.items():
            if "QualityFlag" in df.columns and name.endswith("kV"):
                df = df.copy()
                bad = df["QualityFlag"].isin(["QF2", "QF3"])
                areas = [c for c in df.columns if str(c).strip().endswith(" Area")]
                df.loc[bad, areas] = np.nan
                df.insert(4, "Real depth (m)", df["X Position-mm"] / 1000 + 1.0)
                df.insert(5, "Age (ka)", df["Real depth (m)"] * 15.0)
            df.to_excel(w, sheet_name=name, index=False)
    a = Analysis(RunParams(input_path=str(out), core="TEST-BL", output_root=str(tmp_path), depth_method="file"))
    assert a.step0()
    assert a.loaded.edited and a.loaded.has_file_age
    rem = a.removed_in_file()
    assert sum(b for _, b in rem.values()) > 0 and all(b <= n for n, b in rem.values())
    prev = a.file_age_preview()
    assert prev is not None and abs(prev.points["age"].iloc[0] - prev.points["depth_cm"].iloc[0] * 0.15) < 1e-6
    a.step1()
    a.step2()
    a.step3_candidates()
    assert abs(a.meta["Age"].iloc[0] - a.meta["Composite_depth_cm"].iloc[0] * 0.15) < 1e-6     # exact, as given
    figs = {f[0]: f for f in a.figures()}
    assert "Fig 1.2" in figs


def test_video_button_and_tutorial_files(tmp_path, monkeypatch):
    """The green bar has a Video button; PT gets the Portuguese video, EN and ES the English one; the dialog opens
    even when the file is missing (it then says where it should be)."""
    from streamlit.testing.v1 import AppTest
    monkeypatch.setenv("LAMPLUS_CE_PREFS", str(tmp_path / "prefs.json"))
    import core_explorer.app as app
    assert app.tutorial_file("pt").name == "LAMplus_Core_Explorer_tutorial_PT.mp4"
    assert app.tutorial_file("en").name == "LAMplus_Core_Explorer_tutorial_EN.mp4"
    assert app.tutorial_file("es").name == "LAMplus_Core_Explorer_tutorial_EN.mp4"
    assert app.TUTORIALS == ROOT / "tutorials"
    at = AppTest.from_file(str(ROOT / "src" / "core_explorer" / "app.py"), default_timeout=120)
    at.run()
    assert at.button(key="video_btn") is not None
    at.button(key="video_btn").click().run()
    assert not at.exception
