#!/usr/bin/env python3
"""Страницы PDF в картинки одинаково на Mac и Windows (замена pdftoppm, который на Windows сам не ставится).
Вызов: python3 pdf_v_kartinki.py файл.pdf префикс [--dpi 150] [--ot 1] [--do 3] [--png]
Нужен пакет: python3 -m pip install pymupdf"""

# Windows: весь текст в UTF-8, иначе русские буквы ломают чтение файлов и вывод
import os as _os, sys as _sys
if __name__ == "__main__" and _os.name == "nt" and not _sys.flags.utf8_mode:
    import subprocess as _sp
    _argv = getattr(_sys, "orig_argv", [_sys.executable] + _sys.argv)
    _sys.exit(_sp.call([_sys.executable, "-X", "utf8"] + _argv[1:], env=dict(_os.environ, PYTHONUTF8="1")))

import argparse


def konvert(pdf, prefix, dpi=150, ot=1, do=None, ext="jpg"):
    import fitz  # pymupdf
    out = []
    with fitz.open(str(pdf)) as d:
        n = len(d)
        w = max(2, len(str(n)))
        for i in range(ot, min(do or n, n) + 1):
            p = f"{prefix}-{i:0{w}d}.{ext}"
            d[i - 1].get_pixmap(dpi=dpi).save(p)
            out.append(p)
    return out


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("pdf"); a.add_argument("prefix")
    a.add_argument("--dpi", type=int, default=150); a.add_argument("--ot", type=int, default=1)
    a.add_argument("--do", type=int); a.add_argument("--png", action="store_true")
    v = a.parse_args()
    print("\n".join(konvert(v.pdf, v.prefix, v.dpi, v.ot, v.do, "png" if v.png else "jpg")))
