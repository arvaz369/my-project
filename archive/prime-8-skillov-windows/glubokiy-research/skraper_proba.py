#!/usr/bin/env python3
"""Проба скрапера на одной странице: статус и первые заголовки. Вызов: <python из папки scrapling> skraper_proba.py АДРЕС"""

# Windows: весь текст в UTF-8, иначе русские буквы ломают чтение файлов и вывод
import os as _os, sys as _sys
if __name__ == "__main__" and _os.name == "nt" and not _sys.flags.utf8_mode:
    import subprocess as _sp
    _argv = getattr(_sys, "orig_argv", [_sys.executable] + _sys.argv)
    _sys.exit(_sp.call([_sys.executable, "-X", "utf8"] + _argv[1:], env=dict(_os.environ, PYTHONUTF8="1")))

import sys

if __name__ == "__main__":
    from scrapling.fetchers import StealthyFetcher
    page = StealthyFetcher.fetch(sys.argv[1], headless=True, solve_cloudflare=True, network_idle=True)
    print("status:", page.status, "· заголовков:", len(page.css("h1, h2")))
    print(page.css("h1::text, h2::text").getall()[:5])
