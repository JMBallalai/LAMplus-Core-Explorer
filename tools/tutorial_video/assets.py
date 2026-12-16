"""Moldura do vídeo (fundo, janela com cantos arredondados e sombra, barra superior com rótulo da cena) e
barra de progresso arco-íris, desenhadas em HTML e salvas como PNG com transparência.

Fonte: identidade visual do LAM+ Core Explorer (ui_style.py: #0b5d4a, #f3f6f2, gradiente do cabeçalho; logos em
assets/). Obtido em: 2026-12-15.
Reproduzir: python assets.py -> build/chrome_<lang>_<cena>.png, build/rainbow.png
"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).parent))
from roteiro import SCENES, VERSION

from paths import APP, WORK
V = WORK
A = APP / "assets"
B = V / "build"
B.mkdir(exist_ok=True)
WX, WY, WW, WH = 192, 68, 1536, 864
RAIN = "linear-gradient(90deg,#0b5d4a,#1baf7a,#8bc34a,#eda100,#eb6834,#d03b3b,#6a4c93,#2f6fb0)"

FONTS = f"""
@font-face {{ font-family: Inter; src: url(file://{A}/fonts/Inter-Regular.otf); font-weight: 400; }}
@font-face {{ font-family: Inter; src: url(file://{A}/fonts/Inter-Medium.otf); font-weight: 500; }}
@font-face {{ font-family: Inter; src: url(file://{A}/fonts/Inter-SemiBold.otf); font-weight: 600; }}
@font-face {{ font-family: Inter; src: url(file://{A}/fonts/Inter-Bold.otf); font-weight: 700; }}
@font-face {{ font-family: Montserrat; src: url(file://{A}/fonts/Montserrat-ExtraBold.ttf); font-weight: 800; }}
@font-face {{ font-family: Montserrat; src: url(file://{A}/fonts/Montserrat-SemiBold.ttf); font-weight: 600; }}
@font-face {{ font-family: Oswald; src: url(file://{A}/fonts/Oswald-Medium.ttf); font-weight: 500; }}
@font-face {{ font-family: Oswald; src: url(file://{A}/fonts/Oswald-SemiBold.ttf); font-weight: 600; }}
"""


def chrome_html(label: str, lang: str) -> str:
    num, _, name = label.partition(" · ")
    pill = ""
    if label:
        pill = (f'<div class="pill"><span class="n">{num}</span><span class="t">{name}</span></div>')
    return f"""<html><head><style>{FONTS}
    html, body {{ margin: 0; width: 1920px; height: 1080px; background: transparent; overflow: hidden; }}
    .win {{ position: absolute; left: {WX}px; top: {WY}px; width: {WW}px; height: {WH}px; border-radius: 16px;
            box-shadow: 0 0 0 1px rgba(23,48,42,.13), 0 22px 50px rgba(15,40,33,.20), 0 4px 12px rgba(15,40,33,.10),
                        0 0 0 3000px #eaf0eb; }}
    .rule {{ position: absolute; left: 0; top: 0; width: 1920px; height: 5px; background: {RAIN}; }}
    .brand {{ position: absolute; left: {WX}px; top: 15px; display: flex; align-items: center; gap: 16px; }}
    .brand img {{ height: 40px; }}
    .brand .tag {{ font: 500 17px Inter; color: #5b6f68; letter-spacing: .02em; padding-left: 16px;
                   border-left: 1.5px solid #c9d5cf; }}
    .pill {{ position: absolute; right: {1920 - WX - WW}px; top: 15px; height: 38px; display: flex; align-items: center;
             background: #0b5d4a; border-radius: 19px; padding: 0 20px 0 6px; gap: 12px;
             box-shadow: 0 3px 10px rgba(11,93,74,.25); }}
    .pill .n {{ font: 600 17px Oswald; color: #0b5d4a; background: #fff; border-radius: 14px; padding: 2px 12px; }}
    .pill .t {{ font: 500 19px Oswald; color: #fff; letter-spacing: .06em; text-transform: uppercase; }}
    </style></head><body><div class="rule"></div><div class="win"></div>
    <div class="brand"><img src="file://{A}/core_explorer_lockup.png"><span class="tag">{"Tutorial · versão" if lang == "pt" else "Tutorial · version"} {VERSION}</span></div>
    {pill}</body></html>"""


def main():
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        pg = br.new_page(viewport={"width": 1920, "height": 1080})
        for lang in ("pt", "en"):
            for sc in SCENES:
                if sc["id"] in ("intro", "outro"):
                    continue
                h = B / "_chrome.html"
                h.write_text(chrome_html(sc["label"][lang], lang), encoding="utf-8")
                pg.goto(h.as_uri())
                pg.evaluate("document.fonts.ready")
                pg.wait_for_timeout(250)
                pg.screenshot(path=str(B / f"chrome_{lang}_{sc['id']}.png"), omit_background=True)
        pg.set_viewport_size({"width": 1920, "height": 6})
        pg.set_content(f"<html><body style='margin:0'><div style='width:1920px;height:6px;background:{RAIN}'></div></body></html>")
        pg.screenshot(path=str(B / "rainbow.png"))
        br.close()
    print("ok")


if __name__ == "__main__":
    main()
