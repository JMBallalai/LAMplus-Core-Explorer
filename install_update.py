"""
LAM+ Core Explorer — install_update.py
Finds an installation of an earlier (or the same) version before the installer goes on, asks the user, and
replaces it automatically: the files of the new version are copied over the installed folder, its .venv is kept
(and updated by the installer), and the desktop icon keeps opening the same folder.

Fonte: written for the LAM+ Core Explorer installer (0.5.5). Obtido em: 2026-12-15.
Reproduzir: called by instalar_LAMplus_CoreExplorer.bat; by hand:
    python install_update.py --target-file <file>      (writes the folder where the install must go on)
Exit codes: 0 go on (folder in the target file), 2 cancelled by the user, 1 error.
Only the Python standard library is used (it runs before the .venv exists).
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SHORTCUT_NAME = "LAM+ Core Explorer"
# folders that belong to the app: mirrored (files the new version no longer has are removed)
APP_DIRS = ("src", "assets", "tools", "tutorials", "tests", ".streamlit")
# files of the app at the top of the folder: copied; any other file of the user is left alone
APP_FILES = ("README.md", "LEIA-ME_INSTALACAO.txt", "launch.py", "setup_shortcut.py", "install_update.py",
             "requirements.txt", "environment_CoreExplorer.yml", "instalar_LAMplus_CoreExplorer.bat", ".gitignore",
             "LICENSE", "CITATION.cff")
SKIP = {"__pycache__", ".pytest_cache"}


# ------------------------------------------------------------------ where things are
def record_path() -> Path:
    """Small file that remembers where the app was installed (written by setup_shortcut.py)."""
    if platform.system() == "Windows":
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
        return base / "LAMplus Core Explorer" / "install.json"
    return Path.home() / ".local" / "share" / "lamplus-core-explorer" / "install.json"


def write_record(folder: Path, version: str):
    p = record_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"folder": str(Path(folder).resolve()), "version": version}, indent=1), encoding="utf-8")


def version_of(folder: Path) -> str | None:
    """VERSION of src/core_explorer/config.py in an installed folder (None when it is not the app)."""
    cfg = Path(folder) / "src" / "core_explorer" / "config.py"
    if not cfg.is_file():
        return None
    m = re.search(r'^VERSION\s*=\s*"([^"]+)"', cfg.read_text(encoding="utf-8", errors="replace"), re.M)
    return m.group(1) if m else "?"


def _vkey(v: str | None):
    return tuple(int(x) for x in re.findall(r"\d+", v or "")) or (0,)


def _from_shortcut() -> Path | None:
    """Folder the desktop icon opens (installations made before the record file existed)."""
    if platform.system() == "Windows":
        ps = ("$d=[Environment]::GetFolderPath('Desktop');"
              f"$p=Join-Path $d '{SHORTCUT_NAME}.lnk';"
              "if(Test-Path -LiteralPath $p){(New-Object -ComObject WScript.Shell).CreateShortcut($p).WorkingDirectory}")
        try:
            out = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps],
                                 capture_output=True, text=True, timeout=30).stdout.strip()
        except (OSError, subprocess.SubprocessError):
            return None
        return Path(out) if out else None
    for d in (Path.home() / ".local" / "share" / "applications", Path.home() / "Desktop"):
        f = d / "lamplus-core-explorer.desktop"
        if f.is_file():
            m = re.search(r"^Path=(.+)$", f.read_text(encoding="utf-8", errors="replace"), re.M)
            if m:
                return Path(m.group(1).strip())
    return None


def find_installed() -> Path | None:
    """The installed folder, from the record file or else from the desktop icon; None when there is none."""
    cands = []
    try:
        rec = json.loads(record_path().read_text(encoding="utf-8"))
        cands.append(Path(rec["folder"]))
    except (OSError, ValueError, KeyError, TypeError):
        pass
    sc = _from_shortcut()
    if sc is not None:
        cands.append(sc)
    for c in cands:
        if version_of(c) is not None:
            return c.resolve()
    return None


# ------------------------------------------------------------------ copying
def _same(a: Path, b: Path) -> bool:
    try:
        return a.resolve() == b.resolve() or os.path.samefile(a, b)
    except OSError:
        return False


def _mirror(src: Path, dst: Path):
    """dst becomes a copy of src (files only in dst are removed; caches skipped)."""
    dst.mkdir(parents=True, exist_ok=True)
    keep = set()
    for item in src.iterdir():
        if item.name in SKIP:
            continue
        keep.add(item.name)
        target = dst / item.name
        if item.is_dir():
            if target.exists() and not target.is_dir():
                target.unlink()
            _mirror(item, target)
        else:
            if target.is_dir():
                shutil.rmtree(target)
            shutil.copy2(item, target)
    for old in dst.iterdir():
        if old.name not in keep and old.name not in SKIP:
            shutil.rmtree(old) if old.is_dir() else old.unlink()


def replace_into(new: Path, installed: Path):
    """Copy the app of `new` over `installed`, keeping its .venv and any file of the user at its top level."""
    for d in APP_DIRS:
        if (new / d).is_dir():
            _mirror(new / d, installed / d)
    for f in APP_FILES:
        if (new / f).is_file():
            shutil.copy2(new / f, installed / f)


# ------------------------------------------------------------------ talking to the user
def ask(question: str) -> bool:
    """Yes by default (Enter). Nothing to read (no console): yes."""
    if sys.stdin is None:
        print(question + " S")
        return True
    try:
        ans = input(question + " ").strip().lower()
    except EOFError:
        print("S")
        return True
    return ans in ("", "s", "sim", "y", "yes", "si", "sí")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--target-file", required=True, help="file where the folder to install into is written")
    ap.add_argument("--yes", action="store_true", help="replace without asking (tests)")
    a = ap.parse_args(argv)

    new_v = version_of(HERE) or "?"
    installed = find_installed()
    target = HERE
    if installed is None:
        print(f"  No earlier installation found: version {new_v} is installed in this folder.")
    elif _same(installed, HERE):
        old_v = (json.loads(record_path().read_text(encoding="utf-8")).get("version")
                 if record_path().is_file() else None) or "?"
        print(f"  Updating the installation of this folder ({old_v} -> {new_v}).")
    else:
        old_v = version_of(installed)
        older = _vkey(new_v) < _vkey(old_v)
        print()
        print(f"  LAM+ Core Explorer {old_v} is already installed in:")
        print(f"      {installed}")
        print(f"  Ja existe o LAM+ Core Explorer {old_v} instalado em:")
        print(f"      {installed}")
        if older:
            print(f"  ATTENTION / ATENCAO: the installed version ({old_v}) is NEWER than this one ({new_v}).")
        print("  Close the app before going on. / Feche o app antes de continuar.")
        q = (f"  Replace it with version {new_v}? Your results are not touched (they are not in that folder).\n"
             f"  Substituir pela versao {new_v}? Seus resultados nao sao tocados (nao ficam nessa pasta).\n"
             "  [S] yes/sim (Enter)   [N] no/nao:")
        if not (a.yes or ask(q)):
            print("  Nothing was changed. / Nada foi alterado.")
            return 2
        try:
            replace_into(HERE, installed)
        except OSError as e:
            print(f"  Could not replace the files ({e}). Close the app and run the installer again.")
            print(f"  Nao foi possivel substituir os arquivos ({e}). Feche o app e rode o instalador de novo.")
            return 1
        print(f"  Files of version {new_v} copied to {installed} (its .venv is kept and updated now).")
        target = installed
        try:
            str(target).encode(_console_encoding())
        except (UnicodeEncodeError, LookupError):
            print("  The installed folder has characters this console cannot pass on: run")
            print(f"      {installed / 'instalar_LAMplus_CoreExplorer.bat'}")
            print("  to finish (packages and desktop icon). / Rode esse arquivo para terminar.")
            return 1
    Path(a.target_file).write_bytes(str(target).encode(_console_encoding(), errors="strict"))
    return 0


def _console_encoding() -> str:
    """The .bat reads the target file with `set /p`, which uses the code page of the console window."""
    if platform.system() != "Windows":
        return "utf-8"
    try:
        import ctypes
        cp = ctypes.windll.kernel32.GetConsoleCP() or ctypes.windll.kernel32.GetOEMCP()
        return f"cp{cp}"
    except (OSError, AttributeError):
        return "mbcs"


if __name__ == "__main__":
    sys.exit(main())
