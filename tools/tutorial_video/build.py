"""Monta o vídeo-tutorial: cenas do app (quadros gravados, esperas encurtadas, ritmo ajustado à narração),
moldura, legendas, barra de progresso, narração; abertura e encerramento com transição.

Fonte: escrito para o vídeo-tutorial da versão 0.5.3. Obtido em: 2026-12-15.
Reproduzir: LANG_VIDEO=pt|en python build.py  (depois de tts.py, capture.py, assets.py e titles.py)
Saída: out/LAMplus_Core_Explorer_tutorial_<PT|EN>.mp4 (1920x1080, 30 fps, H.264 + AAC, -16 LUFS) e
out/sync_<lang>.txt (cada clique comparado à fala que o anuncia)
"""
import bisect, json, os, subprocess, sys
import numpy as np
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from roteiro import SCENES

from paths import WORK
V = WORK
LANG = os.environ.get("LANG_VIDEO", "pt")
B, FR, OUT = V / "build", V / f"frames_{LANG}", V / "out"
OUT.mkdir(exist_ok=True)
T = json.loads((V / f"audio/{LANG}/timing.json").read_text())
M = json.loads((V / f"marks_{LANG}.json").read_text())
FRAMES = json.loads((FR / "frames.json").read_text())
FINAL = OUT / f"LAMplus_Core_Explorer_tutorial_{LANG.upper()}.mp4"
FTS = [f[0] for f in FRAMES]
FPS, CUT_KEEP, SMAX = 30, 0.7, 1.6
XF = 0.85
INTRO_LEN = round(T["intro"]["dur"] + XF + 0.1, 2)
OUTRO_LEN = round(XF + T["outro"]["dur"] + 1.8, 2)
ENC = ["-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-r", "30",
       "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2"]
APP_IDS = [s["id"] for s in SCENES if s["id"] not in ("intro", "outro")]


def ff(args):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"] + args)
    if r.returncode:
        raise SystemExit(f"ffmpeg failed: {args[-1]}")


def encode(args, final: Path):
    tmp = final.with_name(final.stem + ".part.mp4")
    ff(args + [str(tmp)])
    tmp.replace(final)


# ------------------------------------------------------------------ time mapping of an app scene
def mapping(sid):
    """Breakpoints (real time, output time) for scene sid, and its output length."""
    m, a = M[sid], T[sid]
    t0, t1 = m["t0"], m["t1"]
    cuts = [(c0, c1, CUT_KEEP) for c0, c1 in m["cuts"]]
    # stretches where nothing moves on the screen (no new frame for more than 1 s) are shortened too; the
    # narration pacing below adds back a held frame where the voice needs the time. Zooms are left alone.
    zooms = [(z["t"] - 0.2, z.get("t_out", z["t"]) + 1.3) for z in m.get("zooms", [])]
    i0, i1 = bisect.bisect_left(FTS, t0), bisect.bisect_right(FTS, t1)
    ts = [t0] + FTS[i0:i1] + [t1]
    for x0, x1 in zip(ts, ts[1:]):
        if x1 - x0 > 1.0 and not any(x0 < z1 and x1 > z0 for z0, z1 in zooms) \
                and not any(x0 < c1 and x1 > c0 for c0, c1, _ in cuts):
            cuts.append((x0 + 0.15, x1 - 0.1, 0.45))
    cuts.sort()

    def eff(r):                                  # real -> effective time (waiting stretches shortened)
        e = r - t0
        for c0, c1, keep in cuts:
            if r > c0:
                e -= max(0.0, min(r, c1) - c0 - keep * min(1.0, (min(r, c1) - c0) / max(1e-6, c1 - c0)))
        return e
    # real breakpoints: start, cut edges, anchors, end; each mapped by eff, then paced to the narration
    anchors = sorted(m.get("anchors", []))
    pts = [(r, eff(r), tgt) for r, tgt in anchors] + [(t1, eff(t1), a["dur"] + 0.45)]
    out = [(t0, 0.0)]
    o_prev, e_prev = 0.0, 0.0
    for r, e, tgt in pts:
        de = max(0.0, e - e_prev)
        fast, real = o_prev + de / SMAX, o_prev + de
        if tgt <= fast:
            out.append((r, fast)); o_prev = fast
        elif tgt <= real:
            out.append((r, tgt)); o_prev = tgt
        else:                                    # video shorter than the narration: hold the frame
            out += [(r, real), (r, tgt)]; o_prev = tgt
        e_prev = e
    return out, out[-1][1], eff


