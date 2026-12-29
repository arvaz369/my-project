#!/usr/bin/env python3
"""
ПОКАЗ экрана/сайта автору = печать КЛИКАБЕЛЬНОЙ VS Code-ссылки в чат (НЕ `open` в браузер).

Зачем (автор): автор работает в окне VS Code и хочет тыкнуть ссылку прямо в
чате, чтобы рендер открылся В ОКНЕ VS Code, а не во всплывающем системном браузере.
Проверено: единственный гарантированно кликабельный из чата Claude Code механизм —
markdown-ссылка на ФАЙЛ (`[текст](путь)`), она открывает файл в окне VS Code. Live
Preview (embedded) по открытию HTML предлагает отрендерить встроенно — без браузера.
(`command:`/`vscode://`/localhost-опенеры в песочнице чата не срабатывают — отсюда файл-ссылка.)

Контракт: показ экрана/сайта идёт ЧЕРЕЗ этот скрипт (Bash-вызов), а не `open`. Скрипт
сам гейтит (status/score/approvals для экрана; все-done + self-review для сайта) и
печатает готовую строку-ссылку, которую агент вставляет в чат. Параллельно хук
`website-review-gate.sh` (PreToolUse) гейтит и сам вызов этого скрипта (полная проверка
референсов/цепочки фаз) — обойти нельзя. Это сохраняет анти-саботаж-гейт при смене
носителя показа `open`→ссылка.

Использование:
    python3 show-screen.py <render-file>            # screen-<name>.html | index.html
    python3 show-screen.py <render-file> --root DIR  # корень для относительного пути (по умолч. $HOME)
    python3 show-screen.py <render-file> --proverka  # v3.0: весь гейт БЕЗ сервера и БЕЗ ссылки, код 0/1
                                                     # (стенды, калибровка, живые билды только читаются).
                                                     # Экран обязан быть в screens[]: это полный гейт показа.
                                                     # Вне карты экранов гейты зовутся напрямую:
                                                     # validate-refs.py и realism-audit.py

Safe-by-design: не прошёл лёгкий гейт → stderr + exit 1 (ссылку НЕ печатает). Печатает
ссылку только когда показывать можно.
"""

# Windows: весь текст в UTF-8, иначе русские буквы ломают чтение файлов и вывод
import os as _os, sys as _sys
if __name__ == "__main__" and _os.name == "nt" and not _sys.flags.utf8_mode:
    import subprocess as _sp
    _argv = getattr(_sys, "orig_argv", [_sys.executable] + _sys.argv)
    _sys.exit(_sp.call([_sys.executable, "-X", "utf8"] + _argv[1:], env=dict(_os.environ, PYTHONUTF8="1")))

import json
import os
import re
import sys

HOME = os.path.expanduser("~")
# v3.0: режим проверки. Гейт отрабатывает целиком, но сервер не поднимается и ссылка не
# печатается: так стенд и калибровка гоняют показ на копиях живых билдов без побочных
# процессов. Код 0 = показ был бы разрешён, 1 = заблокирован (причина в stderr).
PROVERKA = False


def _port_for(proj_dir):
    import hashlib
    h = int(hashlib.sha1(proj_dir.encode("utf-8")).hexdigest(), 16)
    return 8900 + (h % 80)  # детерминированный порт на проект, диапазон 8900-8979


def _is_serving(port, basename):
    import urllib.request
    from urllib.parse import quote
    try:
        with urllib.request.urlopen(
            f"http://127.0.0.1:{port}/{quote(basename)}", timeout=0.7
        ) as r:
            return getattr(r, "status", r.getcode()) == 200
    except Exception:
        return False


def _port_free(port):
    import socket
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind(("127.0.0.1", port))
        return True
    except OSError:
        return False
    finally:
        s.close()


