"""
Fonte: LAM+ Core Explorer 1.0.0 — test of the update step of the installer (install_update.py).
Obtido em: synthetic folders made by the test.
Reproduzir: python -m pytest tests/test_install_update.py -q
"""
import json
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import install_update as IU  # noqa: E402


def _fake_app(folder: Path, version: str):
    (folder / "src" / "core_explorer").mkdir(parents=True)
    (folder / "src" / "core_explorer" / "config.py").write_text(f'VERSION = "{version}"\n', encoding="utf-8")
    (folder / "launch.py").write_text("# launch\n", encoding="utf-8")
    return folder


@pytest.fixture
def where(tmp_path, monkeypatch):
    rec = tmp_path / "record" / "install.json"
    monkeypatch.setattr(IU, "record_path", lambda: rec)
    monkeypatch.setattr(IU, "_from_shortcut", lambda: None)
    return tmp_path, rec


def test_fresh_install(where, monkeypatch):
    tmp, rec = where
    new = _fake_app(tmp / "new", "1.0.0")
    monkeypatch.setattr(IU, "HERE", new)
    assert IU.main(["--target-file", str(tmp / "t.txt")]) == 0
    assert Path((tmp / "t.txt").read_text()) == new


def test_replace_older_version(where, monkeypatch):
    tmp, rec = where
    old = _fake_app(tmp / "old", "0.5.4")
    (old / ".venv").mkdir()
    (old / ".venv" / "keep").write_text("x")
    (old / "src" / "core_explorer" / "gone.py").write_text("stale")
    (old / "my_notes.txt").write_text("mine")
    new = _fake_app(tmp / "new", "1.0.0")
    (new / "src" / "core_explorer" / "added.py").write_text("new module")
    IU.write_record(old, "0.5.4")
    monkeypatch.setattr(IU, "HERE", new)

    monkeypatch.setattr("builtins.input", lambda q: "n")             # the user says no: nothing changes
    assert IU.main(["--target-file", str(tmp / "t.txt")]) == 2
    assert IU.version_of(old) == "0.5.4"

    monkeypatch.setattr("builtins.input", lambda q: "")              # Enter = yes
    assert IU.main(["--target-file", str(tmp / "t.txt")]) == 0
    assert Path((tmp / "t.txt").read_text()) == old.resolve()
    assert IU.version_of(old) == "1.0.0"
    assert (old / "src" / "core_explorer" / "added.py").is_file()
    assert not (old / "src" / "core_explorer" / "gone.py").exists()   # files the new version no longer has
    assert (old / ".venv" / "keep").is_file() and (old / "my_notes.txt").read_text() == "mine"


def test_same_folder_update(where, monkeypatch):
    tmp, rec = where
    app = _fake_app(tmp / "app", "1.0.0")
    IU.write_record(app, "0.5.4")
    monkeypatch.setattr(IU, "HERE", app)
    assert IU.main(["--target-file", str(tmp / "t.txt")]) == 0
    assert Path((tmp / "t.txt").read_text()) == app
    assert json.loads(rec.read_text())["version"] == "0.5.4"            # rewritten by setup_shortcut afterwards


def test_record_to_a_deleted_folder(where, monkeypatch):
    tmp, rec = where
    gone = _fake_app(tmp / "gone", "0.5.4")
    IU.write_record(gone, "0.5.4")
    shutil.rmtree(gone)
    new = _fake_app(tmp / "new", "1.0.0")
    monkeypatch.setattr(IU, "HERE", new)
    assert IU.main(["--target-file", str(tmp / "t.txt")]) == 0
    assert Path((tmp / "t.txt").read_text()) == new
