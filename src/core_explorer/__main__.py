"""
Command line for Phase A (steps 0-5) of the LAM+ XRF-CS Core Explorer.

Fonte do dado: the Avaatech workbook given with --input (RAW or QC output).
Obtido em: recorded per run in the workbook Metadata sheet (file name and MD5).
Reproduzir: python -m core_explorer --input <file.xlsx> --core <ID> [options]
"""

from __future__ import annotations

import argparse

import pandas as pd

from . import config as C
from . import sections as S
from .pipeline import RunParams, run_phase_a
from .session import default_root


def main(argv=None):
    a = argparse.ArgumentParser(prog="core_explorer", description=f"{C.APP_NAME} {C.VERSION} - Phase A without the interface")
    a.add_argument("--input", required=True, help="Avaatech workbook (RAW) or lamplus-Avaatech-QC output")
    a.add_argument("--core", required=True, help="core ID used in file names")
    a.add_argument("--raw", help="RAW workbook to take the replicates from (QC mode)")
    a.add_argument("--out", default=str(default_root()), help="output root folder")
    a.add_argument("--layout", choices=["lamplus", "ai_python"], default="lamplus")
    a.add_argument("--sections", help="CSV/XLSX section table (Section, Top_mm, Base_mm[, First_mm, Last_mm])")
    a.add_argument("--depth-method", choices=S.METHODS, default="top_base")
    a.add_argument("--age-model", help="two-column depth-age file")
    a.add_argument("--age-depth-unit", default="cm")
    a.add_argument("--age-unit", default="ka")
    a.add_argument("--mask", choices=sorted(C.MASK_CHOICES), default=C.DEFAULT_MASK_CHOICE)
    a.add_argument("--zeros", choices=["drop", "half_min"], default="drop")
    a.add_argument("--remove", nargs="*", default=[], help="elements to leave out of the pool (code USER)")
    args = a.parse_args(argv)
    overrides = S.read_section_file(args.sections) if args.sections else None
    p = RunParams(input_path=args.input, core=args.core, output_root=args.out, layout=args.layout,
                  raw_path=args.raw, section_overrides=overrides, section_source=args.sections or "user",
                  depth_method=args.depth_method, age_model_path=args.age_model, age_depth_unit=args.age_depth_unit,
                  age_unit=args.age_unit, mask_choice=args.mask, zero_rule=args.zeros, pool_remove=args.remove)
    out = run_phase_a(p)
    print(out["run_dir"])
    for line in out.get("summary", []):
        print(" ", line)


if __name__ == "__main__":
    main()
