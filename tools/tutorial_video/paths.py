"""Pastas usadas pelos scripts do vídeo-tutorial.

Fonte: LAM+ Core Explorer, ferramentas do vídeo-tutorial. Obtido em: 2026-12-15.
Reproduzir: importado pelos outros scripts. APP = pasta do app (dois níveis acima); WORK = pasta de trabalho
(TUTORIAL_WORK, padrão ~/LAMplus_tutorial_work), nunca dentro da pasta do app; KOKORO = modelos da voz.
"""
import os
from pathlib import Path

APP = Path(__file__).resolve().parents[2]
WORK = Path(os.environ.get("TUTORIAL_WORK", Path.home() / "LAMplus_tutorial_work"))
KOKORO = Path(os.environ.get("KOKORO_DIR", WORK / "kokoro"))
WORK.mkdir(parents=True, exist_ok=True)
