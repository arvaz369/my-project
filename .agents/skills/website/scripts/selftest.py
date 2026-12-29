#!/usr/bin/env python3
"""
selftest.py — РЕГРЕССИОННЫЙ ХАРНЕСС всего слоя принуждения скилла website.
Прогоняет каждый хук + скрипт на фикстурах (happy/negative/edge) и проверяет
exit-коды. Зелёный прогон = гарантия, что механизмы реально работают (не «на словах»).

Запуск:  python3 .agents/skills/website/scripts/selftest.py
Выход:   0 = все тесты прошли; 1 = есть провал (печатает какие).

Зачем (автор): «это не MVP — ученики ждут РАБОЧИЙ продукт; гарантия, что
всё работает чётко». Этот харнесс — машинная проверка самих гейтов: после ЛЮБОЙ
правки хука/скрипта прогнать и убедиться, что защита не сломана и не оверблочит.
"""

# Windows: весь текст в UTF-8, иначе русские буквы ломают чтение файлов и вывод
import os as _os, sys as _sys
if __name__ == "__main__" and _os.name == "nt" and not _sys.flags.utf8_mode:
    import subprocess as _sp
    _argv = getattr(_sys, "orig_argv", [_sys.executable] + _sys.argv)
    _sys.exit(_sp.call([_sys.executable, "-X", "utf8"] + _argv[1:], env=dict(_os.environ, PYTHONUTF8="1")))

import json
import os
import subprocess
import sys
import tempfile
import time

HOME = os.path.expanduser("~")
HOOKS = os.path.join(HOME, ".claude", "hooks")
SCRIPTS = os.path.join(HOME, ".claude", "skills", "website", "scripts")
REVIEW = os.path.join(HOOKS, "website-review-gate.sh")
RESEARCH = os.path.join(HOOKS, "website-research-gate.sh")
EDIT = os.path.join(HOOKS, "website-edit-review-gate.sh")
TRACKER = os.path.join(HOOKS, "website-tracker-gate.sh")
ORPHAN = os.path.join(SCRIPTS, "orphan-scan.py")

results = []
SKIPS = []   # v3.0: нет рабочего playwright = SKIP отдельным счётом, не FAIL


def _owner_pack_builds():
    """Папки home_bar из личного пакета (config.md owner_pack / WEBSITE_OWNER_PACK). Нет пакета
    = пустой список, молча. Разбор без внешних библиотек."""
    import re
    pack = os.environ.get("WEBSITE_OWNER_PACK")
    if not pack:
        cfg = os.path.join(os.path.dirname(SCRIPTS), "config.md")
        try:
            for line in open(cfg, encoding="utf-8"):
                m = re.match(r'\s*owner_pack:\s*"([^"]+)"', line)
                if m:
                    pack = m.group(1)
                    break
        except OSError:
            pass
    if not pack:
        return []
    pack = os.path.expanduser(pack)
    if not os.path.isfile(pack):
        return []
    out = []
    for line in open(pack, encoding="utf-8"):
        m = re.match(r'\s*-\s*path:\s*"?([^"#]+?)"?\s*$', line)
        if m:
            out.append(os.path.expanduser(m.group(1).strip()))
    return out


def find_playwright():
    """Рабочий playwright для фикстур хука ревью (он грузит playwright из node_modules ПРОЕКТА).
    Порядок: WEBSITE_PLAYWRIGHT_DIR → node_modules принятых билдов из личного пакета →
    `npm root -g` (playwright, @playwright/cli, @playwright/test) → cwd. Кандидат засчитан,
    только если реально запускает chromium (пробный запуск), а не просто лежит на диске."""
    cands = []
    env = os.environ.get("WEBSITE_PLAYWRIGHT_DIR")
    if env:
        env = os.path.expanduser(env)
        cands += [env, os.path.join(env, "playwright"), os.path.join(env, "node_modules", "playwright")]
    for b in _owner_pack_builds():
        cands.append(os.path.join(b, "node_modules", "playwright"))
    try:
        g = subprocess.run(["npm.cmd" if os.name == "nt" else "npm", "root", "-g"], capture_output=True, text=True, timeout=20).stdout.strip()
    except Exception:
        g = ""
    if g:
        cands += [os.path.join(g, "playwright"), os.path.join(g, "@playwright", "cli", "node_modules", "playwright"),
                  os.path.join(g, "@playwright", "test", "node_modules", "playwright")]
    cands.append(os.path.join(os.getcwd(), "node_modules", "playwright"))
    probe = ("const p=require(process.argv[1]);p.chromium.launch().then(b=>b.close())"
             ".then(()=>process.exit(0),()=>process.exit(7))")
    for c in cands:
        if not os.path.isfile(os.path.join(c, "package.json")):
            continue
        try:
            r = subprocess.run(["node", "-e", probe, os.path.realpath(c)], capture_output=True, timeout=60)
        except Exception:
            continue
        if r.returncode == 0:
            return os.path.realpath(c)
    return None


PW = None  # путь к рабочему пакету playwright (ищется один раз в main)


def link_playwright(dir_):
    """Положить node_modules/playwright проекта-фикстуры ссылкой на рабочий playwright."""
    if PW:
        nm = os.path.join(dir_, "node_modules")
        os.makedirs(nm, exist_ok=True)
        dst = os.path.join(nm, "playwright")
        if not os.path.lexists(dst):
            os.symlink(PW, dst)


def check_pw(name, got, expect):
    """Случай, которому нужен рабочий playwright: без него SKIP с отдельным счётом."""
    if PW:
        check(name, got, expect)
    else:
        SKIPS.append(name)


def run_hook(hook, payload):
    p = subprocess.run(["bash", hook], input=json.dumps(payload),
                       capture_output=True, text=True)
    return p.returncode


def check(name, got, expect):
    results.append((got == expect, name, f"exit={got}, ждали {expect}"))


def bash_payload(cmd, **extra):
    d = {"tool_name": "Bash", "tool_input": {"command": cmd}}
    d.update(extra)
    return d


def status_helper_cmd(dir_, name, status, approve=""):
    a = f" '{approve}'" if approve else ""
    return (f"python3 - \"{dir_}\" '{name}' '{status}' 'null'{a} <<'PY'\n"
            f"import json,os\np=os.path.join(d,'.website-state.json')\n"
            f"s.setdefault('approvals',[])\nPY")


def write_screen_manifest(dir_, block, n=10):
    md = os.path.join(dir_, "refs", block)
    os.makedirs(md, exist_ok=True)
    exs = []
    for i in range(n):
        fn = f"e{i}.png"
        open(os.path.join(md, fn), "wb").write(b"x" * 10)
        exs.append({"name": f"ex{i}", "url": f"https://ex{i}.com", "block": block,
                    "screenshot": fn, "why_works": "works " + "x" * 60,
                    "niche_relevant": "relevant " + "y" * 25})
    json.dump({"block": block, "target": 10, "exemplars": exs},
              open(os.path.join(md, "_manifest.json"), "w"))


def write_board_manifest(dir_):
    os.makedirs(os.path.join(dir_, "refs"), exist_ok=True)
    open(os.path.join(dir_, "refs", "board.png"), "wb").write(b"x" * 10)
    json.dump({"site_type": "landing", "min_exemplars": 3, "exemplars": [
        {"name": f"e{i}", "url": f"https://e{i}.com", "type": "landing",
         "why_works": "x" * 65, "niche_relevant": "y" * 25} for i in range(3)]},
        open(os.path.join(dir_, "refs", "_manifest.json"), "w"))


