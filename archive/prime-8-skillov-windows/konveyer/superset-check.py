#!/usr/bin/env python3
"""superset-check.py - машинная проверка контракта надмножества скилла konveyer.

Python-порт superset-check.sh: тот же интерфейс, тот же вывод, те же коды,
работает на macOS, Linux и Windows (PowerShell) без bash, grep, awk, shasum.

Что проверяет:
  1) якорные блоки - в SKILL.md обязан присутствовать каждый блок методологии
     автономной оркестрации (поиск дословной фразы-якоря, как grep -F, регистр как записан).
     Якорь ТЕЛЕСНЫЙ: фраза стоит в ТЕЛЕ своего блока и в чужом блоке не встречается;
  2) негативные якоря - специфика владельца (дословный список держит литерал OWNER_RE ниже
     и только он: в комментариях эти слова не повторяются, иначе сам файл становится утечкой).
     В РАЗДАВАЕМОЙ копии (кит, dist, любой путь кроме живого дефолта) это расхождение.
     На живом дефолте это норма и печатается справкой;
  3) дрейф канона - применим ТОЛЬКО когда судится живой файл владельца: sha256 канона
     сверяется с canon.sha256 рядом с ЖИВЫМ SKILL.md. Провал ЗАПИСИ хэша тоже расхождение.
     Для раздаваемой копии дрейф не судится и НИКАКИЕ файлы рядом с ней не создаются.

Вход:  первый позиционный аргумент - путь к SKILL.md. По умолчанию SKILL.md РЯДОМ СО СКРИПТОМ.
       --platform claude|codex - под какую раздачу судить (дефолт claude).
       --anchors - самоотчёт по составу якорей.
Выход: строка на каждый блок (OK / FAIL), затем строка "ИТОГ: расхождений N"
Коды:  0 - расхождений нет; 1 - есть хотя бы одно

Запуск:  python3 superset-check.py [--platform claude|codex] [--anchors] [путь/к/SKILL.md]
Windows: py superset-check.py ...   (или python superset-check.py ...)
"""
# Windows: весь текст в UTF-8, иначе русские буквы ломают чтение файлов и вывод
import os as _os, sys as _sys
if __name__ == "__main__" and _os.name == "nt" and not _sys.flags.utf8_mode:
    import subprocess as _sp
    _argv = getattr(_sys, "orig_argv", [_sys.executable] + _sys.argv)
    _sys.exit(_sp.call([_sys.executable, "-X", "utf8"] + _argv[1:], env=dict(_os.environ, PYTHONUTF8="1")))

import hashlib
import os
import re
import sys
from pathlib import Path

PROG = os.path.basename(sys.argv[0]) if sys.argv and sys.argv[0] else "superset-check.py"

# НЕЙТРАЛЬНЫЕ якоря: (имя блока, якорная фраза из ТЕЛА блока)
BLOCKS_NEUTRAL = [
    ('вопросы-развилки', 'Вопросов-развилок'),
    ('три случая спросить', 'действие в проде'),
    ('критика ТЗ до исполнения', '1k-kritika-tz.md'),
    ('оси готового', 'минимум шесть осей готового'),
    ('панель критиков', 'своим файлом вердикта'),
    ('гейт по типу артефакта', 'Чужой гейт даёт красивый зелёный отчёт мимо предмета'),
    ('текст через humaniser', 'скилл humaniser'),
    ('код через security', 'три независимых security-прохода'),
    ('скан секретов', 'скан секретов'),
    ('регресс', 'Повтор ошибки, которая уже ловилась раньше'),
    ('границы прода', 'Не деплоишь, не пушишь в прод'),
    ('ночной прогон', 'caffeinate'),
    ('открываемый показ', 'в открываемом виде'),
    ('сам чекер', 'superset-check.py'),
    ('маршрут финала', 'Конвейер: аналитик'),
    ('счётчик реестра', 'хвостов открытых:'),
    ('стоп-критерий', 'без НОВЫХ дефектов severity blocker и major'),
    ('контракт нуля', 'Пустое решение и любое четвёртое значение'),
    ('свежесть улик', 'evidence-freshness.py'),
    ('лимит без ожидания', 'не жди сброса'),
    ('тотал-ревью', 'как было / как стало'),
    ('точка возврата', 'где встал'),
    ('входной ассет', 'входном ассете'),
    ('перепроверка находок', 'перепроверяй сам живьём'),
    ('реестр критериев', 'Реестр критериев, судящих живой артефакт по имени'),
    ('целесообразность круга', 'этот круг автоматически последний'),
    ('зона дефекта', 'зона ПРОДУКТ или УЧЁТ'),
    ('единица заказа', 'дедлайн ПЕРВОЙ единицы заказа'),
    ('дробь заказа', 'единиц заказа готово X из Y'),
    ('сигнал направления', 'НЕ ТУДА'),
    ('нулевая приёмка', 'режиме Б (нулевая приёмка ТЗ)'),
]