def real_at(sid, tau, bps, eff):
    """Real time shown at output time tau (piecewise constant speed in effective time; equal real times = hold)."""
    for (r0, o0), (r1, o1) in zip(bps, bps[1:]):
        if tau <= o1:
            if r1 == r0 or o1 <= o0:
                return r0
            e0, e1 = eff(r0), eff(r1)
            e = e0 + (e1 - e0) * max(0.0, (tau - o0) / (o1 - o0))
            lo, hi = r0, r1
            for _ in range(40):
                mid = (lo + hi) / 2
                if eff(mid) < e:
                    lo = mid
                else:
                    hi = mid
            return hi
    return bps[-1][0]


def ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def zoom_amount(z, r):
    """0..1 progress of zoom z at real time r (1 s in, hold, 1 s out)."""
    return ease((r - z["t"]) / 1.0) * (1 - ease((r - z.get("t_out", 1e18)) / 1.0))


def zoomed(src, z, amount, dst):
    import cv2
    im = cv2.imread(str(src))
    H, W = im.shape[:2]
    k = W / 1440.0                                       # CSS px -> frame px
    x, y, w, h = [v * k for v in z["box"]]
    h = min(h, w * 9 / 16)                               # a tall figure: its top part, in the frame's shape
    x0b, y0b, x1b, y1b = max(0.0, x), max(0.0, y), min(W, x + w), min(H, y + h)
    x, y, w, h = x0b, y0b, max(1.0, x1b - x0b), max(1.0, y1b - y0b)
    s = max(1.0, min(z["smax"], z["pad"] * W / w, z["pad"] * H / h))
    zf = 1 + (s - 1) * amount
    cx = W / 2 + (x + w / 2 - W / 2) * amount
    cy = H / 2 + (y + h / 2 - H / 2) * amount
    cw, ch = W / zf, H / zf
    x0 = min(max(0.0, cx - cw / 2), W - cw)
    y0 = min(max(0.0, cy - ch / 2), H - ch)
    M = cv2.getAffineTransform(np.float32([[x0, y0], [x0 + cw, y0], [x0, y0 + ch]]),
                               np.float32([[0, 0], [W, 0], [0, H]]))
    out = cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_CUBIC)
    cv2.imwrite(str(dst), out, [cv2.IMWRITE_JPEG_QUALITY, 92])


def frame_list(sid, render=False):
    bps, L, eff = mapping(sid)
    n = int(round(L * FPS))
    names = []
    zd = B / f"zoomed_{LANG}"
    zd.mkdir(exist_ok=True)
    for k in range(n):
        r = real_at(sid, k / FPS, bps, eff)
        i = max(0, bisect.bisect_right(FTS, r) - 1)
        name = FRAMES[i][1]
        for z in M[sid].get("zooms", []):
            a = zoom_amount(z, r)
            if a > 0.002:
                zn = f"{sid}_{k:05d}.jpg"
                if render:
                    zoomed(FR / name, z, a, zd / zn)
                name = f"../build/zoomed_{LANG}/" + zn
                break
        names.append(name)
    lst = B / f"list_{LANG}_{sid}.txt"
    with open(lst, "w") as fh:
        run, prev = 0, None
        for nm in names + [None]:
            if nm == prev:
                run += 1
                continue
            if prev is not None:
                fh.write(f"file '{FR / prev}'\nduration {run / FPS:.6f}\n")
            prev, run = nm, 1
        fh.write(f"file '{FR / names[-1]}'\n")
    return lst, n / FPS


# ------------------------------------------------------------------ captions
def ass_time(t):
    t = max(0.0, t)
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


