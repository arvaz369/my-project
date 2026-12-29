#!/usr/bin/env python3
"""analyze.py - read-only HTML quality analyzer v2 (Python-порт analyze.sh).

No filesystem mutations. stderr = human logs, stdout = structured JSON.

Usage:
    python3 analyze.py <file_or_directory>      (macOS / Linux)
    py analyze.py <file_or_directory>          (Windows PowerShell)

Каталог обходится рекурсивно (*.html и *.htm, как find). Проверки на файл: doctype, charset
utf-8, viewport, lang у <html>, <title>; <img> без alt и ссылки http:// (по 20 на файл).
В JSON не больше 100 issues и 100 warnings, полные числа в issueCount/warningCount.
Коды: 0 - анализ выполнен (находки не ошибка); 1 - неверный вход (JSON с success:false).
jq не нужен: JSON собирается стандартной библиотекой.
"""
# Windows: весь текст в UTF-8, иначе русские буквы ломают чтение файлов и вывод
import os as _os, sys as _sys
if __name__ == "__main__" and _os.name == "nt" and not _sys.flags.utf8_mode:
    import subprocess as _sp
    _argv = getattr(_sys, "orig_argv", [_sys.executable] + _sys.argv)
    _sys.exit(_sp.call([_sys.executable, "-X", "utf8"] + _argv[1:], env=dict(_os.environ, PYTHONUTF8="1")))

import fnmatch
import json
import os
import re
import sys

MAX_FINDINGS = 100
MAX_PER_CATEGORY_PER_FILE = 20  # cap per high-volume check per file

# grep считает файл двоичным, если в первых 32 КБ есть нулевой байт; тогда -o печатает
# одну строку "Binary file X matches" вместо совпадений
_BINARY_PROBE = 32768

_F = re.IGNORECASE | re.ASCII  # grep -i: регистр только для латиницы
RE_DOCTYPE = re.compile(r"<!doctype html>", _F)
RE_CHARSET = re.compile(r"charset.*utf-8", _F)
RE_VIEWPORT = re.compile(r'name="viewport"', _F)
RE_LANG = re.compile(r"<html[^>]*lang=", _F)
RE_TITLE = re.compile(r"<title>", _F)
RE_IMG = re.compile(r"<img[^>]*>")
# [:space:] grep в UTF-8: ASCII-пробелы плюс неразрывные и типографские пробелы Unicode
_SPACE = "\t\n\v\f\r    -     　"
RE_HTTP = re.compile("http://[^\"'>" + _SPACE + "]*")

ISSUES = []
WARNINGS = []


def log(msg):
    sys.stderr.write(msg + "\n")
    sys.stderr.flush()


def emit_json(obj):
    text = json.dumps(obj, ensure_ascii=False, indent=2)
    text = text.replace("\x7f", "\\u007f")  # jq экранирует DEL
    sys.stdout.write(text + "\n")
    sys.stdout.flush()


def fail(type_, msg, suggestion):
    emit_json({"success": False,
               "error": {"type": type_, "message": msg, "retryable": False, "suggestion": suggestion}})
    sys.exit(1)


def bash_read_two(line):
    """Разбор как `IFS=: read -r a b`: первое поле до двоеточия, остаток во второе;
    одно хвостовое двоеточие срезается, если в остатке оно единственное."""
    if ":" not in line:
        return line, ""
    a, rest = line.split(":", 1)
    if rest.count(":") == 1 and rest.endswith(":"):
        rest = rest[:-1]
    return a, rest


class Source:
    """Содержимое файла для grep-подобных проверок."""

    def __init__(self, path):
        self.path = path
        self.error = None
        self.lines = []
        self.binary = False
        try:
            with open(path, "rb") as fh:
                data = fh.read()
        except OSError as exc:
            self.error = exc.strerror or str(exc)
            return
        self.binary = b"\0" in data[:_BINARY_PROBE]
        self.lines = data.decode("utf-8", errors="surrogateescape").split("\n")

    def q(self, rx):
        """grep -q: есть ли строка с совпадением. Ошибка чтения = сообщение и False."""
        if self.error:
            log("grep: %s: %s" % (self.path, self.error))
            return False
        return any(rx.search(ln) for ln in self.lines)

    def no(self, rx):
        """grep -no: строки вывода "НОМЕР:совпадение" (для двоичного файла одна строка-справка)."""
        if self.error:
            log("grep: %s: %s" % (self.path, self.error))
            return []
        out = []
        for n, ln in enumerate(self.lines, 1):
            for m in rx.finditer(ln):
                if m.group(0):
                    out.append("%d:%s" % (n, m.group(0)))
        if out and self.binary:
            return ["Binary file %s matches" % self.path]
        return out


