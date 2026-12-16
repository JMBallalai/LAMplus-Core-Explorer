"""
core_explorer.session
=====================

Session bookkeeping: the output folder, the activity log, the issues log,
the figure registry (file names `<bloco>-NN.<slug>.png`, bloco = workbook
stem, as in C:\\AI-Python-source\\docs\\arquitetura.md), `session.json`
and `notas.md`.

Output layouts:
- ``lamplus`` (default): <root>/<core>/pool-v<k>_<YYYY-MM-DD_HHMM>/
- ``flat``: <root>/<core>_pool-v<k>_<YYYY-MM-DD_HHMM>/ (directly in the chosen folder)
- ``ai_python`` (command line only; Ballalai's structure, DEVELOPMENT.md section 2):
  <root>/XRF-CS/<core>/analises/core_explorer_pool-v<k>_<YYYY-MM-DD>[_vN]/

Fonte do dado: not applicable (bookkeeping).
Obtido em: per run.
Reproduzir: session.json reloads every choice.
"""

from __future__ import annotations

import datetime as dt
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from . import config as C


def default_root() -> Path:
    return Path.home() / "Documents" / "LAM+ Core Explorer"


LAYOUTS = {
    "lamplus": "<folder>/<core>/pool-v<k>_<date>_<time>",
    "flat": "<folder>/<core>_pool-v<k>_<date>_<time>",
    "ai_python": "<folder>/XRF-CS/<core>/analises/core_explorer_pool-v<k>_<date>[_vN]",
}


def run_dir_name(root, core: str, layout: str = "lamplus", pool_version: int = 1,
                 now: Optional[dt.datetime] = None) -> Path:
    """Where a run is written (the folder is not created)."""
    now = now or dt.datetime.now()
    root = Path(root)
    tag = f"pool-v{pool_version}"
    if layout == "ai_python":
        base = root / "XRF-CS" / core / "analises" / f"core_explorer_{tag}_{now:%Y-%m-%d}"
    elif layout == "flat":
        base = root / f"{core}_{tag}_{now:%Y-%m-%d_%H%M}"
    else:
        base = root / core / f"{tag}_{now:%Y-%m-%d_%H%M}"
    d, k = base, 2
    while d.exists():
        d = base.with_name(f"{base.name}_v{k}")
        k += 1
    return d


def new_run_dir(root, core: str, layout: str = "lamplus", now: Optional[dt.datetime] = None,
                pool_version: int = 1) -> Path:
    d = run_dir_name(root, core, layout, pool_version, now)
    (d / "figures").mkdir(parents=True, exist_ok=False)
    return d


@dataclass
class Session:
    core: str
    run_dir: Optional[Path] = None
    started: dt.datetime = field(default_factory=dt.datetime.now)
    activity: list = field(default_factory=list)
    issues: list = field(default_factory=list)
    choices: dict = field(default_factory=dict)
    figures: list = field(default_factory=list)
    pool_version: int = 1
    n_issues: int = 0

    @property
    def stamp(self) -> str:
        return f"{self.started:%Y-%m-%d_%H%M}"

    @property
    def bloco(self) -> str:
        return f"{self.core}_CoreExplorer_{self.stamp}_pool-v{self.pool_version}"

    def log(self, step: str, message: str):
        self.activity.append({"time": dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "step": step, "message": message})

    def issue(self, step: str, message: str, severity: str = "warning") -> str:
        self.n_issues += 1
        iid = f"I-{self.n_issues:03d}"
        self.issues.append({"id": iid, "time": dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                            "step": step, "severity": severity, "message": message})
        self.log(step, f"[{iid}] {message}")
        return iid

    def drop_issues(self, steps: tuple):
        """Forget the issues and choices of steps that are run again (refine pool)."""
        self.issues = [i for i in self.issues if not i["step"].startswith(steps)]
        self.choices = {k: v for k, v in self.choices.items() if not k.startswith(steps)}

    def choose(self, step: str, key: str, value):
        self.choices.setdefault(step, {})[key] = value
        self.log(step, f"choice {key} = {value}")

    # ------------------------------------------------------------------ figures
    def save_figure(self, fig, label: str, slug: str, description: str, sheet: str = "") -> Path:
        n = sum(1 for f in self.figures if f["bloco"] == self.bloco) + 1
        stem = f"{self.bloco}-{n:02d}.{slug}"
        png = self.run_dir / "figures" / f"{stem}.png"
        fig.savefig(png, dpi=200, bbox_inches="tight")
        fig.savefig(png.with_suffix(".svg"), bbox_inches="tight")
        self.figures.append({"bloco": self.bloco, "n": n, "label": label, "file": png.name,
                             "description": description, "sheet": sheet})
        self.log("figures", f"{label} saved as {png.name} (+ .svg)")
        import matplotlib.pyplot as plt
        plt.close(fig)
        return png

    # ------------------------------------------------------------------ files
    def write_files(self, summary_lines: Optional[list] = None):
        d = self.run_dir
        with open(d / f"{self.core}_{self.stamp}_activity-log.txt", "w", encoding="utf-8") as f:
            f.write(f"{C.APP_NAME} {C.VERSION} - activity log\nCore: {self.core}\nSession: {self.stamp}\n\n")
            for a in self.activity:
                f.write(f"{a['time']}  [{a['step']}]  {a['message']}\n")
        if self.issues:
            with open(d / f"{self.core}_{self.stamp}_issues.txt", "w", encoding="utf-8") as f:
                f.write(f"{C.APP_NAME} {C.VERSION} - issues\nCore: {self.core}\nSession: {self.stamp}\n\n")
                for i in self.issues:
                    f.write(f"{i['id']}  {i['severity'].upper():8s} [{i['step']}]  {i['message']}\n")
        with open(d / "session.json", "w", encoding="utf-8") as f:
            json.dump({"app": C.APP_NAME, "version": C.VERSION, "core": self.core, "session": self.stamp,
                       "pool_version": self.pool_version, "choices": self.choices,
                       "issues": self.issues, "figures": self.figures}, f, indent=2, ensure_ascii=False, default=str)
        with open(d / "notas.md", "w", encoding="utf-8") as f:
            f.write(f"# {self.core} - {C.APP_NAME} {C.VERSION}\n\nSession {self.stamp}, pool v{self.pool_version}.\n\n")
            for line in summary_lines or []:
                f.write(f"- {line}\n")
            f.write("\n## Choices\n\n")
            for step, kv in self.choices.items():
                for k, v in kv.items():
                    f.write(f"- {step} / {k}: {v}\n")
            if self.issues:
                f.write("\n## Issues\n\n")
                for i in self.issues:
                    f.write(f"- {i['id']} ({i['severity']}, {i['step']}): {i['message']}\n")
            f.write("\n## Índice de figuras\n\n| Bloco | # | Figure | Arquivo | Descrição | Aba |\n|---|---|---|---|---|---|\n")
            for fg in self.figures:
                f.write(f"| {fg['bloco']} | {fg['n']:02d} | {fg['label']} | {fg['file']} | {fg['description']} | {fg['sheet']} |\n")
