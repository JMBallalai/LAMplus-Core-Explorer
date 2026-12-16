"""Automatic layout check of a Core Explorer (matplotlib) figure.

Fonte: LAM+ XRF-CS Core Explorer, written for the 0.5.3 review (figures misformatted or overlapping in DGL-1905).
Obtido em: 2026-12-15.
Reproduzir: `from figcheck import check; issues = check(fig)`; an empty list means the figure passed.

Checks, in screen pixels after drawing the figure:
1. panels (axes with their axis on and larger than 0.6 in) overlapping each other;
2. a text (tick label, axis label, title, annotation, legend) over the plot area of another panel;
3. two texts of different owners overlapping (texts of one panel are placed together by the figure code);
4. a text outside the figure;
5. tick labels smaller than `min_tick_pt` (8 pt).
Only the ticks that are drawn are looked at (`Axis._update_ticks()`), so labels outside the view never count.
"""
import itertools
import numpy as np


def _area(b):
    return max(0, b.x1 - b.x0) * max(0, b.y1 - b.y0)


def _inter(a, b):
    x0, y0, x1, y1 = max(a.x0, b.x0), max(a.y0, b.y0), min(a.x1, b.x1), min(a.y1, b.y1)
    return max(0, x1 - x0) * max(0, y1 - y0)


def check(fig, min_tick_pt: float = 8.0) -> list:
    """Layout problems of `fig` as sorted text lines (empty list: no problem found)."""
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    dpi = fig.dpi
    W, H = fig.bbox.width, fig.bbox.height
    issues = []
    axes = [a for a in fig.axes if a.get_visible()]
    main = [a for a in axes if a.axison and a.bbox.width > 0.6 * dpi and a.bbox.height > 0.6 * dpi]  # panels only
    # 1 panels overlapping
    for a, b in itertools.combinations(main, 2):
        ia = _inter(a.bbox, b.bbox)
        if ia > 4 and not (np.allclose(a.bbox.bounds, b.bbox.bounds, atol=2)):
            small = min(_area(a.bbox), _area(b.bbox))
            if ia > 0.02 * small:
                issues.append(f"panels overlap ({ia / small:.0%}): {a.get_title() or a.get_ylabel()} / {b.get_title() or b.get_ylabel()}")
    # texts
    texts = []
    cands = list(fig.texts)
    for a in axes:
        for ax_ in (a.xaxis, a.yaxis):
            if a.axison and ax_.get_visible():
                for tk in ax_._update_ticks():           # only the ticks that are drawn
                    cands += [tk.label1, tk.label2]
                cands.append(ax_.label)
        cands += [a.title, a._left_title, a._right_title] + list(a.texts)
        if a.get_legend():
            cands += list(a.get_legend().get_texts())
    for lg in fig.legends:
        cands += list(lg.get_texts())
    for t in cands:
        if not t.get_visible() or not t.get_text().strip():
            continue
        try:
            bb = t.get_window_extent(r)
        except Exception:
            continue
        if bb.width <= 0 or bb.height <= 0:
            continue
        owner = t.axes
        texts.append((t, bb, owner))
    # 2 text over another panel's plot area
    for t, bb, owner in texts:
        for a in main:
            if a is owner or (owner is not None and np.allclose(a.bbox.bounds, owner.bbox.bounds, atol=2)):
                continue
            ia = _inter(bb, a.bbox)
            if ia > 0.15 * _area(bb) and ia > 6:
                issues.append(f"text over another panel: '{t.get_text()[:40]}'")
                break
    # 3 text over text (different owners or figure-level)
    tt = [(t, bb, o) for t, bb, o in texts if bb.width * bb.height < 0.25 * W * H]
    for (t1, b1, o1), (t2, b2, o2) in itertools.combinations(tt, 2):
        ia = _inter(b1, b2)
        if ia > 0.2 * min(_area(b1), _area(b2)) and ia > 6:
            # tick labels of the same axis may touch at the ends: skip same-axis tick pairs
            if o1 is o2 and o1 is not None:
                continue                       # texts of one panel: placed together by the figure code
            issues.append(f"text over text: '{t1.get_text()[:30]}' / '{t2.get_text()[:30]}'")
    # 4 outside the canvas
    for t, bb, o in texts:
        if bb.x0 < -2 or bb.y0 < -2 or bb.x1 > W + 2 or bb.y1 > H + 2:
            issues.append(f"text outside the figure: '{t.get_text()[:40]}'")
    # 5 tick label size and data-axis length
    for a in main:
        for lab in [tk.label1 for ax_ in (a.xaxis, a.yaxis) if ax_.get_visible() for tk in ax_._update_ticks()]:
            if lab.get_visible() and lab.get_text() and lab.get_fontsize() < min_tick_pt - 0.01:
                issues.append(f"tick labels {lab.get_fontsize():.1f} pt in '{a.get_title()[:30]}'")
                break
    return sorted(set(issues))
