"""
LAM+ Core Explorer - interface
==============================

Two panes: the steps on the left (controls of the step that is open), the
results on the right, under a message board that talks to the user in
every step (what happened, what needs attention, what comes next). Each
step runs only when the user asks; the pool can be refined and run again
(pool v2, v3...) before the workbook and figures are written.

Run:  python -m streamlit run src/core_explorer/app.py   (or launch.py / the .bat)

Fonte do dado: the Avaatech workbook chosen by the user (QC output or RAW),
optional RAW for replicates, section table and age model.
Obtido em: file names and MD5 recorded in the workbook README and session.json.
Reproduzir: session.json of the run folder keeps every choice; the same
choices in RunParams reproduce the run from the command line.
"""

from __future__ import annotations

import hashlib
import html
import io
import inspect
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import uuid
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402
from streamlit.runtime.scriptrunner import add_script_run_ctx, get_script_run_ctx  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core_explorer import agemodel as A  # noqa: E402
from core_explorer import config as C  # noqa: E402
from core_explorer import figures as F  # noqa: E402
from core_explorer import i18n as I  # noqa: E402
from core_explorer.i18n import t  # noqa: E402
from core_explorer import lines as Lm  # noqa: E402
from core_explorer import sections as S  # noqa: E402
from core_explorer import ui_style as U  # noqa: E402
from core_explorer.analysis import (FIGURE_GROUPS, NOT_OFFERED, STEP_NAMES, Analysis,  # noqa: E402
                                    RunParams)
from core_explorer.session import LAYOUTS, default_root, run_dir_name  # noqa: E402

PREFS = Path(os.environ.get("LAMPLUS_CE_PREFS", Path.home() / ".lamplus_core_explorer.json"))
MIN_STREAMLIT = (1, 68)
STEP_HELP = {
    0: "Read the workbook and check it. The data are never changed; problems are listed, not fixed.",
    1: "Join the sections into one composite depth, set their order, and add an age model if you have one.",
    2: "Blank the positions that LAM+ Core QC flagged. Rows are kept, so depths stay aligned.",
    3: "Tick the elements of the PCA, in atomic-number order. Elements read at more than one voltage let you "
       "choose the voltage.",
    4: "Components that pass parallel analysis, loadings and scores. Go back to step 3 to refine the pool.",
    5: "Choose, for each pool version, the workbook and the figures (PNG and SVG) to write; each version gets its own folder.",
    6: "Plot any element, clr, ratio or PC score against depth or age. This never changes the pool.",
    7: "Put two versions side by side: different pools, or the same pool run with another PCA option, mask or "
       "age model. Each run of step 3 is a version.",
}
STEP_ICONS = {0: ":material/upload_file:", 1: ":material/straighten:", 2: ":material/filter_alt:",
              3: ":material/grid_view:", 4: ":material/scatter_plot:", 5: ":material/save:",
              6: ":material/travel_explore:", 7: ":material/compare_arrows:"}
DEPTH_METHODS = {
    "top_base": ("Top and base of each section (default)",
                 "Each section starts at its top; when the base is known too, the scanner ruler is stretched or "
                 "squeezed to fit exactly between top and base (corrects expansion or shortening of the section)."),
    "top_only": ("Top of each section only",
                 "Composite depth = top of the section + position on the ruler, with no stretching. Use it when "
                 "the bases are not reliable."),
    "measured": ("First measured point = top",
                 "The first point measured in each section is placed at its top, instead of the zero of the ruler."),
    "stack": ("Stack the sections end to end",
              "No depths are known: the sections are placed one below the other in the core order of the table "
              "(each as long as its scan, or the nominal length below)."),
    "file": ("Composite depth from the file",
             "The workbook already has a composite depth column, added by hand: it is used as it is."),
}
QC_URL = C.QC_URL
TABLE_GROUPS = {
    "Input and diagnosis": ["Data check", "Sections", "Voltages", "Elements"],
    "Age model": ["Tie points", "Every 0.5 cm", "At XRF resolution"],
    "Pool versions": ["Elements of the version", "Settings of the version"],
    "PCA": ["Variance", "Loadings", "Scores (depth and age)"],
}
KEEP = ("el_", "v_", "sv_", "svf_", "x_counts", "x_clr", "x_ratios", "x_kind", "x_axis", "x_invert", "x_smooth", "x_num", "x_den",
        "zero_rule", "scaling", "biplot_color", "mask_choice", "depth_method", "edge_trim", "nominal",
        "age_depth_unit", "age_unit", "age_sigma_level", "age_interval", "age_mc", "age_others", "out_root", "layout",
        "core", "path_in", "path_raw", "fig_invert", "figsel", "tgroup", "titem", "wide", "pv_one", "pv_a", "pv_b",
        "cmp_a", "cmp_b", "cmp_show", "save_what", "bp_x", "bp_y", "cmp_axis", "cmp_bx", "cmp_by", "cs_", "x_pcs",
        "x_versions", "age_source")

I.install(st)
PT = st.components.v2.component("lamplus_periodic_picker", css=U.PT_CSS, js=U.PT_JS)
TOURJS = st.components.v2.component("lamplus_tour_scroll", js=U.TOUR_JS)
SEPJS = st.components.v2.component("lamplus_list_divider", js=U.SEP_JS)


# --------------------------------------------------------------------------- state
def ss():
    return st.session_state


def init_state():
    d = ss()
    d.setdefault("an", None)
    d.setdefault("step", 0)
    d.setdefault("gen", 0)                # bumps when steps 1-4 run, so cached figures are redrawn
    d.setdefault("figcache", {})
    d.setdefault("tmp", Path(tempfile.gettempdir()) / "lamplus_core_explorer" / uuid.uuid4().hex[:10])
    d.setdefault("ratios_sel", [])
    d.setdefault("last_export", None)
    d.setdefault("sec_ver", 0)
    if "prefs" not in d:
        try:
            d["prefs"] = json.loads(PREFS.read_text(encoding="utf-8"))
        except Exception:
            d["prefs"] = {}
    if d.get("lang") not in I.LANGS:
        d["lang"] = d["prefs"].get("lang") if d["prefs"].get("lang") in I.LANGS else "en"


def keep_widget_state():
    """Streamlit forgets a widget's value when the widget is not drawn (another step is open): keep them."""
    for k in list(ss().keys()):
        if isinstance(k, str) and k.startswith(KEEP):
            try:
                ss()[k] = ss()[k]
            except Exception:  # noqa: BLE001  (buttons and other read-only widget states are not kept)
                pass


def save_prefs(**kw):
    ss()["prefs"].update(kw)
    try:
        PREFS.write_text(json.dumps(ss()["prefs"], indent=2), encoding="utf-8")
    except Exception:
        pass


def bump():
    ss()["gen"] += 1
    ss()["figcache"] = {}


def go(step: int, tab: str | None = None, fig: str | None = None):
    ss()["step"] = step
    if tab:
        # a new key for the tabs: the browser keeps the last tab clicked, so a jump needs a fresh widget
        ss()["rtab_want"] = tab
        ss()["rtab_ver"] = ss().get("rtab_ver", 0) + 1
    if fig:
        ss()["figsel"] = fig


def open_step(k: int):
    """Open a step from the list and show what it produced (nothing is recalculated)."""
    an = ss()["an"]
    view = {0: ("Overview", None), 1: ("Figures", "Fig 1.1"),
            2: ("Figures", f"Fig 1.{3 if an is not None and getattr(an, 'age_model', None) is not None and an.loaded.record_axis == 'depth' else 2}"),
            3: ("Figures", "Fig 3.1"), 4: ("Figures", "Fig 4.1"), 5: ("Overview", None), 6: ("Exploration", None),
            7: ("Comparison", None)}
    tab, fig = view[k]
    go(k, tab=tab, fig=fig)


def reached(an) -> int:
    if an is None or getattr(an, "blocked", False):
        return 0
    d = an.done
    return 6 if 4 in d else 3 if 2 in d else 2 if 1 in d else 1


def keep_upload(f) -> str | None:
    """Uploaded file -> a copy in a temporary folder with its own name (the original is untouched)."""
    if f is None:
        return None
    d = ss()["tmp"]
    d.mkdir(parents=True, exist_ok=True)
    p = d / Path(f.name).name
    p.write_bytes(f.getbuffer())
    return str(p)


def guess_core(name: str) -> str:
    m = re.search(r"([A-Za-z]{2,4})[-_ ]?(\d{3,5})", Path(name).stem)
    return f"{m.group(1).upper()}-{m.group(2)}" if m else Path(name).stem


def on_upload():
    f = ss().get("up_in")
    if f is not None and not ss().get("core"):
        ss()["core"] = guess_core(f.name)


def esc(x) -> str:
    return html.escape(str(x))


def request(action: str, **kw):
    """Long steps run in the page body (not in a button callback), so the progress panel can be seen."""
    ss()["pending"] = (action, kw)


def table_downloads(df: pd.DataFrame, stem: str, key: str):
    c1, c2, _ = st.columns([1, 1, 3])
    c1.download_button("CSV", df.to_csv(index=False).encode(), file_name=f"{stem}.csv", mime="text/csv",
                       icon=":material/download:", key=f"{key}_csv", width="stretch")
    buf = io.BytesIO()
    df.to_excel(buf, index=False)
    c2.download_button("XLSX", buf.getvalue(), file_name=f"{stem}.xlsx", icon=":material/download:", key=f"{key}_xlsx",
                       mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", width="stretch")


# --------------------------------------------------------------------------- tables
NICE = {"component": "Component", "explained_variance_pct": "Explained variance (%)", "cumulative_pct":
        "Cumulative variance (%)", "eigenvalue": "Eigenvalue", "parallel_threshold": "Parallel analysis 95% threshold",
        "passes_parallel": "Passes parallel analysis", "separated_north": "Separated from next (North)",
        "element": "Element", "voltage": "Voltage", "kV": "kV", "median_counts": "Median counts",
        "median_rel_err_pct": "Median counting error (%)", "suspect": "Doubtful (why)", "chosen": "Read here",
        "suggested": "Suggested", "lowest_error": "Lowest counting error", "by_table": "Voltage table",
        "measured_at": "Measured at", "severity": "Severity", "sheet": "Sheet", "issue": "Issue", "column": "Column",
        "count": "How many", "examples": "Example Excel rows", "line": "Line (keV)", "pct_counts_le0": "Counts ≤ 0 (%)",
        "replicate_rsd_pct": "Replicate RSD (%)", "status": "Status", "in_pool": "In pool",
        "exclusion_code": "Code", "suggested_code": "Code", "note": "Note", "method_note": "Method note",
        "voltage_note": "Voltage note", "Order": "Section order", "Scan": "Measurement order", "Top_mm": "Top (mm)",
        "Base_mm": "Base (mm)", "First_mm": "First point given (mm)", "Last_mm": "Last point given (mm)",
        "Ruler_min_mm": "First data point, ruler (mm)", "Ruler_max_mm": "Last data point, ruler (mm)",
        "Data_top_cm": "First data point, composite (cm)", "Data_base_cm": "Last data point, composite (cm)",
        "N_points": "Data points", "Scans": "Times measured", "Use": "Measurement used", "Flags": "Flags",
        "Resolution": "Resolution"}


# short titles for number columns (the full title is the tooltip of the column), so number columns are as wide
# as their numbers
SHORT_TITLES = {"Explained variance (%)": "Variance (%)", "Cumulative variance (%)": "Cumulative (%)",
                "Parallel analysis 95% threshold": "Parallel 95%", "Median counting error (%)": "Error (%)",
                "Median counts": "Counts", "Replicate RSD (%)": "RSD (%)", "Counts ≤ 0 (%)": "≤ 0 (%)",
                "Measurement order": "Measured", "Section order": "Order", "Times measured": "Times",
                "First data point, ruler (mm)": "First, ruler (mm)", "Last data point, ruler (mm)": "Last, ruler (mm)",
                "First data point, composite (cm)": "First (cm)", "Last data point, composite (cm)": "Last (cm)",
                "First point given (mm)": "First (mm)", "Last point given (mm)": "Last (mm)",
                "Data points": "Points", "Composite depth (cm)": "Depth (cm)", "Section depth (mm)": "Ruler (mm)",
                "Positions in the PCA": "Positions", "Variance of each PC (%)": "PCs (%)"}


def _fmt(v, fmt: str) -> str:
    try:
        return (fmt.replace("#", "") % v) if v == v else ""
    except (TypeError, ValueError):
        return str(v)


def fit_columns(df: pd.DataFrame, cfg: dict | None = None) -> dict:
    """Column widths: text columns show the whole title (and the contents up to 420 px); number columns are as wide
    as their numbers, with a short title when the full one is longer (the full title is the column tooltip)."""
    cfg = dict(cfg or {})
    for col in df.columns:
        c = cfg.get(col)
        label = (c.get("label") if isinstance(c, dict) else None) or NICE.get(col, str(col))
        label_t = t(label)
        num = pd.api.types.is_numeric_dtype(df[col]) and not pd.api.types.is_bool_dtype(df[col])
        fmt = None
        if num:
            v = df[col].dropna()
            fmt = ((c.get("type_config") or {}).get("format") if isinstance(c, dict) else None) or (
                "%d" if pd.api.types.is_integer_dtype(df[col]) else
                "%.0f" if len(v) and (v.abs() >= 100).mean() > 0.5 and (v == v.round()).all() else "%.2f")
            sample = [_fmt(x, fmt) for x in df[col].head(300)]
            content_w = int(max([len(x) for x in sample] + [1]) * 7.6 + 30)
            shown = label_t
            if len(label_t) * 7.6 + 40 > content_w + 24:
                shown = t(SHORT_TITLES.get(label, label))
            w = max(int(len(shown) * 7.6 + 40), content_w, 56)
        else:
            sample = df[col].head(300).astype(str)
            content_w = int(min(420, (sample.str.len().max() if len(sample) else 0) * 7.2 + 24))
            shown = label_t
            w = max(int(len(label_t) * 7.6 + 40), content_w, 64)
        helptxt = label_t if shown != label_t else None
        if isinstance(c, dict):
            c = dict(c)
            c["width"] = w
            c["label"] = shown
            if helptxt and not c.get("help"):
                c["help"] = helptxt
        elif num:
            c = st.column_config.NumberColumn(shown, width=w, format=fmt, help=helptxt)
        else:
            c = st.column_config.Column(shown, width=w, help=helptxt)
        cfg[col] = c
    return cfg


def show_df(df, height=None, cfg: dict | None = None, hide_index: bool = True, styler=None):
    """st.dataframe with full column titles."""
    data = styler.data if styler is not None else df
    kw = {"height": height} if height else {}
    st.dataframe(styler if styler is not None else df, hide_index=hide_index, width="stretch",
                 column_config=fit_columns(data, cfg), **kw)


# --------------------------------------------------------------------------- figures
def accepts_kw(fn) -> bool:
    return any(p.kind == p.VAR_KEYWORD for p in inspect.signature(fn).parameters.values())


FIG_LOCK = threading.RLock()     # matplotlib (pyplot) is used from the page and from deferred downloads
VIEW_PX = 2300                   # widest picture sent to the browser; files keep 200 dpi


def figs_of(an) -> list:
    """The figure list of the version shown (built once per analysis state, not on every rerun)."""
    key = ("figs", ss()["gen"], an.ses.pool_version, an.p.biplot_color, tuple(an.p.biplot_pcs),
           tuple(sorted(an.done)))
    cache = ss()["figcache"]
    if key not in cache:
        cache[key] = an.figures()
    return cache[key]


def figure_out(build) -> dict:
    """A figure for the screen: a PNG sized for the browser now; the full PNG (200 dpi) and the SVG are drawn
    only when downloaded or saved (fig_bytes), so that looking at a figure costs one quick picture."""
    with FIG_LOCK:
        fig = build()
        w = fig.get_figwidth()
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=min(150, VIEW_PX / max(w, 1)), bbox_inches="tight")
        plt.close(fig)
    return {"png": buf.getvalue(), "build": build}


def fig_bytes(out: dict, fmt: str) -> bytes:
    """Full PNG (200 dpi) or SVG of a figure from figure_out, drawn once on demand."""
    key = f"_{fmt}"
    if out.get(key) is None:
        with FIG_LOCK:
            fig = out["build"]()
            buf = io.BytesIO()
            fig.savefig(buf, format=fmt, dpi=200, bbox_inches="tight")
            plt.close(fig)
        out[key] = buf.getvalue()
    return out[key]


