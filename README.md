<p align="center">
  <img src="assets/core_explorer_lockup.png" alt="LAM+ Core Explorer" width="520">
</p>

# LAM+ XRF-CS Core Explorer

<!-- After the first release on Zenodo, replace CONCEPT-RECORD-ID by the number of the concept DOI
     (10.5281/zenodo.<number>, "Cite all versions") and remove this comment. -->
<p align="center">
  <a href="https://doi.org/10.5281/zenodo.CONCEPT-RECORD-ID"><img src="https://zenodo.org/badge/DOI/10.5281/zenodo.CONCEPT-RECORD-ID.svg" alt="DOI"></a>
  <img src="https://img.shields.io/badge/python-3.11%E2%80%933.13-blue" alt="Python 3.11–3.13">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-green" alt="License: MIT"></a>
  <img src="https://img.shields.io/badge/built%20with-Streamlit-FF4B4B" alt="Streamlit">
  <a href="https://github.com/JMBallalai/lamplus-Core-Explorer/actions/workflows/tests.yml"><img src="https://github.com/JMBallalai/lamplus-Core-Explorer/actions/workflows/tests.yml/badge.svg" alt="Tests"></a>
  <a href="https://github.com/JMBallalai/lamplus-Core-Explorer/security/dependabot"><img src="https://img.shields.io/badge/dependabot-enabled-025E8C?logo=dependabot" alt="Dependabot"></a>
</p>

**Download:** the latest version is on the *Releases* page of this repository (`LAMplus-Core-Explorer_<version>.zip`);
extract it and double-click `instalar_LAMplus_CoreExplorer.bat` (Windows). See *Installation* below.