def analyze_html(path):
    log("Analyzing: %s" % path)
    src = Source(path)

    if not src.q(RE_DOCTYPE):
        ISSUES.append("%s:0: Missing HTML5 doctype" % path)
    if not src.q(RE_CHARSET):
        WARNINGS.append("%s:0: Missing or non-UTF-8 charset" % path)
    if not src.q(RE_VIEWPORT):
        ISSUES.append("%s:0: Missing viewport meta tag" % path)
    if not src.q(RE_LANG):
        ISSUES.append("%s:0: Missing lang attribute on <html>" % path)
    if not src.q(RE_TITLE):
        ISSUES.append("%s:0: Missing <title> tag" % path)

    # <img> without alt
    alt_count = 0
    for line in src.no(RE_IMG):
        ln, tag = bash_read_two(line)
        if "alt=" in tag:
            continue
        if alt_count >= MAX_PER_CATEGORY_PER_FILE:
            WARNINGS.append("%s:0: <img>-without-alt findings truncated (>%d in this file)"
                            % (path, MAX_PER_CATEGORY_PER_FILE))
            break
        WARNINGS.append("%s:%s: <img> without alt attribute" % (path, ln))
        alt_count += 1

    # Non-HTTPS URLs with line numbers
    http_count = 0
    for line in src.no(RE_HTTP):
        ln, _ = bash_read_two(line)
        if http_count >= MAX_PER_CATEGORY_PER_FILE:
            WARNINGS.append("%s:0: Non-HTTPS URL findings truncated (>%d in this file)"
                            % (path, MAX_PER_CATEGORY_PER_FILE))
            break
        WARNINGS.append("%s:%s: Non-HTTPS URL" % (path, ln))
        http_count += 1


def walk(root):
    """Обход как `find ROOT \\( -name '*.html' -o -name '*.htm' \\)`: сам корень тоже
    проверяется по имени, порядок каталога как у системы, вглубь сразу (preorder),
    по символьным ссылкам на каталоги не заходит."""

    def match(name):
        return fnmatch.fnmatchcase(name, "*.html") or fnmatch.fnmatchcase(name, "*.htm")

    root_name = os.path.basename(root.rstrip("/\\")) or root
    if match(root_name):
        yield root

    def rec(d):
        try:
            entries = list(os.scandir(d))
        except OSError as exc:
            log("find: %s: %s" % (d, exc.strerror or exc))
            return
        for e in entries:
            p = d + e.name if d.endswith(("/", os.sep)) else d + os.sep + e.name
            if match(e.name):
                yield p
            try:
                is_dir = e.is_dir(follow_symlinks=False)
            except OSError:
                is_dir = False
            if is_dir:
                yield from rec(p)

    yield from rec(root)


def to_json_array(items):
    """Как printf '%s\\n' | jq -Rs 'split("\\n") | map(select(length > 0))'."""
    blob = "".join(s + "\n" for s in items)
    blob = blob.encode("utf-8", errors="surrogateescape").decode("utf-8", errors="replace")
    return [s for s in blob.split("\n") if s]


def main(argv):
    me = sys.argv[0]
    if len(argv) < 1:
        fail("invalid_input", "No target provided", "Usage: %s <file_or_directory>" % me)
    target = argv[0]
    if not os.path.exists(target):
        fail("invalid_input", "Target not found: %s" % target, "Pass an existing file or directory path")

    if os.path.isdir(target):
        for f in walk(target):
            analyze_html(f)
    elif os.path.isfile(target):
        analyze_html(target)
    else:
        fail("invalid_input", "Target is not a regular file or directory: %s" % target,
             "Pass a path to an .html/.htm file or a directory")

    issue_total = len(ISSUES)
    warning_total = len(WARNINGS)
    issues_json = to_json_array(ISSUES[:MAX_FINDINGS]) if issue_total > 0 else []
    warnings_json = to_json_array(WARNINGS[:MAX_FINDINGS]) if warning_total > 0 else []

    log("Scanned. %d issues, %d warnings." % (issue_total, warning_total))

    emit_json({
        "success": True,
        "issues": issues_json,
        "warnings": warnings_json,
        "issueCount": issue_total,
        "warningCount": warning_total,
        "truncated": (issue_total > MAX_FINDINGS) or (warning_total > MAX_FINDINGS),
    })
    return 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(errors="surrogateescape")
        sys.stderr.reconfigure(errors="backslashreplace")
    except (AttributeError, ValueError):
        pass
    sys.exit(main(sys.argv[1:]))
