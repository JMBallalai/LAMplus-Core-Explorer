"""Grava o uso do LAM+ Core Explorer para o vídeo-tutorial: Chromium sem janela, cursor desenhado na página,
quadros JPEG (qualidade 92) do screencast do Chrome, marcas de tempo por cena e trechos de espera a cortar.

Fonte: escrito para o vídeo-tutorial da versão 0.5.3. Obtido em: 2026-12-15.
Reproduzir: LANG_VIDEO=pt|en python capture.py  (precisa de audio/<lang>/timing.json e de data/DEMO-01_*).
Saída: frames_<lang>/NNNNNN.jpg, frames_<lang>/frames.json e marks_<lang>.json (cenas, cortes, cliques, zooms).
"""
import base64, json, math, os, re, shutil, subprocess, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).parent))
from paths import APP, WORK  # noqa: E402
V = WORK
LANG = os.environ.get("LANG_VIDEO", "pt")
DATA = V / "data"
FR = V / f"frames_{LANG}"
TIM = json.loads((V / f"audio/{LANG}/timing.json").read_text())
sys.path.insert(0, str(APP / "src"))
from core_explorer.translations import TR  # noqa: E402


def L(text: str) -> str:
    """Label of the interface in the language of the video."""
    return text if LANG == "en" else (TR.get(text, (text, text))[0] or text)
CUT_KEEP = 0.7          # seconds kept of each waiting stretch
SHOTS = os.environ.get("SHOTS")   # set to a folder to save check screenshots instead of a long run

CURSOR_JS = r"""
(() => {
  const add = () => {
    if (document.getElementById('vc-cursor')) return;
    const c = document.createElement('div'); c.id = 'vc-cursor';
    c.innerHTML = '<svg width="24" height="32" viewBox="0 0 24 32"><path d="M3 2 L3 25 L9 19.6 L13.2 29.5 L17.4 27.7 L13.3 18 L21.5 18 Z" fill="#17302a" stroke="#ffffff" stroke-width="2" stroke-linejoin="round"/></svg>';
    Object.assign(c.style, {position: 'fixed', left: '0', top: '0', zIndex: 2147483647, pointerEvents: 'none',
      transform: 'translate(720px,500px)', filter: 'drop-shadow(0 2px 3px rgba(0,0,0,.35))', transition: 'opacity .3s'});
    document.documentElement.appendChild(c);
    window.addEventListener('mousemove', e => { c.style.transform = `translate(${e.clientX - 3}px,${e.clientY - 2}px)`; }, true);
    window.addEventListener('mousedown', e => {
      const r = document.createElement('div');
      Object.assign(r.style, {position: 'fixed', left: (e.clientX - 20) + 'px', top: (e.clientY - 20) + 'px', width: '40px',
        height: '40px', borderRadius: '50%', border: '3px solid #0b5d4a', background: 'rgba(11,93,74,.20)',
        zIndex: 2147483646, pointerEvents: 'none', transform: 'scale(.3)', opacity: '1',
        transition: 'transform .5s ease-out, opacity .6s ease-out'});
      document.documentElement.appendChild(r);
      requestAnimationFrame(() => requestAnimationFrame(() => { r.style.transform = 'scale(1.5)'; r.style.opacity = '0'; }));
      setTimeout(() => r.remove(), 800);
    }, true);
  };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', add); else add();
})();
"""