Part II of the LAM+ XRF-CS workflow: exploration of Avaatech XRF core scanner
data after (or without) the quality check of
[lamplus-Avaatech-QC](https://github.com/lam-plus/lamplus-Avaatech-QC).

Version 0.5.5, the first public release, covers the exploration of a core (steps 0-7) in a two-pane Streamlit
interface in English, Portuguese and Spanish, and on the command line. Sampling plans, discrete data and
calibration come in later versions.

## What it reads

One upload; the kind of workbook is detected (the input file is never changed):

1. **RAW Avaatech export**.
2. **LAM+ Core QC output** (with its `QualityFlag` column); the replicates come from the RAW workbook next to it.
3. **Either one edited by hand**: QF2/QF3 rows removed or emptied, a composite depth column (`Composite depth`,
   `Real depth (m)`, `Corrected depth`, `MCD`, `Profundidade composta/real/corrigida`, `Profundidad compuesta/real`…)
   and/or an age column (`Age (ka)`, `Idade`, `Edad`, `Interpolated age`…), used exactly as given.
4. **Avaatech workbooks of other laboratories** (e.g. LSCE, `<core>_XRFresults_Ratios.xlsx`): only the `10 kV`,
   `30 kV`, `50 kV` sheets are read, an empty voltage sheet is left out, the composite depth column before the
   Avaatech columns (`Core  Depth (cm)`, blank rows between sections) is recognised next to the section ruler
   `CoreDepth`, the sections are read from the end of `Spectrum` (`MD23-3677Q-sec1` → `sec1`) and the measurement
   order from `DateID`/`TimeID`.
5. **Simple tables** of data already processed elsewhere: a depth and/or age column, then the counts of some
   elements (`Fe`, `Fe-Ka Area`, `Média de Mn-Ka Area`…), in one sheet or one sheet per voltage. The record is taken
   as already composite; the app checks that depth (or age) increases, settles a depth unit that differs between
   sheets, estimates the counting error as sqrt(counts) when there is none, and says when the voltage of the
   elements is unknown.

Workbooks without QC information are not masked (step 2 says so) and every output is marked NOT QC-CHECKED.
The replicates (Rep1, Rep2) of any workbook are used for the replicate RSD of each element and the *replicate*
PCA scaling; without a `Replicate Nr Count` column, repeated positions are taken as replicates.

Also in the app: a narrated **video tutorial** (Portuguese and English, `tutorials/`, *Video* button in the green
bar), a guided tour, figures checked automatically for overlaps and cut text, the workbook and figures written in
parallel, and a Windows installer that creates the desktop icon and updates an earlier installation after asking.

## Steps

| Step | What it does |
|---|---|
| 0 Load and check | One upload. Reads (1) the RAW Avaatech workbook, (2) the LAM+ Core QC output, (3) either one edited by hand (QF2/QF3 rows removed, a composite depth column such as `Composite depth (cm)` and optionally `Age (ka)` added), (4) Avaatech workbooks of other laboratories (LSCE: extra sheets, composite column `Core  Depth (cm)`, `secN` section names, empty voltage sheets skipped) or (5) a simple table (depth and/or age, then element counts; one sheet or one per voltage); the kind is detected (QualityFlag column; composite depth and age column names; layout). For a QC workbook given by path, the replicates are read from the RAW file next to it (`<name>.xlsx` or `<name>_RAW.xlsx`) when there is one. Read with python-calamine (10-20x faster than openpyxl). The integrity report lists blanks, text, zeros, negatives, duplicated positions, section-name mismatches between voltages; it never changes the data. |
| 1 Depth and age | Section table from the Spectrum names, editable or replaced by a CSV/XLSX/Xelerate TD file. Composite depth by `top_base` (default), `top_only`, `measured`, `stack`, or `file` (the composite depth column of a hand-edited workbook, used as it is; m, cm or mm from the column name or the values); a section with no top is placed right below the one above (continuity). Optional age model (two columns, linear interpolation, blank outside). |
| 1 (sections) | Scan order = order in which each section was measured (its order in the workbook before the QC; never changes). Section order = order in the core, top first: editable in the table, with the ↑ ↓ buttons, or from a CSV/XLSX (download the template, edit, load it back). Sections without a known top follow in scan order. A section measured more than once (e.g. rescanned after the QC and appended to the file) is detected: by default the latest measurement is used; the other is blanked with Mask = RESCAN and stays in the voltage sheets. |
| 1 (age model) | Tie points (depth, age; optional uncertainty as 1σ or 2σ, type, min/max) or a ready model from other software (depth, median, lower, upper). Preview of the file and of the age-depth plot on upload; templates in the interface. Uncertainty is optional: tie points without one are exact, or get a 1σ by type or one value for all. With uncertainty, Monte Carlo: 1000 draws (seed 42), normal within ±σ or uniform within min-max, draws in which age does not increase with depth rejected, each draw interpolated linearly; 68 % and 95 % ranges at each depth; on the age axis each series is placed on 200 draws and its 95 % range is shaded. A ready model is used as given. Separate age-model workbook: README, Tie_Points, Grid_0.5cm, XRF_Resolution. |
| 2 QC masking | QC mode only. Cells of QF2+QF3 (default), QF3 only, or nothing are blanked per voltage; rows are kept and a `Mask_<kV>` column says why. INDETERMINATE positions are kept and reported. 0.5 cm at each section edge is blanked (`EDGE`). |
| 3 Element pool | One voltage per element for the whole core: the voltage of the NIOZ/Avaatech table when the element was read there; otherwise the lowest median counting error among the voltages that are not doubtful. The other voltages stay available on the element's card. Element quality (Good / Marginal / Reject). Doubtful lines (code SUSPECT) are left out and reported: lines that follow the total count rate (Spearman rho with Throughput >= 0.9), lines inconsistent between voltages (> 5x off the other elements), and the lines listed in `config.SUSPECT_ELEMENTS` (Ag, Te). Cl, Co and Cu are left out of the default pool by LAM+ decision (code LAB_DEFAULT; the user can add them back); Ar and Rh lines (including the scatter peaks) are NOT_SEDIMENT. A voltage change (an element read at another voltage because its usual one is doubtful) is shown in the README, the issues file and the summary figure. Exclusion codes NOT_SEDIMENT, DUPLICATE, QUALITY, OVERLAP, SUSPECT, LAB_DEFAULT, LOW_LOADING, USER. Zeros and negatives dropped (default) or replaced by half the minimum positive. |
| 4 CLR PCA | PCA on CLR (z-score by default), parallel analysis, North's rule with N_eff, LOW_LOADING suggestions (never applied automatically). |
| Refine pool | Back in step 3 after a PCA: tick or untick elements, change the voltage of an element measured at more than one voltage, run again. Each run is a new pool version (v2, v3...) with its own workbook name (`..._pool-v2.xlsx`); the README keeps the version history; elements added by the user keep their earlier code in the note ("added by the user (was LAB_DEFAULT ...)"); a voltage chosen by the user is written as "read at 50kV: chosen by the user (suggested 30kV)". |
| 5 Export workbook and figures | For each pool version, tick the main workbook, the age-model workbook (when there is one) and any figure (buttons *All of vN*, *All pools*, *Clear*); each version is written to its own folder in one go. The export writes a biplot for every pair of significant PCs (Fig 4.1a, b, c…), so the files never depend on the axes shown on screen. Workbook written with xlsxwriter (about 3.5x faster). README: sheets in this workbook first, then attention and numbered categories (input; depth and age; element pool and PCA; pool versions of this session with the elements of each version listed; elements; choices; data check; figures; issues; units; exclusion codes; references, with Bertrand et al., 2024). Voltage sheets are named by what was done to them, e.g. `10kV (QF2+QF3 masked)`, `10kV (not masked)`, `10kV (not QC-checked)`. The age-model workbook has a sedimentation-rate column in every sheet and two native charts on Tie_Points (age model with its range and tie points; sedimentation rate). Other sheets: Charts (native Excel charts of depth-bin means), Section_Depths (flagged rows highlighted), Age_Model, one sheet per voltage, Compiled, CLR, Ln_Ratios (Excel formulas on Compiled), PCA_Input (standardized CLR), PCA_Results, PCA_Scores. Column titles carry units. Figures as PNG and SVG in the LAM+ look (header with figure number, title and rainbow rule, Core Explorer lockup, footer with source), plot areas as large as the page allows, starting with a visual summary. |

## Interface

Other users: extract the zip and double-click `instalar_LAMplus_CoreExplorer.bat`
(see `LEIA-ME_INSTALACAO.txt`); then open it from the "LAM+ Core Explorer" icon on
the desktop. In the laboratory, `abrir_LAMplus_CoreExplorer.bat` activates the
conda environment `env_AvaatechQC` of LAM+ Core QC (with `xlsxwriter` and
`python-calamine` added), or run `python launch.py`. The page opens in the browser.

- **Green bar** (top): language of the interface (EN, PT, ES; the files are
  always written in English), **Guide**, and links to LAM+ Core QC on GitHub
  and lamplus.org. It opens on hover, shows the UFF and LAM+ logos and a line
  on what Core Explorer reads (best after LAM+ Core QC).
- **Video**: the video tutorial in the language of the screen (`tutorials/` folder; Spanish shows the English
  video).
- **Guide**: a tour that lights each area of the screen in turn and dims the
  rest (green bar, steps, settings of the open step, messages, figures and
  tables), then a page on what goes in (the three kinds of workbook, link to
  LAM+ Core QC). It opens when the app starts; Skip closes it; "Do not open this
  tour when the app starts" is remembered. It also stops opening by itself
  after three sessions with a PCA, and opens again once when its content changes.
- **Pool versions**: with two versions or more, a picker on top of the results
  (and in step 6) switches Overview, Figures, Tables and Exploration to the
  version chosen. A new run of step 3 always becomes the next version number.
- **Left pane**: the steps in sequence (0 Load and check, 1 Depth and age,
  2 QC masking, 3 Element pool, 4 CLR PCA, 5 Export workbook and figures), then,
  under a line, the two optional tools side by side (6 Manual exploration,
  7 Compare versions), and the controls of the open step. A step opens once the
  one before has run; the tools open after step 4 (step 7 with two versions).
- **Green bar at the foot of the page**: what Core Explorer reads, with the
  link to LAM+ Core QC on GitHub.
- **Right pane**: Overview (key numbers, quality-flag bars as in Core QC, pool
  chips coloured by voltage, attention list, visual summary), Figures (every
  figure of the run in a list, with a grey line between the summary, input and
  depth figures (0.x, 1.x) and those of the pool version shown; "Invert axes"
  for the down-core figures, PNG and SVG download), Tables (data check, sections with flagged rows highlighted,
  elements, voltages, PCA, pool versions), Log (issues and activity), and
  Exploration in step 6, Comparison in step 7.
- **Message board** above the results, in every step: what was done, what
  needs attention (e.g. the lines that are never in a pool, doubtful lines,
  voltage changes, method limits), the pool version the results refer to,
  and what comes next, with buttons. "Wide view" hides the steps.
- **Progress**: long steps show a progress panel with the stage being run.
- **Voltages**: each element starts at the voltage of the NIOZ/Avaatech XRF
  core scanner periodic table (K lines at 10 kV up to Fe, 30 kV from Co to Mo,
  50 kV from Tc to Ba) when it was measured there (a doubtful line keeps its
  SUSPECT note and stays out of the suggested pool); otherwise at the voltage
  with the lowest counting error among the lines that are not doubtful. The
  voltage-ratio test never marks a line doubtful at its table voltage. The K/L overlaps of
  the same table (Mg-As, Al-Br, Si-Rb+Sr, P-Zr, S-Mo, Cl-Rh, Ti-Ba, As-Pb) are
  shown as notes. Line energies (Kα, Kβ, Lα, Lβ) are xraylib values weighted by
  the radiative rates; they agree with that table within 0.004 keV.
- **PCA**: on the correlation of the clr values (default; every element weighs
  the same; parallel analysis is designed for it), on their covariance (the
  classic log-ratio PCA, Aitchison 1983; elements that vary more weigh more —
  in DGL-1913, Ca alone took PC1), or scaled by replicate precision.
- **Section edges** are optional (0 by default): blanking only removes values
  near the ends; depths do not move.
- **Saving**: per pool version, the workbooks and any figure (step 5); a plot
  of the manual exploration and a comparison are saved from their own panels.
  Steps 3 and 6 stay open without saving. Screen-only choices (invert axes,
  figure shown, language, tables view) never change the files; the biplot
  colour and the analysis settings do.
- **Errors**: a step that fails shows what went wrong and offers to go back a
  step or restart the session; a step with no progress for 2.5 min shows a
  warning. Going back to a step shows what it produced, without recalculating.
- **Step 3**: one card per element, in atomic-number order, grouped by
  voltage (always 10, 30, 50 kV; every voltage of the file is shown), with its counting error, status, code and line energies (Kα, Kβ or
  Lα, Lβ, from xraylib). Elements read at more than one voltage have a voltage
  list. Buttons: *Suggested* (LAM+ default), *Include all reliable* (first
  exploratory PCA: leaves out doubtful lines, Na/Mg/Cl/Co/Cu and Reject),
  *Include all* (every element measured in the sediment), *Clear*. Biplot
  points coloured by depth (default), age or not at all: colour only, never a
  PCA variable.
- **Overview** in collapsible blocks: Quality check (provenance with the MD5
  fingerprint, QF bars), Core Explorer · pool vN (key numbers, pool in a
  periodic table, visual summary), Attention.
- **Tables** by category: Input and diagnosis, Age model, Pool versions (one
  version, or two compared), PCA (variance, loadings, scores with depth and
  age); CSV and XLSX download of each.
- **Step 1**: sections table with *Section order* (#1, #2…, editable) and
  *Measurement order* (as scanned); Tables › Sections shows the first and last
  data point of each section on the scanner ruler (mm) and on the composite
  depth (cm). With an age model the button reads "Build composite depth and
  apply the age model"; the first figure shown is Fig 1.1.
- **Step 4**: the biplot axes can be any two components that pass parallel
  analysis (Figures › Fig 4.1).
- **Tables**: in Pool versions and PCA, a summary of every version and the
  version shown are at the top; the PCA tables follow the version chosen.
  Number columns are as wide as their numbers (full title in the tooltip).
- **Step 5**: tick what to write for each pool version (main workbook,
  age-model workbook, each figure; the summary, input and depth figures are
  listed apart, above a grey line); *All of vN*, then *All pools* and *Clear* on
  their own row. Each version is written to its own folder in one go, so a
  version folder holds every file of that version. Browse for the folder; the
  exact run folder is shown before writing: `<folder>/<core>/pool-v<k>_<date>_<time>` (default) or
  `<folder>/<core>_pool-v<k>_<date>_<time>`. A new session or another core
  starts from the default folder (`Documents/LAM+ Core Explorer`); inside a
  session the folder chosen is kept; "Use the last folder" brings back the one
  used before.
- **Step 6** plots counts (any element, chosen in a periodic table coloured by
  voltage), clr (pool elements), ln ratios (add any) or PC scores against depth
  or age (with the age-model range when there is one), and never changes the
  pool. For PCs, choose the significant components and one or more pool
  versions: each PC is drawn once per version, side by side, signs aligned
  with the first version. PNG, SVG, CSV and XLSX downloads; *Save this plot*
  writes the figure and its table to `<folder>/<core>/exploration_<date>_<time>`.
- **Step 7 Compare versions** opens once there are two pool versions (each run
  of step 3 is a version: another pool, or the same pool with another PCA
  scaling, zero rule, mask or age model). It shows a table of the settings of
  both versions with the changes marked (with the number of elements, the
  significant PCs and their variance), and up to five figures: 7.1 PCA
  (variance, loadings, scores against depth or age), 7.2 biplots side by side
  (any two PCs significant in both), 7.3 loadings with their difference (heat
  map), 7.4 clr of the elements in both pools (shift and r per element; depth or
  age), and 7.5 the age models with PC1 on each age axis. Signs of version B are
  aligned with A. *Save this comparison* writes the figures and the tables
  ticked to `<folder>/<core>/compare_vA-vB_<date>_<time>`.

Nothing is written before step 5 (or a saved plot or comparison). Results are never written inside
`C:\AI-Python-source`; the last output folder and layout are remembered in
`~/.lamplus_core_explorer.json`. The look follows lamplus.org (accent
`#0b5d4a`, background `#f3f6f2`, pill buttons) and the Core QC flag colours;
the theme is in `.streamlit/config.toml`.

## Installation

Same approach as LAM+ Core QC: a virtual environment (`.venv`) in the app
folder, the packages of `requirements.txt`, and a desktop shortcut made by
`setup_shortcut.py` (icon: `assets/core_explorer_icon.png`, converted to
`.ico` on Windows). Needs Python 3.11 to 3.13 and internet during the install.

**Windows, one click.** Extract the zip to a folder that will stay (for
example `Documents\LAMplus-Core-Explorer`) and double-click
`instalar_LAMplus_CoreExplorer.bat`. It finds Python, creates `.venv`,
installs the packages and puts **LAM+ Core Explorer** on the desktop. If
Python is missing it says where to get it (python.org; tick *Add python.exe
to PATH*). Running it again updates the installation.

**Updating.** Extract the zip of the new version anywhere and run its
`instalar_LAMplus_CoreExplorer.bat`. `install_update.py` finds the installed version (from
`%LOCALAPPDATA%\LAMplus Core Explorer\install.json`, written by `setup_shortcut.py`, or else from the folder the
desktop icon opens), says which version is there, and asks *Replace it with version X? [S]/N* (Enter = yes; a
warning if the installed one is newer). On yes it replaces it by itself, in its own folder: `src`, `assets`,
`tools`, `tutorials`, `tests` and `.streamlit` are mirrored (files the new version no longer has are removed),
the app files at the top are copied, the `.venv` is kept and updated with `requirements.txt`, and the shortcut is
made again; any other file of the user in that folder is left alone, and the results are never there. The
extracted folder can then be deleted (the installer says so). On no nothing changes. Close the app before
updating. On Linux, `python install_update.py --target-file <file>` does the same and writes the folder to install
into.

**By hand (Windows or Linux)**, from the app folder:

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux / macOS
source .venv/bin/activate

pip install -r requirements.txt
python setup_shortcut.py
```

With conda, `environment_CoreExplorer.yml` makes an environment with the same
packages (`conda env create -f environment_CoreExplorer.yml`).

## Running the app

Double-click the desktop icon, or from the app folder:

```bash
python launch.py
```

`launch.py` uses the `.venv` Python when it exists, starts Streamlit and opens
the app in the browser. Keep its window open while you use the app; closing
it stops the app. To uninstall, delete the app folder and the desktop icon.

## Command line

```
pip install -r requirements.txt
set PYTHONPATH=src;C:\AI-Python-source
python -m core_explorer --input "<QC output>.xlsx" --raw "<RAW>.xlsx" --core DGL-1913 ^
    --sections sections.csv --out "<AI-Python projects>" --layout ai_python
```

`--layout lamplus` (default) writes to `Documents\LAM+ Core Explorer\<core>\<YYYY-MM-DD_HHMM>\`;
`--layout ai_python` writes to `<root>\XRF-CS\<core>\analises\core_explorer_<date>[_vN]\`.

Figure layout rule: one type scale for every figure (tick labels 9 pt, axis
titles 10.5 pt, panel titles 11.5 pt). Stacked panels keep a fixed 2.0 in gutter
on the left for their name and note; colour bars and notes stay inside the page;
a scree with more than 12 components is labelled with numbers only. The data axis of a panel is never narrower
than about 5 cm (1.9 in) at print size; down-core figures have at most 6 panels
per row and are at most 15 in wide, rows balanced (e.g. 15 clr panels in 3 rows
of 5); stacked panels on the age axis are at least 4.5 cm high and grow when
there are few series.

Each run folder holds the workbook `<core>_CoreExplorer_<YYYY-MM-DD_HHMM>_pool-v<k>.xlsx`,
`figures\<workbook stem>-NN.<slug>.png/.svg`, `notas.md` (choices, issues, figure index),
`session.json`, `<core>_<stamp>_activity-log.txt` and, when something needs attention,
`<core>_<stamp>_issues.txt`.

## Rules

- The input files are never modified (MD5 recorded in Metadata and README).
- Results are never written inside the code folder.
- Everything in the app, outputs and code is in English.
- Coefficients or methods without a confirmed reference are marked `[CITACAO NECESSARIA]` in the code.

## Tests

```
python -m pytest -q tests
```

The tests use the synthetic example workbooks of lamplus-Avaatech-QC (`tests/data`).
`tests/test_figure_layout.py` draws every figure of the example workbook in all its variants (85) and runs the
layout check of `tools/figcheck.py`: no overlapping panels, no text over another panel or over another text,
nothing outside the page, tick labels of at least 8 pt.

To run the same check on a real workbook (it is only read):

```
python tools/simulate_figures.py --input "<workbook>.xlsx" --core DGL-1905 --depth-method file --out <folder>
```

It draws the figures of three pools (suggested, reliable, all) with their inverted orientations, the manual
exploration (1 to 14 ratios, counts, clr, PCs of one or two versions, depth and age) and the comparison
figures, writes `report.json` and a small PNG of each figure with a problem. Last run: DGL-1905 138 figures,
DGL-1913 126, example 85, no problem.

## Layout

```
src/core_explorer/  config, io, integrity, sections, masking, pool, explore, ratios,
                    figures, workbook, session, analysis (steps one by one), pipeline (all at once),
                    agemodel (age model and its uncertainty), lines (atomic number, line energies),
                    app (interface), ui_style (look of the interface), i18n and translations
                    (EN, PT, ES on screen), __main__ (command line)
.streamlit/         config.toml: LAM+ theme of the interface
launch.py           starts the interface (headless Streamlit, opens the browser)
instalar_LAMplus_CoreExplorer.bat, setup_shortcut.py, install_update.py, LEIA-ME_INSTALACAO.txt
                    one-click install and update (Windows)
requirements.txt, environment_CoreExplorer.yml   packages
assets/             xray_lines.csv (xraylib 4.3.0 line energies); LAM+ logo; Core Explorer badge, lockup and icons (PNG, SVG); fonts/ (Montserrat,
                    Oswald, Inter; SIL Open Font License) used by the figures
tools/              figcheck.py (layout check of a figure), simulate_figures.py (every figure in every variant),
                    tutorial_video/ (scripts that make the video tutorial; see its README)
tutorials/          LAMplus_Core_Explorer_tutorial_PT.mp4, LAMplus_Core_Explorer_tutorial_EN.mp4 (Video button)
tests/
LICENSE, CITATION.cff   MIT license; citation metadata (GitHub "Cite this repository", Zenodo)
.github/            workflows/tests.yml (the tests on Linux and Windows at every push; README badge),
                    dependabot.yml (monthly update proposals for the packages)
```

## How to cite

If you use LAM+ Core Explorer in a publication, cite the version you used (the DOI of each version is on its
Zenodo page; the DOI in the badge above always points to the latest version):

> Ballalai, J. M. (2026). *LAM+ Core Explorer: exploration and post-processing of Avaatech XRF core scanner
> data* (Version 0.5.5) [Computer software]. Zenodo. https://doi.org/10.5281/zenodo.CONCEPT-RECORD-ID

The same data are in `CITATION.cff` (GitHub shows them under *Cite this repository*).

## Automatic checks on GitHub

At every push to `main`, GitHub Actions installs the app from `requirements.txt` and runs `tests/` on Linux
(Python 3.11 and 3.13) and Windows (Python 3.12); the *tests* badge above shows the last result. Dependabot
proposes, once a month, updates of the packages and of the actions; each proposal runs the same tests before it
is accepted. Security alerts for the packages are turned on in the repository's *Settings > Code security*.

## Developers

- João Marcelo Ballalai (joaoballalai@id.uff.br), [ORCID 0000-0002-8896-6816](https://orcid.org/0000-0002-8896-6816)

LAM+ Laboratory; Oceanography and Paleoceanography Laboratory (LOOP); Universidade Federal Fluminense (UFF),
Niterói, Brazil.

## A note on AI and this project

The code, tests, documentation and video tutorials of LAM+ Core Explorer were written with Claude (Anthropic) as
an AI collaborator. The scientific choices (the processing steps, the element pool rules, the quality criteria and
what the figures and workbooks must show) and the testing on real cores are the author's, who reviewed the results
and is responsible for the software.

## License

MIT (see `LICENSE`). The fonts in `assets/fonts/` keep their own license (SIL Open Font License).