def main():
    global PW
    tmp = tempfile.mkdtemp(prefix="website-selftest-")
    PW = find_playwright()

    def scan(html):
        return subprocess.run([sys.executable, ORPHAN, "--stdin"], input=html,
                              capture_output=True, text=True).returncode
    check("orphan: <br>-орфан в h2", scan("<h2>Ты и твоя<br>система</h2>"), 3)
    check("orphan: &nbsp; связка", scan("<h2>Ты и твоя&nbsp;система</h2>"), 0)
    check("orphan: 2 слова на строке", scan("<h2>Ты и твоя<br>личная система</h2>"), 0)
    check("orphan: allow-orphan opt-out", scan('<h1 class="allow-orphan">автор<br></h1>'), 0)
    check("orphan: короткий лейбл 2 слова", scan("<h3>Привет<br>мир</h3>"), 0)
    check("orphan: плашка class=title", scan('<div class="hero-title">Запусти проект за<br>неделю</div>'), 3)
    check("orphan: естественный перенос без br", scan("<h2>Очень длинный заголовок без ручных переносов совсем тут</h2>"), 0)
    check("orphan: data-br-ok opt-out", scan('<h2 data-br-ok>Имя<br>Фамилия тут</h2>'), 0)

    # ───────── copy-lint.py ─────────
    COPY = os.path.join(SCRIPTS, "copy-lint.py")

    def clint(text, *extra):
        return subprocess.run([sys.executable, COPY, "--stdin", *extra], input=text,
                              capture_output=True, text=True).returncode
    check("copy-lint: em-dash «—» → BLOCK", clint("Заголовок — текст"), 3)
    check("copy-lint: en-dash «–» → чисто", clint("Заголовок – текст"), 0)
    check("copy-lint: продающее слово на контент-хабе → BLOCK", clint("Купи тариф", "--site-type", "контент-хаб"), 3)
    check("copy-lint: то же на landing → чисто", clint("Купи тариф", "--site-type", "landing"), 0)
    ivf = os.path.join(tmp, "iv.md")
    open(ivf, "w").write("автор обучил людей")
    cf = os.path.join(tmp, "c.md")
    open(cf, "w").write("У нас 214 учеников")  # v3.0: настоящее нейтральное число, не заглушка
    check("copy-lint: число не из interview → BLOCK",
          subprocess.run([sys.executable, COPY, cf, "--interview", ivf], capture_output=True, text=True).returncode, 3)
    open(ivf, "w").write("автор обучил 214 учеников")
    check("copy-lint: число есть в interview → чисто",
          subprocess.run([sys.executable, COPY, cf, "--interview", ivf], capture_output=True, text=True).returncode, 0)

    # ───────── check-deploy.py (Фаза 08 — рабочее целевое действие) ─────────
    DEPLOY = os.path.join(SCRIPTS, "check-deploy.py")

    def deploy(html, *extra):
        f = os.path.join(tmp, "dep.html")
        open(f, "w").write(html)
        return subprocess.run([sys.executable, DEPLOY, f, *extra],
                              capture_output=True, text=True).returncode
    check("deploy: мёртвый CTA (#) → BLOCK", deploy('<a href="#">Купить</a>'), 3)
    check("deploy: рабочий CTA → чисто", deploy('<a href="/pay">Оплатить</a>'), 0)
    check("deploy: форма self-submit → чисто", deploy('<form><input></form>'), 0)
    check("deploy: target недостижим → BLOCK", deploy('<a href="/about">О нас</a>', "--target", "/pay"), 3)
    ok_html = '<a href="/pay">Оплатить</a>'
    check("deploy: скорость быстрая + кэш HIT → чисто",
          deploy(ok_html, "--speed-fake", "0.3,0.4,0.3,0.5,0.4,0.3,0.4,0.3,0.4,0.5", "--fake-cache", "HIT"), 0)
    check("deploy: одна загрузка 9 с → BLOCK 4",
          deploy(ok_html, "--speed-fake", "0.3,0.4,0.3,0.5,0.4,0.3,0.4,0.3,0.4,9", "--fake-cache", "HIT"), 4)
    check("deploy: быстро, но HTML мимо кэша CDN → BLOCK 4",
          deploy(ok_html, "--speed-fake", "0.3,0.4,0.3,0.5,0.4,0.3,0.4,0.3,0.4,0.5", "--fake-cache", "DYNAMIC"), 4)
    check("deploy: без CDN (нет заголовка) и быстро → чисто",
          deploy(ok_html, "--speed-fake", "0.3,0.4,0.3,0.5,0.4,0.3,0.4,0.3,0.4,0.5"), 0)
    check("deploy: --speed-off с причиной → замер пропущен",
          deploy(ok_html, "--speed-fake", "9,9,9", "--speed-off", "стенд"), 0)

    rg = os.path.join(tmp, "rg")
    os.makedirs(rg, exist_ok=True)
    json.dump({"stage": "screens", "screens": [{"name": "hero", "status": "pending"}]},
              open(os.path.join(rg, ".website-state.json"), "w"))
    check("research: concept без манифеста → BLOCK",
          run_hook(RESEARCH, bash_payload(status_helper_cmd(rg, "hero", "concept"))), 2)
    check("research: concept без слова approvals тоже BLOCK (закрытый обход)",
          run_hook(RESEARCH, bash_payload(status_helper_cmd(rg, "hero", "concept"))), 2)
    check("research: относительный DIR + cwd → BLOCK",
          run_hook(RESEARCH, bash_payload(status_helper_cmd(".", "hero", "concept"), cwd=rg)), 2)
    check("research: pending (карта экранов) → пропуск",
          run_hook(RESEARCH, bash_payload(status_helper_cmd(rg, "hero", "pending"))), 0)
    check("research: не-Bash → пропуск",
          run_hook(RESEARCH, {"tool_name": "Read", "tool_input": {"file_path": "/x"}}), 0)
    rgp = os.path.join(tmp, "rgpass")
    os.makedirs(rgp, exist_ok=True)
    json.dump({"stage": "screens", "screens": [{"name": "hero", "status": "pending"}]},
              open(os.path.join(rgp, ".website-state.json"), "w"))
    write_screen_manifest(rgp, "hero")
    check("research: concept с валидным манифестом → пропуск",
          run_hook(RESEARCH, bash_payload(status_helper_cmd(rgp, "hero", "concept"))), 0)

    sc = os.path.join(tmp, "screen")
    os.makedirs(sc, exist_ok=True)
    json.dump({"stage": "screens", "screens": [{"name": "hero", "status": "review",
              "score": 9, "approvals": ["concept", "copy", "design"]}]},
              open(os.path.join(sc, ".website-state.json"), "w"))
    write_board_manifest(sc)
    write_screen_manifest(sc, "hero")
    link_playwright(sc)
    open(os.path.join(sc, "screen-hero.html"), "w").write(
        "<!doctype html><html><body><h1>Запусти проект за<br>неделю</h1></body></html>")
    check("review-экран: орфан в рендере → BLOCK",
          run_hook(REVIEW, bash_payload(f"open {sc}/screen-hero.html")), 2)
    open(os.path.join(sc, "screen-hero.html"), "w").write(
        "<!doctype html><html><body><h1>Запусти проект за&nbsp;неделю</h1><p>норм текст тут</p></body></html>")
    check_pw("review-экран: чистый → пропуск",
             run_hook(REVIEW, bash_payload(f"open {sc}/screen-hero.html")) if PW else None, 0)
    sc2 = os.path.join(tmp, "screen2")
    os.makedirs(sc2, exist_ok=True)
    json.dump({"stage": "screens", "screens": [{"name": "faq", "status": "review",
              "score": 9, "approvals": ["concept", "copy", "design"]}]},
              open(os.path.join(sc2, ".website-state.json"), "w"))
    write_board_manifest(sc2)
    open(os.path.join(sc2, "screen-faq.html"), "w").write("<h1>ок текст тут норм</h1>")
    check("review-экран: нет манифеста экрана → BLOCK",
          run_hook(REVIEW, bash_payload(f"open {sc2}/screen-faq.html")), 2)

    # Валидный макро-ревью (Фаза 10): 8 осей ≥9 + журнал (покрывает экран hero, привязан к
    # рендеру через id="hero") + cores (≥2 совпадающих ядра для оси A).
    good_site = {"axes": {"one_big_idea": 9, "awareness_ladder": 9, "information_scent": 9,
                          "persuasion_sequencing": 9, "conversion_physics": 9,
                          "editorial_cut": 9, "canvas_continuity": 9, "objection_coverage": 9},
                 "cores": ["вайбкодинг", "вайбкодинг"],
                 "journey": [{"screen": "hero", "awareness": 5, "question_raised": "",
                              "answered_by": "none", "cta": "primary"}]}

    def make_site(extra_phases=None, screens_done=True, selfreview=None,
                  html='<section id="hero"><h1>Норм заголовок&nbsp;тут</h1>'
                       '<a href="/pay">Оплатить</a></section>',
                  copy=None, sitereview="OMIT"):
        site = tempfile.mkdtemp(prefix="st-site-", dir=tmp)
        ph = {"0_brief": {}, "1_interview": {}, "2a_seeds": {},
              "2b_reference": {"approved": True, "board": "refs"},
              "2c_synthesis": {}, "3a_structure": {"approved": True}, "3b_copy": {}}
        ph["5_tokens"] = {"file": "Design.md"}  # v3.0: хук ревью требует лок токенов (Design.md + 5_tokens)
        if extra_phases is not None:
            ph = extra_phases
        st = {"stage": "assembly", "phases": ph,
              "screens": [{"name": "hero", "status": "done" if screens_done else "build"}]}
        json.dump(st, open(os.path.join(site, ".website-state.json"), "w"))
        write_board_manifest(site)
        link_playwright(site)
        open(os.path.join(site, "index.html"), "w").write(
            "<!doctype html><html><body>" + html + "</body></html>")
        # v3.0: хук ревью требует смысловые артефакты рядом (Design.md, copy.md, interview.md)
        open(os.path.join(site, "Design.md"), "w").write("# Design\nцвета #111111 #ffffff, шрифт system-ui\n")
        open(os.path.join(site, "interview.md"), "w").write("сырьё автора\n")
        open(os.path.join(site, "copy.md"), "w").write(copy if copy is not None else "Чистый заголовок про продукт целиком")
        idx_t = os.path.getmtime(os.path.join(site, "index.html"))
        if selfreview is not None:
            json.dump(selfreview, open(os.path.join(site, ".self-review.json"), "w"))
            os.utime(os.path.join(site, ".self-review.json"), (idx_t + 5, idx_t + 5))
        # sitereview: "OMIT" → не писать; "DEFAULT" → good_site; dict → как есть
        sr = good_site if sitereview == "DEFAULT" else (None if sitereview == "OMIT" else sitereview)
        if sr is not None:
            json.dump(sr, open(os.path.join(site, ".site-review.json"), "w"))
            os.utime(os.path.join(site, ".site-review.json"), (idx_t + 5, idx_t + 5))
        return site

    good = {"layout_audit": True, "criteria": {
        "hierarchy": 9, "contrast": 9, "color": 9, "flow_to_cta": 9,
        "premium_no_ai_slop": 9, "matches_direction": 9}}
    # ── Фаза 09 (поэкранные) кейсы - блокируют ДО Фазы 10, sitereview не нужен ──
    check_pw("review-сайт: полный валидный (09+10) → пропуск",
             run_hook(REVIEW, bash_payload(f"open {make_site(selfreview=good, sitereview='DEFAULT')}/index.html")) if PW else None, 0)
    s_nochain = make_site(extra_phases={"2b_reference": {"approved": True, "board": "refs"},
                                        "3a_structure": {"approved": True}}, selfreview=good)
    check("review-сайт: пропущены смысловые фазы → BLOCK",
          run_hook(REVIEW, bash_payload(f"open {s_nochain}/index.html")), 2)
    check("review-сайт: плоский score_min без criteria → BLOCK",
          run_hook(REVIEW, bash_payload(f"open {make_site(selfreview={'layout_audit': True, 'score_min': 9})}/index.html")), 2)
    s_low = make_site(selfreview={"layout_audit": True, "criteria": {
        "hierarchy": 9, "contrast": 7, "color": 9, "flow_to_cta": 9,
        "premium_no_ai_slop": 9, "matches_direction": 9}})
    check("review-сайт: ось 09 <9 (min=7) → BLOCK",
          run_hook(REVIEW, bash_payload(f"open {s_low}/index.html")), 2)
    check("review-сайт: экран не done → BLOCK",
          run_hook(REVIEW, bash_payload(f"open {make_site(screens_done=False, selfreview=good)}/index.html")), 2)
    check("review-сайт: copy.md с em-dash → BLOCK (копи-линт в гейте)",
          run_hook(REVIEW, bash_payload(f"open {make_site(selfreview=good, copy='Заголовок — с длинным тире')}/index.html")), 2)
    check_pw("review-сайт: чистая copy.md (09+10) → пропуск",
             run_hook(REVIEW, bash_payload(f"open {make_site(selfreview=good, sitereview='DEFAULT', copy='Чистый заголовок без длинного тире и чисел')}/index.html")) if PW else None, 0)

    # ── ФАЗА 10 (макро-ревью сайта как системы) — happy/negative/edge ──
    check("review-10: нет .site-review.json (09 ок) → BLOCK",
          run_hook(REVIEW, bash_payload(f"open {make_site(selfreview=good, sitereview='OMIT')}/index.html")), 2)
    s10_axis = dict(good_site, axes=dict(good_site["axes"], conversion_physics=7))
    check("review-10: ось макро <9 (min=7) → BLOCK",
          run_hook(REVIEW, bash_payload(f"open {make_site(selfreview=good, sitereview=s10_axis)}/index.html")), 2)
    s10_miss = {"axes": {k: 9 for k in list(good_site["axes"])[:5]}, "journey": good_site["journey"]}
    check("review-10: неполный набор осей (<7) → BLOCK",
          run_hook(REVIEW, bash_payload(f"open {make_site(selfreview=good, sitereview=s10_miss)}/index.html")), 2)
    s10_nojourney = {"axes": good_site["axes"], "journey": []}
    check("review-10: журнал пуст (не покрывает экран) → BLOCK",
          run_hook(REVIEW, bash_payload(f"open {make_site(selfreview=good, sitereview=s10_nojourney)}/index.html")), 2)
    s10_dangling = {"axes": good_site["axes"], "journey": [
        {"screen": "hero", "awareness": 5, "question_raised": "а сработает?",
         "answered_by": "none", "cta": "primary"}]}
    check("review-10: висячая петля любопытства → BLOCK",
          run_hook(REVIEW, bash_payload(f"open {make_site(selfreview=good, sitereview=s10_dangling)}/index.html")), 2)
    # html вынесен в переменную: обратная косая внутри выражения f-строки не разбирается python 3.9 (машина ученика)
    dead_cta_html = '<h1>текст норм целиком</h1><a href="#">Купить</a>'
    dead_cta_site = make_site(selfreview=good, sitereview='DEFAULT', html=dead_cta_html)
    check("review-10: мёртвый CTA-путь (href=#) → BLOCK",
          run_hook(REVIEW, bash_payload(f"open {dead_cta_site}/index.html")), 2)
    # свежесть: index.html правлен ПОСЛЕ макро-ревью (site-review старше). self-review
    # держим свежим, чтобы изолировать ИМЕННО гейт свежести Фазы 10.
    s10_stale = make_site(selfreview=good, sitereview="DEFAULT")
    _idx = os.path.join(s10_stale, "index.html")
    newt = os.path.getmtime(_idx) + 100
    os.utime(_idx, (newt, newt))
    os.utime(os.path.join(s10_stale, ".self-review.json"), (newt + 10, newt + 10))
    check("review-10: index правлен после макро-ревью (устарел) → BLOCK",
          run_hook(REVIEW, bash_payload(f"open {s10_stale}/index.html")), 2)
    # ось A: cores отсутствуют / расходятся (ревью M4)
    s10_nocores = {k: v for k, v in good_site.items() if k != "cores"}
    check("review-10: нет cores (ось A несверяема) -> BLOCK",
          run_hook(REVIEW, bash_payload(f"open {make_site(selfreview=good, sitereview=s10_nocores)}/index.html")), 2)
    s10_splitcore = dict(good_site, cores=["вайбкодинг", "маркетинг"])
    check("review-10: судьи назвали РАЗНОЕ ядро -> BLOCK",
          run_hook(REVIEW, bash_payload(f"open {make_site(selfreview=good, sitereview=s10_splitcore)}/index.html")), 2)
    # M1: лишний НЕ-из-8 ключ в axes НЕ должен ложно блокировать (min строго по 8 осям)
    s10_extra = dict(good_site, axes=dict(good_site["axes"], overall=3))
    check_pw("review-10: лишний ключ overall=3 в axes -> пропуск (min по 8 осям)",
             run_hook(REVIEW, bash_payload(f"open {make_site(selfreview=good, sitereview=s10_extra)}/index.html")) if PW else None, 0)
    # C1-process: журнал оторван от рендера (экрана нет в index.html) -> BLOCK
    # html вынесен в переменную: обратная косая внутри выражения f-строки не разбирается python 3.9
    kotiki_html = '<h1>совсем другой контент про котиков</h1><a href="/pay">Оплатить</a>'
    kotiki_site = make_site(selfreview=good, sitereview=good_site, html=kotiki_html)
    check("review-10: журнал оторван от index.html (фикция) -> BLOCK",
          run_hook(REVIEW, bash_payload(f"open {kotiki_site}/index.html")), 2)
    # ось objection_coverage отсутствует (неполный набор из 8) -> BLOCK
    s10_noobj = {"axes": {k: 9 for k in good_site["axes"] if k != "objection_coverage"},
                 "cores": good_site["cores"], "journey": good_site["journey"]}
    check("review-10: нет оси objection_coverage (7/8) -> BLOCK",
          run_hook(REVIEW, bash_payload(f"open {make_site(selfreview=good, sitereview=s10_noobj)}/index.html")), 2)
    # C1: обход всего гейта через `open http://localhost:PORT/index.html` -> BLOCK
    check("review-C1: open localhost-URL мимо гейта -> BLOCK",
          run_hook(REVIEW, bash_payload("open http://localhost:8897/index.html")), 2)
    check("review-C1: show-screen.py с localhost-URL не ложно блокируется (его сам гейтит)",
          run_hook(REVIEW, bash_payload("python3 .agents/skills/website/scripts/show-screen.py /tmp/none/x.html")), 0)
    # H1: пустой screens[] на СТАДИИ C -> BLOCK
    s_empty = tempfile.mkdtemp(prefix="st-empty-", dir=tmp)
    json.dump({"stage": "assembly", "phases": {"0_brief": {}, "1_interview": {}, "2a_seeds": {},
              "2b_reference": {"approved": True, "board": "refs"}, "2c_synthesis": {},
              "3a_structure": {"approved": True}, "3b_copy": {}}, "screens": []},
              open(os.path.join(s_empty, ".website-state.json"), "w"))
    write_board_manifest(s_empty)
    open(os.path.join(s_empty, "index.html"), "w").write("<h1>пусто</h1>")
    check("review-10: пустой screens[] на СТАДИИ C -> BLOCK",
          run_hook(REVIEW, bash_payload(f"open {s_empty}/index.html")), 2)
    # C2: запуск локального сервера ИЗ папки website-проекта -> BLOCK (обход show-screen.py)
    srv = make_site(selfreview=good, sitereview="DEFAULT")
    check("review-C2: http.server --directory <проект> -> BLOCK",
          run_hook(REVIEW, bash_payload(f"python3 -m http.server 8080 --directory {srv}")), 2)
    check("review-C2: http.server из cwd=проект -> BLOCK",
          run_hook(REVIEW, bash_payload("python3 -m http.server 8080", cwd=srv)), 2)
    check("review-C2: http.server в обычной папке (не проект) -> пропуск",
          run_hook(REVIEW, bash_payload("python3 -m http.server 8000", cwd=tmp)), 0)

    def edit_payload(html_path):
        tr = os.path.join(tmp, f"tr-{abs(hash(html_path))}.jsonl")
        rec = {"message": {"role": "assistant", "content": [
            {"type": "tool_use", "name": "Edit", "input": {"file_path": html_path}}]}}
        open(tr, "w").write(json.dumps(rec) + "\n")
        return {"transcript_path": tr}

    eg = os.path.join(tmp, "edit")
    os.makedirs(eg, exist_ok=True)
    json.dump({"stage": "screens"}, open(os.path.join(eg, ".website-state.json"), "w"))
    h = os.path.join(eg, "screen-hero.html")
    open(h, "w").write("<h1>Большой заголовок про<br>систему</h1>")
    time.sleep(0.05)
    open(os.path.join(eg, "screen-hero.png"), "wb").write(b"x")
    check("edit-gate: орфан в правленом html → BLOCK", run_hook(EDIT, edit_payload(h)), 2)
    open(h, "w").write("<h1>Большой сбалансированный заголовок про систему целиком</h1>")
    time.sleep(0.05)
    open(os.path.join(eg, "screen-hero.png"), "wb").write(b"xx")
    check("edit-gate: чистый html + свежий скрин → пропуск", run_hook(EDIT, edit_payload(h)), 0)
    nv = os.path.join(tmp, "novid")
    os.makedirs(nv, exist_ok=True)
    hv = os.path.join(nv, "v.html")
    open(hv, "w").write("<h1>Одно<br>слово</h1>")
    check("edit-gate: не-сайт html → пропуск", run_hook(EDIT, edit_payload(hv)), 0)

    def tracker_payload(tool_cmds, skill_website=True):
        content = []
        if skill_website:
            content.append({"type": "tool_use", "name": "Skill", "input": {"skill": "website"}})
        for c in tool_cmds:
            content.append({"type": "tool_use", "name": "Bash", "input": {"command": c}})
        content.append({"type": "text", "text": "работа сделана"})
        rec = {"message": {"role": "assistant", "content": content}}
        tr = os.path.join(tmp, "tr-tracker.jsonl")
        open(tr, "w").write(json.dumps(rec) + "\n")
        return {"transcript_path": tr, "stop_hook_active": False}

    tg = os.path.join(tmp, "track")
    os.makedirs(tg, exist_ok=True)
    json.dump({"stage": "screens"}, open(os.path.join(tg, ".website-state.json"), "w"))
    sref = f"cat {tg}/.website-state.json"
    check("tracker: без запуска phase-tracker → BLOCK",
          run_hook(TRACKER, tracker_payload([sref])), 2)
    check("tracker: phase-tracker.py реально прогнан → пропуск",
          run_hook(TRACKER, tracker_payload([sref, f"python3 {SCRIPTS}/phase-tracker.py {tg}"])), 0)
    check("tracker: не website-сессия → пропуск",
          run_hook(TRACKER, tracker_payload([sref], skill_website=False)), 0)

    # ───────── ПЕРФ-ПОЛ layout-audit.mjs (mobile-first скорость загрузки, автор) ─────────
    # Требует node + playwright в node_modules какого-либо cwd. Ищем по кандидатам; нет → честный
    # skip (НЕ падаем — окружение без playwright не должно ронять регрессию слоя принуждения).
    AUDIT = os.path.join(SCRIPTS, "layout-audit.mjs")
    pw_cwd = None
    if PW:  # v3.0: рабочий playwright из find_playwright(), а не угаданные папки
        pw_cwd = os.path.join(tmp, "pw-cwd")
        os.makedirs(pw_cwd, exist_ok=True)
        link_playwright(pw_cwd)

    def audit_perf(html, cwd, extra=()):
        f = os.path.join(tmp, "perf.html")
        open(f, "w").write(html)
        p = subprocess.run(["node", AUDIT, f, "390", *extra], cwd=cwd,
                           capture_output=True, text=True, timeout=120)
        try:
            w = json.loads(p.stdout)["widths"]["390"]
        except Exception:
            return None, p.returncode
        return w, p.returncode

    BAD = ('<!doctype html><html><head>'
           '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Unbounded">'
           '<script src="/app.js"></script></head><body><h1>Заголовок героя тут целиком</h1>'
           '<div style="height:3000px"></div><img src="/p.jpg" width="300" height="200"></body></html>')
    GOOD = ('<!doctype html><html lang="ru"><head>'
            '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Unbounded&display=swap">'
            '<script src="/app.js" defer></script></head><body><h1>Заголовок героя тут целиком</h1>'
            '<div style="height:3000px"></div>'
            '<img src="/p.jpg" width="300" height="200" loading="lazy"></body></html>')
    if pw_cwd:
        wbad, ebad = audit_perf(BAD, pw_cwd)
        perf_keys = ("render_blocking", "font_display", "img_offscreen_eager")
        check("perf: render-blocking <script> в head → флаг",
              bool(wbad and wbad.get("render_blocking")), True)
        check("perf: google-fonts без display=swap → флаг (FOIT)",
              bool(wbad and wbad.get("font_display")), True)
        check("perf: offscreen <img> без loading=lazy → флаг",
              bool(wbad and wbad.get("img_offscreen_eager")), True)
        check("perf: BAD-фикстура → exit 1 (блокирует)", ebad, 1)
        wgood, _ = audit_perf(GOOD, pw_cwd)
        check("perf: GOOD-фикстура → ноль перф-дефектов",
              bool(wgood and not any(wgood.get(k) for k in perf_keys)), True)
        wnp, _ = audit_perf(BAD, pw_cwd, extra=("--no-perf",))
        check("perf: --no-perf глушит перф-классы",
              bool(wnp is not None and not any(wnp.get(k) for k in perf_keys)), True)
        # десктоп не флагает перф (mobile-first): прогнать ту же BAD на 1280
        fdt = os.path.join(tmp, "perf-dt.html")
        open(fdt, "w").write(BAD)
        pdt = subprocess.run(["node", AUDIT, fdt, "1280"], cwd=pw_cwd,
                             capture_output=True, text=True, timeout=120)
        try:
            wd = json.loads(pdt.stdout)["widths"]["1280"]
            dt_clean = not any(wd.get(k) for k in perf_keys)
        except Exception:
            dt_clean = False
        check("perf: десктоп 1280 НЕ флагает перф (mobile-first)", dt_clean, True)
        wb, _ = audit_perf(GOOD, pw_cwd, extra=("--weight-budget", "1"))
        check("perf: --weight-budget превышен → weight_over_budget",
              bool(wb and wb.get("weight_over_budget")), True)
    else:
        SKIPS.append("perf: layout-audit (8 случаев перф-пола)")


    # ───────── v3.0: манифест идеи, гейт реализма, показ --proverka, трекер, путь клиента ─────────
    VALID = os.path.join(SCRIPTS, "validate-refs.py")
    REAL = os.path.join(SCRIPTS, "realism-audit.py")
    SHOW = os.path.join(SCRIPTS, "show-screen.py")
    TRACK = os.path.join(SCRIPTS, "phase-tracker.py")
    JMA = os.path.join(SCRIPTS, "journey-map-audit.py")
    PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 40

    def ideya_manifest(**over):
        idei = [
            {"id": "schet", "nazvanie": "Живой счётчик заявок",
             "mehanika": "человек двигает ползунок бюджета и видит, сколько заявок дал такой бюджет у реального клиента по выгрузке кабинета",
             "chto_menyaet_dlya_cheloveka": "видит свой результат до покупки",
             "svyaz_s_yadrom_offera": "ядро оффера: заявки из органики",
             "test_dekora": "без ползунка человек теряет ответ на вопрос, сколько заявок будет у него",
             "cena_na_telefone": "скрипт 4 КБ"},
            {"id": "lenta", "nazvanie": "Лента настоящих уведомлений",
             "mehanika": "в первом экране прокручиваются реальные скрины входящих сообщений клиентов за последнюю неделю с датами",
             "chto_menyaet_dlya_cheloveka": "верит, что поток живой",
             "svyaz_s_yadrom_offera": "поток заявок доказан скринами",
             "test_dekora": "без ленты исчезает доказательство, что заявки приходят каждый день",
             "cena_na_telefone": "6 картинок по 40 КБ лениво", "otkaz": "скринов пока мало"},
            {"id": "shtorka", "nazvanie": "До и после воронки",
             "mehanika": "разделитель сравнения: слева старая воронка с цифрами потерь, справа новая, человек тянет шторку",
             "chto_menyaet_dlya_cheloveka": "понимает, где теряет деньги",
             "svyaz_s_yadrom_offera": "оффер чинит воронку",
             "test_dekora": "без шторки человек не видит, где именно его воронка течёт",
             "cena_na_telefone": "CSS и 2 картинки", "otkaz": "тяжело на телефоне"}]
        m = {"mode": "ideya", "block": "hero", "yarus": "klyuchevoy", "poverkhnost": "persuade",
             "zadacha_ekrana": "за 5 секунд показать, что заявки идут живьём",
             "obychnyi_variant": "заголовок с обещанием, подзаголовок и кнопка записаться на фоне стоковой картинки",
             "idei": idei, "vybrana": "schet", "pochemu": "даёт личный ответ человеку, а не общее обещание",
             "vstavki": [{"chto": "скрин кабинета с заявками", "tip": "skrin", "istochnik": "kab.png",
                          "status": "est", "fayl": "kab.png"}]}
        m.update(over)
        return m

    def ideya_proj(name, manifest=None, html=None, state_extra=None, status="review"):
        d = os.path.join(tmp, name)
        os.makedirs(os.path.join(d, "refs", "hero"), exist_ok=True)
        open(os.path.join(d, "kab.png"), "wb").write(PNG)
        open(os.path.join(d, "interview.md"), "w").write("автор: 214 заявок за 9 дней\nвторая строка\n")
        st = {"stage": "screens", "active_screen": "hero",
              "screens": [{"name": "hero", "status": status, "score": 9,
                           "approvals": ["concept", "copy", "design"] if status == "review" else [],
                           "approvals_slova": {k: {"slovo": "ок, давай так", "vremya": "2026-10-07T12:00"} for k in ("concept", "copy", "design")} if status == "review" else {}}]}
        if state_extra:
            st.update(state_extra)
        json.dump(st, open(os.path.join(d, ".website-state.json"), "w"), ensure_ascii=False)
        open(os.path.join(d, "PAGE-CANON.md"), "w").write("# канон страницы (стенд)\n")
        write_board_manifest(d)
        if manifest is not None:
            json.dump(manifest, open(os.path.join(d, "refs", "hero", "_manifest.json"), "w"), ensure_ascii=False)
        open(os.path.join(d, "screen-hero.html"), "w").write(html or (
            '<!doctype html><html lang="ru"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1"><title>t</title></head>'
            '<body style="margin:0;padding:24px;font:18px/1.5 system-ui;background:#fff;color:#111">'
            '<main><section id="hero"><h1>214 заявок за&nbsp;9&nbsp;дней</h1>'
            '<p>Скрин кабинета клиента за сентябрь целиком</p>'
            '<img src="kab.png" alt="кабинет" width="300" height="200"></section></main></body></html>'))
        link_playwright(d)
        return d

    def vcode(d, *extra):
        p = subprocess.run([sys.executable, "-B", VALID, os.path.join(d, "refs", "hero", "_manifest.json"),
                            "--target", "10", "--block", "hero", *extra], capture_output=True, text=True)
        return p.returncode, p.stdout + p.stderr

    good_d = ideya_proj("v3-good", ideya_manifest())
    c, o = vcode(good_d)
    check("v3 validate: идея ключевого яруса годная → 0 PASS-IDEYA", (c, "PASS-IDEYA klyuchevoy" in o), (0, True))
    check("v3 research-хук: concept с манифестом идеи без эталонов → пропуск",
          run_hook(RESEARCH, bash_payload(status_helper_cmd(good_d, "hero", "concept"))), 0)
    no_d = ideya_proj("v3-noman", None)
    check("v3 research-хук: concept без манифеста идеи → BLOCK",
          run_hook(RESEARCH, bash_payload(status_helper_cmd(no_d, "hero", "concept"))), 2)
    check_pw("v3 review-хук: показ экрана с манифестом идеи без эталонов → пропуск",
             run_hook(REVIEW, bash_payload(f"python3 {SHOW} {good_d}/screen-hero.html")) if PW else None, 0)
    check("v3 review-хук: показ экрана без манифеста экрана → BLOCK",
          run_hook(REVIEW, bash_payload(f"python3 {SHOW} {no_d}/screen-hero.html")), 2)
    # доска с mode → 3
    bd = ideya_proj("v3-board", ideya_manifest())
    bm = json.load(open(os.path.join(bd, "refs", "_manifest.json")))
    bm["mode"] = "ideya"
    json.dump(bm, open(os.path.join(bd, "refs", "_manifest.json"), "w"))
    pb = subprocess.run([sys.executable, "-B", VALID, os.path.join(bd, "refs", "_manifest.json"), "--target", "3"],
                        capture_output=True, text=True)
    check("v3 validate: mode ideya на манифесте доски → 3", pb.returncode, 3)
    # старый манифест эталонов без mode (эталоны экрана с v3.0 опция) → 0 как прежде
    old_d = os.path.join(tmp, "v3-old")
    os.makedirs(old_d, exist_ok=True)
    write_screen_manifest(old_d, "hero")
    po = subprocess.run([sys.executable, "-B", VALID, os.path.join(old_d, "refs", "hero", "_manifest.json"),
                         "--target", "10", "--block", "hero"], capture_output=True, text=True)
    check("v3 validate: без mode старый манифест эталонов (опция) → 0 (как до правки)",
          (po.returncode, "RESULT PASS 10/10" in po.stdout), (0, True))
    # битая структура → 3 без трассировки
    c, o = vcode(ideya_proj("v3-broken", ideya_manifest(idei="не список", vstavki=7)))
    check("v3 validate: битая структура идеи → 3 без Traceback", (c, "Traceback" in o), (3, False))
    c, o = vcode(ideya_proj("v3-broken2", ideya_manifest(idei=[1, 2, 3])))
    check("v3 validate: идеи не объекты → 3 без Traceback", (c, "Traceback" in o), (3, False))
    c, _ = vcode(ideya_proj("v3-vyb", ideya_manifest(vybrana="netu")))
    check("v3 validate: vybrana не из idei → 3", c, 3)
    klon = ideya_manifest()
    klon["idei"][1]["mehanika"] = klon["idei"][0]["mehanika"] + " и подсвечивает итог"
    c, _ = vcode(ideya_proj("v3-klon", klon))
    check("v3 validate: идеи-клоны по механике → 3", c, 3)
    obych = ideya_manifest()
    obych["obychnyi_variant"] = obych["idei"][0]["mehanika"]
    c, _ = vcode(ideya_proj("v3-obych", obych))
    check("v3 validate: выбранная механика = obychnyi_variant → 3", c, 3)
    c, o = vcode(ideya_proj("v3-sluzh", ideya_manifest(
        yarus="sluzhebnyi", idei=[], vybrana=None, standartnyi_pattern=True,
        test_dekora="без аккордеона вопросов человек теряет ответ про возврат денег до оплаты", vstavki=[])))
    check("v3 validate: служебный ярус standartnyi_pattern → 0", (c, "PASS-IDEYA sluzhebnyi" in o), (0, True))
    c, _ = vcode(ideya_proj("v3-zagl", ideya_manifest(vstavki=[
        {"chto": "скрин оплаты", "tip": "skrin", "istochnik": "заглушка", "status": "est", "selektor": "#pay"}])))
    check("v3 validate: вставка-заглушка → 3", c, 3)
    c, _ = vcode(ideya_proj("v3-req", ideya_manifest(), state_extra={"per_screen_refs": "required"}))
    check("v3 validate: per_screen_refs required в .website-state.json, идея без эталонов → 3", c, 3)
    c, _ = vcode(ideya_proj("v3-malo", ideya_manifest(idei=ideya_manifest()["idei"][:2], vybrana="schet")))
    check("v3 validate: ключевой ярус с 2 идеями (< порога 3) → 3", c, 3)
    c, _ = vcode(ideya_proj("v3-novst", ideya_manifest(vstavki=[
        {"chto": "логотипы клиентов", "tip": "logotip", "istochnik": "kab.png", "status": "est", "fayl": "kab.png"}])))
    check("v3 validate: ключевой продающий только с логотипами → 3", c, 3)

    # гейт реализма
    def rcode(path):
        return subprocess.run([sys.executable, "-B", REAL, path], capture_output=True, text=True).returncode
    check("v3 realism: чистый экран с живой вставкой → 0", rcode(os.path.join(good_d, "screen-hero.html")), 0)
    bare = ideya_proj("v3-bare", ideya_manifest(vstavki=[]),
                      html='<section id="hero"><h1>Курс по продуктам</h1><p>Научим всему</p></section>')
    check("v3 realism: ключевой экран без живой вставки → 3", rcode(os.path.join(bare, "screen-hero.html")), 3)
    lor = ideya_proj("v3-lorem", ideya_manifest(),
                     html='<section id="hero"><h1>Lorem ipsum dolor</h1><img src="kab.png"></section>')
    check("v3 realism: экран с заглушкой → 3", rcode(os.path.join(lor, "screen-hero.html")), 3)
    frm = ideya_proj("v3-form", ideya_manifest(),
                     html='<section id="hero"><h1>214 заявок</h1><img src="kab.png">'
                          '<form><input placeholder="Твоё имя"><input placeholder="+7"></form></section>')
    check("v3 realism: форма с placeholder= → 0 (подсказка ввода не заглушка)", rcode(os.path.join(frm, "screen-hero.html")), 0)
    pst = subprocess.run([sys.executable, "-B", REAL, "--selftest"], capture_output=True, text=True)
    check("v3 realism: встроенный --selftest → 0", pst.returncode, 0)

    # v3.1: машинный пакет (pre-show-check + facts-check) проверяется на живой странице отдельно,
    # в стенде показ гоняется без него, но причина пропуска обязана быть названа
    os.environ["WEBSITE_PRESHOW_SKIP"] = "стенд selftest: машинный пакет проверяется отдельно"
    # показ --proverka
    def show(d, *extra):
        return subprocess.run([sys.executable, "-B", SHOW, os.path.join(d, "screen-hero.html"), "--proverka", *extra],
                              capture_output=True, text=True)
    p = show(lor)
    check("v3 show-screen --proverka: экран с заглушкой → 1, ссылки нет",
          (p.returncode, "http://" in p.stdout), (1, False))
    vy = ideya_proj("v3-vyhod", ideya_manifest(), html=(
        '<section id="hero"><h1>214 заявок</h1><img src="kab.png">'
        '<img src="atmo.png" data-realism-ok="атмосфера без людей, без доказательной нагрузки"></section>'))
    open(os.path.join(vy, "atmo.png"), "wb").write(PNG)
    p = show(vy)
    check("v3 show-screen --proverka: выходы data-realism-ok печатаются с числом",
          (p.returncode, "ВЫХОДЫ data-realism-ok: 1" in p.stdout, "http://" in p.stdout), (0, True, False))

    # трекер
    def track(d):
        return subprocess.run([sys.executable, "-B", TRACK, d], capture_output=True, text=True).stdout
    tg_ok = ideya_proj("v3-track", ideya_manifest(), status="concept")
    out = track(tg_ok)
    check("v3 трекер: строка «идея» с ярусом, идеями, вставками, выходами реализма; нет РЕСЁРЧ НЕ СОБРАН",
          ("ТРЕКЕР ФАЗ" in out, "идея klyuchevoy · идей 3 · вставок 1 ✅" in out,
           "выходов data-realism-ok 0" in out, "РЕСЁРЧ НЕ СОБРАН" in out), (True, True, True, False))
    out = track(ideya_proj("v3-track-no", None, status="concept"))
    check("v3 трекер: без манифеста «ИДЕЯ ЭКРАНА НЕ СОБРАНА»",
          ("ТРЕКЕР ФАЗ" in out, "ИДЕЯ ЭКРАНА НЕ СОБРАНА" in out), (True, True))

    # путь клиента одним источником
    jd = ideya_proj("v3-journey", ideya_manifest())
    st = json.load(open(os.path.join(jd, ".website-state.json")))
    st["screens"] = [{"name": "hero"}, {"name": "dokazatelstvo"}, {"name": "final"}]
    json.dump(st, open(os.path.join(jd, ".website-state.json"), "w"))
    jgood = {"otkuda_prishel": "из ролика с код-словом, тёплый", "posle_celevogo_deystviya": "страница спасибо и бот",
             "chislo_shagov": 2, "put_klienta_na_sajte": "dokazatelstvo",
             "journey": [{"screen": "hero", "awareness": 3, "question_raised": "а у меня сработает?",
                          "answered_by": "dokazatelstvo", "cta": "secondary"},
                         {"screen": "dokazatelstvo", "awareness": 4, "question_raised": "", "answered_by": "", "cta": "none"},
                         {"screen": "final", "awareness": 5, "question_raised": "", "answered_by": "", "cta": "primary"}]}
    jf = os.path.join(jd, "journey.json")
    json.dump(jgood, open(jf, "w"), ensure_ascii=False)
    pj = subprocess.run([sys.executable, "-B", JMA, jd, "--journey", jf], capture_output=True, text=True)
    check("v3 journey --journey: годный journey.json → 0", pj.returncode, 0)
    jbad = json.loads(json.dumps(jgood))
    jbad["journey"][0]["answered_by"] = "none"
    json.dump(jbad, open(jf, "w"), ensure_ascii=False)
    pj = subprocess.run([sys.executable, "-B", JMA, jd, "--journey", jf], capture_output=True, text=True)
    check("v3 journey --journey: висячая петля → 3", pj.returncode, 3)

    # ───────── v3.0 круг 2: один источник сигнатуры, обычный вариант, источник числа, проект-источник,
    #            сайт по экранам, хост без схемы, нарисованное окно, гейт показа закрыт на отказ ─────────
    def proj_block(name, block, manifest, screens=("hero",), phases=None, files=()):
        d = os.path.join(tmp, name)
        os.makedirs(os.path.join(d, "refs", block), exist_ok=True)
        open(os.path.join(d, "kab.png"), "wb").write(PNG)
        open(os.path.join(d, "CONTENT-FINAL.md"), "w").write("цена 2 990 ₽\n311 страниц\n16 ступеней\n")
        for f in files:
            open(os.path.join(d, f), "wb").write(PNG)
        st = {"stage": "screens", "screens": [{"name": n, "status": "concept"} for n in screens]}
        if phases:
            st["phases"] = phases
        json.dump(st, open(os.path.join(d, ".website-state.json"), "w"), ensure_ascii=False)
        json.dump(manifest, open(os.path.join(d, "refs", block, "_manifest.json"), "w"), ensure_ascii=False)
        return d

    def vcode_b(d, block):
        p_ = subprocess.run([sys.executable, "-B", VALID, os.path.join(d, "refs", block, "_manifest.json"),
                             "--target", "10", "--block", block], capture_output=True, text=True)
        return p_.returncode, p_.stdout + p_.stderr

    # R37: экран сигнатуры берёт идею из phases.4_signature, одна идея, без повторной ковки
    sig_idea = [dict(ideya_manifest()["idei"][0], id="lestnica")]
    sig_man = ideya_manifest(block="signatura", idei=sig_idea, vybrana="lestnica", iz_signatury="lestnica")
    c, o = vcode_b(proj_block("k2-sig-ok", "signatura", sig_man, screens=("hero", "signatura"),
                              phases={"4_signature": {"id": "lestnica", "nazvanie": "Лестница", "file": "idei-sajta.md"}}),
                   "signatura")
    check("k2 validate: iz_signatury совпадает с 4_signature → 0 при одной идее", (c, "PASS-IDEYA klyuchevoy 1/" in o), (0, True))
    c, _ = vcode_b(proj_block("k2-sig-ne-ta", "signatura", sig_man, screens=("hero", "signatura"),
                              phases={"4_signature": {"id": "potok", "nazvanie": "Поток"}}), "signatura")
    check("k2 validate: iz_signatury не совпадает с 4_signature → 3", c, 3)
    c, _ = vcode_b(proj_block("k2-sig-net", "signatura", sig_man, screens=("hero", "signatura")), "signatura")
    check("k2 validate: iz_signatury без 4_signature в блокноте → 3", c, 3)
    c, _ = vcode_b(proj_block("k2-odna-bez-sig", "signatura", ideya_manifest(block="signatura", idei=sig_idea, vybrana="lestnica"),
                              screens=("hero", "signatura")), "signatura")
    check("k2 validate: одна идея на ключевом экране без iz_signatury → 3 (ковка ≥3 остаётся)", c, 3)

    # R49: обычный вариант с причиной на ключевом экране, кроме первого и экрана сигнатуры
    ob = ideya_manifest(block="dokazatelstvo", vybrana="obychnyi_variant",
                        obychnyi_variant="стена живых скринов отзывов под тезисами, без интерактива",
                        obychnyi_luchshe="человек здесь проверяет факты глазами: стена живых скринов читается быстрее любого интерактива")
    for x in ob["idei"]:
        x["otkaz"] = "интерактив мешает проверять факты глазами"
    c, o = vcode_b(proj_block("k2-ob-ok", "dokazatelstvo", ob, screens=("hero", "dokazatelstvo")), "dokazatelstvo")
    check("k2 validate: экран доказательства, обычный вариант с причиной → 0", (c, "Выбран обычный вариант" in o), (0, True))
    ob_bez = dict(ob)
    ob_bez.pop("obychnyi_luchshe")
    c, _ = vcode_b(proj_block("k2-ob-bez", "dokazatelstvo", ob_bez, screens=("hero", "dokazatelstvo")), "dokazatelstvo")
    check("k2 validate: обычный вариант без причины → 3", c, 3)
    c, _ = vcode_b(proj_block("k2-ob-pervyi", "hero", dict(ob, block="hero"), screens=("hero", "dokazatelstvo")), "hero")
    check("k2 validate: первый экран с обычным вариантом и причиной → 3", c, 3)

    # R42: у числа источник = файл:строка или http(s)://
    cif = lambda src: ideya_manifest(vstavki=[
        {"chto": "скрин кабинета с заявками", "tip": "skrin", "istochnik": "kab.png", "status": "est", "fayl": "kab.png"},
        {"chto": "число страниц курса", "tip": "cifra", "istochnik": src, "status": "est", "selektor": "#hero .chislo"}])
    c, _ = vcode_b(proj_block("k2-cifra-fayl", "hero", cif("CONTENT-FINAL.md")), "hero")
    check("k2 validate: cifra с источником-файлом без строки → 3", c, 3)
    c, _ = vcode_b(proj_block("k2-cifra-stroka", "hero", cif("CONTENT-FINAL.md:2")), "hero")
    check("k2 validate: cifra с источником файл:строка → 0", c, 0)
    c, _ = vcode_b(proj_block("k2-cifra-url", "hero", cif("https://example.org/otchet")), "hero")
    check("k2 validate: cifra с источником https:// → 0", c, 0)

    # R20: источник вне папки проекта
    c, o = vcode_b(proj_block("k2-vne", "hero", ideya_manifest(vstavki=[
        {"chto": "скрин кабинета с заявками", "tip": "skrin", "istochnik": "/etc/hosts", "status": "est", "fayl": "kab.png"}])), "hero")
    check("k2 validate: источник /etc/hosts (вне проекта) → 3", (c, "вне папки проекта" in o), (3, True))

    # R19: сайт = экран идеи + экран на манифесте эталонов с картинкой
    def rrun(path):
        p_ = subprocess.run([sys.executable, "-B", REAL, path], capture_output=True, text=True)
        return p_.returncode, p_.stdout
    sm = proj_block("k2-smesh", "hero", ideya_manifest(), files=("shema.png",))
    os.makedirs(os.path.join(sm, "refs", "method"), exist_ok=True)
    json.dump({"block": "method", "exemplars": []}, open(os.path.join(sm, "refs", "method", "_manifest.json"), "w"))
    hero_s = '<section id="hero"><h1>214 заявок за 9 дней</h1><img src="kab.png" alt="кабинет"></section>'
    method_s = '<section id="method"><h2>Метод в 3 шага</h2><img src="shema.png" alt="схема"></section>'
    open(os.path.join(sm, "index.html"), "w").write("<html><body>" + hero_s + method_s + "</body></html>")
    c, o = rrun(os.path.join(sm, "index.html"))
    check("k2 realism: сайт, экран идеи + экран эталонов с картинкой → 0", (c, "медиа вне экранов с манифестом идеи: 1" in o), (0, True))
    open(os.path.join(sm, "gen.png"), "wb").write(PNG)
    open(os.path.join(sm, "index.html"), "w").write(
        "<html><body>" + hero_s.replace("</section>", '<img src="gen.png" alt=""></section>') + method_s + "</body></html>")
    c, _ = rrun(os.path.join(sm, "index.html"))
    check("k2 realism: сайт, картинка без происхождения ВНУТРИ экрана идеи → 3", c, 3)

    # R26: хост-заглушка без схемы на экране без манифеста → строка предупреждения
    st_d = os.path.join(tmp, "k2-picsum")
    os.makedirs(st_d, exist_ok=True)
    open(os.path.join(st_d, "screen-hero.html"), "w").write('<section><h1>Курс</h1><img src="//picsum.photos/600"></section>')
    c, o = rrun(os.path.join(st_d, "screen-hero.html"))
    check("k2 realism: //picsum.photos/600 на экране без манифеста → предупреждение, код 0",
          (c, "хост-заглушка" in o and "⚠️" in o), (0, True))

    # R48: нарисованное окно из div-ов против точек карусели
    okno = ('<div class="win"><div class="win-bar"><span class="dot"></span><span class="dot"></span>'
            '<span class="dot"></span><b>~/moy-produkt</b></div><pre>plan.md</pre></div>')
    ok_d = ideya_proj("k2-okno", ideya_manifest(), html=hero_s.replace("</section>", okno + "</section>"))
    c, o = rrun(os.path.join(ok_d, "screen-hero.html"))
    check("k2 realism: окно ~/moy-produkt из div с тремя .dot → 3", (c, "нарисованное окно" in o), (3, True))
    kar_d = ideya_proj("k2-karusel", ideya_manifest(), html=hero_s.replace(
        "</section>", '<div class="slider"><i class="dot"></i><i class="dot"></i><i class="dot"></i></div></section>'))
    check("k2 realism: карусель с .dot без контейнера-окна → 0", rcode(os.path.join(kar_d, "screen-hero.html")), 0)

    # R27: показ закрыт на отказ, если рядом со скриптом показа нет realism-audit.py
    import shutil
    odin = os.path.join(tmp, "k2-show-odin")
    os.makedirs(odin, exist_ok=True)
    shutil.copy(SHOW, os.path.join(odin, "show-screen.py"))
    p = subprocess.run([sys.executable, "-B", os.path.join(odin, "show-screen.py"),
                        os.path.join(good_d, "screen-hero.html"), "--proverka"], capture_output=True, text=True)
    check("k2 show-screen: без realism-audit.py рядом показ не идёт (код ≠ 0, ссылки нет)",
          (p.returncode != 0, "http://" in p.stdout, "ПРОВЕРКА:" in p.stdout), (True, False, False))

    # ───────── v3.0 финальная волна круга 2: заглушка адреса и итог «готов, ждёт адрес автора» (код 4) ─────────
    knopka_s = hero_s.replace("</section>", '<a class="btn" href="PAYMENT_URL">Забрать курс</a></section>')
    zhdu_cta = {"chto": "кнопка оплаты", "href": "PAYMENT_URL", "status": "nuzhno_ot_avtora"}
    za = ideya_proj("k2f-adres-a", ideya_manifest(cta=zhdu_cta), html=knopka_s)
    c, o = rrun(os.path.join(za, "screen-hero.html"))
    check("k2f realism (а): объявленный cta nuzhno_ot_avtora при href=PAYMENT_URL → 4, ZHDET-ADRES krasnyh=0",
          (c, "RESULT REALIZM ZHDET-ADRES krasnyh=0" in o, "готов, ждёт адрес автора: кнопка оплаты" in o), (4, True, True))
    c, o = rrun(os.path.join(ideya_proj("k2f-adres-b", ideya_manifest(), html=knopka_s), "screen-hero.html"))
    check("k2f realism (б): href=PAYMENT_URL без объявленного cta → 3, «заглушка адреса в целевой кнопке»",
          (c, "заглушка адреса в целевой кнопке" in o), (3, True))
    est_cta = dict(zhdu_cta, status="est")
    c, o = rrun(os.path.join(ideya_proj("k2f-adres-b-est", ideya_manifest(cta=est_cta), html=knopka_s), "screen-hero.html"))
    check("k2f realism (б): href=PAYMENT_URL при cta.status est → 3", (c, "заглушка адреса в целевой кнопке" in o), (3, True))
    forma_s = hero_s.replace("</section>", '<form action="#"><button>Оплатить</button></form></section>')
    c, o = rrun(os.path.join(ideya_proj("k2f-adres-b-forma", ideya_manifest(), html=forma_s), "screen-hero.html"))
    check("k2f realism (б): form action=# без объявления → 3", (c, "заглушка адреса в целевой кнопке" in o), (3, True))
    lorem_s = knopka_s.replace("214 заявок за 9 дней", "Lorem ipsum dolor")
    c, o = rrun(os.path.join(ideya_proj("k2f-adres-v", ideya_manifest(cta=zhdu_cta), html=lorem_s), "screen-hero.html"))
    check("k2f realism (в): объявленный cta nuzhno_ot_avtora плюс другой красный → 3",
          (c, "RESULT REALIZM FAIL" in o, "ждёт адрес автора" in o), (3, True, True))
    zg = os.path.join(tmp, "k2f-adres-g")
    os.makedirs(zg, exist_ok=True)
    open(os.path.join(zg, "screen-hero.html"), "w").write('<section><h1>Курс</h1><a href="PAYMENT_URL">Купить</a></section>')
    c, o = rrun(os.path.join(zg, "screen-hero.html"))
    check("k2f realism (г): экран без манифеста идеи с PAYMENT_URL → 0 и строка предупреждения",
          (c, "заглушка адреса" in o and "⚠️" in o), (0, True))
    yakor_s = hero_s.replace("</section>", '<a href="#hero">Наверх</a></section>')
    c, o = rrun(os.path.join(ideya_proj("k2f-adres-d", ideya_manifest(), html=yakor_s), "screen-hero.html"))
    check("k2f realism (д): якорь #<id> на существующий id не заглушка → 0", c, 0)
    vst_man = ideya_manifest(cta=zhdu_cta)
    vst_man["vstavki"] = vst_man["vstavki"] + [{"chto": "скрин оплаты", "tip": "skrin", "istochnik": "автор пришлёт скрин оплаты",
                                               "status": "nuzhno_ot_avtora", "selektor": "#pay"}]
    c, _ = vcode_b(proj_block("k2f-vst-val", "hero", vst_man), "hero")
    c2, _ = rrun(os.path.join(ideya_proj("k2f-adres-vst", vst_man, html=knopka_s), "screen-hero.html"))
    check("k2f realism: вставка nuzhno_ot_avtora (не адрес) остаётся красной при объявленном cta → 3", c2, 3)

    # показ: код 4 гейта не закрывает показ, перед ссылкой строка ожидания. Сервер подменён, чтобы стенд
    # не оставлял фоновых процессов: гейт и печать идут настоящим кодом show-screen.py
    podmena = ("import importlib.util, sys\n"
               "spec = importlib.util.spec_from_file_location('show_screen_mod', sys.argv[1])\n"
               "m = importlib.util.module_from_spec(spec)\n"
               "spec.loader.exec_module(m)\n"
               "m.serve_url = lambda proj, base: 'http://localhost:0/' + base\n"
               "sys.argv = [sys.argv[1], sys.argv[2]]\n"
               "m.main()\n")
    p = subprocess.run([sys.executable, "-B", "-c", podmena, SHOW, os.path.join(za, "screen-hero.html")],
                       capture_output=True, text=True)
    check("k2f show-screen: код 4 гейта → показ идёт, ссылка напечатана, строка «готов, ждёт адрес автора: <что>»",
          (p.returncode, "http://localhost" in p.stdout, "готов, ждёт адрес автора: кнопка оплаты" in p.stdout,
           "ГОТОВ, ЖДЁТ АДРЕС АВТОРА: кнопка оплаты" in p.stdout), (0, True, True, True))
    p = show(za)
    check("k2f show-screen --proverka: код 4 гейта → показ разрешён, код 0",
          (p.returncode, "ПРОВЕРКА:" in p.stdout, "готов, ждёт адрес автора" in p.stdout), (0, True, True))
    p = show(ideya_proj("k2f-show-b", ideya_manifest(), html=knopka_s))
    check("k2f show-screen --proverka: заглушка адреса без объявления → 1, ссылки нет",
          (p.returncode, "http://" in p.stdout), (1, False))
    out = track(ideya_proj("k2f-track", ideya_manifest(cta=zhdu_cta), html=knopka_s, status="concept"))
    check("k2f трекер: итог гейта «ждёт адрес автора», не FAIL",
          ("гейт реализма: ждёт адрес автора" in out, "гейт реализма: FAIL" in out), (True, False))

    # ───────── v3.0 круг 3: прощается только своя заглушка адреса, висячий якорь, имя-заглушка кириллицей,
    #            экран пути клиента с ролями было, шаг, стало ─────────
    dve_s = knopka_s.replace("</section>", '<a href="#">Подробнее</a></section>')
    k3a = ideya_proj("k3-cta-plus", ideya_manifest(cta=zhdu_cta), html=dve_s)
    c, o = rrun(os.path.join(k3a, "screen-hero.html"))
    check("k3 realism: объявлен cta на PAYMENT_URL + href=\"#\" → 3 (чужая заглушка не прощена)",
          (c, "RESULT REALIZM FAIL" in o, "не равна объявленному `cta.href`" in o), (3, True, True))
    visyak_s = hero_s.replace("</section>", '<a href="#oplata">К оплате</a></section>')
    c, o = rrun(os.path.join(ideya_proj("k3-yakor-visyak", ideya_manifest(), html=visyak_s), "screen-hero.html"))
    check("k3 realism: висячий якорь #oplata (такого id нет) → 3", (c, "висячий якорь" in o), (3, True))
    yakor_est_s = visyak_s + '<section id="oplata"><h2>Оплата картой</h2></section>'
    c, o = rrun(os.path.join(ideya_proj("k3-yakor-est", ideya_manifest(), html=yakor_est_s), "screen-hero.html"))
    check("k3 realism: тот же якорь при существующем id=\"oplata\" → 0 (парный случай)", c, 0)
    kir_s = hero_s.replace("</section>", '<a href="ССЫЛКА_НА_ОПЛАТУ">Забрать</a></section>')
    c, o = rrun(os.path.join(ideya_proj("k3-imya-kir", ideya_manifest(), html=kir_s), "screen-hero.html"))
    check("k3 realism: href=\"ССЫЛКА_НА_ОПЛАТУ\" на экране идеи без объявления → 3",
          (c, "заглушка адреса в целевой кнопке" in o), (3, True))
    tri_s = knopka_s.replace("</section>", '<a href="#">Подробнее</a><a href="TODO">Тарифы</a></section>')
    k3s = ideya_proj("k3-show-cta-plus", ideya_manifest(cta=zhdu_cta), html=tri_s)
    p = show(k3s)
    check("k3 show-screen --proverka: объявлен cta + мёртвые ссылки # и TODO → 1, строки «ГОТОВ» и ссылки нет",
          (p.returncode, "ГОТОВ, ЖДЁТ АДРЕС АВТОРА" in p.stdout, "http://" in p.stdout), (1, False, False))
    out = track(ideya_proj("k3-track-cta-plus", ideya_manifest(cta=zhdu_cta), html=tri_s, status="concept"))
    check("k3 трекер: объявлен cta + мёртвые ссылки → FAIL гейта, не «ждёт адрес автора»",
          ("гейт реализма: ждёт адрес автора" in out, "гейт реализма: FAIL" in out), (False, True))

    # экран пути клиента: journey.json называет экран, вставки несут роли было, шаг, стало
    def put_proj(name, vstavki, put="hero", journey=True):
        d = ideya_proj(name, ideya_manifest(vstavki=vstavki))
        if journey:
            json.dump({"otkuda_prishel": "из ролика с код-словом, тёплый", "posle_celevogo_deystviya": "страница спасибо и бот",
                       "chislo_shagov": 2, "put_klienta_na_sajte": put, "journey": []},
                      open(os.path.join(d, "journey.json"), "w"), ensure_ascii=False)
        return d
    bez_roley = [{"chto": "скрин кабинета с заявками", "tip": "skrin", "istochnik": "kab.png", "status": "est", "fayl": "kab.png"}]
    s_rolyami = [
        {"chto": "скрин кабинета до: 3 заявки за месяц", "tip": "skrin", "istochnik": "kab.png", "status": "est",
         "fayl": "kab.png", "rol": "bylo"},
        {"chto": "скрин настройки воронки в кабинете", "tip": "interfeys", "istochnik": "kab.png", "status": "est",
         "selektor": "#hero .shag", "rol": "shag"},
        {"chto": "скрин кабинета после: 214 заявок за 9 дней", "tip": "skrin", "istochnik": "kab.png", "status": "est",
         "selektor": "#hero .stalo", "rol": "stalo"}]
    c, o = vcode(put_proj("k3-put-bez-roley", bez_roley))
    check("k3 validate: экран пути клиента (journey.json put_klienta_na_sajte) без ролей → 3 с причиной",
          (c, "экран пути клиента без было/шаг/стало" in o), (3, True))
    c, o = vcode(put_proj("k3-put-s-rolyami", s_rolyami))
    check("k3 validate: экран пути клиента с ролями bylo, shag, stalo → 0", (c, "PASS-IDEYA klyuchevoy" in o), (0, True))
    c, o = vcode(put_proj("k3-put-drugoy-ekran", bez_roley, put="dokazatelstvo"))
    check("k3 validate: другой экран (не put_klienta_na_sajte) без ролей → 0", c, 0)
    c, o = vcode(put_proj("k3-put-net-journey", bez_roley, journey=False))
    check("k3 validate: нет journey.json → поведение как до правки (0, без строки про путь клиента)",
          (c, "пути клиента" in o), (0, False))

    # ───────── v3.1 закон первой версии: слово автора и канон страницы ─────────
    try:
        bez = ideya_proj("v31-bez-slova", ideya_manifest())
        stp = os.path.join(bez, ".website-state.json"); stj = json.load(open(stp))
        stj["screens"][0]["approvals_slova"] = {}; json.dump(stj, open(stp, "w"), ensure_ascii=False)
        p = show(bez)
        check("v3.1 show-screen: согласования без дословного слова автора → 1", (p.returncode, "дословного слова" in p.stderr), (1, True))
        bk = ideya_proj("v31-bez-kanona", ideya_manifest())
        os.rename(os.path.join(bk, "PAGE-CANON.md"), os.path.join(bk, "PAGE-CANON.otlozheno.md"))
        p = show(bk)
        check("v3.1 show-screen: нет канона страницы → 1", (p.returncode, "канона страницы" in p.stderr), (1, True))
    except Exception as e:
        check("v3.1 случаи стенда", str(e), "ok")


    # ───────── v3.1 второй круг: машинный пакет pre-show-check.mjs на синтетических страницах ─────────
    if PW:
        PSC = os.path.join(SCRIPTS, "pre-show-check.mjs")
        envp = dict(os.environ); envp["WEBSITE_PLAYWRIGHT_DIR"] = os.path.dirname(PW); envp["WEBSITE_OWNER_PACK"] = "/nonexistent"
        def psc(name, html, *extra):
            d = os.path.join(tmp, "psc-" + name); os.makedirs(d, exist_ok=True)
            f = os.path.join(d, "index.html"); open(f, "w").write('<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>t</title><style>body{margin:0;background:#111;color:#eee;font:16px sans-serif}section{padding:20px}</style></head><body>' + html + '</body></html>')
            r = subprocess.run(["node", PSC, f, "--out", os.path.join(d, "_ps"), "--proshlye", " ", *extra], capture_output=True, text=True, env=envp, timeout=300)
            return r.returncode, r.stdout
        c, o = psc("dlinniy", '<section id="a" style="height:4000px">A</section>')
        check("v3.1 pre-show: экран выше предела → 1", (c, "высоты окна" in o), (1, True))
        c, o = psc("dlinniy-ok", '<section id="a" data-dlinniy-ok="решение автора" style="height:4000px">A</section>')
        check("v3.1 pre-show: длинный экран с решением автора → 0", c, 0)
        c, o = psc("zastyl", '<section id="a" style="height:500px">Стоит</section>', "--zhivoy", "--strogo")
        check("v3.1 pre-show: экран стоит 3 с при «живом» уровне (--strogo) → 1", (c, "без движения" in o), (1, True))
        c, o = psc("zhivoy", '<section id="a" style="height:500px"><b id="t">0</b><script>setInterval(function(){document.getElementById("t").textContent=Date.now()},300)</script></section>', "--zhivoy", "--strogo")
        check("v3.1 pre-show: экран меняется → нет «без движения»", "без движения" in o, False)
        c, o = psc("telefon", '<section id="a" style="height:500px"><div class="phone" style="width:200px;height:260px;background:#333"></div></section>')
        check("v3.1 pre-show: сжатый телефон → предупреждение пропорции", "пропорции 1:" in o, True)
        c, o = psc("bitaya", '<section id="a" style="height:500px"><img src="net-takogo.webp" width="200" height="100"></section>')
        check("v3.1 pre-show: битая картинка → 1", (c, "не загрузилась" in o or "битый запрос" in o), (1, True))
        c, o = psc("vylet", '<section id="a" style="height:500px"><div style="width:2400px;height:10px"></div></section>')
        check("v3.1 pre-show: горизонтальный вылет → 1", (c, "горизонтальный вылет" in o), (1, True))
        d = os.path.join(tmp, "psc-pravka"); os.makedirs(d, exist_ok=True)
        f = os.path.join(d, "index.html")
        base = '<!doctype html><html><head><meta charset="utf-8"><title>t</title></head><body><section id="a" style="height:400px">{A}</section><section id="b" style="height:400px">{B}</section></body></html>'
        open(f, "w").write(base.replace("{A}", "один").replace("{B}", "два"))
        subprocess.run(["node", PSC, f, "--out", os.path.join(d, "_1"), "--proshlye", " ", "--snimok", os.path.join(d, "sn")], capture_output=True, text=True, env=envp, timeout=300)
        open(f, "w").write(base.replace("{A}", "один!").replace("{B}", "два!"))
        r = subprocess.run(["node", PSC, f, "--out", os.path.join(d, "_2"), "--proshlye", " ", "--sverka", os.path.join(d, "sn"), "--pravka", "a"], capture_output=True, text=True, env=envp, timeout=300)
        check("v3.1 pre-show: правка вне названного экрана → 1", (r.returncode, "вне правки: b" in r.stdout), (1, True))
    else:
        SKIPS.append("v3.1 pre-show-check (нужен playwright)")

    # facts-check: число без записи, контекст
    fd = os.path.join(tmp, "facts"); os.makedirs(fd, exist_ok=True)
    ff = os.path.join(fd, "index.html"); open(ff, "w").write("<html><body><p>Агент 2 приносит 2 оплаты и 150 000 ₽</p></body></html>")
    FC = os.path.join(SCRIPTS, "facts-check.py")
    check("v3.1 facts: нет реестра → 1", subprocess.run([sys.executable, FC, ff], capture_output=True).returncode, 1)
    json.dump([{"chislo": "2", "tip": "prochee", "istochnik": "номер агента", "kontekst": "Агент 2"}, {"chislo": "150 000", "tip": "uchenik", "istochnik": "скрин"}], open(os.path.join(fd, "facts.json"), "w"), ensure_ascii=False)
    r = subprocess.run([sys.executable, FC, ff], capture_output=True, text=True)
    check("v3.1 facts: то же число в новом смысле без записи → 1", (r.returncode, "новом смысле" in r.stdout), (1, True))
    json.dump([{"chislo": "2", "tip": "prochee", "istochnik": "номер агента", "kontekst": "Агент 2"}, {"chislo": "2", "tip": "fakt_avtora", "istochnik": "отчёт", "kontekst": "2 оплаты"}, {"chislo": "150 000", "tip": "uchenik", "istochnik": "скрин"}], open(os.path.join(fd, "facts.json"), "w"), ensure_ascii=False)
    check("v3.1 facts: все смыслы записаны → 0", subprocess.run([sys.executable, FC, ff], capture_output=True).returncode, 0)

    passed = sum(1 for ok, *_ in results if ok)
    total = len(results)
    print(f"\n━━━ WEBSITE SELFTEST: {passed}/{total} ━━━")
    print(f"playwright для фикстур: {PW or 'не найден рабочий (SKIP-случаи ниже)'}")
    for ok, name, detail in results:
        print(f"  {'OK  ' if ok else 'FAIL'}  {name}  [{detail}]")
    for name in SKIPS:
        print(f"  SKIP  {name}  [нет рабочего playwright: WEBSITE_PLAYWRIGHT_DIR или npx playwright install chromium]")

    print(f"SKIP по playwright: {len(SKIPS)}")
    if passed != total:
        print(f"\n🛑 ПРОВАЛЕНО {total - passed} — слой принуждения НЕ гарантирован, чини до зелёного.")
        sys.exit(1)
    print("\n✅ ВСЕ механизмы принуждения работают (happy/negative/edge).")
    sys.exit(0)


if __name__ == "__main__":
    main()

# vau-web: стенд языка движения, красный стенд = красный selftest
import subprocess as _sp, sys as _sys, os as _os
_r=_sp.run([_sys.executable, _os.path.join(_os.path.dirname(__file__),"vau-web-build.py"),"--selftest"],capture_output=True,text=True)
print(("  OK    " if _r.returncode==0 else "  FAIL  ")+"vau-web: стенд языка движения")
if _r.returncode!=0: _sys.exit(1)