def main():
    if FR.exists():
        shutil.rmtree(FR)
    FR.mkdir(parents=True)
    prefs = Path(f"/tmp/ce_prefs_video_{LANG}.json")
    prefs.unlink(missing_ok=True)
    out_root = Path("/home/lab/Documentos/LAM+ Core Explorer")
    shutil.rmtree("/home/lab", ignore_errors=True)
    (Path("/home/lab/Documentos")).mkdir(parents=True)
    env = dict(os.environ, LAMPLUS_CE_PREFS=str(prefs), HOME="/home/lab")
    srv = subprocess.Popen([sys.executable, "-m", "streamlit", "run", "src/core_explorer/app.py", "--server.headless",
                            "true", "--server.port", "8650", "--browser.gatherUsageStats", "false"],
                           cwd=APP, stdout=open("/tmp/st_video.log", "w"), stderr=subprocess.STDOUT, env=env)
    time.sleep(7)
    frames, marks = [], {}
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch(args=["--disable-threaded-scrolling", "--disable-threaded-animation",
                                              "--disable-checker-imaging"])
            ctx = br.new_context(viewport={"width": 1440, "height": 810}, device_scale_factor=4 / 3,
                                 locale="pt-BR" if LANG == "pt" else "en-US")
            ctx.add_init_script(CURSOR_JS)
            page = ctx.new_page()
            cdp = ctx.new_cdp_session(page)

            def on_frame(p):
                fn = f"{len(frames):06d}.jpg"
                (FR / fn).write_bytes(base64.b64decode(p["data"]))
                frames.append([p["metadata"]["timestamp"], fn])
                try:
                    cdp.send("Page.screencastFrameAck", {"sessionId": p["sessionId"]})
                except Exception:
                    pass
            cdp.on("Page.screencastFrame", on_frame)
            page.goto("http://localhost:8650")
            R = Runner(page, marks)
            R.idle(3)
            cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 92, "maxWidth": 1920, "maxHeight": 1080,
                                              "everyNthFrame": 1})
            page.mouse.move(720, 470)
            R.cur = (720, 470)
            page.wait_for_timeout(600)
            try:
                run_scenes(R)
            except Exception:
                page.screenshot(path='/tmp/vshots/error.png')
                raise
            cdp.send("Page.stopScreencast")
            page.wait_for_timeout(500)
            br.close()
    finally:
        srv.terminate()
        (FR / "frames.json").write_text(json.dumps(frames))
        (V / f"marks_{LANG}.json").write_text(json.dumps(marks, indent=1))
        print(len(frames), "frames")


