# Video tutorial: how it is made

The two videos in `tutorials/` (`LAMplus_Core_Explorer_tutorial_PT.mp4` and `..._EN.mp4`) are made with these
scripts, so they can be made again when the interface changes. The **Video** button in the green bar of the app
plays the one that matches the language of the screen (Spanish shows the English video).

Everything is written to a work folder, never inside the app folder: `TUTORIAL_WORK` (default
`~/LAMplus_tutorial_work`).

## What is needed

```
pip install kokoro-onnx soundfile opencv-python playwright
python -m playwright install chromium
```

- ffmpeg on the PATH (with libass, for the captions).
- The offline voice (Kokoro 82M, Apache-2.0): `kokoro-v1.0.int8.onnx` and `voices-v1.0.bin` from the GitHub release
  `thewh1teagle/kokoro-onnx`, tag `model-files-v1.0`, in `KOKORO_DIR` (default `<work>/kokoro`). Voices:
  `pf_dora` (Portuguese) and `af_heart` (English).
- Fonts and logos come from `assets/` of the app.

## Steps, in order

| Script | What it does |
|---|---|
| `make_demo_core.py` | Synthetic core DEMO-01 (6 sections, 588 positions, invented signals and age model): no real data in the video. |
| `roteiro.py` | The script: per scene, the label and the lines in Portuguese and English (same order), and the pronunciation fixes (`SPEAK`). Edit the text here. |
| `tts.py pt` / `tts.py en` | Narration, one sentence at a time (the caption times come from it), with light audio treatment. |
| `capture.py` (`LANG_VIDEO=pt` or `en`) | Runs the app in a headless Chromium (1440 × 810, scale 4/3, so 1920 × 1080 frames), uses it with a drawn mouse pointer, and records JPEG frames of the Chrome screencast with the time of every scene, click, wait and zoom. Actions wait for the narration line they belong to. |
| `assets.py` | Frame of the video (window, shadow, scene label, rainbow rule), per language. |
| `titles.py pt intro <s>` (and `outro`, `en`) | Opening and closing animations. |
| `build.py` (`LANG_VIDEO=pt` or `en`) | Builds the video: waits and idle stretches shortened, pace matched to the narration (held frames, never slow motion), zooms drawn from the full-size frames, captions, progress bar, -16 LUFS. Writes `sync_<lang>.txt`: every click next to the narration line it belongs to. |

Then copy `out/LAMplus_Core_Explorer_tutorial_PT.mp4` and `..._EN.mp4` to `tutorials/` of the app.

## Checks done for version 0.5.4

- Interface audit before recording (buttons, labels and pills wrapped or cut) in EN, PT and ES at 1280, 1366 and
  1440 px wide: no problem left.
- `sync_pt.txt` / `sync_en.txt`: every click happens during the line that announces it.
- Frames scanned for blank windows and the captions checked never to overlap the window.