def render(an, label, factory, orient=None) -> dict:
    key = (ss()["gen"], an.ses.pool_version, label, orient, an.p.biplot_color, tuple(an.p.biplot_pcs))
    cache = ss()["figcache"]
    if key not in cache:
        kw = {"orient": orient} if (orient and accepts_kw(factory)) else {}
        kick = Analysis.kicker(label)
        cache[key] = figure_out(lambda: factory(kick, **kw))
    return cache[key]


def fig_name(an, label, slug, ext):
    return f"{an.p.core}_CoreExplorer_pool-v{an.ses.pool_version}_{label.replace(' ', '')}.{slug}.{ext}"


# --------------------------------------------------------------------------- long actions with progress
STALL_S = 150        # seconds without a new progress message before the user is warned


def run_pending():
    """Run the long step in a worker thread; the page shows the stage, the time, and a warning if it stalls."""
    pend = ss().pop("pending", None)
    if not pend:
        return
    action, kw = pend
    titles = {"step0": "Loading and checking the workbook", "step1": "Building the composite depth",
              "step2": "Masking and checking the element lines", "step3": "CLR and PCA",
              "step5": "Writing the selection"}
    state = {"msg": "Starting…", "frac": 0.0, "t_msg": time.time(), "err": None, "tb": ""}

    def progress(message, fraction=None):
        state["msg"], state["t_msg"] = message, time.time()
        if fraction is not None:
            state["frac"] = min(1.0, max(0.0, float(fraction)))

    def work():
        try:
            ACTIONS[action](progress, **kw)
        except Exception as e:  # noqa: BLE001
            state["err"], state["tb"] = e, traceback.format_exc()

    titles = {k: t(v) for k, v in titles.items()}
    with st.status(titles[action] + "…", expanded=True) as status:
        bar, line, clock, warn = st.progress(0.0), st.empty(), st.empty(), st.empty()
        th = threading.Thread(target=work, daemon=True)
        add_script_run_ctx(th, get_script_run_ctx())
        t0 = time.time()
        th.start()
        while th.is_alive():
            line.markdown(f"<span style='font-size:.86rem'>{esc(t(state['msg']))}</span>", unsafe_allow_html=True)
            bar.progress(state["frac"])
            clock.caption(f"Running for {time.time() - t0:.0f} s")
            idle = time.time() - state["t_msg"]
            if idle > STALL_S:
                warn.warning(f"No progress for {idle / 60:.0f} min on this stage. Large files can take long; if it "
                             "does not move, press Stop (top right of the page), then go back to the previous step "
                             "or restart the session.")
            th.join(0.5)
        if state["err"] is not None:
            status.update(label=f"{titles[action]}: {t('stopped by an error')}", state="error", expanded=False)
            ss()["crash"] = {"where": titles[action], "step": {"step0": 0, "step1": 1, "step2": 2, "step3": 3,
                                                               "step5": 5}[action],
                             "msg": f"{type(state['err']).__name__}: {state['err']}", "tb": state["tb"]}
        else:
            bar.progress(1.0)
            status.update(label=t(f"{titles[action]}: done in {time.time() - t0:.0f} s"), state="complete",
                          expanded=False)
            if action == "step3" and not ss().get("pca_counted"):
                ss()["pca_counted"] = True
                save_prefs(sessions_with_pca=int(ss()["prefs"].get("sessions_with_pca", 0)) + 1)
    st.rerun()


def restart_session():
    keep = {k: ss()[k] for k in ("prefs", "lang", "guide_checked") if k in ss()}
    for k in list(ss().keys()):
        del ss()[k]
    ss().update(keep)


def crash_card(key: str = "card-crash"):
    """Shown after an error: what failed, and the ways out."""
    c = ss().get("crash")
    if not c:
        return
    with st.container(key=key):
        st.error(f"Something went wrong while {c['where'].lower()}: {c['msg']}. The data on disk were not changed.")
        k = c["step"]
        c1, c2, c3 = st.columns([1.3, 1.3, 2])
        c1.button(f"Back to step {max(0, k - 1) if k else 0}", key=f"{key}_back", icon=":material/undo:",
                  on_click=lambda: (ss().pop("crash", None), open_step(max(0, k - 1))), width="stretch")
        c2.button("Restart the session", key=f"{key}_restart", icon=":material/restart_alt:", on_click=restart_session,
                  width="stretch",
                  help="Clears the analysis (your last output folder is kept)")
        c3.button("Dismiss", key=f"{key}_dismiss", on_click=lambda: ss().pop("crash", None))
        with st.expander("Details for the developer"):
            st.code(c["tb"] or c["msg"])


def do_step0(progress, pin, praw, core):
    d = ss()
    p = RunParams(input_path=pin, core=core, output_root=d["prefs"].get("out_root", str(default_root())),
                  layout=d["prefs"].get("layout", "lamplus"), raw_path=praw)
    an = Analysis(p, progress=progress)
    ok = an.step0()
    d["an"], d["last_export"] = an, None
    for k in [k for k in d.keys() if str(k).startswith(("el_", "v_", "sec_edit"))] + ["sec_table", "sec_suggest"]:
        d.pop(k, None)
    bump()
    go(1 if ok else 0, tab="Overview")
    if not ok:
        d["flash"] = ("error", "A blocking problem stops the analysis: see the message board and the data check.")
    return True


def do_step1(progress, an):
    an.progress = progress
    progress("Section table and composite depth…", 0.2)
    an.step1()
    bump()
    go(2, tab="Figures", fig="Fig 1.1")
    return True


def do_step2(progress, an):
    an.progress = progress
    progress("Masking the flagged positions…", 0.2)
    an.step2()
    progress("Choosing the voltage of each element and checking quality…", 0.6)
    an.step3_candidates()
    set_pool(an.suggested_pool())
    for _, r in an.element_table().iterrows():
        if len(r["voltages"]) > 1:
            ss()[f"v_{r['element']}"] = r["voltage"]
    bump()
    go(3, tab="Figures", fig=f"Fig 1.{3 if an.age_model is not None and an.loaded.record_axis == 'depth' else 2}")
    return True


def do_step3(progress, an, volts, pool):
    an.progress = progress
    progress("CLR of the pool…", 0.15)
    cur = an.choice[an.choice["chosen"]].set_index("element")["voltage"].to_dict()
    if any(cur.get(e) != v for e, v in volts.items()) or an.history:
        an.step3_candidates(volts)
    an.step3_pool(pool)
    progress("PCA with parallel analysis (200 permutations)…", 0.45)
    an.step4()
    bump()
    go(4, tab="Figures", fig="Fig 4.1")
    return True


def do_step5(progress, an, plan):
    an.progress = progress
    outs = an.export_versions(plan)
    dirs = [Path(o["run_dir"]) for o in outs]
    ss()["last_export"] = str(dirs[0].parent if len(dirs) > 1 else dirs[0])
    ss()["flash"] = ("success", t("Saved {a} in {b}").format(a=", ".join(f"pool v{v}" for v in sorted(plan)),
                                                             b=ss()["last_export"]))
    return True


ACTIONS = {"step0": do_step0, "step1": do_step1, "step2": do_step2, "step3": do_step3, "step5": do_step5}


# --------------------------------------------------------------------------- header and navigation
def draw_header(an):
    chips = []
    if an is not None:
        chips.append(U.chip("Core", an.p.core, "dark"))
        chips.append(U.chip("simple table" if an.loaded.layout == "simple" else
                            "RAW workbook (composite depth)" if an.loaded.other_lab else
                            an.loaded.mode + " workbook" + (" (edited)" if an.loaded.edited else ""), "",
                            "" if an.loaded.mode == "QC" else "warn"))
        if 3 in an.done or an.history:
            chips.append(U.chip("pool", f"v{an.ses.pool_version}"))
        if 4 in an.done:
            chips.append(U.chip("PCs", str(an.pca["n_significant"])))
    if ss()["last_export"]:
        chips.append(U.chip("saved", Path(ss()["last_export"]).name))
    with st.container(key="topbar", horizontal=True, vertical_alignment="center", gap="small"):
        st.html(U.topbar_left(), width="stretch")
        st.segmented_control("Language", list(I.LANGS), key="lang", format_func=I.SHORT.get, required=True,
                             label_visibility="collapsed", on_change=lang_changed,
                             width="content")
        st.button("Guide", icon=":material/help:", key="guide_btn", on_click=open_guide, width="content",
                  help="What each pane and step does")
        if st.button("Video", icon=":material/play_circle:", key="video_btn", width="content",
                     help="Video tutorial (about 4 minutes) in the language of the screen"):
            video_dialog()
        st.html(U.topbar_right(), width="content")
    st.html(U.header([t_chip(c) for c in chips]))


def lang_changed():
    save_prefs(lang=ss()["lang"])
    ss()["rtab_ver"] = ss().get("rtab_ver", 0) + 1     # tab labels change with the language


def t_chip(html_chip: str) -> str:
    """Chips are built in English: translate the label part."""
    m = re.match(r'(<span class="lam-chip[^"]*">)([^<]*)(.*)$', html_chip, re.S)
    return f"{m.group(1)}{esc(t(html.unescape(m.group(2).strip())))} {m.group(3)}" if m else html_chip


# --------------------------------------------------------------------------- welcome guide
GUIDE_VERSION = 3          # raise it when the guide gets new content: it then opens again once, even if hidden
GUIDE_RETIRE_RUNS = 3      # after this many sessions with a PCA, the guide stops opening by itself
GUIDE_IDLE_DAYS = 21       # after three weeks without opening the app, the tour opens once again, whatever was ticked


TUTORIALS = U.ASSETS.parent / "tutorials"


def tutorial_file(lg: str):
    """Video tutorial for the language of the screen: PT or EN (no Spanish version yet: English)."""
    return TUTORIALS / f"LAMplus_Core_Explorer_tutorial_{'PT' if lg == 'pt' else 'EN'}.mp4"


def video_dialog():
    lg = I.lang()

    def body():
        f = tutorial_file(lg)
        if lg == "es":
            st.caption("There is no Spanish version yet: the English video is shown.")
        if f.exists():
            st.video(str(f), autoplay=True)
            st.caption("The same video is in the tutorials folder of the app: {a}".format(a=f))
        else:
            st.warning("Video not found: {a}. Download the app again or copy the tutorials folder next to "
                       "the src folder.".format(a=f))
    st.dialog(t("Video tutorial"), width="medium")(body)()


def open_guide():
    d = ss()
    d["guide_open"], d["guide_page"] = True, 0
    d["wide"] = False                   # the tour shows the steps pane


def guide_should_open() -> bool:
    if os.environ.get("LAMPLUS_CE_NO_GUIDE"):
        return False
    pr = ss()["prefs"]
    if pr.get("guide_version") != GUIDE_VERSION:
        return True                    # new or changed guide
    last = pr.get("last_used")
    if last and (time.time() - float(last)) / 86400 >= GUIDE_IDLE_DAYS:
        return True                    # back after a long break: a reminder, once
    if pr.get("guide_off"):
        return False                   # the user asked not to see it
    return int(pr.get("sessions_with_pca", 0)) < GUIDE_RETIRE_RUNS


def close_guide():
    d = ss()
    d["guide_open"] = False
    save_prefs(guide_version=GUIDE_VERSION, guide_off=bool(d.get("guide_off_box")))


def tour_go(k: int):
    ss()["guide_page"] = k


QC_LINK = f'<a href="{QC_URL}" target="_blank">LAM+ Core QC</a>'

# the tour: each page lights one area of the screen (its container key) and dims the rest
TOUR = [
    {"target": None, "title": "Welcome to LAM+ Core Explorer",
     "text": ["A short tour of the screen: five areas, then what the app expects as input.",
              "Use Next and Back, or Skip at any time. The Guide button in the green bar opens it again."]},
    {"target": "topbar", "title": "The green bar",
     "text": ["Language of the screen (EN, PT, ES). Files are always written in English.",
              "Guide opens this tour again; Video plays the video tutorial in the language of the screen.",
              "Links to the LAM+ site and to LAM+ Core QC on GitHub."]},
    {"target": "card-nav", "title": "Steps",
     "text": ["Six steps, in order: load, depth and age, QC masking, element pool, CLR PCA, export of the workbook "
              "and figures. A step opens when the one before has run; click a finished step to see what it produced.",
              "Below the line, two optional tools for any time after step 4: manual exploration (any element, clr, "
              "ratio or PC) and comparison of pool versions. Each saves its own files."]},
    {"target": "card-step", "title": "Settings of the open step",
     "text": ["The choices of the step you are in, and the button that runs it.",
              "The (?) next to an option explains it. Nothing is written to disk before step 5."]},
    {"target": "card-msg", "title": "Messages",
     "text": ["What was done, what needs attention and what comes next, after each step.",
              "Its buttons jump to the next step. Wide view hides the steps so the results use the whole width."]},
    {"target": "card-right", "title": "Figures and tables",
     "text": ["Overview: the summary of the run. Figures: every figure, chosen in the list above it.",
              "Tables: grouped by category (input, depth and age, pool, PCA, pool versions); pick the category, "
              "then the table. Log: issues and activity.",
              "With two pool versions or more, the version picker on top switches every tab."]},
    {"target": None, "title": "What goes in", "purpose": True,
     "text": ["Core Explorer works with the workbook of the Avaatech XRF core scanner. It reads the RAW export, but it "
              "works best on RAW data that went through LAM+ Core QC first.",
              "Load any of three kinds; the app recognises which:"]},
]


def tour_css(target, k: int) -> str:
    """Spotlight on the area of the page being explained; the rest of the page is dimmed and not clickable."""
    place = {None: "left:50%;top:50%;transform:translate(-50%,-50%);",
             "topbar": "right:2.5rem;top:96px;",
             "card-nav": "left:calc(34% + 3.5rem);top:120px;",
             "card-step": "left:calc(34% + 3.5rem);top:32vh;",
             "card-msg": "left:2.5rem;top:150px;",
             "card-right": "left:2.5rem;top:34vh;"}[target]
    veil = "0 0 0 200vmax rgba(12,28,22,.58)"
    lit = (f".st-key-{target} {{ position:relative; z-index:1001; "
           f"box-shadow:0 0 0 4px {U.ACCENT}, {veil} !important; border-radius:12px; }}") if target else ""
    card_shadow = f"box-shadow:{veil}, 0 18px 50px rgba(0,0,0,.35);" if not target else ""
    # the language buttons stay usable during the tour, so it can be followed in PT or ES
    return (f"<style>{lit} .st-key-card-nav, .st-key-card-step, .st-key-card-msg, .st-key-card-right "
            "{{ pointer-events:none; }} "
            f".st-key-tour-card {{ pointer-events:auto; position:fixed; z-index:1003; {place} {card_shadow} "
            "width:min(440px, 92vw); max-height:86vh; overflow:auto; }}</style>")


def tour(k: int):
    """Draws page k of the tour over the page."""
    d = ss()
    k = max(0, min(k, len(TOUR) - 1))
    pg = TOUR[k]
    st.html(tour_css(pg["target"], k))
    TOURJS(data={"target": pg["target"] or "", "k": k}, key=f"tour_js_{k}")
    with st.container(key="tour-card"):
        dots = "".join(f'<i class="{"on" if i == k else ""}"></i>' for i in range(len(TOUR)))
        body = "".join(f"<p>{esc(t(x))}</p>" for x in pg["text"])
        if pg.get("purpose"):
            body += kinds_html()
            body += f'<p class="qc">{QC_LINK}: <a href="{QC_URL}" target="_blank">{esc(QC_URL)}</a></p>'
        st.html(f'<div class="lam-guide"><div class="dots">{dots}</div>'
                f'<div class="kick">{k + 1} / {len(TOUR)}</div><h3>{esc(t(pg["title"]))}</h3>{body}</div>')
        if k == len(TOUR) - 1:
            d.setdefault("guide_off_box", bool(d["prefs"].get("guide_off")))
            st.checkbox("Do not open this tour when the app starts", key="guide_off_box",
                        help="It still opens once by itself after three weeks without using the app, and when it "
                             "gets new content. The Guide button in the green bar always opens it.")
        c1, c2, c3 = st.columns([1, 1, 1.2])
        c1.button("Skip", key="g_skip", width="stretch", on_click=close_guide)
        if k > 0:
            c2.button("Back", key="g_back", icon=":material/arrow_back:", width="stretch", on_click=tour_go,
                      args=(k - 1,))
        if k < len(TOUR) - 1:
            c3.button("Next", key="g_next", type="primary", icon=":material/arrow_forward:", width="stretch",
                      on_click=tour_go, args=(k + 1,))
        else:
            c3.button("Start", key="g_start", type="primary", icon=":material/play_arrow:", width="stretch",
                      on_click=close_guide)