def captions(sid, path, shift=0.0, length=None):
    lines = T[sid]["lines"]
    head = ("[Script Info]\nScriptType: v4.00+\nPlayResX: 1920\nPlayResY: 1080\nWrapStyle: 0\n"
            "ScaledBorderAndShadow: yes\n\n[V4+ Styles]\n"
            "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
            "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, "
            "MarginR, MarginV, Encoding\n"
            "Style: Cap,Inter Medium,32,&H002A3017,&H002A3017,&H00EBF0EA,&H00EBF0EA,0,0,0,0,100,100,0,0,1,0,0,2,250,250,34,1\n\n"
            "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")
    ev = []
    for k, ln in enumerate(lines):
        a = ln["start"] + shift - 0.05
        b = (lines[k + 1]["start"] + shift - 0.10) if k + 1 < len(lines) else min(ln["end"] + shift + 0.6, (length or 1e9) - 0.1)
        txt = ln["text"].replace("\n", " ")
        ev.append(f"Dialogue: 0,{ass_time(a)},{ass_time(b)},Cap,,0,0,0,,{{\\fad(140,140)}}{txt}")
    path.write_text(head + "\n".join(ev) + "\n", encoding="utf-8")


# ------------------------------------------------------------------ scenes
def progress_filter(g0, total):
    return f"overlay=x='-1920+1920*({g0:.3f}+t)/{total:.3f}':y=1074:shortest=0:eof_action=pass"


def app_scene(sid, g0, total, length):
    lst, L = frame_list(sid, render=True)
    ass = B / f"cap_{LANG}_{sid}.ass"
    captions(sid, ass, 0.0, L)
    fc = (f"color=c=black:s=1920x1080:r=30:d={L:.3f}[base];"
          f"[0:v]fps=30,scale=1536:864:flags=lanczos,setsar=1[app];"
          f"[base][app]overlay=192:68:shortest=0[a];[a][1:v]overlay=0:0[b];[b][2:v]{progress_filter(g0, total)}[c];"
          f"[c]ass={ass}[v];[3:a]aresample=48000,apad,atrim=0:{L:.3f}[au]")
    encode(["-f", "concat", "-safe", "0", "-i", str(lst), "-loop", "1", "-framerate", "30", "-i", str(B / f"chrome_{LANG}_{sid}.png"),
            "-loop", "1", "-framerate", "30", "-i", str(B / "rainbow.png"), "-i", str(V / f"audio/{LANG}/{sid}.wav"),
            "-filter_complex", fc, "-map", "[v]", "-map", "[au]", "-t", f"{L:.3f}"] + ENC, OUT / f"s_{LANG}_{sid}.mp4")
    return L


def still(src: Path, at: str, dst: Path):
    ff(["-sseof" if at == "end" else "-ss", "-0.05" if at == "end" else "0", "-i", str(src), "-frames:v", "1", "-update", "1", str(dst)])


def intro(total):
    first = B / f"first_{LANG}_tela.png"
    still(OUT / f"s_{LANG}_tela.mp4", "start", first)
    ass = B / f"cap_{LANG}_intro.ass"
    captions("intro", ass, 0.0, INTRO_LEN)
    off = INTRO_LEN - XF
    fc = (f"[0:v]fps=30,format=yuv420p,trim=duration={INTRO_LEN:.3f}[i];[1:v]fps=30,format=yuv420p,trim=duration={XF + 0.1:.3f}[s];"
          f"[i][s]xfade=transition=fade:duration={XF}:offset={off:.3f}[x];[x][2:v]{progress_filter(0, total)}[c];"
          f"[c]ass={ass}[v];[3:a]aresample=48000,apad,atrim=0:{INTRO_LEN:.3f}[au]")
    encode(["-framerate", "30", "-i", str(B / f"intro_{LANG}/%05d.jpg"), "-loop", "1", "-framerate", "30", "-i", str(first),
            "-loop", "1", "-framerate", "30", "-i", str(B / "rainbow.png"), "-i", str(V / f"audio/{LANG}/intro.wav"),
            "-filter_complex", fc, "-map", "[v]", "-map", "[au]", "-t", f"{INTRO_LEN:.3f}"] + ENC, OUT / f"s_{LANG}_intro.mp4")


