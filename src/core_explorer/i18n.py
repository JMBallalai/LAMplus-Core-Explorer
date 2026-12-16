"""
LAM+ Core Explorer - interface languages (English, Portuguese, Spanish)
=======================================================================

Only the interface is translated. Everything written to disk (workbook,
figures, logs, notas.md, session.json) stays in English, so files from
different users can be compared and cited the same way.

How it works: t(text) looks the English text up in translations.TR. A key
may hold {placeholders}; then any text that matches the pattern is
translated and the values found in it are put back (translated too when
they are known words). Text without a translation is shown in English.
install() makes the labels, help texts and options of the Streamlit
widgets go through t(), so the code keeps its English strings.

Fonte do dado: translations.py (written for this app; reviewed by the user).
Obtido em: -
Reproduzir: -
"""

from __future__ import annotations

import functools
import re

from core_explorer.translations import TR

LANGS = {"en": "English", "pt": "Português", "es": "Español"}
SHORT = {"en": "EN", "pt": "PT", "es": "ES"}
_COL = {"pt": 0, "es": 1}
_PATTERNS: list | None = None
_CACHE: dict = {}
_MISS_LOG = __import__("os").environ.get("LAMPLUS_CE_I18N_LOG")   # development: texts without a translation


_LAST = {"lang": "en"}


def lang() -> str:
    """Language of the session; outside a script run (Streamlit formatting a widget value) the last one seen."""
    try:
        from streamlit.runtime.scriptrunner import get_script_run_ctx
        if get_script_run_ctx(suppress_warning=True) is None:
            return _LAST["lang"]
        import streamlit as st
        v = st.session_state.get("lang", "en")
        v = v if v in LANGS else "en"
        _LAST["lang"] = v
        return v
    except Exception:  # noqa: BLE001  (no session: command line, tests)
        return _LAST["lang"]


def _patterns():
    global _PATTERNS
    if _PATTERNS is None:
        out = []
        for key, val in TR.items():
            if "{" not in key:
                continue
            names = re.findall(r"\{(\w+)\}", key)
            if not names:
                continue
            rx = re.escape(key)
            for n in dict.fromkeys(names):
                rx = rx.replace(re.escape("{" + n + "}"), f"(?P<{n}>.*?)", 1)
                rx = rx.replace(re.escape("{" + n + "}"), f"(?P={n})")
            out.append((re.compile(rf"^{rx}$", re.S), key, val, len(key)))
        out.sort(key=lambda x: -x[3])          # the most specific pattern first
        _PATTERNS = out
    return _PATTERNS


def t(text, lg: str | None = None):
    """Text in the language of the session (English when there is no translation)."""
    if not isinstance(text, str) or not text:
        return text
    lg = lg or lang()
    if lg == "en":
        if _MISS_LOG:
            t(text, "pt")                 # development: logs the text when Portuguese has no translation
        return text
    ck = (lg, text)
    if ck in _CACHE:
        return _CACHE[ck]
    out = text
    hit = TR.get(text)
    if hit is not None:
        out = hit[_COL[lg]] or text
    elif len(text) < 4000:
        for rx, key, val, _ in _patterns():
            m = rx.match(text)
            if m:
                tpl = val[_COL[lg]] or key
                vals = {k: t(v, lg) for k, v in m.groupdict().items()}
                try:
                    out = tpl.format(**vals)
                except (KeyError, IndexError, ValueError):
                    out = text
                break
    if out == text and _MISS_LOG and re.search(r"[A-Za-z]{3}", text) and " " in text.strip():
        try:
            with open(_MISS_LOG, "a", encoding="utf-8") as fh:
                fh.write(text.replace("\n", "\\n") + "\n")
        except OSError:
            pass
    if len(_CACHE) > 20000:
        _CACHE.clear()
    _CACHE[ck] = out
    return out


def tf(fn):
    """A format_func whose result is translated."""
    if fn is None:
        return t
    return lambda x: t(fn(x))


# --------------------------------------------------------------------------- HTML blocks
_INLINE = r"(?:b|i|code|small|br|a|strong|em|sup|sub|u)"
_INNER = re.compile(r"<(div|li|p|h3|td|th|span|summary)(\b[^>]*)>((?:[^<]|</?" + _INLINE + r"\b[^>]*>)*?)</\1>", re.S)
_TAG = re.compile(r"<[^>]+>")


def t_html(body):
    """Translate the text of the innermost blocks of an HTML snippet (inline tags such as <b> and <code> stay inside
    the text that is looked up, so a sentence is translated as a whole)."""
    if not isinstance(body, str) or lang() == "en" or "<" not in body:
        return t(body) if isinstance(body, str) and "<" not in body else body

    def sub(m):
        inner = m.group(3)
        plain = _TAG.sub("", inner).strip()
        if len(plain) < 2 or not re.search(r"[A-Za-z]", plain):
            return m.group(0)
        if " " not in plain and inner not in TR and plain not in TR:
            return m.group(0)
        new = t(inner)
        if new == inner and plain != inner.strip():
            alt = t(inner.strip())
            new = alt if alt != inner.strip() else inner
        return f"<{m.group(1)}{m.group(2)}>{new}</{m.group(1)}>"
    return _INNER.sub(sub, body)


# --------------------------------------------------------------------------- Streamlit widgets
_LABEL_FIRST = ("button", "download_button", "checkbox", "toggle", "radio", "selectbox", "multiselect",
                "segmented_control", "pills", "text_input", "number_input", "slider", "select_slider",
                "file_uploader", "text_area", "expander", "popover", "caption", "info", "warning", "error",
                "success", "markdown", "subheader", "link_button", "spinner", "html")
_OPTIONS = ("radio", "selectbox", "multiselect", "segmented_control", "pills", "select_slider")


def _wrap(name, fn):
    @functools.wraps(fn)
    def inner(*args, **kw):
        args = list(args)
        # bound methods of DeltaGenerator get self first when patched on the class
        i0 = 1 if args and not isinstance(args[0], str) and hasattr(args[0], "_root_container") else 0
        if name == "html":
            if len(args) > i0 and isinstance(args[i0], str):
                args[i0] = t_html(args[i0])
            elif isinstance(kw.get("body"), str):
                kw["body"] = t_html(kw["body"])
            return fn(*args, **kw)
        if len(args) > i0 and isinstance(args[i0], str):
            args[i0] = t(args[i0])
        elif isinstance(kw.get("label"), str):
            kw["label"] = t(kw["label"])
        elif isinstance(kw.get("body"), str):
            kw["body"] = t(kw["body"])
        elif isinstance(kw.get("text"), str):
            kw["text"] = t(kw["text"])
        for k in ("help", "placeholder"):
            if isinstance(kw.get(k), str):
                kw[k] = t(kw[k])
        if name in _OPTIONS:
            ff = kw.get("format_func")
            kw["format_func"] = tf(ff) if ff is not None else t
        return fn(*args, **kw)
    inner._lamplus_t = True
    return inner


def install(st_module):
    """Translate labels, help texts and options of the Streamlit widgets (once per process)."""
    from streamlit.delta_generator import DeltaGenerator
    if getattr(DeltaGenerator, "_lamplus_i18n", False):
        return
    for name in _LABEL_FIRST:
        f = getattr(DeltaGenerator, name, None)
        if f is not None and not getattr(f, "_lamplus_t", False):
            setattr(DeltaGenerator, name, _wrap(name, f))
        g = getattr(st_module, name, None)
        if g is not None and not getattr(g, "_lamplus_t", False):
            setattr(st_module, name, _wrap(name, g))
    DeltaGenerator._lamplus_i18n = True