def draw_nav(an):
    top = reached(an)
    with st.container(key="card-nav"):
        st.html('<div class="lam-section">Steps</div>')
        for k in range(6):                                   # the sequence
            done = an is not None and k in an.done
            icon = ":material/check_circle:" if done and k != ss()["step"] else STEP_ICONS[k]
            st.button(f"{k}  ·  {STEP_NAMES[str(k)]}", key=f"nav{k}", icon=icon, on_click=open_step, args=(k,),
                      type="primary" if k == ss()["step"] else "secondary", disabled=k > top, width="stretch")
        # optional tools, outside the sequence
        st.html(f'<div class="lam-tools-head">{esc(t("Optional tools, any time after step 4"))}</div>')
        no_pca = an is None or 4 not in an.done
        few = an is None or len(an.history) < 2
        c1 = c2 = st                                        # one under the other: names never wrap
        c1.button(f"6  ·  {STEP_NAMES['6']}", key="nav6", icon=STEP_ICONS[6], on_click=open_step, args=(6,),
                  type="primary" if ss()["step"] == 6 else "secondary", disabled=no_pca, width="stretch",
                  help="Plot any element, clr, ratio or PC of a pool version. Never changes the pool.")
        c2.button(f"7  ·  {STEP_NAMES['7']}", key="nav7", icon=STEP_ICONS[7], on_click=open_step, args=(7,),
                  type="primary" if ss()["step"] == 7 else "secondary", disabled=few, width="stretch",
                  help="Opens when there are two versions (run step 3 again with another pool or option)" if few
                  else "Put pool versions side by side.")


def step_head(k):
    st.html(f'<div class="lam-section">Step {k}</div><div class="lam-steptitle">{STEP_NAMES[str(k)]}</div>'
            f'<div class="lam-stephelp">{esc(STEP_HELP[k])}</div>')
    an = ss().get("an")
    done = an is not None and (k in an.done or (k == 3 and 3 in an.done))
    if done and k in (1, 2, 3):
        st.html('<div class="lam-help" style="margin-bottom:.6rem"><b>Already run.</b> Its results are on the right '
                "(Figures, Tables). Your settings are kept below; running it again redoes the steps after it.</div>")


def section_label(text: str, about: str | None = None):
    """Title of a block of a step; `about` (HTML) goes behind a small (i) button instead of a box of text."""
    if not about:
        st.html(f'<div class="lam-section" style="margin-top:.6rem">{esc(t(text))}</div>')
        return
    c1, c2 = st.columns([5, 1], vertical_alignment="bottom")
    c1.html(f'<div class="lam-section" style="margin-top:.6rem">{esc(t(text))}</div>')
    with c2.popover("", icon=":material/info:", width="stretch", help="How it works"):
        st.html(f'<div class="lam-pop">{about}</div>')


# --------------------------------------------------------------------------- step 0
INPUT_KINDS = [("verified", "LAM+ Core QC output", "recommended: positions flagged QF2 and QF3 are masked in step 2"),
               ("science", "RAW Avaatech export", "works too, but nothing is quality-checked"),
               ("edit_note", "Either one edited by hand", "flagged rows removed, composite depth (and age) columns "
                                                          "added: they are used as they are")]


def kinds_html() -> str:
    """The three kinds of workbook Core Explorer reads (step 0 and the tour)."""
    return ('<div class="lam-kinds">' + "".join(
        f'<div class="k"><span class="n">{i + 1}</span><div><b>{esc(t(a))}</b>'
        f'<small>{esc(t(b))}</small></div></div>' for i, (ic, a, b) in enumerate(INPUT_KINDS)) + "</div>")


def step0():
    step_head(0)
    st.file_uploader("Workbook (.xlsx)", type=["xlsx"], key="up_in", on_change=on_upload)
    st.html(kinds_html())
    with st.expander("Use a file path on this computer instead"):
        st.text_input("Workbook path", key="path_in", placeholder=r"C:\...\Dados Consolidados-dgl1913_RAW QC.xlsx",
                      help="With a path, the replicates of a QC workbook are read from the RAW file next to it, "
                           "when there is one.")
    st.text_input("Core ID", key="core", placeholder="e.g. DGL-1913")
    st.button("Load and check", type="primary", icon=":material/play_arrow:", on_click=ask_step0, width="stretch")


def ask_step0():
    d = ss()
    pin = keep_upload(d.get("up_in")) or (d.get("path_in") or "").strip().strip('"') or None
    praw = None                      # replicates: found next to a QC file (step 0 of the analysis)
    if not pin or not Path(pin).exists():
        d["flash"] = ("error", "Choose a workbook (upload one, or give a path that exists).")
        return
    core = (d.get("core") or "").strip() or guess_core(pin)
    d["core"] = core
    request("step0", pin=pin, praw=praw, core=core)


# --------------------------------------------------------------------------- step 1
def sec_table() -> pd.DataFrame:
    d = ss()
    an = d["an"]
    if "sec_suggest" not in d:
        d["sec_suggest"] = S.suggest_section_table(an.loaded)
    if "sec_table" not in d:
        d["sec_table"] = d["sec_suggest"].copy()
    return d["sec_table"]


def merge_sec_edits():
    """Write the edits of the section editor into the working table."""
    d = ss()
    tb = sec_table().copy()
    ed = d.get(f"sec_edit_{d['sec_ver']}") or {}
    resort = False
    for i, ch in ed.get("edited_rows", {}).items():
        i = int(i)
        for col, v in ch.items():
            if col in ("Top_mm", "Base_mm"):
                tb.at[i, col] = float(v) if v is not None and v == v else np.nan
            elif col == "Order" and v is not None:
                tb.at[i, "Order"] = float(v) - 0.5 if float(v) < tb.at[i, "Order"] else float(v) + 0.5
                resort = True
            elif col == "Use" and tb.at[i, "Scans"] > 1 and v in S.USE_OPTIONS:
                tb.at[i, "Use"] = v
    if resort:
        tb = tb.sort_values("Order", kind="stable").reset_index(drop=True)
        tb["Order"] = range(1, len(tb) + 1)
        d["sec_ver"] += 1
    d["sec_table"] = tb


def move_section(delta: int | None = None, to: int | None = None):
    merge_sec_edits()
    d = ss()
    tb = d["sec_table"].reset_index(drop=True)
    sec = d.get("sec_move")
    if sec not in set(tb["Section"]):
        return
    i = int(tb.index[tb["Section"] == sec][0])
    j = int(np.clip((i + delta) if delta is not None else (to - 1), 0, len(tb) - 1))
    order = list(tb.index)
    order.insert(j, order.pop(i))
    tb = tb.loc[order].reset_index(drop=True)
    tb["Order"] = range(1, len(tb) + 1)
    d["sec_table"] = tb
    d["sec_ver"] += 1


def load_section_file():
    d = ss()
    f = d.get("up_sec")
    if f is None:
        return
    path = keep_upload(f)
    try:
        u = S.read_section_file(path)
    except Exception as e:  # noqa: BLE001
        d["flash"] = ("error", f"Could not read the section file: {e}")
        return
    merge_sec_edits()
    tb = d["sec_table"].copy()
    keyed = {(s_ if s_ in set(tb["Section"]) else S.section_key(s_) if "_T" in s_ else s_.replace("_", "-")): r
             for s_, r in zip(u["Section"], u.to_dict("records"))}
    for i, r in tb.iterrows():
        g = keyed.get(r["Section"])
        if g is None:
            continue
        for col in ("Top_mm", "Base_mm"):
            if col in g and g[col] == g[col]:
                tb.at[i, col] = g[col]
        if g.get("Use") in S.USE_OPTIONS and r["Scans"] > 1:
            tb.at[i, "Use"] = g["Use"]
        if "Order" in g and g["Order"] == g["Order"]:
            tb.at[i, "Order"] = g["Order"]
    if "Order" in u and u["Order"].notna().any():
        tb = tb.sort_values("Order", kind="stable").reset_index(drop=True)
        tb["Order"] = range(1, len(tb) + 1)
    d["sec_table"], d["sec_source"] = tb, Path(path).name
    d["sec_ver"] += 1
    d["flash"] = ("success", f"Section table loaded from {Path(path).name}: {len(keyed)} rows")


def step1_simple(an):
    """Simple table (depth/age + counts): the record is already a composite; no sections to place."""
    d, lo = ss(), an.loaded
    sh0 = next(iter(lo.sheets.values()))
    if lo.record_axis == "depth":
        st.info(t("Composite depth already in the file (column {a}): the record is used as it is. The workbook has "
                  "no sections, so there is no section table.").format(a=sh0.file_depth_col))
    else:
        st.info(t("Age already in the file (column {a}) and no depth column: the record is placed by its age. "
                  "The workbook has no sections, so there is no section table; the depth axis of the figures shows "
                  "the position number.").format(a=sh0.file_age_col))
    units = sorted({sh.file_depth_unit for sh in lo.sheets.values() if sh.file_depth_col})
    if any(sh.unit_note for sh in lo.sheets.values()):
        st.warning(t("The depth columns of the sheets give different units for the same values: {a} is used (the "
                     "unit that gives a scanning step closest to 1 cm).").format(a=", ".join(units)))
    d["depth_method"], d["edge_trim"] = "file", 0.0
    am = age_block(an) if lo.record_axis == "depth" else None
    with_age = am is not None or (lo.has_file_age and d.get("age_source", "file") == "file")
    st.button("Build composite depth and apply the age model" if with_age and lo.record_axis == "depth"
              else "Next step", type="primary", icon=":material/play_arrow:", on_click=ask_step1, args=(an,),
              width="stretch")


def step1(an):
    step_head(1)
    d = ss()
    if an.loaded.layout == "simple":
        return step1_simple(an)
    tb = sec_table()
    methods = [k for k in DEPTH_METHODS if k != "file" or an.loaded.edited]
    if an.loaded.edited and not d.get("depth_method_set_for") == an.p.input_path:
        d["depth_method"], d["depth_method_set_for"] = "file", an.p.input_path
    if d.get("depth_method") not in methods:
        d["depth_method"] = "top_base"
    st.selectbox("Depth method", methods, format_func=lambda k: DEPTH_METHODS[k][0], key="depth_method",
                 help=DEPTH_METHODS[d["depth_method"]][1])
    if an.loaded.edited:
        sh0 = next(iter(an.loaded.sheets.values()))
        st.info(t("Composite depth already in the workbook (column {a}): the record is already a composite, not "
                  "tops and bases of sections. The section table below was built from it (top and base = first "
                  "and last data point of each section).").format(a=sh0.file_depth_col))

    rescans = bool((tb["Scans"] > 1).any())
    section_label("Sections", '<ul class="lam-ul">'
            + "<li>" + t("<b>Section order</b> (#1, #2…): order of the sections in the core, top first. Change a "
                         "number, use the arrows below, or load a table.") + "</li>"
            + "<li>" + t("<b>Measurement order</b>: order in which the sections were measured (their order in the "
                         "workbook before the QC). It never changes.") + "</li>"
            + "<li>" + t("<b>Top</b> and <b>base</b> (mm) can be edited.") + "</li>"
            + ("<li>" + t("<b>Measurement used</b>: a section measured more than once (e.g. rescanned after the QC) "
                          "has every scan listed in Flags; choose latest, first or all.") + "</li>" if rescans else "")
            + "</ul>")
    cols = ["Order", "Scan", "Section", "Top_mm", "Base_mm"] + (["Use"] if rescans else []) + ["N_points", "Flags"]
    view = tb[cols].copy()
    cfg = {"Order": st.column_config.NumberColumn("Section order", step=1, format="#%d"),
           "Scan": st.column_config.NumberColumn("Measurement order", format="%d"),
           "Top_mm": st.column_config.NumberColumn("Top (mm)", format="%.0f"),
           "Base_mm": st.column_config.NumberColumn("Base (mm)", format="%.0f"),
           "Use": st.column_config.SelectboxColumn("Measurement used", options=list(S.USE_OPTIONS),
                                                  help="Only for a section measured more than once"),
           "N_points": st.column_config.NumberColumn("Data points"),
           "Flags": st.column_config.TextColumn("Flags")}
    st.data_editor(view, key=f"sec_edit_{d['sec_ver']}", hide_index=True, height=300, on_change=merge_sec_edits,
                   disabled=["Scan", "Section", "N_points", "Flags"], column_config=fit_columns(view, cfg))
    c1, c2, c3, c4 = st.columns([2.0, 0.8, 0.8, 1.3], vertical_alignment="bottom")
    c1.selectbox("Move section", list(tb["Section"]), key="sec_move")
    c2.button("↑", on_click=move_section, kwargs={"delta": -1}, width="stretch",
              help="Move up one place")
    c3.button("↓", on_click=move_section, kwargs={"delta": 1}, width="stretch",
              help="Move down one place")
    with c4.popover("To #", width="stretch", help="Move the section to a given section order"):
        st.number_input("Section order", 1, len(tb), 1, key="sec_to")
        st.button("Move", on_click=lambda: move_section(to=int(ss()["sec_to"])), width="stretch")
    c1, c2 = st.columns(2)
    c1.download_button("Section table template (CSV)", S.section_template(tb).to_csv(index=False).encode(),
                       file_name=f"{an.p.core}_sections.csv", mime="text/csv", icon=":material/download:",
                       width="stretch", help="Edit it in Excel (Order = section order, Top_mm, Base_mm, Use) and "
                                             "load it back")
    with c2.popover("Load a section table…", icon=":material/upload:", width="stretch"):
        st.caption("CSV or XLSX with the columns of the template: Section and any of Order, Top_mm, Base_mm, Use "
                   "(a Xelerate TD file also works).")
        st.file_uploader("Section table", type=["csv", "xlsx"], key="up_sec", on_change=load_section_file,
                         label_visibility="collapsed")

    section_label("Section edges (optional)")
    d.setdefault("edge_trim", 0.0)
    st.number_input("Blank this much at each end of every section (cm)", 0.0, 5.0, step=0.1, key="edge_trim",
                    help="Only blanks the element values near the ends, where the sediment can be disturbed; depths "
                         "do not move. Leave 0 when the tops and bases were already set to the good sediment.")
    if d["depth_method"] == "stack":
        d.setdefault("nominal", 0.0)
        st.number_input("Nominal section length for stacking (mm; 0 = the scanned length)", 0.0, 3000.0, step=10.0,
                        key="nominal")

    am = age_block(an)
    with_age = am is not None or (an.loaded.has_file_age and d.get("age_source", "file") == "file")
    st.button("Build composite depth and apply the age model" if with_age else "Build composite depth",
              type="primary", icon=":material/play_arrow:", on_click=ask_step1, args=(an,),
              width="stretch")


def file_age_card(an, col: str):
    """The age model held by the workbook, shown before step 1 runs: figure with the sedimentation rate."""
    d = ss()
    key = ("file_age_png", ss()["gen"], d.get("lang"))
    if key not in ss()["figcache"]:
        am = an.file_age_preview()
        png = None
        if am is not None:
            fig = F.age_model_figure(am, None, info=an.info, kicker="Age model in the workbook", preview=True)
            buf = io.BytesIO()
            fig.savefig(buf, format="png", dpi=90, bbox_inches="tight")
            plt.close(fig)
            png = buf.getvalue()
        ss()["figcache"][key] = (am, png)
    am, png = ss()["figcache"][key]
    if am is None:
        st.caption(t("The ages of column '{a}' are placed on the composite depth when step 1 runs.").format(a=col))
        return
    p_ = am.points
    st.caption(t("Read from the workbook: ages {a}-{b} ka over {c}-{d} cm; interpolated to the scanner positions, "
                 "no tie points and no uncertainty in the file.").format(
        a=f"{p_['age'].min():.1f}", b=f"{p_['age'].max():.1f}", c=f"{p_['depth_cm'].min():.1f}",
        d=f"{p_['depth_cm'].max():.1f}") + (f" {'; '.join(am.notes)}." if am.notes else ""))
    st.image(png, width="stretch")


def _age_preview():
    """Read the uploaded age file with the current units (cached by content and settings)."""
    d = ss()
    f = d.get("up_age")
    if f is None:
        return None, None
    key = (hashlib.md5(f.getbuffer()).hexdigest(), d.get("age_depth_unit"), d.get("age_unit"),
           d.get("age_sigma_level"), d.get("age_interval"))
    if d.get("age_prev_key") != key:
        path = keep_upload(f)
        try:
            am = A.read_age_file(path, d["age_depth_unit"], d["age_unit"], d["age_sigma_level"], d["age_interval"])
            err = None
        except Exception as e:  # noqa: BLE001
            am, err = None, str(e)
        d["age_prev_key"], d["age_prev"], d["age_prev_err"], d["age_prev_png"] = key, am, err, None
        d["age_path"] = path
    return d.get("age_prev"), d.get("age_prev_err")