def outro(g0, total):
    last = B / f"last_{LANG}_e7.png"
    still(OUT / f"s_{LANG}_e7.mp4", "end", last)
    ass = B / f"cap_{LANG}_outro.ass"
    captions("outro", ass, XF, OUTRO_LEN)
    fc = (f"[0:v]fps=30,format=yuv420p,trim=duration={XF + 0.1:.3f}[s];[1:v]fps=30,format=yuv420p[o];"
          f"[s][o]xfade=transition=fade:duration={XF}:offset=0.05[x];[x][2:v]{progress_filter(g0, total)}[c];"
          f"[c]ass={ass},fade=t=out:st={OUTRO_LEN - 0.7:.3f}:d=0.7[v];"
          f"[3:a]aresample=48000,adelay={int(XF * 1000)}|{int(XF * 1000)},apad,atrim=0:{OUTRO_LEN:.3f},"
          f"afade=t=out:st={OUTRO_LEN - 0.8:.3f}:d=0.8[au]")
    encode(["-loop", "1", "-framerate", "30", "-i", str(last), "-framerate", "30", "-i", str(B / f"outro_{LANG}/%05d.jpg"),
            "-loop", "1", "-framerate", "30", "-i", str(B / "rainbow.png"), "-i", str(V / f"audio/{LANG}/outro.wav"),
            "-filter_complex", fc, "-map", "[v]", "-map", "[au]", "-t", f"{OUTRO_LEN:.3f}"] + ENC, OUT / f"s_{LANG}_outro.mp4")


def main():
    lengths = {sid: frame_list(sid)[1] for sid in APP_IDS}
    total = INTRO_LEN + sum(lengths.values()) + OUTRO_LEN
    print("lengths", {k: round(v, 1) for k, v in lengths.items()}, "total", round(total, 1), flush=True)
    only = sys.argv[1:]
    g = INTRO_LEN
    for sid in APP_IDS:
        if not only or sid in only:
            app_scene(sid, g, total, lengths[sid])
            print("scene", sid, flush=True)
        g += lengths[sid]
    if not only or "intro" in only:
        intro(total)
    if not only or "outro" in only:
        outro(g, total)
    order = ["intro"] + APP_IDS + ["outro"]
    (B / f"concat_{LANG}.txt").write_text("".join(f"file '{OUT / f's_{LANG}_{s}.mp4'}'\n" for s in order))
    joined = OUT / f"_joined_{LANG}.mp4"
    encode(["-f", "concat", "-safe", "0", "-i", str(B / f"concat_{LANG}.txt"), "-c", "copy"], joined)
    encode(["-i", str(joined), "-map", "0:v", "-map", "0:a", "-c:v", "copy", "-af",
            "loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart"],
           FINAL)
    joined.unlink()
    sync_report(lengths)
    print("done", FINAL)


def sync_report(lengths):
    """Each click, at its time in the video, next to the narration line it belongs to."""
    rows, g = [], INTRO_LEN
    for sid in APP_IDS:
        bps, L, eff = mapping(sid)
        lines = T[sid]["lines"]
        for tc, what in M[sid].get("clicks", []):
            # output time of the real time tc: invert real_at by scanning the breakpoints
            o = None
            for (r0, o0), (r1, o1) in zip(bps, bps[1:]):
                if r0 <= tc <= r1:
                    e0, e1 = eff(r0), eff(r1)
                    o = o0 + (o1 - o0) * ((eff(tc) - e0) / (e1 - e0) if e1 > e0 else 0)
                    break
            if o is None:
                continue
            k = max([i for i, l in enumerate(lines) if l["start"] <= o] or [0])
            rows.append(f"{sid:5s} {g + o:7.2f} s  click: {what:28s} | line {k + 1}: "
                        f"{lines[k]['start']:5.1f}-{lines[k]['end']:5.1f} s  {lines[k]['text'][:70]}")
        g += lengths[sid]
    (OUT / f"sync_{LANG}.txt").write_text("\n".join(rows) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