def serve_url(proj_dir, basename):
    """Поднять (или переиспользовать) http.server из ПАПКИ ПРОЕКТА на чистом порту и
    вернуть КЛИКАБЕЛЬНЫЙ localhost-URL (автор: кликается только localhost-URL,
    не file-ссылка). Сервер из папки проекта на своём порту — не переиспользуем чужой."""
    import subprocess
    from urllib.parse import quote
    import time
    base_port = _port_for(proj_dir)
    cands = [base_port + i for i in range(6)]
    for c in cands:
        if _is_serving(c, basename):
            return f"http://localhost:{c}/{quote(basename)}"
    for c in cands:
        if _port_free(c):
            popen_kwargs = dict(
                cwd=proj_dir, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            if os.name != "nt":
                popen_kwargs["start_new_session"] = True
            subprocess.Popen(
                [sys.executable, "-m", "http.server", str(c), "--bind", "127.0.0.1"],
                **popen_kwargs,
            )
            for _ in range(12):
                time.sleep(0.3)
                if _is_serving(c, basename):
                    return f"http://localhost:{c}/{quote(basename)}"
            return f"http://localhost:{c}/{quote(basename)}"
    return None


def die(msg):
    sys.stderr.write("🛑 показ заблокирован: " + msg + "\n")
    sys.exit(1)


REALISM = os.path.join(os.path.dirname(os.path.abspath(__file__)), "realism-audit.py")
HERE = os.path.dirname(os.path.abspath(__file__))


def kanon_gate(proj_dir):
    """v3.1 (закон первой версии, канон страницы): принятые решения автора живут в файле рядом со сборкой."""
    for name in ("PAGE-CANON.md", "YAZYK-STRANICY.md"):
        if os.path.exists(os.path.join(proj_dir, name)):
            return
    die("нет канона страницы PAGE-CANON.md рядом со сборкой (шаблон references/page-canon-template.md): "
        "принятые экраны, отвергнутое и запреты автора должны лежать в файле, а не в голове сессии.")


def pokrytie_gate(proj_dir, st):
    """v3.1 (К8): ключевой сайт (поле "klyuchevoy": true в блокноте) показывается финалом только с таблицей покрытия скиллов:
    файл SVOD.md прогона website-skills-audit в <проект>/_skills-audit/ не старше index.html на 3 суток."""
    if not st.get("klyuchevoy"):
        return
    svod = os.path.join(proj_dir, "_skills-audit", "SVOD.md")
    if not os.path.exists(svod):
        die("ключевой сайт без покрытия скиллов: прогони процесс website-skills-audit (args out=<проект>/_skills-audit), "
            "внеси правки, потом показ. Таблица «правило скилла → есть/нет → улика → правка» обязательна.")
    idx = os.path.join(proj_dir, "index.html")
    if os.path.exists(idx) and os.path.getmtime(idx) - os.path.getmtime(svod) > 3 * 86400:
        die("покрытие скиллов старше страницы больше чем на 3 суток: перепрогони website-skills-audit.")


def mashina_gate(url_or_file, proj_dir):
    """v3.1 (К3, К4, К5): машинный пакет до показа. pre-show-check.mjs + facts-check.py, код 1 = показ запрещён.
    Пропуск только с причиной: WEBSITE_PRESHOW_SKIP="причина" (пишется в stderr)."""
    import subprocess
    skip = os.environ.get("WEBSITE_PRESHOW_SKIP", "").strip()
    if skip:
        sys.stderr.write(f"⚠️ машинный пакет пропущен по причине: {skip}\n")
        return
    r = subprocess.run(["node", os.path.join(HERE, "pre-show-check.mjs"), url_or_file, "--out", os.path.join(proj_dir, "_pre-show")],
                       capture_output=True, text=True)
    out = (r.stdout or "") + (r.stderr or "")
    if r.returncode == 2:
        die("pre-show-check не запустился (нет playwright): задай WEBSITE_PLAYWRIGHT_DIR. " + out[-300:])
    if r.returncode != 0:
        die("pre-show-check нашёл брак (смотри снимки в _pre-show/):\n" + "\n".join(l for l in out.splitlines() if l.startswith("FAIL"))[:3000])
    index = url_or_file if url_or_file.endswith((".html", ".htm")) and not url_or_file.startswith("http") else os.path.join(proj_dir, "index.html")
    if os.path.exists(index):
        r2 = subprocess.run([sys.executable, os.path.join(HERE, "facts-check.py"), index], capture_output=True, text=True)
        if r2.returncode != 0:
            die("facts-check: числа без хозяина и источника:\n" + (r2.stdout or "")[-2500:])
    print("машинный пакет: чисто (pre-show-check + facts-check)")


def realism_gate(render):
    """v3.0: гейт реализма ДО печати ссылки (references/realism-standard.md). Выходы
    data-realism-ok и предупреждения печатаются всегда; красный = показ заблокирован.
    Код 4 гейта = «готов, ждёт адрес автора» (красных нет, в манифесте объявлен cta со
    статусом nuzhno_ot_avtora): показ идёт, перед ссылкой печатается строка ожидания.
    Старый билд без манифеста идеи получает только предупреждения (код 0): это совместимость с уже принятыми
    страницами, а не разрешение на нарисованное. Новый или переделываемый экран идёт манифестом идеи (его требует
    хук) и судится красным.
    Закрыт на отказ: нет realism-audit.py рядом или он не отработал = показ не идёт."""
    import subprocess
    if not os.path.exists(REALISM):
        # круг 2 v3.0: гейт закрыт на отказ, как хук ревью. Нет проверяющего = показа нет
        die("realism-audit.py не найден рядом со скриптом показа: гейт реализма не может отработать, "
            "показ без него запрещён (верни файл scripts/realism-audit.py в папку скилла)")
    try:
        r = subprocess.run([sys.executable, "-B", REALISM, render],
                           capture_output=True, text=True, timeout=60)
    except Exception as e:
        die(f"гейт реализма не отработал ({e}); показ без него запрещён")
    lines = (r.stdout or "").splitlines()
    for ln in lines:
        if ln.startswith(("ВЫХОДЫ", "   ↪", "  ⚠️", "РЕАЛИЗМ:")):
            print(ln)
    if r.returncode == 4 and any("RESULT REALIZM ZHDET-ADRES krasnyh=0" in ln for ln in lines):
        # финальная волна круга 2: объявленный блокер автора по адресу не закрывает показ
        for ln in lines:
            if ln.strip().startswith("⏳ готов, ждёт адрес автора:"):
                chto = ln.split("ждёт адрес автора:", 1)[1].strip()
                print("ГОТОВ, ЖДЁТ АДРЕС АВТОРА: " + chto)
                print(ln)
        return
    if r.returncode != 0:
        reds = [ln.strip() for ln in lines if ln.strip().startswith("🛑")]
        die("гейт реализма красный (scripts/realism-audit.py):\n  " + "\n  ".join(reds or lines[-3:]))


def rel_link_path(abs_path, root):
    """Путь для markdown-ссылки: относительный от root (workspace), если файл под root —
    так ссылка кликается в чате VS Code. Иначе абсолютный (фолбэк)."""
    try:
        if os.path.commonpath([abs_path, root]) == root:
            return os.path.relpath(abs_path, root)
    except ValueError:
        pass
    return abs_path


def show_screen(abs_path, proj_dir, name, root):
    state = os.path.join(proj_dir, ".website-state.json")
    if not os.path.exists(state):
        die(f"нет блокнота {state} (карта экранов пишется в конце фазы 3a).")
    try:
        st = json.load(open(state, encoding="utf-8"))
    except Exception as e:
        die(f"{state} нечитаем ({e}).")
    match = [s for s in st.get("screens", []) if str(s.get("name", "")).lower() == name]
    if not match:
        die(f"экрана «{name}» нет в screens[] блокнота — сначала карта экранов (фаза 3a).")
    s = match[0]
    if s.get("status") not in ("review", "done"):
        die(f"экран «{name}» не прошёл review (status={s.get('status')}). Дотяни 3 слоя ≥9.")
    if int(s.get("score") or 0) < 9:
        die(f"балл экрана «{name}» {s.get('score')}/10 < 9. Чини по находкам критика.")
    missing = {"concept", "copy", "design"} - set(s.get("approvals", []))
    if missing:
        die(f"экран «{name}» идёт мимо согласований: не согласовано {sorted(missing)} "
            "(концепция→копи→дизайн ✋ ДО сборки).")
    slova = s.get("approvals_slova") or {}
    bez_slova = [k for k in ("concept", "copy", "design") if len(str((slova.get(k) or {}).get("slovo", "")).strip()) < 2]
    if bez_slova:
        die(f"экран «{name}»: согласования {bez_slova} записаны без дословного слова автора "
            "(v3.1, К1: агент не согласует сам себе; helper статуса, 6-й аргумент).")
    score = s.get("score")
    kanon_gate(proj_dir)
    realism_gate(abs_path)
    mashina_gate(abs_path, proj_dir)
    if PROVERKA:
        print(f"ПРОВЕРКА: экран «{name}» (ревью {score}/10) показ разрешён; сервер не поднимался, ссылка не печатается")
        return
    url = serve_url(proj_dir, os.path.basename(abs_path))
    if not url:
        die("не поднять локальный сервер (нет свободного порта 8900-8979).")
    print(f"▶ Экран «{name}» (ревью {score}/10) — кликабельный URL:")
    print(f"   {url}")


def show_site(abs_path, proj_dir, root):
    index = abs_path if abs_path.lower().endswith((".html", ".htm")) else os.path.join(proj_dir, "index.html")
    if not os.path.exists(index):
        die(f"нет собранного index.html ({index}).")
    state = os.path.join(proj_dir, ".website-state.json")
    marker = os.path.join(proj_dir, ".self-review.json")
    if not os.path.exists(state):
        die("показ сайта без .website-state.json (конвейер фаз не пройден).")
    try:
        st = json.load(open(state, encoding="utf-8"))
    except Exception as e:
        die(f"{state} нечитаем ({e}).")
    not_done = [str(x.get("name", "?")) for x in st.get("screens", []) if x.get("status") != "done"]
    if not_done:
        die(f"сайт с недоделанными экранами: {', '.join(not_done)} (СТАДИЯ B не закрыта).")
    if not os.path.exists(marker):
        die("нет .self-review.json (Фаза 09 self-review не пройдена).")
    # Балл из ОСЕЙ criteria/lenses (v2.0) — согласовано с website-review-gate; плоский
    # score_min отвергаем (его вписывали не прогнав критика).
    try:
        data = json.load(open(marker, encoding="utf-8"))
    except Exception:
        die(f"{marker} нечитаем — перепрогони Фазу 09.")
    axes = data.get("criteria") or data.get("lenses") or {}
    axes = {k: v for k, v in axes.items() if isinstance(v, (int, float))} if isinstance(axes, dict) else {}
    if len(axes) < 6:
        die("маркер без разложенных ОСЕЙ критика (criteria/lenses ≥6) — плоский score_min "
            "больше не принимается. Прогони Слой 3, запиши баллы по осям.")
    score = int(min(axes.values()))
    if score < 9:
        die(f"self-review min по осям {score}/10 < 9 — чини до ≥9 на каждой оси, потом показ.")
    kanon_gate(proj_dir)
    pokrytie_gate(proj_dir, st)
    realism_gate(index)
    mashina_gate(index, proj_dir)
    if PROVERKA:
        print(f"ПРОВЕРКА: сайт (self-review {score}/10) показ разрешён; сервер не поднимался, ссылка не печатается")
        return
    url = serve_url(proj_dir, os.path.basename(index))
    if not url:
        die("не поднять локальный сервер (нет свободного порта 8900-8979).")
    print(f"▶ Собранный сайт (self-review {score}/10) — кликабельный URL:")
    print(f"   {url}")


def main():
    global PROVERKA
    if "--proverka" in sys.argv:
        PROVERKA = True
    args = [a for a in sys.argv[1:] if a not in ("--root", "--proverka")]
    root = HOME
    if "--root" in sys.argv:
        i = sys.argv.index("--root")
        if i + 1 < len(sys.argv):
            root = os.path.abspath(os.path.expanduser(sys.argv[i + 1]))
            args = [a for a in args if a != sys.argv[i + 1]]
    if not args:
        die("укажи файл рендера: show-screen.py <screen-<name>.html | index.html>")
    abs_path = os.path.abspath(os.path.expanduser(args[0]))
    proj_dir = os.path.dirname(abs_path)
    base = os.path.basename(abs_path).lower()
    m = re.match(r"screen-(.+)\.(html?|png|jpe?g)$", base)
    if m:
        show_screen(abs_path, proj_dir, m.group(1), root)
    elif base in ("index.html", "index.htm"):
        show_site(abs_path, proj_dir, root)
    else:
        die(f"не распознал тип показа по имени «{base}» (ожидал screen-<name>.html или index.html).")


if __name__ == "__main__":
    main()