def age_block(an):
    d = ss()
    section_label("Age model (optional)")
    for k, v in {"age_depth_unit": "cm", "age_unit": "ka", "age_sigma_level": "1σ", "age_interval": "95%",
                 "age_mc": True, "age_others": 0.0}.items():
        d.setdefault(k, v)
    if an.loaded.has_file_age:
        col = next(iter(an.loaded.sheets.values())).file_age_col
        d.setdefault("age_source", "file")
        st.radio("Age model", ["file", "upload", "none"], key="age_source",
                 format_func=lambda k: {"file": t("From the workbook (column '{a}')").format(a=col),
                                        "upload": t("Load another age model file"),
                                        "none": t("No age model")}[k],
                 help="The ages of the workbook are used exactly as given at each position. Another file gives "
                      "another version of the age model: run step 3 again and compare the versions in step 7.")
        if d["age_source"] == "file":
            file_age_card(an, col)
            return None
        if d["age_source"] == "none":
            return None
    for k, v in {"age_depth_unit": "cm", "age_unit": "ka", "age_sigma_level": "1σ", "age_interval": "95%",
                 "age_mc": True, "age_others": 0.0}.items():
        d.setdefault(k, v)
    st.file_uploader("Age model file (CSV, TXT or XLSX)", type=["csv", "xlsx", "txt"], key="up_age")
    with st.expander("File format and templates"):
        st.html(f'<div class="lam-help">{esc(A.FORMAT_HELP)}</div>')
        c1, c2 = st.columns(2)
        c1.download_button("Tie points template", A.TEMPLATE_TIEPOINTS.to_csv(index=False).encode(),
                           file_name="age_model_tie_points_template.csv", mime="text/csv", width="stretch")
        c2.download_button("Ready model template", A.TEMPLATE_MODEL.to_csv(index=False).encode(),
                           file_name="age_model_ready_template.csv", mime="text/csv", width="stretch")
    c1, c2 = st.columns(2)
    c1.selectbox("Depth unit in the file", ["cm", "m", "mm"], key="age_depth_unit",
                 help="Expected: depth in cm. Change it if your file uses another unit.")
    c2.selectbox("Age unit in the file", ["ka", "yr BP", "Ma"], key="age_unit",
                 help="Expected: age in ka (uncertainty in ka too). Change it if your file uses another unit.")
    am, err = _age_preview()
    if err:
        st.error(f"Could not read the age model: {err}")
    if am is None:
        return None
    kind = "tie points" if am.kind == "tiepoints" else "a ready age model (median, lower, upper)"
    st.caption(f"Read as {kind}: {len(am.points)} rows, {am.points['depth_cm'].min():.1f}-"
               f"{am.points['depth_cm'].max():.1f} cm." + (f" Notes: {'; '.join(am.notes)}." if am.notes else ""))
    if am.kind == "tiepoints":
        has_col = am.points["sigma_source"].eq("file").any()
        if has_col:
            st.radio("The uncertainty column is", ["1σ", "2σ"], key="age_sigma_level", horizontal=True)
        st.toggle("Propagate the age uncertainty (Monte Carlo)", key="age_mc",
                  help="Off: ages are exact, as in the file. On: each tie-point age is drawn 1000 times within "
                       "its uncertainty.")
        if d["age_mc"]:
            missing = am.points["sigma_source"].ne("file") & ~(am.points["min_age"].notna() & am.points["max_age"].notna())
            if missing.any():
                st.caption(f"{int(missing.sum())} tie points have no uncertainty. Give one (1σ, {d['age_unit']}) "
                           "by type, or one value for all of them; 0 keeps them exact.")
                types = sorted(x for x in am.points.loc[missing, "type"].unique() if x)
                if types:
                    base = d.get("age_types_df")
                    if base is None or set(base["Type"]) != set(types):
                        base = pd.DataFrame({"Type": types, f"1σ ({d['age_unit']})": [0.0] * len(types)})
                    d["age_types_df"] = st.data_editor(base, key="age_types_edit", hide_index=True, disabled=["Type"])
                st.number_input(f"Every other tie point without uncertainty: 1σ ({d['age_unit']})", 0.0, 1e6,
                                step=0.1, key="age_others")
    else:
        st.radio("Lower and upper in the file are the", ["95%", "68%"], key="age_interval", horizontal=True,
                 format_func=lambda k: f"{k} range")
    with st.expander("How the age uncertainty is used"):
        st.html('<div class="lam-help"><ul class="lam-ul">'
                "<li><b>Tie points without uncertainty</b>: the age is interpolated linearly between them, exactly "
                "as in your model. No range is shown, because nothing in the file says how uncertain they are.</li>"
                "<li><span><b>Tie points with uncertainty</b> (each with its own 1σ, e.g. 14C ±1 ka and LR04 ±4 ka, or "
                "a min-max range for biostratigraphy):</span><ul>"
                "<li>1000 sets of ages are drawn: normal within ±1σ, uniform within min-max, fixed when nothing "
                "is given;</li>"
                "<li>sets in which age does not increase with depth are rejected;</li>"
                "<li>each set is interpolated linearly (constant sedimentation rate between two tie points);</li>"
                "<li>the spread gives the 68 % and 95 % age range at each depth;</li>"
                "<li>on the age axis each curve is placed on 200 of these sets: the shading is the 95 % range of "
                "the curve.</li></ul></li>"
                "<li><b>A ready model</b> from other software (e.g. Bacon, undatable) is used as given: median and "
                "range interpolated, nothing recalculated.</li></ul></div>")
    if d.get("age_prev_png") is None:
        fig = F.age_model_figure(am, None, info=an.info, kicker="Preview", preview=True)
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=90, bbox_inches="tight")
        plt.close(fig)
        d["age_prev_png"] = buf.getvalue()
    st.image(d["age_prev_png"], width="stretch")
    show_df(am.display_table(), height=180)
    return am


def _overrides(sug: pd.DataFrame, tb: pd.DataFrame) -> pd.DataFrame | None:
    s_ = sug.set_index("Section")
    rows = []
    for _, r in tb.iterrows():
        a, b = s_.loc[r["Section"], ["Top_mm", "Base_mm"]]
        same = lambda x, y: (x != x and y != y) or x == y
        if not (same(a, r["Top_mm"]) and same(b, r["Base_mm"])):
            rows.append({"Section": r["Section"], "Top_mm": r["Top_mm"], "Base_mm": r["Base_mm"]})
    return pd.DataFrame(rows) if rows else None


def ask_step1(an):
    d, p = ss(), an.p
    if an.loaded.layout == "simple":
        p.depth_method, p.edge_trim_cm, p.section_overrides, p.section_order, p.rescan_use = "file", 0.0, None, None, {}
        src = d.get("age_source", "file") if an.loaded.has_file_age else "upload"
        am = d.get("age_prev") if d.get("up_age") is not None and src == "upload" else None
        p.age_model_path = d.get("age_path") if am is not None else None
        p.age_from_file = src == "file"
        if am is not None:
            p.age_depth_unit, p.age_unit = d["age_depth_unit"], d["age_unit"]
            p.age_sigma_level, p.age_interval = d["age_sigma_level"], d["age_interval"]
            p.age_uncertainty = bool(d["age_mc"])
        request("step1", an=an)
        return
    merge_sec_edits()
    tb, sug = d["sec_table"], d["sec_suggest"]
    p.depth_method = d["depth_method"]
    p.edge_trim_cm = float(d["edge_trim"])
    p.nominal_length_mm = float(d.get("nominal") or 0) or None
    p.section_overrides = _overrides(sug, tb)
    p.section_source = d.get("sec_source", "edited in the app")
    p.section_order = list(tb["Section"]) if list(tb["Section"]) != list(sug["Section"]) else None
    p.rescan_use = {r["Section"]: r["Use"] for _, r in tb.iterrows() if r["Scans"] > 1 and r["Use"]}
    src = d.get("age_source", "file") if an.loaded.has_file_age else "upload"
    am = d.get("age_prev") if d.get("up_age") is not None and src == "upload" else None
    p.age_model_path = d.get("age_path") if am is not None else None
    p.age_from_file = src == "file"
    p.age_depth_unit, p.age_unit = d["age_depth_unit"], d["age_unit"]
    p.age_sigma_level, p.age_interval = d["age_sigma_level"], d["age_interval"]
    p.age_uncertainty = bool(d["age_mc"])
    td = d.get("age_types_df")
    p.age_type_sigma = dict(zip(td["Type"], td.iloc[:, 1])) if td is not None else {}
    p.age_other_sigma = float(d.get("age_others") or 0)
    request("step1", an=an)


# --------------------------------------------------------------------------- step 2
def step2(an):
    step_head(2)
    rem = an.removed_in_file() if an.loaded.mode == "QC" else {}
    n_bad, n_gone = sum(a for a, b in rem.values()), sum(b for a, b in rem.values())
    if n_gone:
        st.info(t("The workbook already has the values of {a} of its {b} QF2/QF3 positions removed (empty cells). "
                  "Masking again makes sure none is left; the figures 1.x mark those positions on the depth axis.")
                .format(a=n_gone, b=n_bad))
    if an.loaded.mode == "QC":
        st.radio("Positions to blank", list(C.MASK_CHOICES), key="mask_choice",
                 format_func=lambda k: {"QF2+QF3": "QF2 and QF3 (default)", "QF3 only": "QF3 only",
                                        "none": "None"}[k],
                 help="INDETERMINATE positions are kept and listed in the messages. Edge-trimmed positions, and the "
                      "unused measurement of a section measured twice, are blanked too.")
        st.button("Apply mask", type="primary", icon=":material/play_arrow:", on_click=ask_step2, args=(an,),
                  width="stretch")
        return
    # no QC information: neither the LAM+ Core QC output nor a workbook with its QualityFlag column
    st.warning("No QC information in this workbook (it is not the output of LAM+ Core QC and has no QualityFlag "
               "column): there is no mask to apply. Every output is marked NOT QC-CHECKED.")
    if an.loaded.layout != "simple" and float(an.p.edge_trim_cm or 0) > 0:
        st.caption("Only the section edges set in step 1 are blanked.")
    st.button("Next step", type="primary", icon=":material/arrow_forward:", on_click=ask_step2, args=(an,),
              width="stretch")


def ask_step2(an):
    an.p.mask_choice = ss().get("mask_choice", C.DEFAULT_MASK_CHOICE)
    request("step2", an=an)


def set_pool(names: list):
    an = ss()["an"]
    for e in an.element_table()["element"]:
        ss()[f"el_{e}"] = e in names


# --------------------------------------------------------------------------- step 3
def _status_for(err: float) -> str:
    Q = C.QUALITY
    return "Good" if err <= Q["good_max_rel_err_pct"] else "Marginal" if err <= Q["marginal_max_rel_err_pct"] else "Reject"


def step3(an):
    step_head(3)
    d = ss()
    tab = an.element_table()
    offered = tab[~tab["suggested_code"].isin(NOT_OFFERED)]
    c1, c2 = st.columns(2)
    c1.button("Suggested", icon=":material/auto_awesome:", on_click=set_pool, args=(an.suggested_pool(),),
              width="stretch", help="LAM+ default: Good quality, not doubtful, not left out by the laboratory")
    c2.button("Clear", icon=":material/deselect:", on_click=set_pool, args=([],), width="stretch")
    c1.button("Include all reliable", icon=":material/verified:", on_click=set_pool, args=(an.sensible_pool(),),
              width="stretch", help="First exploratory PCA: every element that is not doubtful, not left out by the "
                                    "laboratory (Na, Mg, Cl, Co, Cu) and not Reject")
    c2.button("Include all", icon=":material/select_all:", on_click=set_pool, args=(an.all_pool(),),
              width="stretch", help="Every element measured in the sediment, whatever its quality")
    if not an.loaded.voltage_known:
        st.warning("The workbook does not say at which voltage each element was read: only the elements of the table "
                   "are offered, grouped by sheet, and the voltage rules of the LAM+ pool are not applied.")
    if any(sh.est_error for sh in an.loaded.sheets.values()):
        st.caption("No counting error in the table: the quality status uses sqrt(counts) as the error, a rough "
                   "guide only.")
    picked = [e for e in offered["element"] if d.get(f"el_{e}")]
    low = set(an.low_loading) if 4 in an.done else set()
    st.html(f'<div style="margin:.4rem 0 .3rem 0">{U.chip("ticked", str(len(picked)), "dark")}'
            + (U.chip("low loading in the last PCA", ", ".join(sorted(low)), "warn") if low else "") + "</div>")
    choice = an.choice.set_index(["element", "voltage"])
    with st.container(key="elements"):
        ncol = 4
        kv_of = lambda v: float(re.sub(r"[^0-9.]", "", str(v)) or 0)   # 10, 30, 50 kV, always in this order
        # one group per voltage of the file, always 10, 30, 50 kV; each element in the group of its default
        # voltage (NIOZ/Avaatech table), in periodic-table order; another voltage is picked on the card
        for volt in sorted(an.labels, key=kv_of):
            grp = offered[offered["voltage"] == volt]
            grp = grp.iloc[sorted(range(len(grp)), key=lambda i: Lm.order_key(grp["element"].iloc[i]))]
            n_on = sum(1 for e in grp["element"] if d.get(f"el_{e}"))
            st.html(f'<div class="lam-vhead"><span class="lam-dot" style="background:{an.vcol[volt][0]}"></span>'
                    f'{esc(volt)}<span>{n_on} of {len(grp)} ticked</span></div>')
            if not len(grp):
                st.caption("No element has this voltage as its default; it can be picked on the card of an element "
                           "read here too.")
            rows = list(grp.itertuples())
            for k0 in range(0, len(rows), ncol):
                cols = st.columns(ncol, gap="small")
                for c, r in zip(cols, rows[k0:k0 + ncol]):
                    with c.container(border=True):
                        element_card(an, r, choice, low)
    with st.expander("PCA options"):
        st.radio("Zeros and negative counts", ["drop", "half_min"], key="zero_rule", horizontal=True,
                 format_func=lambda k: {"drop": "leave the position out (default)",
                                        "half_min": "half the smallest positive count"}[k])
        st.radio("PCA on the", ["correlation", "covariance", "replicate"], key="scaling",
                 format_func=lambda k: {"correlation": "correlation of the clr values (default)",
                                        "covariance": "covariance of the clr values",
                                        "replicate": "clr scaled by replicate precision"}[k],
                 help="Correlation (clr standardized): every element weighs the same, so the PCA shows how elements "
                      "co-vary whatever their range; parallel analysis is designed for it. Covariance (clr only "
                      "centred, the classic log-ratio PCA of Aitchison, 1983): elements that vary more weigh more; "
                      "in marine cores the carbonate-dilution element (Ca) can take almost all the variance.")
        st.radio("Colour of the points in the biplot", ["depth", "age", "none"], key="biplot_color", horizontal=True,
                 format_func=lambda k: {"depth": "depth (default)", "age": "age", "none": "no colour"}[k],
                 help="Only the colour of the points: depth and age never enter the PCA")
    nxt = next_version(an)
    st.button(f"Run CLR PCA · pool v{nxt}", type="primary", icon=":material/play_arrow:", on_click=ask_step3,
              args=(an,), disabled=len(picked) < 3, width="stretch",
              help=None if len(picked) >= 3 else "Tick at least 3 elements")


def element_card(an, r, choice, low):
    e = r.element
    multi = len(r.voltages) > 1
    with st.container(horizontal=True, vertical_alignment="center", gap="small"):
        st.checkbox(f"**{e}**", key=f"el_{e}", width="content")
        if multi:
            st.selectbox(f"Voltage of {e}", r.voltages, key=f"v_{e}", label_visibility="collapsed", width=84)
    v = ss().get(f"v_{e}", r.voltage) if multi else r.voltage
    row = choice.loc[(e, v)]
    same = v == r.voltage
    status = r.status if same else _status_for(row["median_rel_err_pct"])
    codes = [r.suggested_code] if same and r.suggested_code else []
    if row["suspect"] and "SUSPECT" not in codes:
        codes.append("SUSPECT")
    if e in low:
        codes.append("LOW_LOADING")
    st.html(U.element_line(v, an.vcol[v][0], row["median_rel_err_pct"], status, codes, _why_text(r),
                           show_voltage=False)
            + f'<div class="lam-el" style="margin-top:.15rem;font-size:.66rem">{esc(r.line)}</div>')


