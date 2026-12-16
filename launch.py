"""
LAM+ Core Explorer — launch.py
Starts the interface (src/core_explorer/app.py) from the repository folder,
so the LAM+ theme (.streamlit/config.toml) is used. Uses the Python of the
local .venv when there is one (as LAM+ Core QC does), otherwise the Python
that runs this file. Works on Windows and Ubuntu/Linux.

Usage:
    python launch.py
"""

import os
import platform
import re
import subprocess
import sys
import webbrowser

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
APP_FILE = os.path.join(BASE_DIR, "src", "core_explorer", "app.py")


def find_python():
    """The .venv Python when it exists, otherwise this one."""
    if platform.system() == "Windows":
        candidate = os.path.join(BASE_DIR, ".venv", "Scripts", "python.exe")
    else:
        candidate = os.path.join(BASE_DIR, ".venv", "bin", "python")
    return candidate if os.path.isfile(candidate) else sys.executable


def has_streamlit(python_exe):
    try:
        return subprocess.run([python_exe, "-c", "import streamlit"], capture_output=True).returncode == 0
    except OSError:
        return False


def main():
    if not os.path.isfile(APP_FILE):
        print(f"App file not found: {APP_FILE}")
        sys.exit(1)

    python_exe = find_python()
    if not has_streamlit(python_exe):
        print(
            "Could not find Streamlit.\n"
            "Run the installer again (instalar_LAMplus_CoreExplorer.bat on Windows), or create the\n"
            "virtual environment by hand:\n\n"
            "    python -m venv .venv\n"
            "    .venv\\Scripts\\pip install -r requirements.txt   (Windows)\n"
            "    .venv/bin/pip install -r requirements.txt         (Linux)\n"
        )
        input("Press Enter to close.")
        sys.exit(1)

    # headless: Streamlit does not stop at its first-run e-mail question (it would wait for Enter in this
    # window on a new computer); the browser is opened here as soon as the app answers
    cmd = [python_exe, "-m", "streamlit", "run", APP_FILE, "--server.headless", "true"]
    print(f"Starting LAM+ Core Explorer ({platform.system()})...")
    print("Keep this window open while you use the app; close it to stop the app.")
    print(" ".join(cmd))

    proc = subprocess.Popen(cmd, cwd=BASE_DIR, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                            encoding="utf-8", errors="replace", bufsize=1)
    opened = False
    try:
        for line in proc.stdout:
            print(line, end="")
            m = re.search(r"Local URL:\s*(http\S+)", line)
            if m and not opened:
                webbrowser.open(m.group(1))
                opened = True
        proc.wait()
    except KeyboardInterrupt:
        proc.terminate()


if __name__ == "__main__":
    main()