# ПЛАТФОРМЕННЫЕ якоря: (имя блока, claude-литерал, codex-литерал)
BLOCKS_PLATFORM = [
    ('fan-out', 'Workflow-оркестратор', 'spawn_agent'),
    ('экономика моделей', 'суждение НИКОГДА не опускается ниже opus',
     'суждение НИКОГДА не опускается ниже старшей модели твоего плана'),
    ('версии моделей', 'только актуальные пятые', 'только актуальные слаги из codex debug models'),
]

# Литерал разорван НАМЕРЕННО: скраб-скрипты пересборки дистрибутива делают литеральную замену
# имени владельца по всем файлам и убивали регулярку детектора. Python склеивает строку обратно.
OWNER_RE = re.compile("Ив" "ан|theivan" "sergeev")

# BSD/GNU grep считает файл двоичным, если в первых 32 КБ есть нулевой байт
_BINARY_PROBE = 32768


def _out(line=""):
    sys.stdout.write(line + "\n")


# ── POSIX-семантика dirname/basename (как в оболочке) ────────────────────────
def sh_dirname(p):
    if os.name == "nt":
        return os.path.dirname(p) or "."
    if p == "":
        return "."
    s = p.rstrip("/")
    if s == "":
        return "/"
    if "/" not in s:
        return "."
    d = s[: s.rfind("/")].rstrip("/")
    return d or "/"


def sh_basename(p):
    if os.name == "nt":
        return os.path.basename(p.rstrip("\\/")) or p
    s = p.rstrip("/")
    if s == "":
        return "/" if p else ""
    return s[s.rfind("/") + 1:]


def abspath(p):
    """Каталог файла разрешается физически (как cd + pwd -P), имя файла остаётся как есть.
    Нет каталога - путь возвращается без изменений."""
    b = sh_basename(p)
    d = sh_dirname(p)
    if os.path.isdir(d) and os.access(d, os.X_OK):
        return os.path.normcase(os.path.join(os.path.realpath(d), b))
    return os.path.normcase(p)


def read_text(path):
    """Возвращает (текст, байты) или (None, текст ошибки) как у grep."""
    try:
        with open(path, "rb") as fh:
            data = fh.read()
    except OSError as exc:
        return None, exc.strerror or str(exc)
    return data.decode("utf-8", errors="surrogateescape"), data


def grep_error(path, reason):
    sys.stderr.write("grep: %s: %s\n" % (path, reason))
    sys.stderr.flush()


def bash_read_two(line):
    """Разбор строки как `IFS=: read -r a b`: первое поле до двоеточия, остаток во второе.
    Как bash, срезает одно хвостовое двоеточие, если в остатке оно единственное."""
    if ":" not in line:
        return line, ""
    a, rest = line.split(":", 1)
    if rest.count(":") == 1 and rest.endswith(":"):
        rest = rest[:-1]
    return a, rest


def sha256_of(path):
    try:
        with open(path, "rb") as fh:
            return hashlib.sha256(fh.read()).hexdigest()
    except OSError:
        return ""


def strip_ws(s):
    return "".join(ch for ch in s if ch not in " \t\r\n")


