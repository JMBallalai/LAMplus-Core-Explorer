"""Abertura e encerramento animados do vídeo-tutorial, na identidade do LAM+ Core Explorer.
Cada quadro é desenhado em HTML (Chromium) para um instante t e salvo em JPEG (qualidade 92), 30 quadros/s.

Fonte: logos e fontes de assets/ do Core Explorer; cores de ui_style.py. Obtido em: 2026-12-15.
Reproduzir: python titles.py pt|en intro|outro <segundos> [atraso da fala] -> build/<nome>_<lang>/NNNNN.jpg
"""
import json, shutil, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).parent))
from assets import FONTS, RAIN, A
from roteiro import VERSION

from paths import WORK
V = WORK
B = V / "build"

CSS = f"""{FONTS}
html, body {{ margin: 0; width: 1920px; height: 1080px; overflow: hidden; background: #eaf0eb; }}
.abs {{ position: absolute; }}
.c {{ left: 0; width: 1920px; text-align: center; }}
.rule {{ height: 6px; background: {RAIN}; border-radius: 3px; }}
.kick {{ font: 600 22px Oswald; letter-spacing: .22em; color: #0b5d4a; text-transform: uppercase; }}
.h1 {{ font: 800 64px Montserrat; color: #17302a; letter-spacing: -.01em; }}
.sub {{ font: 500 30px Inter; color: #4d625b; }}
.chips {{ display: flex; justify-content: center; align-items: center; gap: 18px; }}
.chip {{ font: 600 24px Inter; color: #0b5d4a; background: #fff; border: 2px solid #cfe0d8; border-radius: 30px;
         padding: 14px 26px; box-shadow: 0 6px 18px rgba(15,40,33,.08); }}
.chip.dark {{ background: #0b5d4a; color: #fff; border-color: #0b5d4a; }}
.arrow {{ font: 600 28px Inter; color: #8aa79c; }}
.badge {{ display: inline-flex; gap: 14px; align-items: center; font: 600 24px Inter; color: #7a4a00;
          background: #fff4dc; border: 2px solid #f0cf86; border-radius: 30px; padding: 12px 26px; }}
.foot {{ display: flex; justify-content: center; align-items: center; gap: 34px; font: 500 20px Inter; color: #5b6f68; }}
.foot img {{ height: 54px; }}
.card {{ background: #fff; border-radius: 22px; box-shadow: 0 18px 50px rgba(15,40,33,.14), 0 0 0 1px rgba(23,48,42,.08); }}
.step {{ display: flex; align-items: center; gap: 18px; font: 600 26px Inter; color: #17302a; }}
.step b {{ width: 46px; height: 46px; border-radius: 23px; background: #0b5d4a; color: #fff; display: grid; place-items: center;
           font: 600 22px Oswald; }}
.mono {{ font: 600 24px "DejaVu Sans Mono", monospace; color: #0b5d4a; background: #eef5f1; padding: 4px 12px; border-radius: 8px; }}
.steps8 {{ display: flex; justify-content: center; gap: 14px; }}
.s8 {{ width: 178px; padding: 16px 10px; border-radius: 16px; background: #fff; border: 2px solid #d6e3dc; text-align: center;
       font: 600 19px Inter; color: #17302a; }}
.s8 i {{ display: block; font: 600 26px Oswald; font-style: normal; color: #0b5d4a; margin-bottom: 6px; }}
.s8.opt {{ border-style: dashed; }}
"""

TXT = {
    "pt": dict(kick=f"Tutorial · versão {VERSION} · português", h1="Do scanner à PCA em CLR, passo a passo",
               chips=["Planilha Avaatech", "Profundidade composta", "Pool de elementos", "PCA em CLR", "Planilhas e figuras"],
               badge="Testemunho DEMO-01 · dados sintéticos, só para demonstração",
               done="Pronto!", sub="Do scanner à interpretação, com cada escolha registrada.",
               steps=["Carregar", "Profundidade e idade", "Máscara do QC", "Pool de elementos", "CLR PCA", "Exportar",
                      "Exploração", "Comparar versões"],
               inst="Para instalar (Windows)", i0="Extraia o zip numa pasta definitiva", i1="Dê dois cliques em",
               i2a="Abra pelo ícone", i2b="na área de trabalho", foot="Universidade Federal Fluminense · LAM+ · lamplus.org"),
    "en": dict(kick=f"Tutorial · version {VERSION} · English", h1="From the scanner to the CLR PCA, step by step",
               chips=["Avaatech workbook", "Composite depth", "Element pool", "CLR PCA", "Workbooks and figures"],
               badge="Core DEMO-01 · synthetic data, for demonstration only",
               done="That's it!", sub="From the scanner to interpretation, with every choice recorded.",
               steps=["Load", "Depth and age", "QC masking", "Element pool", "CLR PCA", "Export", "Exploration",
                      "Compare versions"],
               inst="To install (Windows)", i0="Extract the zip to a folder that will stay", i1="Double-click",
               i2a="Open it from the", i2b="icon on the desktop", foot="Universidade Federal Fluminense · LAM+ · lamplus.org"),
}


