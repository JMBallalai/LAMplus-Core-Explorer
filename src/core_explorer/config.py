"""
core_explorer.config
====================

Single source of every default, threshold, colour and name used by the
LAM+ XRF-CS Core Explorer. Nothing else in the package hard-codes these
values: change them here (or pass an override) and every step follows.

Fonte do dado: not applicable (configuration only).
Obtido em: 2026-12-09
Reproduzir: not applicable.
"""

from __future__ import annotations

import re

APP_NAME = "LAM+ XRF-CS Core Explorer"
VERSION = "1.0.0"
QC_URL = "https://github.com/lam-plus/lamplus-Avaatech-QC"

# ---------------------------------------------------------------------------
# Input detection
# ---------------------------------------------------------------------------
ENERGY_SHEET_RE = re.compile(r"^\s*(\d+)\s*kv\s*$", re.IGNORECASE)

# Avaatech / bAxil element columns: "Fe-Ka Area", "K -Ka AreaStd", "Rh-Ka-Coh Chi2",
# and the older Xelerate layout "Fe_Area", "Fe_DArea", "Fe_ChiSqr".
ELEMENT_COL_RE = re.compile(
    r"^\s*(?P<sym>[A-Z][a-z]?)\s*-\s*(?P<line>K[ab]|L[ab]|M[ab])(?P<extra>(?:-(?:Inc|Coh))?)\s+"
    r"(?P<kind>Area|AreaStd|Chi2)\s*$")
XELERATE_COL_RE = re.compile(r"^\s*(?P<sym>[A-Z][a-z]?)_(?P<kind>Area|DArea|ChiSqr)\s*$")

DEPTH_COL_CANDIDATES = ["CoreDepth", "Depth", "Position", "SampleID"]
SECTION_COL_CANDIDATES = ["Spectrum", "SectionID", "Section"]
REPLICATE_COL = "Replicate Nr Count"
QF_COL = "QualityFlag"
# columns added by hand to an Avaatech/QC workbook (input type 3): composite depth and age
# a depth column added by hand (composite / real / corrected depth), in English, Portuguese or Spanish
FILE_DEPTH_RE = re.compile(
    r"^(composite|comp\.?|real|true|corrected|adjusted|final|total)[\s_-]*depth|^mcd\b|^cd\s*\(|"
    r"^depth\s*\(\s*(cm|m)\s*\)|^depth[\s_-]*(composite|real|corrected)|"
    r"^prof(undidade|\.)?[\s_-]*(composta|real|corrigida|verdadeira|final|total)|"
    r"^profundidad[\s_-]*(compuesta|real|corregida|verdadera|final|total)", re.I)
FILE_AGE_RE = re.compile(r"^(age|idade|edad|interpolated[\s_-]*age|idade[\s_-]*interpolada|"
                         r"edad[\s_-]*interpolada|cal(ibrated)?\.?[\s_-]*age)\b", re.I)
AGE_COL_CANDIDATES = ["Age", "Age_ka", "Age (ka)", "Age (ka BP)", "age", "Idade"]

# Section key inside a Spectrum name such as "dgl_1913_T3_S3A_4760 - 5680mm".
SECTION_KEY_RE = re.compile(r"_T(?P<tube>[0-9]+[a-z]?)_S(?P<sec>[0-9]+[a-zA-Z]+)_", re.IGNORECASE)
# Section written at the end of the Spectrum name by other laboratories (LSCE): "MD23-3677Q-sec1", "DGL-1914_sec12.1"
LAB_SECTION_RE = re.compile(r"[-_\s]sec(?:tion)?[-_\s]?(?P<num>\d+(?:[.,]\d+)?[A-Za-z]?)\s*$", re.IGNORECASE)
# Depth interval written in the same name ("4760 - 5680mm", "00-920mm").
SECTION_INTERVAL_RE = re.compile(r"(?P<top>\d+)\s*-\s*(?P<base>\d+)\s*m{0,2}\s*$", re.IGNORECASE)

# ---------------------------------------------------------------------------
# Elements
# ---------------------------------------------------------------------------
# Lines that are not part of the sediment: argon in the air path, rhodium tube lines.
NOT_SEDIMENT_SYMBOLS = {"Ar", "Rh"}
# L-lines with a known overlap that makes them a poor choice when a K-line exists.
OVERLAP_NOTES = {"Ba_La": "Ba-La (4.47 keV) overlaps Ti-Ka (4.51 keV); use Ba-Ka (50 kV)"}