def _why_text(r) -> str:
    parts = [f"Z = {r.Z}; {r.line}.", f"Read at {r.voltage}; measured at {', '.join(r.voltages)}.",
             f"Status {r.status}."]
    if r.note:
        parts.append(r.note)
    if r.voltage_note:
        parts.append(r.voltage_note)
    return " ".join(parts)


def ask_step3(an):
    d = ss()
    tab = an.element_table()
    volts = {e: d[f"v_{e}"] for e in tab["element"] if f"v_{e}" in d}
    pool = [e for e in tab["element"] if d.get(f"el_{e}")]
    an.p.zero_rule = d.get("zero_rule", "drop")
    an.p.pca_scaling = d.get("scaling", "correlation")
    an.p.biplot_color = d.get("biplot_color", "depth")
    request("step3", an=an, volts=volts, pool=pool)


# --------------------------------------------------------------------------- step 4
def step4(an):
    st.html(f'<div class="lam-section">Step 4</div><div class="lam-steptitle">CLR PCA · pool v{an.ses.pool_version}'
            f'</div><div class="lam-stephelp">{esc(STEP_HELP[4])}</div>')
    if 4 not in an.done:
        st.info("Run the PCA in step 3 first.")
        return
    k = max(1, an.pca["n_significant"])
    cards = [(f"{an.vt.iloc[i]['explained_variance_pct']:.1f}%", f"PC{i + 1}") for i in range(k)]
    if k > 1:
        cards.append((f"{an.vt.iloc[:k]['explained_variance_pct'].sum():.1f}%", f"PC1-PC{k} together"))
    cards.append((f"{len(an.pr.clr):,}", "positions in the PCA"))
    st.html(f'<div style="font-size:.85rem;margin-bottom:.4rem">{k} components pass parallel analysis '
            f'({len(an.pool)} elements):</div>' + U.kpis(cards, per_row=3, small=True))
    low = an.low_loading
    if low:
        st.button("Untick the low-loading elements and refine", icon=":material/tune:",
                  on_click=lambda: (set_pool([e for e in an.pool if e not in low]), go(3)), width="stretch")
    c1 = c2 = st
    c1.button("Refine pool", icon=":material/tune:", on_click=go, args=(3,), width="stretch")
    c2.button("Write workbook", type="primary", icon=":material/save:", on_click=go, args=(5,), width="stretch")


def history_table(an) -> pd.DataFrame:
    return pd.DataFrame([{"Pool": f"v{h['version']}", "Elements": len(h["pool"]), "PCs": h["n_pcs"],
                          "PCA scaling": h.get("settings", {}).get("PCA scaling", ""),
                          "Variance of each PC (%)": ", ".join(f"{v:.1f}" for v in h.get("pcs_pct", [])),
                          "Change": "; ".join(x for x in [f"+{', '.join(h['added'])}" if h["added"] else "",
                                                           f"−{', '.join(h['removed'])}" if h["removed"] else ""] if x)
                          or h["note"]} for h in an.history])


# --------------------------------------------------------------------------- step 5
def browse_folder():
    """Folder dialog of the computer the app runs on (the interface runs locally)."""
    code = ("import tkinter as tk; from tkinter import filedialog; r = tk.Tk(); r.withdraw(); "
            "r.attributes('-topmost', True); print(filedialog.askdirectory(title='Output folder'))")
    try:
        out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=600)
        path = out.stdout.strip()
        if path:
            ss()["out_root"] = str(Path(path))
    except Exception as e:  # noqa: BLE001
        ss()["flash"] = ("info", f"The folder dialog is not available here ({e}); type the folder instead.")


def step5(an):
    step_head(5)
    d = ss()
    # a new session or another core starts from the default folder, so a run is never written by mistake where
    # another core (or an earlier v1 of the same core) was saved; inside the session the folder chosen is kept
    if d.get("out_root_core") != an.p.core or not d.get("out_root"):
        d["out_root"], d["out_root_core"] = str(default_root()), an.p.core
    if d.get("layout") not in ("lamplus", "flat"):
        d["layout"] = d["prefs"].get("layout") if d["prefs"].get("layout") in ("lamplus", "flat") else "lamplus"
    st.text_input("Output folder", key="out_root",
                  help="A new session or another core starts from the default folder; the folder you choose is kept "
                       "for the next versions of this session.")
    c1 = c2 = st
    c1.button("Browse for a folder…", icon=":material/folder_open:", on_click=browse_folder, width="stretch",
              help="Opens the folder dialog of this computer")
    last = d["prefs"].get("out_root")
    if last and Path(last) != Path(d["out_root"]):
        c2.button("Use the last folder", icon=":material/history:", width="stretch", help=last,
                  on_click=lambda: d.update(out_root=last))
    with st.expander("Folder layout"):
        st.radio("Folders inside it", ["lamplus", "flat"], key="layout", label_visibility="collapsed",
                 format_func=lambda k: {"lamplus": "A folder for the core, then one per pool version (default)",
                                        "flat": "One folder per pool version, directly in the output folder"}[k])
    save_selection(an)
    plan = save_plan(an)
    if plan:
        def what(it):
            parts = ([t("workbook")] if it["workbook"] else []) + ([t("age model workbook")] if it["age_workbook"]
                                                                   else [])
            parts += [t("{a} figures").format(a=len(it["figures"]))] if it["figures"] else []
            return " + ".join(parts)
        rows = "".join(f'<li><code style="word-break:break-all">'
                       f'{esc(run_dir_name(d["out_root"] or ".", an.p.core, d["layout"], v))}</code>'
                       f'<small> · {esc(what(it))}</small></li>' for v, it in plan.items())
        st.html(f'<div class="lam-help"><b>{esc(t("Will be written to"))}</b><ul class="lam-ul">{rows}</ul>'
                f'<small>{esc(t("Each pool version gets its own folder, with the activity log, session.json and notas.md."))}'
                f'</small></div>')
    st.button(t("Write the selection") if plan else t("Tick something to write"), type="primary",
              icon=":material/save:", on_click=ask_step5, args=(an,), width="stretch", disabled=not plan)
    if d["last_export"]:
        st.button("Open the folder", icon=":material/folder_open:", on_click=open_folder,
                  args=(Path(d["last_export"]),), width="stretch")


def _fig_labels(an, v) -> list:
    key = ("figlist", ss()["gen"], v)
    if key not in ss()["figcache"]:
        ss()["figcache"][key] = an.figure_list(v)
    return ss()["figcache"][key]


def _fig_key(v, lab: str) -> str:
    return f"svf_{v}_" + re.sub(r"\W", "", lab)


def has_age(an, v) -> bool:
    st_ = an.states.get(v)
    return (st_.get("age_model") if st_ else an.age_model) is not None


def pick_all(an, versions: list, on: bool = True):
    for v in an.versions:
        sel = v in versions and on
        ss()[f"sv_{v}_wb"] = sel
        ss()[f"sv_{v}_age"] = sel and has_age(an, v)
        for lab, _ in _fig_labels(an, v):
            ss()[_fig_key(v, lab)] = sel


def save_selection(an):
    """What to write, per pool version: the workbook and any figure."""
    d = ss()
    section_label("What to write")
    vers = an.versions or [an.ses.pool_version]
    if not any(f"sv_{v}_wb" in d for v in vers):
        pick_all(an, [an.view or vers[-1]])
    per_row = 2
    for r in range(0, len(vers), per_row):
        row = vers[r:r + per_row]
        cols = st.columns(per_row)
        for c, v in zip(cols, row):
            c.button(f"All of v{v}", key=f"svb_all_{v}", on_click=pick_all, args=(an, [v]), width="stretch")
    # always on their own row, centred under the versions
    c1, c2 = st.columns(2)
    if len(vers) > 1:
        c1.button("All pools", key="svb_all", on_click=pick_all, args=(an, vers), width="stretch")
    (c2 if len(vers) > 1 else c1).button("Clear", key="svb_none", on_click=pick_all, args=(an, [], False),
                                         width="stretch")
    hist = {h["version"]: h for h in an.history}
    for v in vers:
        h = hist.get(v, {})
        figs = _fig_labels(an, v)
        n_f = sum(bool(d.get(_fig_key(v, lab))) for lab, _ in figs)
        tick = "✓ " if (d.get(f"sv_{v}_wb") or d.get(f"sv_{v}_age") or n_f) else ""
        head = tick + t("pool v{a} · {b} elements · {c} PCs").format(a=v, b=len(h.get("pool", [])),
                                                                     c=h.get("n_pcs", "")) \
            + (f" · {t('shown now')}" if v == an.view else "")
        with st.expander(head, expanded=v == an.view):
            st.html(f'<div class="lam-sub">{esc(t("Workbooks (Excel)"))}</div>')
            st.checkbox("Main workbook: data, CLR, ratios and PCA", key=f"sv_{v}_wb")
            if has_age(an, v):
                st.checkbox("Age model workbook: tie points, model and sedimentation rate", key=f"sv_{v}_age")
            st.html(f'<div class="lam-sub">{esc(t("Figures (PNG and SVG)"))} · {n_f}/{len(figs)}</div>'
                    f'<div class="lam-figgroup">{esc(t("Summary, input and depth"))}</div>')
            shared_done = False
            for lab, desc in figs:
                if not is_shared_figure(lab) and not shared_done:
                    shared_done = True
                    st.html(f'<div class="lam-figdiv">{esc(t("Pool v{a}: element pool, PCA, CLR and ratios").format(a=v))}</div>')
                st.checkbox(f"{lab.replace('Fig ', '')} · {t(desc)}", key=_fig_key(v, lab))


def save_plan(an) -> dict:
    d = ss()
    plan = {}
    for v in an.versions or [an.ses.pool_version]:
        wb, age = bool(d.get(f"sv_{v}_wb")), bool(d.get(f"sv_{v}_age")) and has_age(an, v)
        figs = [lab for lab, _ in _fig_labels(an, v) if d.get(_fig_key(v, lab))]
        if wb or age or figs:
            plan[v] = {"workbook": wb, "age_workbook": age, "figures": figs}
    return plan


def inside_code_folder(root) -> bool:
    """Results never go inside the folder of the app (nor the laboratory's code folder C:\\AI-Python-source)."""
    r = Path(root).resolve()
    app_dir = U.ASSETS.parent.resolve()
    return r == app_dir or app_dir in r.parents or r.as_posix().lower().startswith("c:/ai-python-source")


def ask_step5(an):
    d = ss()
    root = (d.get("out_root") or "").strip().strip('"')
    if not root:
        d["flash"] = ("error", "Choose an output folder.")
        return
    if inside_code_folder(root):
        d["flash"] = ("error", "Results are never written inside the folder of the app: choose another folder.")
        return
    an.p.output_root, an.p.layout = root, d["layout"]
    save_prefs(out_root=root, layout=d["layout"])
    request("step5", an=an, plan=save_plan(an))


def open_folder(path: Path):
    try:
        if sys.platform.startswith("win"):
            os.startfile(path)  # noqa: S606
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(path)])
        else:
            subprocess.Popen(["xdg-open", str(path)])
    except Exception:
        ss()["flash"] = ("info", f"Open it by hand: {path}")


# --------------------------------------------------------------------------- step 6
def toggle_element(list_key: str, comp_key: str):
    v = ss().get(comp_key)
    sym = (v.get("toggle") if hasattr(v, "get") else getattr(v, "toggle", None)) if v is not None else None
    if not sym:
        return
    an = ss()["an"]
    cand = [e for e in an.areas.columns if Lm.symbol(e) == sym]
    cur = list(ss().get(list_key) or [])
    for e in cand[:1]:
        cur = [x for x in cur if x != e] if e in cur else cur + [e]
    ss()[list_key] = sorted(cur, key=Lm.order_key)


def periodic_picker(an, items: list, selected: list, key: str, list_key: str):
    cells = []
    for e in items:
        v = an.volt_of.get(e)
        col = an.vcol[v][0] if v in an.vcol else U.ACCENT
        cells.append({"symbol": Lm.symbol(e), "state": "on" if e in selected else "off", "color": col, "sub": v or "",
                      "title": f"{e} · {v} · {Lm.label(e)} · click to {'remove' if e in selected else 'add'}"})
    PT(data={"html": U.periodic_html(cells, clickable=True)}, key=key,
       on_toggle_change=lambda: toggle_element(list_key, key))
    legend = "".join(f'<span><i style="background:{c[0]}"></i>{esc(v)}</span>' for v, c in an.vcol.items())
    st.html(f'<div class="lam-legend" style="margin:.2rem 0 .4rem 0">{legend}<span>filled = plotted · '
            'outline = click to add · grey = not measured</span></div>')


def step6(an):
    step_head(6)
    d = ss()
    for k, v in {"x_kind": "Counts", "x_axis": "Depth", "x_smooth": an.p.smooth_points,
                 "x_counts": [e for e in an.pool[:6]], "x_clr": an.pool[:6]}.items():
        d.setdefault(k, v)
    d["x_clr"] = [e for e in d["x_clr"] if e in an.pool] or an.pool[:6]
    kind = st.segmented_control("Plot", ["Counts", "CLR", "Ratios", "PCs"], key="x_kind", required=True)
    if kind == "PCs":
        vers = an.versions or [an.view]
        if len(vers) > 1:
            d.setdefault("x_versions", [an.view])
            d["x_versions"] = [v for v in d["x_versions"] if v in vers] or [an.view]
            st.pills("Pool versions to explore", vers, key="x_versions", selection_mode="multi",
                     format_func=lambda x: f"v{x}",
                     help="Several versions: each PC is drawn once per version, side by side, with the sign of "
                          "the other versions aligned with the first one. The other tabs show the version picked "
                          "on top of the results.")
        sel = d.get("x_versions") or [an.view]
        hist = {h["version"]: h for h in an.history}
        n_sig = max([max(2, int(hist[v]["n_pcs"])) for v in sel if v in hist] or [2])
        opts = [f"PC{i + 1}" for i in range(n_sig)]
        d.setdefault("x_pcs", opts[:2])
        d["x_pcs"] = [x for x in d["x_pcs"] if x in opts] or opts[:2]
        st.pills("Components (significant in the versions chosen)", opts, key="x_pcs", selection_mode="multi")
    else:
        version_picker(an, "view_v_left", "Pool version to explore")
    if kind == "Counts":
        st.caption("Counts of any element measured, at the voltage it is read. Choose the elements in the periodic "
                   "table on the right.")
    elif kind == "CLR":
        st.caption(f"clr of the elements of pool v{an.ses.pool_version}. Choose them in the periodic table on the "
                   "right.")
    elif kind == "Ratios":
        els = sorted(an.areas.columns, key=Lm.order_key)
        d.setdefault("x_num", "Ti" if "Ti" in els else els[0])
        d.setdefault("x_den", "Ca" if "Ca" in els else els[1])
        c1, c2 = st.columns(2)
        c1.selectbox("Numerator", els, key="x_num")
        c2.selectbox("Denominator", els, key="x_den")
        st.button("Add this ratio", icon=":material/add:", on_click=add_ratio, width="stretch")
        if not d["ratios_sel"]:
            d["ratios_sel"] = [f"{a}/{b}" for a, b, *_ in C.DEFAULT_RATIOS if a in els and b in els][:6]
            d["x_ratios"] = list(d["ratios_sel"])
        st.pills("Ratios (ln)", d["ratios_sel"], selection_mode="multi", key="x_ratios")
    c1, c2 = st.columns(2)
    if not an.has_age:
        d["x_axis"] = "Depth"
    c1.segmented_control("Position", ["Depth", "Age"] if an.has_age else ["Depth"], key="x_axis", required=True)
    c2.toggle("Invert axes", key="x_invert", help="Position along the horizontal axis, panels stacked")
    st.slider("Running median (points)", 0, 101, step=2, key="x_smooth")
    explore_save_panel(an)


def explore_save_panel(an):
    """Write the plot on the right (figure and its table) to its own folder, without going through step 5."""
    d = ss()
    section_label("Save this plot")
    c1, c2 = st.columns(2)
    d.setdefault("x_save_fig", True)
    d.setdefault("x_save_tab", True)
    c1.checkbox("Figure (PNG and SVG)", key="x_save_fig")
    c2.checkbox("Table (Excel)", key="x_save_tab")
    ok = d.get("x_save_fig") or d.get("x_save_tab")
    st.button(t("Save the selection") if ok else t("Tick something to write"), key="x_save", type="primary",
              icon=":material/save:", on_click=save_exploration, args=(an,), width="stretch", disabled=not ok,
              help="Writes to an exploration folder in the core folder, next to the pool folders; uses the output "
                   "folder of step 5.")
    if d.get("last_explore"):
        st.button("Open the folder", key="x_open", icon=":material/folder_open:", on_click=open_folder,
                  args=(Path(d["last_explore"]),), width="stretch")