def main(argv):
    platform = "claude"
    anchors_only = False
    skill = ""
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg == "--platform":
            platform = argv[i + 1] if i + 1 < len(argv) else ""
            i += 2
        elif arg.startswith("--platform="):
            platform = arg[len("--platform="):]
            i += 1
        elif arg == "--anchors":
            anchors_only = True
            i += 1
        else:
            if not skill:
                skill = arg
            i += 1

    if platform not in ("claude", "codex"):
        _out("FAIL аргумент: --platform принимает claude или codex, получено '%s'" % platform)
        _out("ИТОГ: расхождений 1")
        return 1

    if not skill:
        here = sys.argv[0] if sys.argv and sys.argv[0] else __file__
        # как "$(dirname "$0")/SKILL.md": SKILL.md рядом со скриптом
        if os.name == "nt":
            skill = os.path.join(sh_dirname(here), "SKILL.md")
        else:
            skill = sh_dirname(here) + "/SKILL.md"
    default_skill = str(Path.home() / ".agents" / "skills" / "konveyer" / "SKILL.md")
    # Канон (если есть) живёт по ученическому пути. У получателя канона нет по построению.
    canon = str(Path.home() / ".business" / "processes" / "autonomous-orchestration-prompt.md")
    # Хэш канона живёт рядом с ЖИВЫМ SKILL.md, а не рядом со скриптом
    hashfile = os.path.join(os.path.dirname(default_skill), "canon.sha256")

    diff = 0

    if anchors_only:
        _out("нейтральных якорей: %d" % len(BLOCKS_NEUTRAL))
        _out("платформенных якорей: %d" % len(BLOCKS_PLATFORM))
        _out("всего якорей: %d" % (len(BLOCKS_NEUTRAL) + len(BLOCKS_PLATFORM)))
        return 0

    if not os.path.isfile(skill):
        _out("FAIL файл скилла: не найден путь %s" % skill)
        _out("ИТОГ: расхождений 1")
        return 1

    is_live = abspath(skill) == abspath(default_skill)

    text, raw = read_text(skill)
    lines = text.split("\n") if text is not None else []

    def has_anchor(anchor):
        if text is None:
            grep_error(skill, raw)
            return False
        return any(anchor in ln for ln in lines)

    _out("платформа: %s" % platform)

    for name, anchor in BLOCKS_NEUTRAL:
        if has_anchor(anchor):
            _out("OK %s" % name)
        else:
            _out("FAIL %s: якорь '%s' не найден" % (name, anchor))
            diff += 1

    for name, claude_lit, codex_lit in BLOCKS_PLATFORM:
        anchor = codex_lit if platform == "codex" else claude_lit
        if has_anchor(anchor):
            _out("OK %s (платформенный, %s)" % (name, platform))
        else:
            _out("FAIL %s (платформенный, %s): якорь '%s' не найден" % (name, platform, anchor))
            diff += 1

    # ── негативные якоря: специфика владельца в раздаваемой копии ────────────
    hits = []
    if text is not None:
        hits = [(n, ln) for n, ln in enumerate(lines, 1) if OWNER_RE.search(ln)]
    own_n = len(hits)

    if is_live:
        _out("специфика владельца: %d строк (норма для живого файла)" % own_n)
    elif own_n > 0:
        _out("FAIL специфика владельца в раздаваемой копии: %d строк с личным владельца - "
             "раздаваемый артефакт не должен его нести" % own_n)
        if b"\0" in raw[:_BINARY_PROBE]:
            shown = ["Binary file %s matches" % skill]
        else:
            shown = ["%d:%s" % (n, ln) for n, ln in hits[:3]]
        for entry in shown:
            ln_no, rest = bash_read_two(entry)
            _out("    %s:%s  %s" % (skill, ln_no, rest[:70]))
        diff += 1
    else:
        _out("OK специфика владельца: 0 строк в раздаваемой копии")

    if not is_live:
        # Копия судится только по якорям. Ни чтения, ни записи canon.sha256.
        _out("дрейф канона: применим только к живому файлу, пропущен")
    elif os.path.isfile(canon):
        cur = sha256_of(canon)
        if not cur:
            _out("дрейф-проверка пропущена: не найден ни shasum, ни sha256sum")
        elif not os.path.isfile(hashfile):
            # Запись первого хэша обязана быть проверена: каталог скилла бывает только для чтения
            ok = False
            try:
                with open(hashfile, "w", encoding="utf-8", newline="\n") as fh:
                    fh.write(cur + "\n")
                with open(hashfile, "r", encoding="utf-8", newline="") as fh:
                    ok = strip_ws(fh.read()) == cur
            except OSError as exc:
                sys.stderr.write("%s: %s: %s\n" % (PROG, hashfile, exc.strerror or exc))
            if ok:
                _out("канон-хэш зафиксирован впервые")
            else:
                _out("FAIL: хэш канона не записался в %s" % hashfile)
                diff += 1
        else:
            try:
                with open(hashfile, "r", encoding="utf-8", errors="surrogateescape", newline="") as fh:
                    prev = strip_ws(fh.read())
            except OSError as exc:
                sys.stderr.write("%s: %s: %s\n" % (PROG, hashfile, exc.strerror or exc))
                prev = ""
            if prev != cur:
                _out("FAIL дрейф канона: канон правлен после последней сверки надмножества - "
                     "перенеси новое в SKILL.md и обнови canon.sha256 (одной строкой: пересчитай и перезапиши)")
                diff += 1
            else:
                _out("OK дрейф канона")
    else:
        _out("канон не найден: дрейф-проверка применима только на машине владельца, пропущена")

    _out("ИТОГ: расхождений %d" % diff)
    return 0 if diff == 0 else 1


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(errors="surrogateescape")
        sys.stderr.reconfigure(errors="backslashreplace")
    except (AttributeError, ValueError):
        pass
    sys.exit(main(sys.argv[1:]))

# ── ТЕСТЫ (ручные) ──
# happy:    python3 superset-check.py                         → строки OK, "ИТОГ: расхождений 0", exit=0
# классы:   python3 superset-check.py --anchors               → числа нейтральных/платформенных/всех, exit=0
# codex:    python3 superset-check.py --platform codex <codex-кит>/skills/konveyer/SKILL.md → "ИТОГ: расхождений 0"
# кросс:    python3 superset-check.py --platform codex <claude SKILL.md> → "ИТОГ: расхождений 3"
# аргумент: python3 superset-check.py --platform windows      → FAIL аргумент, exit=1
# edge:     python3 superset-check.py net-takogo.md           → FAIL файл скилла, exit=1
# обнов. хэша (живой файл): python3 -c "import hashlib,pathlib as p;h=p.Path.home();
#   (h/'.agents/skills/konveyer/canon.sha256').write_text(hashlib.sha256(
#   (h/'.business/processes/autonomous-orchestration-prompt.md').read_bytes()).hexdigest()+'\n')"
