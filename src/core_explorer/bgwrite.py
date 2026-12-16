"""
Worker that writes one workbook, or a share of the figures, in its own process (started by the export of
analysis.Analysis, so that the export runs on several processor cores).

Fonte: LAM+ XRF-CS Core Explorer (core_explorer.workbook)
Obtido em: 2026-12-15 (escrito para a versão 0.5.3)
Reproduzir: python -m core_explorer.bgwrite <job.pkl>   (job = {"fn": "write_workbook" | "write_age_workbook" | "figures", ...})
"""
import pickle
import sys


def main(job_path: str) -> int:
    with open(job_path, "rb") as fh:
        job = pickle.load(fh)
    if job["fn"] == "figures":                       # a share of the figures of an export
        import matplotlib
        matplotlib.use("Agg")
        from pathlib import Path
        from core_explorer import figures as F
        an = job["analysis"]
        an.progress = lambda *a, **k: None
        factories = {f[0]: f[4] for f in an.figures(all_pairs=True)}
        out = Path(job["dir"])
        for label, stem in job["jobs"]:
            F.save_png_svg(factories[label](an.kicker(label)), out / f"{stem}.png")
        return 0
    if job["fn"] in ("write_workbook", "write_age_workbook"):
        from core_explorer import workbook as W
        getattr(W, job["fn"])(*job["args"], **job["kw"])
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