# Left out of the default pool by LAM+ decision (code LAB_DEFAULT); the user can add them back.
LIGHT_ELEMENT_NOTE = ("light element: its low-energy X-rays are strongly absorbed by the pore water and the film, "
                      "so its counts are low and noisy (the water effect is already strong for Al and Si; "
                      "Tjallingii et al., 2007)")
DEFAULT_EXCLUDED = {
    "Na": LIGHT_ELEMENT_NOTE,
    "Mg": LIGHT_ELEMENT_NOTE,
    "Cl": "Cl is mostly sea salt dissolved in the pore water, not the solid sediment (Tjallingii et al., 2007)",
    "Co": "left out of the LAM+ default pool",
    "Cu": "left out of the LAM+ default pool",
}

# Known limits of the method for elements that stay in the pool: shown to the user, nothing is removed.
METHOD_NOTES = {
    "Al": "counts lowered by the water content of the sediment (Tjallingii et al., 2007); read Al-based ratios with care",
    "Si": "counts lowered by the water content of the sediment (Tjallingii et al., 2007); read Si-based ratios with care",
}
# Voltage at which each element is read, from the NIOZ/Avaatech XRF core scanner periodic table
# (K lines 10 kV, 30 kV and 50 kV; heavier elements by their L lines, no voltage given). The element is
# read at this voltage when it was measured there and the line is not doubtful; otherwise at the
# voltage with the lowest counting error.
VOLTAGE_TABLE = {**{s_: 10 for s_ in "Mg Al Si P S Cl Ar K Ca Sc Ti V Cr Mn Fe".split()},
                 **{s_: 30 for s_ in "Co Ni Cu Zn Ga Ge As Se Br Kr Rb Sr Y Zr Nb Mo".split()},
                 **{s_: 50 for s_ in "Tc Ru Rh Pd Ag Cd In Sn Sb Te I Xe Cs Ba".split()}}
VOLTAGE_TABLE_SOURCE = "NIOZ/Avaatech XRF core scanner periodic table"
# K/L line overlaps listed in the same table: (K-line element, L-line element(s))
KL_OVERLAPS = [("Mg", "As"), ("Al", "Br"), ("Si", "Rb, Sr"), ("P", "Zr"), ("S", "Mo"), ("Cl", "Rh"), ("Ti", "Ba"),
               ("As", "Pb")]

# Full references cited in notes, README and figures (verified 2026-12-10).
REFERENCES = {
    "Tjallingii et al., 2007": "Tjallingii, R., Röhl, U., Kölling, M., & Bickert, T. (2007). Influence of the water content on "
                               "X-ray fluorescence core-scanning measurements in soft marine sediments. Geochemistry, "
                               "Geophysics, Geosystems, 8(2), Q02004. https://doi.org/10.1029/2006GC001393",
    "Aitchison, 1983": "Aitchison, J. (1983). Principal component analysis of compositional data. Biometrika, 70(1), "
                       "57-65. https://doi.org/10.1093/biomet/70.1.57",
    "Bertrand et al., 2024": "Bertrand, S., Tjallingii, R., Kylander, M. E., Wilhelm, B., Roberts, S. J., Arnaud, F., Brown, "
                             "E., & Bindler, R. (2024). Inorganic geochemistry of lake sediments: A review of analytical "
                             "techniques and guidelines for data interpretation. Earth-Science Reviews, 249, 104639. "
                             "https://doi.org/10.1016/j.earscirev.2023.104639",
    "Schoonjans et al., 2011": "Schoonjans, T., Brunetti, A., Golosio, B., Sanchez del Rio, M., Solé, V. A., Ferrero, C., & "
                               "Vincze, L. (2011). The xraylib library for X-ray-matter interactions. Recent developments. "
                               "Spectrochimica Acta Part B, 66, 776-784. https://doi.org/10.1016/j.sab.2011.09.011",
}