def save_exploration(an):
    d = ss()
    root = Path(d.get("out_root") or d["prefs"].get("out_root", str(default_root())))
    if inside_code_folder(root):
        d["flash"] = ("error", "Results are never written inside the folder of the app: choose another folder in step 5.")
        return
    try:
        out, kind, items = explore_current(an)
        folder = root / an.p.core / f"exploration_{time.strftime('%Y-%m-%d_%H%M%S')}"
        folder.mkdir(parents=True, exist_ok=True)
        what = "-".join(x.replace("/", "_").replace(" · ", "_") for x in items)[:60]
        stem = f"{an.p.core}_CoreExplorer_explore_{kind.lower()}_{what}"
        if d.get("x_save_fig"):
            (folder / f"{stem}.png").write_bytes(fig_bytes(out, "png"))
            (folder / f"{stem}.svg").write_bytes(fig_bytes(out, "svg"))
        if d.get("x_save_tab"):
            (folder / f"{stem}.xlsx").write_bytes(table_xlsx(out))
        d["last_explore"] = str(folder)
        d["flash"] = ("success", f"Exploration saved in {folder}")
    except Exception as e:  # noqa: BLE001
        d["flash"] = ("error", f"Could not save the exploration: {e}")


def add_ratio():
    d = ss()
    r = f"{d['x_num']}/{d['x_den']}"
    if d["x_num"] != d["x_den"] and r not in d["ratios_sel"]:
        d["ratios_sel"].append(r)
        d["x_ratios"] = list(d.get("x_ratios") or []) + [r]


# --------------------------------------------------------------------------- step 7
CMP_KINDS = {"pca": "PCA: variance, loadings, scores against depth or age",
             "biplots": "PCA biplots side by side",
             "loadings": "Loadings and their difference (heat map)",
             "clr": "clr of the elements in both pools",
             "age": "Age models and PC1 on each age axis"}


def cmp_pair(an):
    vers = [h["version"] for h in an.history]
    d = ss()
    if d.get("cmp_a") not in vers:
        d["cmp_a"] = vers[-2]
    if d.get("cmp_b") not in vers:
        d["cmp_b"] = vers[-1]
    ha = next(h for h in an.history if h["version"] == d["cmp_a"])
    hb = next(h for h in an.history if h["version"] == d["cmp_b"])
    return ha, hb


def step7(an):
    step_head(7)
    d = ss()
    vers = [h["version"] for h in an.history]
    cmp_pair(an)
    c1, c2 = st.columns(2)
    c1.selectbox("Version A", vers, key="cmp_a", format_func=lambda x: f"pool v{x}")
    c2.selectbox("Version B", vers, key="cmp_b", format_func=lambda x: f"pool v{x}")
    ha, hb = cmp_pair(an)
    has_age = not same_age(ha, hb)
    opts = [k for k in CMP_KINDS if k != "age" or has_age]
    if d.get("cmp_show") is None:                      # first visit: everything shown; "Clear all" keeps an empty list
        d["cmp_show"] = list(opts)
    d["cmp_show"] = [k for k in d["cmp_show"] if k in opts]
    st.pills("Compare", opts, key="cmp_show", selection_mode="multi", format_func=CMP_KINDS.get)
    b1, b2 = st.columns(2)                             # side by side, under the options
    b1.button("Show all", key="btn_cmp_all", on_click=lambda: d.update(cmp_show=list(opts)),
              disabled=set(d["cmp_show"]) == set(opts), width="stretch")
    b2.button("Clear all", key="btn_cmp_none", on_click=lambda: d.update(cmp_show=[]),
              disabled=not d["cmp_show"], width="stretch")
    both_age = bool(ha.get("age")) and bool(hb.get("age"))
    if not both_age:
        d["cmp_axis"] = "Depth"
    d.setdefault("cmp_axis", "Depth")
    c1, c2 = st.columns(2)
    c1.segmented_control("Position axis", ["Depth", "Age"], key="cmp_axis", required=True, disabled=not both_age,
                         help="For the PC scores, the clr comparison and the colour of the biplots. Age needs an age "
                              "model in both versions; each version is drawn on its own age axis.")
    n_both = max(2, min(ha["n_pcs"], hb["n_pcs"]))
    pcs = list(range(n_both))
    d.setdefault("cmp_bx", 0)
    d.setdefault("cmp_by", 1)
    if d["cmp_bx"] not in pcs:
        d["cmp_bx"] = 0
    if d["cmp_by"] not in pcs or d["cmp_by"] == d["cmp_bx"]:
        d["cmp_by"] = next(i for i in pcs if i != d["cmp_bx"])
    if "biplots" in (d.get("cmp_show") or []):
        b1, b2 = c2.columns(2)
        b1.selectbox("Biplot x", pcs, key="cmp_bx", format_func=lambda i: f"PC{i + 1}")
        b2.selectbox("Biplot y", [i for i in pcs if i != d["cmp_bx"]], key="cmp_by", format_func=lambda i: f"PC{i + 1}",
                     help="Components significant in both versions")
    if not has_age:
        st.caption("Age models: neither version has one." if not (ha.get("age") or hb.get("age"))
                   else "Age models: both versions use the same one, so there is nothing to compare.")
    st.caption("Both versions must come from this session. To compare different PCA options on the same pool, run "
               "step 3 again with only that option changed.")
    cmp_save_panel(an, opts)


def same_age(ha: dict, hb: dict) -> bool:
    """True when the two versions have no age model, or the same one."""
    a, b = ha.get("age"), hb.get("age")
    if a is None and b is None:
        return True
    if a is None or b is None:
        return False
    try:
        return a["label"] == b["label"] and a["grid"].reset_index(drop=True).equals(b["grid"].reset_index(drop=True))
    except Exception:  # noqa: BLE001
        return False


CMP_NUM = {"pca": "7.1", "biplots": "7.2", "loadings": "7.3", "clr": "7.4", "age": "7.5"}


def cmp_figure(an, kind: str, ha: dict, hb: dict) -> dict:
    d = ss()
    axis = "age" if d.get("cmp_axis") == "Age" else "depth"
    pcs = (int(d.get("cmp_bx", 0)), int(d.get("cmp_by", 1)))
    key = ("cmp", kind, ha["version"], hb["version"], axis if kind in ("pca", "clr", "biplots") else "",
           pcs if kind == "biplots" else ())
    cache = ss()["figcache"]
    if key not in cache:
        fn = {"pca": F.compare_pools_figure, "biplots": F.compare_biplots_figure, "loadings": F.loading_diff_figure,
              "clr": F.clr_compare_figure, "age": F.age_compare_figure}[kind]
        num = CMP_NUM[kind]
        kw = ({"axis": axis} if kind in ("pca", "clr") else {"pcs": pcs, "color_by": axis} if kind == "biplots"
              else {})
        info = an.info
        cache[key] = figure_out(lambda: fn(ha, hb, info=info, kicker=f"Figure {num}  ·  Compare versions", **kw))
        cache[key]["num"] = num
    return cache[key]


def cmp_tables(ha: dict, hb: dict) -> dict:
    va, vb = f"v{ha['version']}", f"v{hb['version']}"
    sa_, sb_ = dict(ha["settings"]), dict(hb["settings"])
    for h, s_ in ((ha, sa_), (hb, sb_)):      # results worth seeing next to the settings
        s_["Elements in the pool"] = str(len(h["pool"]))
        s_["Significant PCs (parallel analysis)"] = str(h["n_pcs"])
        s_["Variance of the significant PCs (%)"] = ", ".join(f"PC{i + 1} {v:.1f}" for i, v in
                                                            enumerate(h.get("pcs_pct", [])))
    sett = pd.DataFrame([{"Setting": k, va: str(sa_.get(k, "")), vb: str(sb_.get(k, "")),
                          "Changed": "yes" if str(sa_.get(k, "")) != str(sb_.get(k, "")) else ""}
                         for k in dict.fromkeys(list(sa_) + list(sb_))])
    els = sorted(set(ha["pool"]) | set(hb["pool"]), key=Lm.order_key)
    el = pd.DataFrame({"Element": els, va: [ha["voltages"].get(e, "") if e in ha["pool"] else "" for e in els],
                       vb: [hb["voltages"].get(e, "") if e in hb["pool"] else "" for e in els]})
    el["Change"] = ["only in A" if r[vb] == "" else "only in B" if r[va] == "" else
                    ("voltage changed" if r[va] != r[vb] else "") for _, r in el.iterrows()]
    n = max(len(ha["variance"]), len(hb["variance"]))
    var = pd.DataFrame({"PC": [f"PC{i + 1}" for i in range(n)],
                        f"{va} variance (%)": list(ha["variance"]["explained_variance_pct"].round(2)) + [np.nan] * (n - len(ha["variance"])),
                        f"{vb} variance (%)": list(hb["variance"]["explained_variance_pct"].round(2)) + [np.nan] * (n - len(hb["variance"]))})
    return {"Settings": sett, "Elements": el, "Variance": var}


def settings_html(df: pd.DataFrame, single: bool = False) -> str:
    """Settings of two versions as a wrapped table; rows that differ are marked (single: one version)."""
    va, vb = df.columns[1], df.columns[2]
    chip = esc(t("changed"))
    rows = "".join(
        f'<tr class="{"chg" if r["Changed"] else ""}"><td>{esc(t(r["Setting"]))}'
        f'{f" <span class=chip>{chip}</span>" if r["Changed"] else ""}</td>'
        f'<td>{esc(t(r[va]))}</td>' + ("" if single else f'<td>{esc(t(r[vb]))}</td>') + "</tr>"
        for _, r in df.iterrows())
    head = f"<th>{esc(t('Setting'))}</th><th>{esc(va)}</th>" + ("" if single else f"<th>{esc(vb)}</th>")
    return ('<style>.lam-cmp{width:100%;border-collapse:collapse;font-size:.88rem;margin:.3rem 0 1rem}'
            '.lam-cmp th{text-align:left;font-weight:600;color:#5b6660;border-bottom:1px solid #dcd8d0;padding:.4rem .5rem}'
            '.lam-cmp td{vertical-align:top;padding:.4rem .5rem;border-bottom:1px solid #ece8e1;'
            'overflow-wrap:anywhere;word-break:break-word}'
            '.lam-cmp td:first-child{width:24%;color:#3b4540}.lam-cmp td:not(:first-child){width:38%}'
            '.lam-cmp tr.chg td{background:#FBF3E6}'
            '.lam-cmp .chip{font-size:.72rem;color:#9a5b12;border:1px solid #e3c08e;border-radius:9px;padding:0 .4rem;'
            'margin-left:.3rem;white-space:nowrap}</style>'
            f'<table class="lam-cmp"><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table>')


def comparison_tab(an):
    ha, hb = cmp_pair(an)
    if ha["version"] == hb["version"]:
        st.info("Choose two different versions on the left.")
        return
    tabs = cmp_tables(ha, hb)
    st.html('<div class="lam-section">What differs between the two versions</div>' + settings_html(tabs["Settings"]))
    for kind in ss().get("cmp_show") or []:
        with st.spinner("Drawing…"):
            out = cmp_figure(an, kind, ha, hb)
        st.image(out["png"], width="stretch")
        c1, c2, _ = st.columns([1, 1, 3])
        stem = f"{an.p.core}_CoreExplorer_compare_v{ha['version']}-v{hb['version']}-{out['num'].replace('.', '')}.{kind}"
        c1.download_button("PNG", lambda o=out: fig_bytes(o, "png"), file_name=f"{stem}.png", mime="image/png",
                           icon=":material/image:", key=f"cmp_png_{kind}", width="stretch", on_click="ignore")
        c2.download_button("SVG", lambda o=out: fig_bytes(o, "svg"), file_name=f"{stem}.svg", mime="image/svg+xml",
                           icon=":material/draw:", key=f"cmp_svg_{kind}", width="stretch", on_click="ignore")
    st.html('<div class="lam-section" style="margin-top:1rem">Elements</div>')
    show_df(tabs["Elements"])


def cmp_save_panel(an, opts: list):
    """What to write for this comparison, independent of what is shown."""
    d = ss()
    section_label("Save this comparison")
    for k in opts:
        d.setdefault(f"cs_{k}", k in (d.get("cmp_show") or []))
    d.setdefault("cs_tables", True)
    for k in opts:
        st.checkbox(f"{CMP_NUM[k]} · {t(CMP_KINDS[k])}", key=f"cs_{k}")
    st.checkbox("Tables (Excel): settings, elements, variance, loadings", key="cs_tables")
    pick = [k for k in opts if d.get(f"cs_{k}")]
    st.button(t("Save the selection") if (pick or d.get("cs_tables")) else t("Tick something to write"),
              type="primary", icon=":material/save:", on_click=save_comparison, args=(an, pick, d.get("cs_tables")),
              width="stretch", disabled=not (pick or d.get("cs_tables")),
              help="Writes to a compare_vA-vB folder in the core folder, next to the pool folders; uses the output "
                   "folder of step 5.")
    if d.get("last_cmp"):
        st.button("Open the folder", key="cmp_open", icon=":material/folder_open:", on_click=open_folder,
                  args=(Path(d["last_cmp"]),), width="stretch")


def save_comparison(an, kinds=None, tables=True):
    d = ss()
    ha, hb = cmp_pair(an)
    kinds = list(d.get("cmp_show") or []) if kinds is None else list(kinds)
    root = Path(d.get("out_root") or d["prefs"].get("out_root", str(default_root())))
    if inside_code_folder(root):
        d["flash"] = ("error", "Results are never written inside the folder of the app: choose another folder in step 5.")
        return
    folder = root / an.p.core / f"compare_v{ha['version']}-v{hb['version']}_{time.strftime('%Y-%m-%d_%H%M')}"
    try:
        (folder / "figures").mkdir(parents=True, exist_ok=True)
        for kind in kinds:
            out = cmp_figure(an, kind, ha, hb)
            stem = f"{an.p.core}_CoreExplorer_compare_v{ha['version']}-v{hb['version']}-{out['num'].replace('.', '')}.{kind}"
            (folder / "figures" / f"{stem}.png").write_bytes(fig_bytes(out, "png"))
            (folder / "figures" / f"{stem}.svg").write_bytes(fig_bytes(out, "svg"))
        if tables:
            with pd.ExcelWriter(folder / f"{an.p.core}_CoreExplorer_compare_v{ha['version']}-v{hb['version']}.xlsx") as w:
                for name, df in cmp_tables(ha, hb).items():
                    df.to_excel(w, sheet_name=name, index=False)
                for h in (ha, hb):
                    h["loadings"].to_excel(w, sheet_name=f"Loadings v{h['version']}")
        if not kinds:
            (folder / "figures").rmdir()
        d["last_cmp"] = str(folder)
        d["flash"] = ("success", f"Comparison saved in {folder}")
    except Exception as e:  # noqa: BLE001
        d["flash"] = ("error", f"Could not save the comparison: {e}")


