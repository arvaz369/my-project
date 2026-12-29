#!/usr/bin/env python3
"""record.py - ui-record wrapper (Python-порт record.sh).

Запускает Playwright recorder (tools/ui-record/record.mjs) из пакета content-factory.

Usage:
    python3 record.py <scenario-name-or-path> [out-path]      (macOS / Linux)
    py record.py <scenario-name-or-path> [out-path]           (Windows PowerShell)

Если out-path не указан - пишет в <CF>/tools/ui-record/library/<scenario>.mp4
Путь к content-factory (<CF>) ищется в этом порядке:
  1. переменная окружения CONTENT_FACTORY_DIR (каталог должен существовать)
  2. tools/ui-record/record.mjs рядом со скриптом
  3. tools/ui-record/record.mjs уровнем выше скрипта
Нужен Node.js (node в PATH). ffprobe (из FFmpeg) необязателен: есть - печатает метаданные ролика.
Коды: 1 - нет record.mjs или не задан сценарий; 127 - нет node; иначе код record.mjs / ffprobe.
"""
# Windows: весь текст в UTF-8, иначе русские буквы ломают чтение файлов и вывод
import os as _os, sys as _sys
if __name__ == "__main__" and _os.name == "nt" and not _sys.flags.utf8_mode:
    import subprocess as _sp
    _argv = getattr(_sys, "orig_argv", [_sys.executable] + _sys.argv)
    _sys.exit(_sp.call([_sys.executable, "-X", "utf8"] + _argv[1:], env=dict(_os.environ, PYTHONUTF8="1")))

import fnmatch
import os
import shutil
import subprocess
import sys


def err(msg):
    sys.stdout.flush()
    sys.stderr.write(msg + "\n")
    sys.stderr.flush()


def sh_basename(p, suffix=""):
    """Как `basename PATH SUFFIX`: срезает хвостовые разделители, суффикс снимается,
    только если имя длиннее суффикса."""
    seps = "\\/" if os.name == "nt" else "/"
    s = p.rstrip(seps)
    if s == "":
        return "/" if p else ""
    name = s
    for sep in seps:
        name = name[name.rfind(sep) + 1:]
    if suffix and name.endswith(suffix) and name != suffix:
        name = name[: -len(suffix)]
    return name


def sh_dirname(p):
    if os.name == "nt":
        return os.path.dirname(p) or "."
    s = p.rstrip("/")
    if s == "":
        return "/" if p else "."
    if "/" not in s:
        return "."
    d = s[: s.rfind("/")].rstrip("/")
    return d or "/"


def check_call(cmd, prog_name, **kw):
    """Запуск внешней программы с поведением set -e: ненулевой код = выход с тем же кодом."""
    exe = shutil.which(prog_name)
    if not exe:
        hint = {
            "node": "поставь Node.js: https://nodejs.org (на Windows - установщик LTS, потом заново открой PowerShell)",
        }.get(prog_name, "")
        err("%s: %s: command not found%s" % (os.path.basename(sys.argv[0]), prog_name, (" - " + hint) if hint else ""))
        sys.exit(127)
    sys.stdout.flush()
    sys.stderr.flush()
    rc = subprocess.call([exe] + cmd, **kw)
    if rc != 0:
        sys.exit(128 - rc if rc < 0 else rc)


def main(argv):
    scenario = argv[0] if len(argv) > 0 else ""
    out = argv[1] if len(argv) > 1 else ""
    me = sys.argv[0]

    script_dir = os.path.dirname(os.path.abspath(__file__))
    cfd = os.environ.get("CONTENT_FACTORY_DIR", "")
    if cfd and os.path.isdir(cfd):
        cf = cfd
    elif os.path.isfile(os.path.join(script_dir, "tools", "ui-record", "record.mjs")):
        cf = script_dir
    elif os.path.isfile(os.path.join(script_dir, "..", "tools", "ui-record", "record.mjs")):
        cf = os.path.abspath(os.path.join(script_dir, ".."))
    else:
        err("record.mjs не найден. Этот скилл требует внешний пакет content-factory (см. SKILL.md).")
        if os.name == "nt":
            err("Либо поставь его и укажи путь: $env:CONTENT_FACTORY_DIR=\"C:\\путь\\к\\content-factory\"; "
                "py %s %s" % (me, " ".join(argv)))
        else:
            err("Либо поставь его и укажи путь: CONTENT_FACTORY_DIR=/путь/к/content-factory %s %s" % (me, " ".join(argv)))
        err("Либо собери record.mjs на своём проекте по инструкции SKILL.md ('Synthetic UI mock pipeline').")
        return 1

    if not scenario:
        err("Usage: %s <scenario-name-or-path> [out-path]" % me)
        err("Available scenarios:")
        sdir = cf + "/tools/ui-record/scenarios"
        try:
            names = sorted(n for n in os.listdir(sdir)
                           if fnmatch.fnmatchcase(n, "*.json") and not n.startswith("."))
        except OSError:
            names = []
        for n in names:
            err("  " + n[: -len(".json")] if n != ".json" else "  ")
        return 1

    if not out:
        name = sh_basename(scenario, ".json")
        out = cf + "/tools/ui-record/library/" + name + ".mp4"

    try:
        os.makedirs(sh_dirname(out), exist_ok=True)
    except OSError as exc:
        err("mkdir: %s: %s" % (sh_dirname(out), exc.strerror or exc))
        return 1

    os.chdir(cf)
    check_call(["tools/ui-record/record.mjs", "--scenario", scenario, "--out", out], "node")

    # Print metadata
    if shutil.which("ffprobe"):
        err("---")
        check_call(["-v", "error", "-show_entries", "stream=width,height,r_frame_rate,duration,codec_name",
                    "-of", "default=noprint_wrappers=1", out], "ffprobe", stdout=sys.stderr.fileno())
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except KeyboardInterrupt:
        sys.exit(130)