def intro_html(x):
    chips = "".join((f'<span class="chip{" dark" if i == 4 else ""}" id="c{i}">{c}</span>'
                     + (f'<span class="arrow" id="a{i}">→</span>' if i < 4 else "")) for i, c in enumerate(x["chips"]))
    return f"""<div class="abs c" id="lock" style="top:205px"><img src="file://{A}/core_explorer_lockup.png" style="height:200px"></div>
<div class="abs rule" id="rule" style="top:440px; left:560px; width:800px"></div>
<div class="abs c kick" id="kick" style="top:478px">{x["kick"]}</div>
<div class="abs c h1" id="h1" style="top:520px">{x["h1"]}</div>
<div class="abs c" id="chips" style="top:660px"><div class="chips">{chips}</div></div>
<div class="abs c" id="badge" style="top:770px"><span class="badge">{x["badge"]}</span></div>
<div class="abs c" id="foot" style="top:860px"><div class="foot"><img src="file://{A}/uff_logo.png"><span>{x["foot"]}</span></div></div>
"""


def outro_html(x):
    steps = "".join(f'<div class="s8{" opt" if i >= 6 else ""}" id="s{i}"><i>{i}</i>{n}</div>' for i, n in enumerate(x["steps"]))
    return f"""<div class="abs c h1" id="h1" style="top:120px">{x["done"]}</div>
<div class="abs c sub" id="sub" style="top:205px">{x["sub"]}</div>
<div class="abs c" id="steps" style="top:290px"><div class="steps8">{steps}</div></div>
<div class="abs card" id="card" style="top:470px; left:430px; width:1060px; height:370px">
  <div class="kick" style="position:absolute; left:56px; top:40px">{x["inst"]}</div>
  <div class="step" id="i0" style="position:absolute; left:56px; top:100px"><b>1</b>{x["i0"]}</div>
  <div class="step" id="i1" style="position:absolute; left:56px; top:180px"><b>2</b>{x["i1"]} <span class="mono">instalar_LAMplus_CoreExplorer.bat</span></div>
  <div class="step" id="i2" style="position:absolute; left:56px; top:260px"><b>3</b>{x["i2a"]} <img src="file://{A}/core_explorer_icon.png" style="height:44px; margin:0 6px"> {x["i2b"]}</div>
</div>
<div class="abs c" id="foot" style="top:872px"><div class="foot"><img src="file://{A}/uff_logo.png"><img src="file://{A}/core_explorer_lockup.png" style="height:64px"><span>lamplus.org · github.com/lam-plus</span></div></div>
<div class="abs rule" id="rule" style="top:1074px; left:0; width:1920px; border-radius:0"></div>
"""


JS = r"""
window.ease = u => u <= 0 ? 0 : u >= 1 ? 1 : 1 - Math.pow(1 - u, 3);
window.show = (id, t, t0, d = 0.7, dy = 24, sc = 1) => {
  const e = document.getElementById(id); if (!e) return;
  const u = ease((t - t0) / d);
  e.style.opacity = u; e.style.transform = `translateY(${(1 - u) * dy}px) scale(${sc + (1 - sc) * u})`;
};
"""

RENDER = {
    "intro": """t => {
      const L = %s;
      show('lock', t, 0.15, 0.9, 0, 0.9);
      const r = document.getElementById('rule'); const u = ease((t - 0.7) / 1.0);
      r.style.width = (800 * u) + 'px'; r.style.left = (960 - 400 * u) + 'px';
      show('kick', t, 1.1); show('h1', t, 1.35, 0.8, 30);
      for (let i = 0; i < 5; i++) { show('c' + i, t, L[1] + 0.3 + i * 1.35, 0.6, 18, 0.9); if (i < 4) show('a' + i, t, L[1] + 0.8 + i * 1.35, 0.4, 0); }
      show('badge', t, L[2] + 0.2, 0.7, 16, 0.92);
      show('foot', t, 1.8, 0.9, 10);
    }""",
    "outro": """t => {
      const L = %s;
      show('h1', t, 0.9, 0.8, 30, 0.9); show('sub', t, 1.3);
      for (let i = 0; i < 8; i++) show('s' + i, t, 1.8 + i * 0.18, 0.5, 20);
      show('card', t, L[1] - 0.1, 0.8, 30);
      for (let i = 0; i < 3; i++) show('i' + i, t, L[1] + 0.7 + i * 1.6, 0.5, 12);
      show('foot', t, 2.2, 0.9, 10);
      const r = document.getElementById('rule'); r.style.opacity = 1;
    }""",
}


def main(lang: str, name: str, seconds: float, offset: float):
    T = json.loads((V / f"audio/{lang}/timing.json").read_text())
    body = intro_html(TXT[lang]) if name == "intro" else outro_html(TXT[lang])
    starts = [l["start"] + offset for l in T[name]["lines"]]
    out = B / f"{name}_{lang}"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    h = B / f"_{name}.html"
    h.write_text(f"<html><head><style>{CSS}</style><script>{JS}</script></head><body>{body}</body></html>",
                 encoding="utf-8")
    n = int(round(seconds * 30))
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        pg = br.new_page(viewport={"width": 1920, "height": 1080})
        pg.goto(h.as_uri())
        pg.evaluate("document.fonts.ready")
        pg.wait_for_timeout(400)
        pg.evaluate(f"window.R = {RENDER[name] % json.dumps(starts)}")
        for i in range(n):
            pg.evaluate(f"R({i / 30})")
            pg.screenshot(path=str(out / f"{i:05d}.jpg"), type="jpeg", quality=92)
        br.close()
    print(lang, name, n, "frames")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]) if len(sys.argv) > 4 else 0.0)
