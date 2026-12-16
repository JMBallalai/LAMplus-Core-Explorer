"""Draw every figure of Core Explorer in many variants and run the layout check on each.

Fonte: LAM+ XRF-CS Core Explorer, written for the 0.5.3 review ("run many simulations with the DGL-1905 file,
testing every display option").
Obtido em: 2026-12-15.
Reproduzir (from the app folder):
    python tools/simulate_figures.py --input "<workbook>.xlsx" --core DGL-1905 [--depth-method file]
           [--age-model <file>] [--out <folder for the report>]
The workbook is only read. Variants: pools suggested / reliable / all; every figure of steps 0-5 (all biplot
pairs) and its inverted orientation; manual exploration with 1, 4, all counts at one voltage and every element,
1 and all clr, 1, 4, 9 and 14 ratios, depth and age, normal and inverted; PC scores (1, 2, 4 PCs, one or two
pool versions); the comparison figures of step 7. Writes report.json and a small PNG of each figure with a
problem to --out (default: a temporary folder, never inside the app folder). Exit code 1 when a figure has a
problem.
"""
import argparse
import inspect
import json
import os
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "src"), str(HERE)]
os.environ.setdefault("LAMPLUS_CE_NO_WORKERS", "1")
os.environ.setdefault("MPLBACKEND", "Agg")

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from core_explorer import figures as F  # noqa: E402
from core_explorer.analysis import Analysis, RunParams  # noqa: E402
from figcheck import check  # noqa: E402

RATIOS = ["Ti/Ca", "Fe/Ca", "Zr/Rb", "Si/Al", "Fe/K", "Mn/Ti", "Br/Ti", "Sr/Ca", "K/Ti", "Ca/Fe", "Fe/Ti", "Si/Ti",
          "Rb/Sr", "Zr/Ti"]


def simulate(input_path: str, core: str, depth_method: str | None = None, age_model: str | None = None,
             out: str | None = None, quick: bool = False, verbose: bool = True) -> dict:
    """Run the variants; returns {figure name: [problems]}."""
    out_dir = Path(out or tempfile.mkdtemp(prefix="ce_figcheck_"))
    out_dir.mkdir(parents=True, exist_ok=True)
    kw = dict(input_path=input_path, core=core, output_root=str(out_dir / "_unused"))
    if depth_method:
        kw["depth_method"] = depth_method
    if age_model:
        kw["age_model_path"] = age_model
    an = Analysis(RunParams(**kw))
    an.step0(); an.step1(); an.step2(); an.step3_candidates()
    report: dict = {}

    def run(name, build):
        t0 = time.time()
        try:
            fig = build()
        except Exception as e:  # noqa: BLE001
            report[name] = [f"ERROR {type(e).__name__}: {e}"]
            if verbose:
                print(f"{name:55s} ERROR {e}", flush=True)
            return
        issues = check(fig)
        if issues:
            fig.savefig(out_dir / f"{name}.png", dpi=45)
        w, h = fig.get_size_inches()
        plt.close(fig)
        report[name] = issues
        if verbose:
            print(f"{name:55s} {w:5.1f}x{h:5.1f} in  {len(issues)} problem(s)  {time.time() - t0:4.1f} s", flush=True)
            for i in issues[:6]:
                print("      ", i)

    pools = [("sug", None)] if quick else [("sug", None), ("rel", an.sensible_pool()), ("all", an.all_pool())]
    for pool_name, pool in pools:
        an.step3_pool(pool); an.step4()
        for f in an.figures(all_pairs=True):
            lab, slug, fac = f[0], f[1], f[4]
            run(f"{pool_name}_{lab[4:]}_{slug}", lambda: fac(an.kicker(lab)))
            if not quick and "orient" in inspect.signature(fac).parameters:
                o = "vertical" if slug.endswith("-age") else "horizontal"
                run(f"{pool_name}_{lab[4:]}_{slug}_inv", lambda: fac(an.kicker(lab), orient=o))
    if len(an.history) < 2:                      # the comparison needs two versions
        an.step3_pool(an.sensible_pool()); an.step4()
    axes = ["depth", "age"] if an.has_age else ["depth"]
    if not quick:
        first_v = [e for e in an.areas.columns if an.volt_of.get(e) == sorted(set(an.volt_of.values()))[0]]
        sets = [("Counts", first_v[:1]), ("Counts", first_v[:4]), ("Counts", first_v), ("Counts", list(an.areas.columns)),
                ("CLR", an.pool[:1]), ("CLR", an.pool), ("Ratios", RATIOS[:1]), ("Ratios", RATIOS[:4]),
                ("Ratios", RATIOS[:9]), ("Ratios", RATIOS)]
        for kind, items in sets:
            try:
                vals = an.explore_series(items, {"Counts": "counts", "CLR": "clr", "Ratios": "ratio"}[kind])
            except Exception as e:  # noqa: BLE001
                if verbose:
                    print("skip", kind, len(items), e)
                continue
            for axis in axes:
                for inv in (False, True):
                    orient = ("horizontal" if axis == "depth" else "vertical") if inv else None
                    run(f"explore_{kind}_{len(items)}_{axis}{'_inv' if inv else ''}",
                        lambda: F.downcore_figure(an.meta["Composite_depth_cm"], vals, info=an.info, kicker="Figure 6.x",
                                                  title="t", subtitle="s", axis=axis, age=an.meta["Age"],
                                                  sublabels={c: "ln ratio" for c in vals.columns}, smooth=11,
                                                  compact=kind == "Counts", orient=orient))
        for pcs in ([1], [1, 2], [1, 2, 3, 4]):
            for vers in ([2], [1, 2]):
                vals = an.explore_pcs(pcs, vers)
                for axis in axes:
                    run(f"explore_PCs_{len(pcs)}x{len(vers)}_{axis}",
                        lambda: F.downcore_figure(an.meta["Composite_depth_cm"], vals, info=an.info, kicker="Figure 6.x",
                                                  title="t", subtitle="s", axis=axis, age=an.meta["Age"],
                                                  sublabels={c: "pool v1 · 20.0% of the variance" for c in vals.columns}))
    ha, hb = an.history[0], an.history[1]
    for axis in axes:
        run(f"cmp_pca_{axis}", lambda: F.compare_pools_figure(ha, hb, info=an.info, kicker="k", axis=axis))
        run(f"cmp_clr_{axis}", lambda: F.clr_compare_figure(ha, hb, info=an.info, kicker="k", axis=axis))
        run(f"cmp_biplots_{axis}", lambda: F.compare_biplots_figure(ha, hb, info=an.info, kicker="k", color_by=axis))
    run("cmp_loadings", lambda: F.loading_diff_figure(ha, hb, info=an.info, kicker="k"))
    (out_dir / "report.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    if verbose:
        bad = sum(1 for v in report.values() if v)
        print(f"\nTOTAL {len(report)} figures, {bad} with problems; report in {out_dir}")
    return report


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--input", required=True)
    ap.add_argument("--core", required=True)
    ap.add_argument("--depth-method", default=None)
    ap.add_argument("--age-model", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--quick", action="store_true", help="suggested pool and the comparison only")
    a = ap.parse_args(argv)
    rep = simulate(a.input, a.core, a.depth_method, a.age_model, a.out, a.quick)
    return 1 if any(rep.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