# Doubtful signals (code SUSPECT): left out of the default pool and reported to the user.
# Listed lines: may come from instrument parts or be too weak to be sediment signal at the
# counts seen in Avaatech scans. [CITACAO NECESSARIA] confirm with the Avaatech/bAxil manual
# and the LAM+ instrument records before citing.
SUSPECT_ELEMENTS = {
    "Ag": "Ag counts far above any plausible sediment level; likely instrumental [CITACAO NECESSARIA]",
    "Te": "Te is near zero in marine sediment; signal likely instrumental or an unresolved overlap [CITACAO NECESSARIA]",
}
# Data checks that mark an element line as doubtful (every element, every core):
SUSPECT_RULES = {
    # |Spearman rho| between the line's counts and the Throughput of the same voltage:
    # a line that follows the total count rate behaves like scatter, not like an element.
    "throughput_rho": 0.9,
    # counts at voltage B / counts at voltage A, against the same ratio of the other elements
    # measured at both voltages: off by more than this factor = inconsistent between voltages.
    "voltage_ratio_factor": 5.0,
    "min_shared_elements": 3,
}

# Element quality thresholds (step 3), on Rep0 rows after masking.
QUALITY = {
    "good_max_rel_err_pct": 10.0,
    "good_max_nonpositive_pct": 1.0,
    "marginal_max_rel_err_pct": 25.0,
    "marginal_max_nonpositive_pct": 5.0,
}

# Scatter ratio: incoherent over coherent Rh K-alpha (30 kV); rises with organic matter and water.
SCATTER_RATIO = ("Rh_Ka_Inc", "Rh_Ka_Coh", "inc/coh")

# Default main ratios (numerator, denominator, what it tracks). All ln.
DEFAULT_RATIOS = [
    ("Ti", "Ca", "terrigenous input vs carbonate"),
    ("Fe", "Ca", "terrigenous input vs carbonate"),
    ("Zr", "Rb", "grain size, bottom-current strength"),
    ("Si", "Al", "biogenic silica or quartz vs clay"),
    ("Fe", "K", "chemical weathering"),
    ("Mn", "Ti", "redox"),
    ("Br", "Ti", "marine organic matter"),
    ("Ba", "Ti", "productivity (Ba-Ka, 50 kV)"),
    ("Sr", "Ca", "carbonate mineralogy (aragonite)"),
]

# ---------------------------------------------------------------------------
# QC flags and masking (step 2)
# ---------------------------------------------------------------------------
QF_COLORS = {
    "QF0": "#1baf7a",
    "QF1": "#eda100",
    "QF2": "#eb6834",
    "QF3": "#d03b3b",
    "INDETERMINATE": "#888780",
}
MASK_CHOICES = {
    "QF2+QF3": {"QF2", "QF3"},
    "QF3 only": {"QF3"},
    "none": set(),
}
DEFAULT_MASK_CHOICE = "QF2+QF3"
MASKED_FILL = "D9D9D9"          # grey fill of masked cells in the workbook

# ---------------------------------------------------------------------------
# Depth, age, merging
# ---------------------------------------------------------------------------
ENERGY_MATCH_TOLERANCE_MM = 0.5
EDGE_TRIM_CM = 0.0          # optional blanking at each section end (cm); 0 = off (tops and bases already set)
DEPTH_UNIT_OUT = "cm"

# ---------------------------------------------------------------------------
# PCA
# ---------------------------------------------------------------------------
PARALLEL_ANALYSIS_ITER = 200
PARALLEL_ANALYSIS_ALPHA = 0.05
RANDOM_STATE = 0

# ---------------------------------------------------------------------------
# Exclusion reason codes (README of the workbook)
# ---------------------------------------------------------------------------
EXCLUSION_CODES = {
    "NOT_SEDIMENT": "Not part of the sediment (Ar in the air path, Rh tube lines)",
    "DUPLICATE": "Measured at two voltages; the other voltage was chosen for this element",
    "QUALITY": "Fails element quality: high counting error or many counts <= 0",
    "OVERLAP": "Peak overlap with another element's line",
    "SUSPECT": "Doubtful signal: may not come from the sediment (see the note)",
    "LAB_DEFAULT": "Left out of the LAM+ default pool; can be added back by the user",
    "LOW_LOADING": "Contributes little to the PCs that pass parallel analysis (suggestion only)",
    "USER": "Removed by the user",
}