class Runner:
    def __init__(self, page, marks):
        self.p, self.marks, self.cur = page, marks, (720, 470)
        self.sc = None

    # ---- timing
    def scene(self, sid):
        self.sc = {"id": sid, "t0": time.time(), "cuts": [], "anchors": []}
        print("scene", sid, flush=True)

    def eff(self):
        s = self.sc
        return time.time() - s["t0"] - sum(max(0, b - a - CUT_KEEP) for a, b in s["cuts"])

    def line(self, k, offset=0.0):
        """Wait until narration line k (plus offset seconds) starts."""
        target = TIM[self.sc["id"]]["lines"][k]["start"] + offset
        dt = target - self.eff()
        if dt > 0:
            self.p.wait_for_timeout(int(dt * 1000))
        self.sc.setdefault("anchors", []).append([time.time(), target])

    def end(self, extra=0.7):
        dt = TIM[self.sc["id"]]["dur"] + extra - self.eff()
        if dt > 0:
            self.p.wait_for_timeout(int(dt * 1000))
        self.sc["t1"] = time.time()
        self.marks[self.sc["id"]] = self.sc
        if SHOTS:
            self.p.screenshot(path=f"{SHOTS}/{self.sc['id']}_end.jpg", type="jpeg", quality=70)

    def busy(self):
        p = self.p
        return (p.locator('[data-testid="stStatusWidget"]').count() + p.locator('[data-testid="stSpinner"]').count()
                + p.get_by_text(re.compile("^Running for|^Rodando há")).count()
                + p.locator(".st-key-progress, [data-testid='stProgress']").count())

    def idle(self, extra=0.6, timeout=600):
        t = time.time()
        self.p.wait_for_timeout(700)
        while time.time() - t < timeout and self.busy():
            self.p.wait_for_timeout(250)
        self.p.wait_for_timeout(int(extra * 1000))

    def wait_cut(self, extra=0.8):
        """A waiting stretch (computation): kept short in the video."""
        a = time.time()
        self.idle(0.2)
        b = time.time()
        if b - a > 1.6:
            self.sc["cuts"].append([a + 0.35, b])
        self.p.wait_for_timeout(int(extra * 1000))

    # ---- mouse
    def move(self, x, y, speed=1.0):
        x0, y0 = self.cur
        dist = math.hypot(x - x0, y - y0)
        dur = (0.35 + min(0.65, dist / 1400)) / speed
        n = max(6, int(dur * 50))
        for i in range(1, n + 1):
            u = i / n
            e = u * u * (3 - 2 * u)
            self.p.mouse.move(x0 + (x - x0) * e, y0 + (y - y0) * e)
            self.p.wait_for_timeout(int(dur * 1000 / n))
        self.cur = (x, y)

    def box(self, loc):
        """Bounding box of the element, bringing it into view with a smooth wheel scroll (no jump)."""
        loc.first.wait_for(state="attached", timeout=20000)
        for _ in range(4):
            b = loc.first.bounding_box()
            if b is None:
                break
            cy = b["y"] + b["height"] / 2
            if 70 < cy < 740 or (b["y"] > 40 and b["y"] + b["height"] < 790):
                return b
            self.wheel(cy - 400, steps=max(10, int(abs(cy - 400) / 30)))
        loc.first.scroll_into_view_if_needed(timeout=15000)
        self.p.wait_for_timeout(250)
        return loc.first.bounding_box()

    def hover(self, loc, dx=0.5, dy=0.5, speed=1.0):
        b = self.box(loc)
        self.move(b["x"] + b["width"] * dx, b["y"] + b["height"] * dy, speed)
        return b

    def click(self, loc, dx=0.5, dy=0.5, pause=0.25, what=""):
        self.hover(loc, dx, dy)
        if self.sc is not None:
            self.sc.setdefault("clicks", []).append([time.time() + pause, what])
        self.p.wait_for_timeout(int(pause * 1000))
        self.p.mouse.down(); self.p.wait_for_timeout(90); self.p.mouse.up()

    def type(self, text):
        self.p.keyboard.type(text, delay=75)

    def wheel(self, dy, steps=None, x=None, y=None):
        if x is not None:
            self.move(x, y)
        steps = steps or max(6, int(abs(dy) / 45))
        for _ in range(steps):
            self.p.mouse.wheel(0, dy / steps)
            self.p.wait_for_timeout(22)
        self.p.wait_for_timeout(300)

    # ---- zoom on a region: only recorded here (time and box); the zoom itself is drawn in build.py
    def zoom(self, loc, smax=1.9, hold=0.0, pad=0.92):
        b = loc.first.bounding_box()
        if b and abs(b["y"] - 70) > 30:                  # bring the top of the element near the top of the screen
            self.wheel(b["y"] - 70, steps=max(10, int(abs(b["y"] - 70) / 30)))
            self.p.wait_for_timeout(350)
            b = loc.first.bounding_box()
        self.p.evaluate("() => { const c = document.getElementById('vc-cursor'); if (c) c.style.opacity = '0'; }")
        self.sc.setdefault("zooms", []).append({"t": time.time(), "box": [b["x"], b["y"], b["width"], b["height"]],
                                                 "smax": smax, "pad": pad, "hold": hold})
        self.p.wait_for_timeout(int((1.05 + hold) * 1000))

    def unzoom(self):
        z = self.sc["zooms"][-1]
        z["t_out"] = time.time()
        self.p.wait_for_timeout(1050)
        self.p.evaluate("() => { const c = document.getElementById('vc-cursor'); if (c) c.style.opacity = '1'; }")

    # ---- app helpers
    def seg(self, key, text):
        return self.p.locator(f".st-key-{key} button").filter(has_text=re.compile(f"^{text}$"))

    def btn(self, name):
        """Button whose label starts with the translated text (a regex is used as it is)."""
        rx = name if name.startswith("^(") else "^" + re.escape(L(name.lstrip("^")))
        return self.p.get_by_role("button", name=re.compile(rx)).first

    def pick_figure(self, prefix):
        """Open the figure list, type the figure number to filter it, and choose it."""
        cur = self.p.locator(".st-key-figsel").inner_text(timeout=5000)
        if re.search(r"(^|\n)\s*" + re.escape(prefix) + r"\s", cur):
            self.hover(self.p.locator(".st-key-figsel"), 0.4, 0.5)
            return
        self.idle(0.2)
        self.click(self.p.locator(".st-key-figsel"), what="figure list")
        self.p.wait_for_timeout(600)
        self.type(prefix)
        self.p.wait_for_timeout(500)
        opt = self.p.get_by_role("option", name=re.compile("^" + re.escape(prefix))).first
        try:
            b = opt.bounding_box(timeout=2000)
        except Exception:
            b = None
        if b:
            self.move(b["x"] + b["width"] * 0.3, b["y"] + b["height"] / 2)
            self.p.mouse.down(); self.p.wait_for_timeout(90); self.p.mouse.up()
            self.sc.setdefault("clicks", []).append([time.time(), "figure " + prefix])
        else:
            self.p.keyboard.press("Enter")
        self.idle(0.4)