# --------------------------------------------------------------------------- message board
def messages(an) -> tuple:
    """(title, items, actions) for the step that is open. items: (severity, html); actions: (label, step)."""
    k = ss()["step"]
    if an is None:
        return ("Start here", [("next", "Load an Avaatech workbook in <b>step 0</b>: the output of LAM+ Core QC, or "
                                        "the RAW export.")], [])
    items, acts = [], []
    issues = an.ses.issues
    warn = [i for i in issues if i["severity"] in ("warning", "error") and "Section name differs" not in i["message"]]
    if getattr(an, "blocked", False):
        return ("Stopped", [("error", "A blocking problem stops the analysis: " + esc("; ".join(
            f"{r['sheet']}: {r['issue']}" for _, r in an.check[an.check["severity"] == "error"].iterrows())))], [])
    if k <= 1 and 1 not in an.done:
        n_dc = int((an.check["severity"] != "info").sum())
        if an.loaded.layout == "simple":
            items.append(("done", f"Read <b>{esc(Path(an.p.input_path).name)}</b>: simple table, "
                                  f"{len(an.labels)} sheet(s) of element counts."))
        elif an.loaded.other_lab:
            items.append(("done", f"Read <b>{esc(Path(an.p.input_path).name)}</b>: {len(an.labels)} voltages, "
                                  "RAW workbook with its composite depth."))
        else:
            items.append(("done", f"Read <b>{esc(Path(an.p.input_path).name)}</b>: {len(an.labels)} voltages, "
                                  f"{an.loaded.mode} workbook" + (" (edited)" if an.loaded.edited else "") + "."))
        if an.loaded.mode == "RAW" and an.loaded.layout != "simple":
            items += [("info", esc(i["message"]) + ".") for i in issues
                      if i["step"].startswith("0") and i["message"].startswith(("Replicates in the file",
                                                                                 "No replicates in the file"))]
        if an.loaded.edited or an.loaded.has_file_age:
            sh0 = next(iter(an.loaded.sheets.values()))
            # \u2060 (invisible) keeps a column name such as "Depth (cm)" from being translated as a label
            found = ([f"composite depth <b>\u2060{esc(sh0.file_depth_col)}</b>"] if an.loaded.edited else []) + \
                    ([f"age <b>\u2060{esc(sh0.file_age_col)}</b>"] if an.loaded.has_file_age else [])
            items.append(("info", "Already in the workbook: " + " and ".join(found) + "; used in step 1 "
                                  "(you can choose another age model there)."))
        if an.loaded.layout == "simple" or not an.loaded.voltage_known:
            items += [("warning" if i["severity"] != "info" else "info", esc(i["message"])) for i in issues
                      if i["step"].startswith("0") and ("units" in i["message"] or "voltage" in i["message"]
                                                         or "goes back" in i["message"])]
        items.append(("info" if not n_dc else "warning",
                      f"Data check: {n_dc} item(s) to look at (Tables › Input and diagnosis › Data check). "
                      "Nothing was changed in the data." if n_dc else "Data check: no problem found."))
        items += [("warning", esc(i["message"])) for i in issues if "measured" in i["message"] and "times" in i["message"]]
        items.append(("next", "Next: <b>step 1</b>, composite depth and age model."))
        return ("Load and check", items, [])
    if k == 1 or (k == 2 and 2 not in an.done):
        fs = an.flag_state
        n_open = sum(v != "resolved" for v in fs.values())
        if an.loaded.layout == "simple":
            items.append(("done", "One record, placed by the " + ("depth" if an.loaded.record_axis == "depth"
                                                                  else "age") + " of the file."))
        else:
            items.append(("done", f"{len(an.table)} sections joined by <b>{esc(an.p.depth_method)}</b>; "
                                  f"{len(an.breaks)} place(s) where the depth does not increase."))
        if fs:
            items.append(("warning" if n_open else "info",
                          f"{len(fs)} sections flagged: {len(fs) - n_open} resolved, {n_open} not resolved "
                          "(Tables › Sections: yellow resolved, red not resolved)."))
        if an.age_model is not None:
            items.append(("done", "Age model: " + esc(A.method_text(an.age_model))))
            items += [("warning", "Age model: " + esc(n)) for n in an.age_model.notes]
        items += [("warning", esc(i["message"])) for i in warn if i["step"].startswith("1")][:6]
        items.append(("next", "Next: <b>step 2</b>, mask the positions flagged by the QC." if an.loaded.mode == "QC"
                      else "Next: <b>step 2</b> (no QC information in this workbook: nothing to mask)."))
        return ("Depth and age", items, [])
    if k in (2, 3) and 3 not in an.done or k == 3:
        q = an.quality_base
        never = q[q["suggested_code"].isin(["NOT_SEDIMENT", "OVERLAP"])]
        if 2 in an.done:
            items.append(("done", f"Masked: {esc(an.mres.choice)}; {an.n_masked:,} positions blanked (rows kept)."))
        if len(never):
            items.append(("info", "<b>Never in a pool</b> (instrument and overlapped lines): " + "; ".join(
                f"<b>{esc(r['element'])}</b> ({esc(r['voltage'])}): {esc(r['note'])}" for _, r in never.iterrows())))
        labd = q[q["suggested_code"] == "LAB_DEFAULT"]
        if len(labd):
            items.append(("info", "Left out of the LAM+ default pool (tick them to add them back): " + "; ".join(
                f"<b>{esc(r['element'])}</b>: {esc(r['note'])}" for _, r in labd.iterrows())))
        sus = q[q["suggested_code"] == "SUSPECT"]
        if len(sus):
            items.append(("warning", "Doubtful lines: " + "; ".join(f"<b>{esc(r['element'])}</b>: {esc(r['note'])}"
                                                                    for _, r in sus.iterrows())))
        sw = q[q["voltage_note"].fillna("").str.contains("read at")]
        items += [("warning", f"<b>{esc(r['element'])}</b> {esc(r['voltage_note'])}") for _, r in sw.iterrows()]
        meth = q[q["method_note"].fillna("") != ""]
        if len(meth):
            items.append(("info", "Method limits: " + "; ".join(f"<b>{esc(r['element'])}</b>: {esc(r['method_note'])}"
                                                               for _, r in meth.iterrows())))
        items.append(("next", "Tick the elements and press <b>Run CLR PCA</b>."))
        return ("Element pool", items, [])
    if k == 4:
        vt, kk = an.vt, max(1, an.pca["n_significant"])
        pcs = ", ".join(f"PC{i + 1} {vt.iloc[i]['explained_variance_pct']:.1f}%" for i in range(kk))
        items.append(("done", f"<b>Pool v{an.ses.pool_version}</b> ({len(an.pool)} elements, {len(an.pr.clr):,} "
                              f"positions): {kk} components pass parallel analysis: {pcs}."))
        if an.low_loading:
            items.append(("warning", "Low loading on every significant PC (communality &lt; 0.3): "
                          f"<b>{esc(', '.join(an.low_loading))}</b>. Removing them is a suggestion, not a rule."))
        if len(an.history) > 1:
            items.append(("info", "Pool versions: " + "; ".join(
                f"v{h['version']} {len(h['pool'])} el., {h['n_pcs']} PCs"
                + (f" (+{', '.join(h['added'])})" if h["added"] else "")
                + (f" (−{', '.join(h['removed'])})" if h["removed"] else "") for h in an.history)
                + ". Compare them in step 7, Compare versions."))
        items.append(("next", "Next: refine the pool and run again, or write the workbook (buttons at the bottom "
                              "left). Steps 5 and 6 can be opened without saving."))
        return (f"CLR PCA · pool v{an.ses.pool_version}", items, [])
    if k == 5:
        if ss()["last_export"]:
            items.append(("done", f"Saved in <code>{esc(ss()['last_export'])}</code>."))
            items.append(("next", "Next: look at any element, clr or ratio in <b>step 6 Manual exploration</b> "
                                  "(nothing changes), or go back to <b>step 3</b> for a new pool selection "
                                  f"(it becomes pool v{next_version(an)})."))
            return ("Saved", items, [("Manual exploration", 6), ("New pool selection", 3)])
        items.append(("next", "Tick what to write for each pool version on the left, then write the selection. "
                              "Each version gets its own folder."))
        return ("Export workbook and figures", items, [])
    if k == 7:
        ha, hb = cmp_pair(an)
        diff = [kk for kk in ha["settings"] if str(ha["settings"][kk]) != str(hb["settings"][kk])]
        items.append(("info", f"Comparing <b>pool v{ha['version']}</b> with <b>pool v{hb['version']}</b>. "
                              f"What differs: {esc(', '.join(diff)) if diff else 'nothing in the settings'}."))
        items.append(("info", "Signs of a PC can flip from one run to another: version B is aligned with A where it "
                              "is drawn. Nothing here changes a version."))
        items.append(("next", "Choose what to compare on the left; save the comparison to a folder if you want it "
                              "with the run files."))
        return ("Compare versions", items, [])
    items.append(("info", f"Plots use pool v{an.ses.pool_version}; nothing here changes the pool or the files "
                          "already written. Download what you need under the figure."))
    return ("Manual exploration", items, [("New pool selection", 3)])


def message_board(an):
    title, items, acts = messages(an)
    with st.container(key="card-msg"):
        c1, c2 = st.columns([3.4, 1.6], vertical_alignment="center")
        c1.html(f'<div class="lam-section" style="margin:0">Messages · {esc(title)}</div>')
        c2.toggle("Wide view", key="wide", help="Hide the steps so the results use the whole width")
        main_items = [x for x in items if x[0] != "next"]
        nxt = [x for x in items if x[0] == "next"]
        if len(main_items) > 3:
            st.html(U.messages_html(main_items[:2] + nxt))
            with st.expander(f"{len(main_items) - 2} more messages"):
                st.html(U.messages_html(main_items[2:]))
        else:
            st.html(U.messages_html(main_items + nxt))
        if acts:
            cols = st.columns(len(acts) + 2)
            for c, (label, step) in zip(cols, acts):
                c.button(label, key=f"msg_{step}_{label}", on_click=go, args=(step,), width="stretch",
                         type="primary" if step == 6 or label.startswith("Write") else "secondary")


# --------------------------------------------------------------------------- right pane
def overview(an):
    if an is None:
        st.html(U.welcome())
        return
    with st.expander("Quality check · LAM+ Core QC", expanded=True):
        prov = [("Input file", Path(an.p.input_path).name),
                ("MD5 (fingerprint of the file content: proves which file was used)", an.loaded.md5),
                ("Replicates", Path(an.p.raw_path).name if an.p.raw_path else
                 ("from the input file: " + an.loaded.replicate_summary()) if an.loaded.replicate_summary()
                 else "none"),
                ("Status", an.status)]
        st.html('<div class="lam-help" style="margin-bottom:.6rem">' + "<br>".join(
            f"<b>{esc(t(k))}</b>: <code style='word-break:break-all'>{esc(t(v))}</code>" for k, v in prov) + "</div>")
        qf = an.qf_counts
        if qf is not None:
            st.html(U.qf_bars(qf))
        elif an.loaded.layout == "simple":
            st.warning("Simple table (depth or age + counts): not QC-checked.")
        else:
            st.warning("RAW workbook: not QC-checked.")
    title = (f"Core Explorer · pool v{an.ses.pool_version}" if 3 in an.done else "Core Explorer")
    with st.expander(title, expanded=True):
        st.html(U.kpis([(f"{len(an.labels)}", "voltages" if an.loaded.voltage_known else "sheets")] + an.cards()))
        if hasattr(an, "quality_base"):
            q = an.quality if 3 in an.done else an.quality_base.assign(in_pool=an.quality_base["in_pool_default"],
                                                                       exclusion_code=an.quality_base["suggested_code"])
            q = q[q["suggested_code"] != "DUPLICATE"].sort_values("in_pool", ascending=False)
            cells, seen = [], set()
            for _, r in q.iterrows():
                sym = Lm.symbol(r["element"])
                if sym in seen:
                    continue
                seen.add(sym)
                inp = bool(r["in_pool"])
                cells.append({"symbol": sym, "state": "pool" if inp else "out", "color": an.vcol[r["voltage"]][0],
                              "sub": r["voltage"] if inp else F.CODE_SHORT.get(r["exclusion_code"], ""),
                              "title": f"{r['element']} · {r['voltage']} · " + (
                                  "in the pool" if inp else f"left out: {r['exclusion_code']} {r['note']}")})
            lab = f"Pool v{an.ses.pool_version}" if 3 in an.done else "Suggested pool (not run yet)"
            legend = "".join(f'<span><i style="background:{c[0]}"></i>{esc(v)}</span>' for v, c in an.vcol.items())
            st.html(f'<div class="lam-section">{lab} · filled = in the pool (colour = voltage read) · grey = left out'
                    f'</div>{U.periodic_html(cells)}<div class="lam-legend" style="margin-top:.35rem">{legend}</div>')
        if 4 in an.done:
            figs = {f[0]: f for f in figs_of(an)}
            st.html('<div class="lam-section" style="margin-top:1rem">Visual summary (Figure 0.1)</div>')
            with st.spinner("Drawing…"):
                st.image(render(an, "Fig 0.1", figs["Fig 0.1"][4])["png"], width="stretch")
    warn = [i for i in an.ses.issues if i["severity"] in ("warning", "error")
            and "Section name differs" not in i["message"]]
    with st.expander(f"Attention ({len(warn)})", expanded=False):
        st.html(U.attention([(i["severity"], f"{i['id']} · {i['message']}") for i in warn]) if warn else "Nothing.")


def is_shared_figure(label: str) -> bool:
    """Figures 0.x and 1.x come before the pool (input, depth, age); the others belong to one pool version."""
    return label.split()[1].split(".")[0] in ("0", "1")


def figures_tab(an):
    if an is None or 1 not in an.done:
        st.info("Figures appear here from step 1 on.")
        return
    if "bp_x" in ss() and "bp_y" in ss() and 4 in an.done:
        an.p.biplot_pcs = (int(ss()["bp_x"]), int(ss()["bp_y"]))
    figs = figs_of(an)
    labels = [f[0] for f in figs]
    by = {f[0]: f for f in figs}
    if ss().get("figsel") not in labels:
        ss()["figsel"] = labels[-1]

    def name(k):
        return f"{k.replace('Fig ', '')}  ·  {t(by[k][2])}"
    n_shared = sum(is_shared_figure(k) for k in labels)
    c1, c2 = st.columns([4, 1.2], vertical_alignment="top")
    # a list that opens on click (native drop-down), grouped: summary, input and depth / the pool version shown;
    # a grey line in the open list marks where the figures of the pool version start
    c1.selectbox("Figure", labels, key="figsel", format_func=name, label_visibility="collapsed")
    if n_shared < len(labels):
        v = an.view or an.ses.pool_version
        SEPJS(data={"first": name(labels[n_shared]),
                    "label": t("Pool v{a}: element pool, PCA, CLR and ratios").format(a=v),
                    "top": t("Summary, input and depth")}, key="figsep")
    label, slug, desc, sheet, factory = by[ss()["figsel"]]
    downcore = accepts_kw(factory)
    inv = c2.toggle("Invert axes", key="fig_invert", disabled=not downcore,
                    help="Depth (or age) along the horizontal axis, panels stacked")
    orient = None
    if downcore and inv:
        orient = "vertical" if slug.endswith("-age") else "horizontal"
    if slug == "biplot":
        an.p.biplot_color = ss().get("biplot_color", an.p.biplot_color)
        n_sig = max(2, int(an.pca["n_significant"]))
        opts = list(range(min(n_sig, len(an.vt))))
        d = ss()
        d.setdefault("bp_x", 0)
        d.setdefault("bp_y", 1)
        c1, c2, c3 = st.columns([1, 1, 2.4], vertical_alignment="bottom")
        if d["bp_x"] not in opts:
            d["bp_x"] = 0
        c1.selectbox("Horizontal axis", opts, key="bp_x", format_func=lambda i: f"PC{i + 1}")
        yopts = [i for i in opts if i != d["bp_x"]]
        if d.get("bp_y") not in yopts:
            d["bp_y"] = yopts[0]
        c2.selectbox("Vertical axis", yopts, key="bp_y", format_func=lambda i: f"PC{i + 1}")
        c3.caption("Only the components that pass parallel analysis (at least PC1 and PC2).")
        an.p.biplot_pcs = (int(d["bp_x"]), int(d["bp_y"]))
        label, slug, desc, sheet, factory = {f[0]: f for f in figs_of(an)}[label]   # drawn with these axes
    with st.spinner(f"Drawing {label}…"):
        out = render(an, label, factory, orient)
    st.image(out["png"], width="stretch")
    c1, c2, c3 = st.columns([1, 1, 3])
    c1.download_button("PNG", lambda o=out: fig_bytes(o, "png"), file_name=fig_name(an, label, slug, "png"),
                       mime="image/png", on_click="ignore",
                       icon=":material/image:", width="stretch")
    c2.download_button("SVG", lambda o=out: fig_bytes(o, "svg"), file_name=fig_name(an, label, slug, "svg"),
                       mime="image/svg+xml", on_click="ignore",
                       icon=":material/draw:", width="stretch")
    c3.caption(f"Workbook sheet: {sheet}. Every figure is written in step 5. Click the image corner to see it full "
               "screen.")


def _flag_style(df: pd.DataFrame, flag_state: dict):
    def row(r):
        s_ = flag_state.get(r["Section"])
        col = "#FFF2CC" if s_ == "resolved" else "#FADBD8" if s_ else ""
        return [f"background-color:{col}" if col else ""] * len(r)
    return df.style.apply(row, axis=1)


