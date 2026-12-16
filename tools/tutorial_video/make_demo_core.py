"""Synthetic Avaatech QC workbook for the Core Explorer video tutorial (no real data).

Fonte: written for the LAM+ Core Explorer tutorial video; column layout copied from
tests/data/example_three_energies_QC.xlsx (synthetic example of lamplus-Avaatech-QC).
Obtido em: 2026-12-15.
Reproduzir: python make_demo_core.py [pasta do app] [pasta de saída]  (padrão: o app e <WORK>/data)
Core DEMO-01: 6 sections of 1 m, 1 cm step, counts built from an invented glacial-interglacial signal
(carbonate vs terrigenous), Poisson noise, cracks and section edges flagged QF2/QF3. Invented age model.
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

from paths import APP, WORK
app = Path(sys.argv[1]) if len(sys.argv) > 1 else APP
out = Path(sys.argv[2]) if len(sys.argv) > 2 else WORK / "data"
out.mkdir(parents=True, exist_ok=True)
rng = np.random.default_rng(7)
tpl = {s: pd.read_excel(app / "tests/data/example_three_energies_QC.xlsx", s) for s in ["10kV", "30kV", "50kV"]}
sections = [("T1", "S1A"), ("T1", "S1B"), ("T2", "S2A"), ("T2", "S2B"), ("T3", "S3A"), ("T3", "S3B")]
rows = []
for i, (tb, sc) in enumerate(sections):
    top = i * 1000
    for cd in np.arange(15.0, 990.0, 10.0):
        rows.append({"sec": i, "name": f"demo_01_{tb}_{sc}_{top} - {top + 1000}mm", "cd": cd, "z": (top + cd) / 10})
pos = pd.DataFrame(rows)
z = pos["z"].to_numpy()                                   # composite depth (cm)
age = np.interp(z, [0, 60, 150, 260, 380, 470, 600], [0, 9, 22, 48, 78, 101, 128])
g = (0.55 * np.sin(2 * np.pi * (age - 18) / 100 + np.pi / 2) + 0.25 * np.sin(2 * np.pi * age / 41)
     + 0.18 * np.sin(2 * np.pi * age / 23))
g = (g - g.min()) / (g.max() - g.min())                    # 1 = glacial
carb = 0.25 + 0.6 * (1 - g) + 0.04 * rng.standard_normal(len(z))
terr = 1.15 - carb
org = 0.55 + 0.35 * np.sin(2 * np.pi * age / 19 + 0.8) + 0.15 * np.sin(2 * np.pi * age / 7.5)
grain = 0.5 + 0.35 * np.sin(2 * np.pi * age / 31 + 1.0) + 0.1 * np.sin(2 * np.pi * age / 5.3)
fine = terr * (1.25 - 0.5 * grain)                        # clay: Al, K, Rb, Fe...
coarse = terr * (0.55 + 0.7 * grain)                      # silt and sand: Si, Zr, Ti...
mn_spike = np.zeros(len(z))
for c in (95, 233, 402, 515):
    mn_spike += 3.5 * np.exp(-0.5 * ((z - c) / 2.2) ** 2)
base = {  # element: (mean counts, driver)
    "Mg": (700, fine), "Al": (3200, fine), "Si": (11000, coarse), "P": (420, 0.9 + 0 * z),
    "S": (1600, org), "Cl": (5200, 1 + 0 * z), "Ar": (2100, 1 + 0 * z), "K": (7200, fine), "Ca": (52000, carb),
    "Ti": (5600, coarse), "V": (260, fine), "Cr": (190, fine), "Mn": (1500, 1 + mn_spike), "Fe": (36000, fine),
    "Co": (90, 1 + 0 * z), "Ni": (240, fine), "Cu": (210, 1 + 0 * z), "Zn": (900, fine), "Ga": (160, fine),
    "As": (60, 1 + 0 * z), "Br": (1900, org), "Rb": (2600, fine), "Sr": (11000, carb), "Y": (380, coarse),
    "Zr": (3300, coarse), "Nb": (210, coarse), "Mo": (230, org), "Ag": (40, 1 + 0 * z),
    "Sb": (55, 1 + 0 * z), "Te": (35, 1 + 0 * z), "I": (180, org), "Ba": (1700, 0.5 * org + 0.5 * (1 - g) + 0.3),
    "Pb": (420, fine), "Rh": (30000, 1 + 0 * z),
}
volt_scale = {"10kV": {"Mn": 0.5, "Fe": 0.6}, "30kV": {"Rb": 1.0, "Sr": 1.0}, "50kV": {"Rb": 0.45, "Sr": 0.5, "Zr": 0.6, "Mo": 0.8}}
# flags: section edges (2 first, 2 last) QF2; cracks QF3; a few QF1
qf = np.array(["QF0"] * len(z), dtype=object)
first = pos.groupby("sec").head(2).index
last = pos.groupby("sec").tail(2).index
qf[first] = "QF2"; qf[last] = "QF2"
cracks = [int(i) for i in rng.choice(len(z), 9, replace=False)]
for c in cracks:
    qf[max(0, c - 1):c + 2] = "QF3"
qf[[int(i) for i in rng.choice(len(z), 25, replace=False) if qf[i] == "QF0"]] = "QF1"
dent = np.where(qf == "QF3", 0.35, np.where(qf == "QF2", 0.7, 1.0))   # cracks and edges give low counts
cause = {"QF0": "", "QF1": "incoherent", "QF2": "section edge", "QF3": "crack / low total counts"}
with pd.ExcelWriter(out / "DEMO-01_XRF-CS_QC.xlsx") as xw:
    for s, t in tpl.items():
        df = pd.DataFrame({c: [t[c].iloc[0]] * len(z) for c in t.columns})
        df["Spectrum"] = pos["name"].to_numpy(); df["CoreDepth"] = pos["cd"].to_numpy()
        df["X Position-mm"] = pos["cd"].to_numpy(); df["Throughput"] = (84000 * dent + rng.normal(0, 900, len(z))).round()
        for col in [c for c in t.columns if c.endswith(" Area")]:
            sym = col.split("-")[0].strip()
            if sym not in base:
                continue
            m, drv = base[sym]
            k = volt_scale.get(s, {}).get(sym, 1.0)
            if "Inc" in col: k *= 1.3
            if "Coh" in col: k *= 0.3
            lam = np.clip(m * k * drv * dent * np.exp(rng.normal(0, 0.03, len(z))), 1, None)
            a = rng.poisson(lam).astype(float)
            df[col] = a
            std_col = next(c for c in t.columns if c.startswith(col.replace(" Area", " AreaStd")))
            df[std_col] = np.round(np.sqrt(a) * 1.35 + 25)
            chi = col.replace(" Area", " Chi2")
            if chi in df: df[chi] = np.round(1 + np.abs(rng.normal(0, 0.8, len(z))), 1)
        df["QualityFlag"] = qf; df["QF_Cause"] = [cause[q] for q in qf]
        df["Review"] = "NO"
        df.to_excel(xw, sheet_name=s, index=False)
tie = pd.DataFrame({"depth": [8, 62, 148, 262, 381, 468, 590],
                    "age": [1.2, 9.3, 21.8, 48.5, 77.6, 100.9, 126.5],
                    "uncertainty": [0.15, 0.3, 0.5, 1.2, 4, 4, 4],
                    "type": ["14C", "14C", "14C", "14C", "LR04", "LR04", "LR04"]})
tie.to_csv(out / "DEMO-01_age_model_INVENTED.csv", index=False)
print(len(z), "positions;", pd.Series(qf).value_counts().to_dict())