def run_scenes(R: Runner):
    p = R.p
    RUN = "^(Rodar|Run|Ejecutar) CLR PCA"

    def seg_any(key, *texts):
        return p.locator(f".st-key-{key} button").filter(has_text=re.compile("^(" + "|".join(map(re.escape, texts)) + ")$"))

    # ---------------- the screen, with the tour
    R.scene("tela")
    R.line(0, 1.6)
    R.p.evaluate("() => window.scrollTo(0, 0)")
    R.hover(p.locator(".st-key-topbar"), 0.55, 0.5)
    R.p.wait_for_timeout(800)
    if LANG == "pt":
        R.click(R.seg("lang", "PT"), what="PT")
        R.idle(0.3)
    else:
        for code in ("EN", "PT", "ES"):
            R.hover(R.seg("lang", code))
            R.p.wait_for_timeout(350)
    R.line(1, 0.2)
    R.hover(p.locator(".st-key-guide_btn button").first)
    R.p.wait_for_timeout(900)
    R.hover(p.locator(".st-key-video_btn button").first)
    R.p.wait_for_timeout(900)
    R.click(p.locator(".st-key-g_next button"), what="Next: green bar")
    R.idle(0.2)
    R.line(2, 0.2)
    R.click(p.locator(".st-key-g_next button"), what="Next: steps")
    R.idle(0.2)
    R.p.wait_for_timeout(1200)
    R.click(p.locator(".st-key-g_next button"), what="Next: settings")
    R.idle(0.2)
    R.click(p.locator(".st-key-g_next button"), what="Next: messages")
    R.idle(0.2)
    R.click(p.locator(".st-key-g_next button"), what="Next: results")
    R.idle(0.2)
    R.end(0.2)
    R.click(p.locator(".st-key-g_skip button"), what="Skip")
    R.idle(0.4)
    R.sc["t1"] = time.time(); R.marks["tela"] = R.sc

    # ---------------- step 0
    R.scene("e0")
    up = p.locator(".st-key-up_in")
    R.hover(up.get_by_role("button").first)
    R.p.wait_for_timeout(400)
    R.click(up.get_by_role("button").first, pause=0.15, what="Upload")
    up.locator("input[type=file]").set_input_files(str(DATA / "DEMO-01_XRF-CS_QC.xlsx"))
    R.idle(0.4)
    R.line(1, 1.0)
    R.click(p.get_by_label(L("Core ID")), what="Core ID")
    p.keyboard.press("Control+A")
    R.type("DEMO-01")
    p.keyboard.press("Enter")
    R.idle(0.3)
    R.click(R.btn("Load and check"), what="Load and check")
    R.wait_cut(0.6)
    R.line(2, 0.2)
    R.hover(p.locator(".st-key-card-msg"), 0.3, 0.5)
    R.end(0.4)

    # ---------------- step 1
    R.scene("e1")
    sec = p.locator(".st-key-card-step [data-testid='stDataFrame']")
    if sec.count():
        R.hover(sec, 0.35, 0.3)
        R.p.wait_for_timeout(900)
        R.move(R.cur[0] + 60, R.cur[1] + 70)
    R.line(1, 0.0)
    age = p.locator(".st-key-up_age")
    R.click(age.get_by_role("button").first, pause=0.15, what="Upload age model")
    age.locator("input[type=file]").set_input_files(str(DATA / "DEMO-01_age_model_INVENTED.csv"))
    R.wait_cut(0.4)
    R.line(2, 0.0)
    R.click(R.btn("Build composite depth"), what="Build composite depth")
    R.wait_cut(0.5)
    R.click(p.get_by_role("tab", name=L("Figures")), what="Figures tab")
    R.idle(0.5)
    R.pick_figure("1.2")
    R.zoom(p.locator(".st-key-card-right img").first, smax=1.55, hold=1.4)
    R.unzoom()
    R.end(0.3)

    # ---------------- step 2
    R.scene("e2")
    R.pick_figure("1.3")
    R.zoom(p.locator(".st-key-card-right img").first, smax=1.6, hold=1.6)
    R.unzoom()
    R.line(1, 0.3)
    R.click(R.btn("Apply mask"), what="Apply mask")
    R.wait_cut(0.6)
    R.end(0.3)

    # ---------------- step 3
    R.scene("e3")
    R.wheel(380, x=330, y=520)
    al = p.locator(".st-key-el_Al")
    if al.count():
        R.hover(al, 0.5, 0.45)
    R.line(1, 0.6)
    vfe = p.locator(".st-key-v_Fe")
    if vfe.count():
        R.click(vfe, what="Fe voltage list")
        R.p.wait_for_timeout(1500)
        p.keyboard.press("Escape")
        R.p.wait_for_timeout(300)
    R.line(2, 0.0)
    R.wheel(900, x=330, y=520)
    ag = p.locator(".st-key-el_Ag")
    if ag.count():
        R.hover(ag, 0.5, 0.45)
    R.end(0.3)

    # ---------------- step 4
    R.scene("e4")
    R.click(R.btn(RUN), what="Run CLR PCA")
    R.wait_cut(0.6)
    R.line(1, 0.0)
    R.click(p.get_by_role("tab", name=L("Figures")), what="Figures tab")
    R.idle(0.4)
    R.pick_figure("4.1")
    R.p.wait_for_timeout(700)
    R.pick_figure("4.2")
    R.p.wait_for_timeout(500)
    R.pick_figure("4.4")
    png = p.locator(".st-key-card-right").get_by_role("button", name="PNG").first
    if png.count():
        R.hover(png)
        R.p.wait_for_timeout(500)
        R.hover(p.locator(".st-key-card-right").get_by_role("button", name="SVG").first)
    R.end(0.3)

    # ---------------- tables
    R.scene("tab")
    R.click(p.get_by_role("tab", name=L("Tables")), what="Tables tab")
    R.idle(0.4)
    for cat in ("Input and diagnosis", "Age model", "PCA"):
        b = p.locator(".st-key-tgroup button").filter(has_text=re.compile("^" + re.escape(L(cat)) + "$"))
        if b.count():
            R.click(b, what="Category " + cat)
            R.idle(0.5)
    R.line(1, 0.0)
    ld = p.locator(".st-key-titem button").filter(has_text=re.compile("^" + re.escape(L("Loadings")) + "$"))
    if ld.count():
        R.click(ld, what="Loadings table")
        R.idle(0.5)
    for name in ("CSV", "XLSX"):
        b = p.locator(".st-key-card-right").get_by_role("button", name=name).first
        if b.count():
            R.hover(b)
            R.p.wait_for_timeout(600)
    R.end(0.3)

    # ---------------- second pool version
    R.scene("v2")
    R.click(R.btn("Refine pool"), what="Refine pool")
    R.idle(0.5)
    R.click(R.btn("Include all reliable"), what="Include all reliable")
    R.idle(0.3)
    R.line(1, 0.0)
    R.click(R.btn(RUN), what="Run CLR PCA v2")
    R.wait_cut(0.6)
    R.end(0.3)

    # ---------------- step 5
    R.scene("e5")
    R.click(p.locator(".st-key-nav5 button").first, what="Step 5")
    R.idle(0.5)
    of = p.get_by_label(L("Output folder"), exact=True)
    if of.count():
        R.hover(of, 0.7, 0.5)
        R.p.wait_for_timeout(500)
    R.hover(R.btn("Browse for a folder…"))
    R.p.wait_for_timeout(500)
    lay = p.get_by_text(L("Folder layout")).first
    if lay.count():
        R.click(lay, what="Folder layout")
        R.idle(0.3)
        R.p.wait_for_timeout(900)
    R.line(1, 0.0)
    R.click(R.btn("All of v{a}".replace("{a}", "") if LANG == "en" else "^(Tudo da v)"), what="All of v1")
    R.idle(0.3)
    fig = p.locator(".st-key-card-step label").filter(has_text=re.compile(r"^4\.2")).first
    if fig.count():
        R.click(fig, dx=0.06, what="untick 4.2")
        R.idle(0.2)
    R.click(R.btn("All pools"), what="All pools")
    R.idle(0.3)
    R.line(2, 0.0)
    R.click(R.btn("Write the selection"), what="Write the selection")
    R.wait_cut(0.8)
    op = R.btn("Open the folder")
    if op.count():
        R.hover(op)
    R.end(0.3)

    # ---------------- step 6
    R.scene("e6")
    R.click(p.locator(".st-key-nav6 button").first, what="Tool 6")
    R.idle(0.6)
    R.click(R.seg("x_kind", L("Ratios")), what="Ratios")
    R.idle(0.4)
    R.line(1, 0.0)
    R.click(R.seg("x_axis", L("Age")), what="Age axis")
    R.wait_cut(0.5)
    img = p.locator(".st-key-card-right img").first
    if img.count():
        R.zoom(img, smax=1.45, hold=1.0)
        R.unzoom()
    R.line(2, 0.0)
    R.click(p.locator(".st-key-x_save button").first, what="Save this plot")
    R.wait_cut(0.5)
    R.end(0.3)

    # ---------------- step 7
    R.scene("e7")
    R.click(p.locator(".st-key-nav7 button").first, what="Tool 7")
    R.wait_cut(0.6)
    tab = p.locator(".st-key-card-right [data-testid='stTable'], .st-key-card-right table").first
    if tab.count():
        R.hover(tab, 0.3, 0.25)
    R.line(1, 0.0)
    R.wheel(1500, x=1050, y=560)
    R.line(2, 0.0)
    sv = p.get_by_role("button", name=re.compile("^" + re.escape(L("Save the selection")))).last
    R.click(sv, what="Save comparison")
    R.wait_cut(0.5)
    R.end(0.5)


if __name__ == "__main__":
    main()