def tables_tab(an):
    if an is None:
        st.info("Tables appear here after step 0.")
        return
    avail = {"Input and diagnosis": ["Data check"] + (["Sections"] if 1 in an.done else [])
             + (["Voltages", "Elements"] if 2 in an.done and hasattr(an, "quality_base") else []),
             "Age model": TABLE_GROUPS["Age model"] if getattr(an, "age_model", None) is not None and 1 in an.done
             else [],
             "Pool versions": TABLE_GROUPS["Pool versions"] if an.history else [],
             "PCA": TABLE_GROUPS["PCA"] if 4 in an.done else []}
    groups = [g for g, v in avail.items() if v]
    if ss().get("tgroup") not in groups:
        ss()["tgroup"] = groups[-1]
    g = st.segmented_control("Category", groups, key="tgroup", required=True)
    h = version_bar(an) if g in ("Pool versions", "PCA") and an.history else None
    items = avail[g]
    if ss().get("titem") not in items:
        ss()["titem"] = items[0]
    it = st.pills("Table", items, key="titem", required=True)
    stem = (f"{an.p.core}_" + (f"pool-v{h['version']}_" if h else "")
            + it.replace(' ', '_').replace('(', '').replace(')', ''))
    df = None
    if it == "Data check":
        st.caption("How many: the number of rows (positions) concerned by each line; for section names, the "
                   "number of different names.")
        df = an.check.rename(columns=NICE)
        show_df(df)
    elif it == "Sections":
        st.caption("Yellow: flagged and resolved. Red: flagged, not resolved.")
        cols = ["Order", "Scan", "Section", "Top_mm", "Base_mm"] + \
               (["First_mm", "Last_mm"] if an.p.depth_method == "measured" else []) + \
               ["Ruler_min_mm", "Ruler_max_mm", "Data_top_cm", "Data_base_cm", "N_points", "Scans"] + \
               (["Use"] if (an.table["Scans"] > 1).any() else []) + ["Flags", "Resolution"]
        raw = an.table[[c for c in cols if c in an.table]]
        show_df(None, height=520, styler=_flag_style(raw, an.flag_state).format({"Order": "#{:.0f}"}),
                cfg={"Order": st.column_config.Column("Section order")})
        df = raw.rename(columns=NICE)
    elif it == "Voltages":
        cols = ["element", "voltage", "measured_at", "median_counts", "median_rel_err_pct", "suspect", "lowest_error",
                "by_table", "chosen"]
        df = an.choice[[c for c in cols if c in an.choice]].rename(columns=NICE)
        st.caption(f"Each element starts at the voltage of the {C.VOLTAGE_TABLE_SOURCE} when it was measured there; "
                   "otherwise at the voltage with the lowest counting error among the lines that are not doubtful.")
        show_df(df, height=520)
    elif it == "Elements":
        q = an.quality if 3 in an.done else an.quality_base
        cols = ["Z", "element", "line", "voltage", "measured_at", "median_counts", "median_rel_err_pct",
                "pct_counts_le0", "replicate_rsd_pct", "status"] + \
               (["in_pool", "exclusion_code"] if 3 in an.done else ["suggested_code"]) + ["note", "method_note",
                                                                                         "voltage_note"]
        df = q[cols].rename(columns=NICE)
        show_df(df, height=560, cfg={"Median counts": st.column_config.NumberColumn(format="%.0f"),
                                     "Median counting error (%)": st.column_config.NumberColumn(format="%.1f"),
                                     "Counts ≤ 0 (%)": st.column_config.NumberColumn(format="%.1f"),
                                     "Replicate RSD (%)": st.column_config.NumberColumn(format="%.1f")})
    elif g == "Age model":
        tabs = an.age_tables()
        df = {"Tie points": tabs["tie_points"], "Every 0.5 cm": tabs["grid"], "At XRF resolution": tabs["xrf"]}[it]
        st.caption(A.method_text(an.age_model))
        show_df(df, height=480)
    elif it == "Elements of the version":
        st.html(f'<div class="lam-help"><b>{esc(t("Pool"))} v{h["version"]}</b> · {h["date"]:%Y-%m-%d %H:%M} · '
                f'{len(h["pool"])} {esc(t("elements"))}: {esc(", ".join(h["pool"]))}</div>')
        df = h["quality"][["Z", "element", "voltage", "status", "in_pool", "exclusion_code", "note",
                           "voltage_note"]].rename(columns=NICE)
        show_df(df, height=420)
    elif it == "Settings of the version":
        df = pd.DataFrame({"Setting": list(h["settings"]), "Value": [str(v) for v in h["settings"].values()]})
        st.html(settings_html(pd.DataFrame({"Setting": df["Setting"], f"v{h['version']}": df["Value"],
                                            " ": [""] * len(df), "Changed": [""] * len(df)}), single=True))
    elif it == "Variance":
        df = (h["variance"] if h else an.vt).rename(columns=NICE)
        st.caption(f"PCA on the {h['settings'].get('PCA scaling') if h else an.pca['scaling']}.")
        show_df(df)
    elif it == "Loadings":
        ld = h["loadings"] if h else an.pca["loadings"]
        df = ld.reset_index().rename(columns={"index": "Element"})
        show_df(None, styler=ld.style.background_gradient(cmap="RdBu_r", vmin=-1, vmax=1).format("{:.2f}"),
                hide_index=False)
    elif it == "Scores (depth and age)":
        df = h["scores"] if h else an._scores_table()
        show_df(df, height=480)
    if df is not None:
        table_downloads(pd.DataFrame(df), stem, key=f"dl_{it}")


def next_version(an) -> int:
    """Number the next step-3 run gets (a new version after the last one, whichever version is shown)."""
    return max([h["version"] for h in an.history], default=an.ses.pool_version - 1) + 1 if an.history \
        else an.ses.pool_version


def version_bar(an) -> dict:
    """Summary of every pool version; the tables below follow the version shown (picker above the tabs)."""
    show_df(history_table(an))
    return next((x for x in an.history if x["version"] == an.view), an.history[-1])


def show_version(an, key: str):
    """Show another pool version everywhere (Overview, Figures, Tables, Exploration); kept in step with the other
    picker."""
    v = ss().get(key)
    if v is None or v not in an.states:
        return
    an.activate(v)
    for k in ("view_v_right", "view_v_left"):
        if k != key:
            ss()[k] = v


def version_picker(an, key: str, label: str = "Pool version shown"):
    if an is None or len(an.states) < 2 or 4 not in an.done:
        return
    if ss().get(key) != an.view:
        ss()[key] = an.view
    st.segmented_control(label, an.versions, key=key, format_func=lambda x: f"v{x}", required=True,
                         on_change=show_version, args=(an, key),
                         help="Every tab shows this version. Running step 3 again starts a new version from it.")


def log_tab(an):
    if an is None:
        st.info("Nothing yet.")
        return
    if an.ses.issues:
        st.html('<div class="lam-section">Issues</div>' + U.attention(
            [(i["severity"], f"{i['id']} · [{i['step']}] {i['message']}") for i in an.ses.issues]))
    st.html('<div class="lam-section" style="margin-top:1rem">Activity</div>')
    show_df(pd.DataFrame(an.ses.activity), height=380)


def explore_items(an, kind: str) -> list:
    d = ss()
    if kind == "PCs":
        return [f"{x} · v{v}" for x in d.get("x_pcs") or [] for v in sorted(d.get("x_versions") or [an.view])]
    return {"Counts": d.get("x_counts"), "CLR": d.get("x_clr"), "Ratios": d.get("x_ratios")}[kind] or []


def explore_current(an):
    """(rendered plot, kind, items) of the manual exploration as chosen now; drawn once per choice."""
    d = ss()
    kind = d.get("x_kind") or "Counts"
    items = explore_items(an, kind)
    axis = "age" if d.get("x_axis") == "Age" else "depth"
    ckey = ("explore", ss()["gen"], an.view, kind, tuple(items), axis, bool(d.get("x_invert")),
            int(d.get("x_smooth", 11)))
    cache = ss()["figcache"]
    if ckey not in cache:
        cache[ckey] = explore_render(an, kind, items, axis, d)
        for k in [k for k in cache if k[0] == "explore" and k != ckey][:-6]:   # keep the last few
            cache.pop(k, None)
    return cache[ckey], kind, items


def explore_render(an, kind, items, axis, d) -> dict:
    """Figure (PNG, SVG) and table (CSV, XLSX) of a manual exploration plot; drawn once per choice."""
    if kind == "PCs":
        pcs = sorted({int(x.split()[0][2:]) for x in items})
        vers = sorted(dict.fromkeys(int(x.split("v")[-1]) for x in items))
        vals = an.explore_pcs(pcs, vers)
    else:
        vals = an.explore_series(items, {"Counts": "counts", "CLR": "clr", "Ratios": "ratio"}[kind])
    orient = (("horizontal" if axis == "depth" else "vertical") if d.get("x_invert") else None)
    sub = {"Counts": "Peak area counts at the voltage each element is read", "CLR": f"clr, pool v{an.ses.pool_version}",
           "Ratios": "Natural-log ratios of counts",
           "PCs": "Scores of the significant components" + ("; signs of the other versions aligned with the first"
                                                             if kind == "PCs" and len(vers) > 1 else "")}[kind]
    if kind == "PCs":
        vc = {v: (F.PALETTE[i % len(F.PALETTE)], F.PALETTE_PALE[i % len(F.PALETTE)]) for i, v in enumerate(vers)}
        colors = {c: vc[int(c.split("v")[-1])] for c in vals.columns}
        hist = {h["version"]: h for h in an.history}
        labels = {c: f"pool {c.split(' · ')[1]} · " + (f"{hist[int(c.split('v')[-1])]['pcs_pct'][int(c.split()[0][2:]) - 1]:.1f}% of the variance"
                                                      if int(c.split()[0][2:]) <= len(hist[int(c.split('v')[-1])]['pcs_pct']) else "score")
                  for c in vals.columns}
    else:
        labels = ({e: f"{an.volt_of.get(e, '')} · counts" for e in vals.columns} if kind == "Counts" else
                  {e: "clr" for e in vals.columns} if kind == "CLR" else {c: "ln ratio" for c in vals.columns})
        colors = ({e: an.vcol[an.volt_of[e]] for e in vals.columns if e in an.volt_of} if kind != "Ratios" else None)
    bands = an.age_bands(vals, an.meta["Composite_depth_cm"]) if axis == "age" and kind != "PCs" else None
    depth, age, info, unit, smooth = an.meta["Composite_depth_cm"], an.meta["Age"], an.info, an.p.age_unit, \
        int(d.get("x_smooth", 11))
    title = {"Counts": "Element counts", "CLR": "Elements in centred log-ratio", "Ratios": "Element ratios",
             "PCs": "Principal component scores"}[kind]
    subtitle = sub + (an._band_note() if bands else "")
    out = figure_out(lambda: F.downcore_figure(depth, vals, info=info, kicker="Figure 6.x  ·  Manual exploration",
                                               title=title, subtitle=subtitle, colors=colors or None, sublabels=labels,
                                               axis=axis, age=age, age_unit=unit, smooth=smooth,
                                               compact=kind == "Counts", orient=orient,
                                               bands=None if kind == "PCs" else bands))
    out["data"] = pd.concat([an.meta.reset_index(), vals.reset_index(drop=True)], axis=1)
    return out


def table_xlsx(out: dict) -> bytes:
    """The table of an exploration plot as an Excel file, written on demand."""
    if out.get("_xlsx") is None:
        buf = io.BytesIO()
        out["data"].to_excel(buf, index=False)
        out["_xlsx"] = buf.getvalue()
    return out["_xlsx"]


def exploration_tab(an):
    d = ss()
    kind = d.get("x_kind") or "Counts"
    items = explore_items(an, kind)
    if kind == "Counts":
        periodic_picker(an, sorted(an.areas.columns, key=Lm.order_key), d.get("x_counts") or [], "pt_counts",
                        "x_counts")
    elif kind == "CLR":
        periodic_picker(an, an.pool, d.get("x_clr") or [], "pt_clr", "x_clr")
    if not items:
        st.info("Choose at least one series.")
        return
    with st.spinner("Drawing…"):
        out, kind, items = explore_current(an)
    st.image(out["png"], width="stretch")
    stem = f"{an.p.core}_CoreExplorer_explore_{kind.lower()}"
    c = st.columns(4)
    c[0].download_button("PNG", lambda o=out: fig_bytes(o, "png"), file_name=f"{stem}.png", mime="image/png",
                         icon=":material/image:", width="stretch", on_click="ignore")
    c[1].download_button("SVG", lambda o=out: fig_bytes(o, "svg"), file_name=f"{stem}.svg", mime="image/svg+xml",
                         icon=":material/draw:", width="stretch", on_click="ignore")
    c[2].download_button("CSV", lambda o=out: o["data"].to_csv(index=False).encode(), file_name=f"{stem}.csv",
                         mime="text/csv", icon=":material/table:", width="stretch", on_click="ignore")
    c[3].download_button("XLSX", lambda o=out: table_xlsx(o), file_name=f"{stem}.xlsx", icon=":material/table_view:",
                         mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", width="stretch",
                         on_click="ignore")


# --------------------------------------------------------------------------- page
def main():
    st.set_page_config(page_title="LAM+ Core Explorer", page_icon=str(U.ASSETS / "core_explorer_icon.png"),
                       layout="wide", initial_sidebar_state="collapsed")
    st.html(U.css())
    if tuple(int(x) for x in re.findall(r"\d+", st.__version__)[:2]) < MIN_STREAMLIT:
        st.error(f"This interface needs Streamlit {'.'.join(map(str, MIN_STREAMLIT))} or newer (found {st.__version__}). "
                 "Update it in the environment:  python -m pip install -U streamlit")
        st.stop()
    init_state()
    keep_widget_state()
    if not ss().get("guide_checked"):
        ss()["guide_checked"] = True
        ss()["guide_open"] = guide_should_open()
        save_prefs(last_used=time.time())
    an = ss()["an"]
    if ss()["step"] == 7 and (an is None or len(an.history) < 2):
        ss()["step"] = reached(an)
    elif ss()["step"] != 7 and ss()["step"] > reached(an):
        ss()["step"] = reached(an)
    draw_header(an)
    if ss().get("guide_open"):
        tour(int(ss().get("guide_page", 0)))
    run_pending()
    an = ss()["an"]
    crash_card()
    flash = ss().pop("flash", None)
    if flash:
        getattr(st, flash[0])(flash[1])
    try:
        body(an)
    except Exception as e:  # noqa: BLE001
        ss()["crash"] = {"where": "drawing the page", "step": ss().get("step", 0),
                         "msg": f"{type(e).__name__}: {e}", "tb": traceback.format_exc()}
        crash_card("card-crash-page")
    st.html(U.footer())


def body(an):

    wide = bool(ss().get("wide"))
    if wide:
        left, right = None, st.container()
    else:
        left, right = st.columns([0.47, 0.53] if ss()["step"] == 3 else [0.34, 0.66], gap="large")
    if left is not None:
        with left:
            draw_nav(an)
            st.write("")
            with st.container(key="card-step"):
                k = ss()["step"]
                if k == 0 or an is None:
                    step0()
                else:
                    {1: step1, 2: step2, 3: step3, 4: step4, 5: step5, 6: step6, 7: step7}[k](an)
    with right:
        message_board(an)
        with st.container(key="card-right"):
            tabs = ["Overview", "Figures", "Tables", "Log"]
            if ss()["step"] == 6 and an is not None and 4 in an.done:
                tabs = ["Exploration"] + tabs
            if ss()["step"] == 7 and an is not None and len(an.history) > 1:
                tabs = ["Comparison"] + tabs
            labels = [t(x) for x in tabs]
            key = f"rtab_{ss().get('rtab_ver', 0)}"
            shown = ss().get(key)
            # the open tab: the one clicked (its label, in any language), else the one a step asked for
            cur = next((x for x in tabs if shown in (x, t(x, "pt"), t(x, "es"))), None) or ss().get("rtab_want")
            cur = cur if cur in tabs else tabs[0]
            ss()["rtab_want"] = cur
            if cur not in ("Exploration", "Comparison"):   # these two choose their versions in the left pane
                version_picker(an, "view_v_right")
            panes = {"Overview": overview, "Figures": figures_tab, "Tables": tables_tab, "Log": log_tab,
                     "Exploration": exploration_tab, "Comparison": comparison_tab}
            for name, tab in zip(tabs, st.tabs(labels, key=key, default=t(cur), on_change="rerun")):
                if tab.open is not False:       # lazy: only the open tab is drawn
                    with tab:
                        panes[name](an)
    st.html(U.footbar())


if __name__ == "__main__" or "streamlit" in sys.modules:
    main()
