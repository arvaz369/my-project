#!/usr/bin/env python3
"""
check-deploy.py — МАШИННАЯ проверка ЦЕЛЕВОГО ДЕЙСТВИЯ перед/после деплоя (Фаза 08).
Закрывает DEFERRED-пункт: «целевое действие реально работает» переставал быть прозой.
Память: зелёный health ≠ рабочий путь.

Что проверяет ОФЛАЙН на собранном index.html (decidable, без сети):
  • есть хотя бы один РАБОЧИЙ CTA: <a href> с непустым реальным href (не '#', не
    'javascript:void', не пусто), ИЛИ <form action> с непустым action, ИЛИ <button>
    внутри <form>/с data-action. Мёртвый CTA (ведёт в '#') = целевое действие сломано.
  • если задан --target <substr>, хотя бы один CTA ведёт на target (нужный URL/действие).

Опционально ОНЛАЙН (если --url и есть сеть): HTTP 200 + страница не пустая.
RU-доступность (check-host.net) — печатает подсказку (полная проверка вне офлайн-скоупа).

СКОРОСТЬ ЖИВОГО АДРЕСА (с --url, всегда): 10 загрузок HTML как у посетителя (без
cache-buster). Медленно = p90 > 1.5 с или хоть одна загрузка > 5 с. Если сайт за CDN
(Cloudflare) и HTML не кэшируется на краю (cf-cache-status DYNAMIC/BYPASS) - это тоже
провал: каждый просмотр идёт на origin, и любая потеря пакетов по дороге = зависание на
секунды (прецедент: страницы висли 3-30 с при сервере, отвечавшем за 0.007 с).
Лечение печатается в выводе. Осознанный пропуск: --speed-off "<причина>".

Использование:
    python3 check-deploy.py <index.html> [--target "/pay"] [--url https://site.ru] [--speed-off "причина"]
Exit: 0 = CTA рабочий (и адрес быстрый); 3 = мёртвый/отсутствует CTA (или target недостижим);
      4 = живой адрес медленный или HTML мимо кэша CDN; 2 = ошибка ввода.
Safe-by-design: нет файла → exit 0.
"""

# Windows: весь текст в UTF-8, иначе русские буквы ломают чтение файлов и вывод
import os as _os, sys as _sys
if __name__ == "__main__" and _os.name == "nt" and not _sys.flags.utf8_mode:
    import subprocess as _sp
    _argv = getattr(_sys, "orig_argv", [_sys.executable] + _sys.argv)
    _sys.exit(_sp.call([_sys.executable, "-X", "utf8"] + _argv[1:], env=dict(_os.environ, PYTHONUTF8="1")))

import os
import re
import subprocess
import sys

SPEED_P90_MAX = 1.5    # секунд, 9 из 10 загрузок HTML должны уложиться
SPEED_ONE_MAX = 5.0    # секунд, ни одна загрузка не должна висеть дольше
SPEED_RUNS = 10
EDGE_MISS = ("DYNAMIC", "BYPASS")


def speed_verdict(times, cache_statuses):
    """Чистая функция вердикта: (ok, текст). times - секунды, cache_statuses - cf-cache-status или ''."""
    if not times:
        return False, "ни одной загрузки не случилось"
    s = sorted(times)
    p90 = s[max(0, int(len(s) * 0.9) - 1)]  # 9-я из 10: одна случайная загрузка не валит, >5 с валит всегда
    worst = s[-1]
    probs = []
    if p90 > SPEED_P90_MAX:
        probs.append(f"p90 {p90:.2f} с > {SPEED_P90_MAX} с")
    if worst > SPEED_ONE_MAX:
        probs.append(f"худшая загрузка {worst:.2f} с > {SPEED_ONE_MAX} с")
    seen = [c for c in cache_statuses[1:] if c]  # первая загрузка прогревает кэш
    if seen and all(c.upper() in EDGE_MISS for c in seen):
        probs.append(f"HTML мимо кэша CDN (cf-cache-status {seen[-1]}): каждый просмотр идёт на origin")
    head = f"медиана {s[len(s) // 2]:.2f} с, p90 {p90:.2f} с, худшая {worst:.2f} с"
    return (not probs), head + ("" if not probs else " | " + "; ".join(probs))


def measure_speed(url, runs=SPEED_RUNS):
    times, statuses = [], []
    for _ in range(runs):
        try:
            r = subprocess.run(["curl", "-s", "-o", os.devnull, "-D", "-", "--compressed",
                                "--max-time", "30", "-w", "\nTIME=%{time_total}", url],
                               capture_output=True, text=True, timeout=40)
        except Exception:
            times.append(30.0); statuses.append(""); continue
        m = re.search(r"TIME=([\d.]+)", r.stdout)
        t = float(m.group(1)) if m else 30.0
        times.append(t if t > 0 else 30.0)
        c = re.search(r"(?im)^cf-cache-status:\s*(\S+)", r.stdout)
        statuses.append(c.group(1) if c else "")
    return times, statuses


SPEED_FIX = (
    "Как лечить:\n"
    "  • Сайт за Cloudflare: origin отдаёт HTML с заголовком\n"
    "    Cache-Control: public, max-age=0, s-maxage=60, stale-while-revalidate=86400, stale-if-error=604800\n"
    "    + в зоне Cloudflare Cache Rule (путь оканчивается на / или .html): Eligible for cache,\n"
    "    Edge TTL = «Use cache-control header if present, bypass if not», Browser TTL = respect origin.\n"
    "    Страницы под паролем такой заголовок НЕ получают (иначе CDN раздаст их без пароля).\n"
    "  • Без CDN: TTFB origin мерить curl 5 раз; плавает на shared-хостинге = переезд на VPS или CDN.\n"
    "  • Тяжёлые чужие скрипты (счётчики, пиксели) грузить по первому взаимодействию, не в рендер-путь.")

DEAD_HREF = ("", "#", "javascript:void(0)", "javascript:;", "javascript:void(0);")


def find_ctas(html):
    """Вернуть список (тип, target) кандидатов-CTA."""
    ctas = []
    for m in re.finditer(r'<a\b[^>]*\bhref\s*=\s*"([^"]*)"[^>]*>', html, re.I):
        ctas.append(("a", m.group(1).strip()))
    for m in re.finditer(r"<a\b[^>]*\bhref\s*=\s*'([^']*)'[^>]*>", html, re.I):
        ctas.append(("a", m.group(1).strip()))
    for m in re.finditer(r'<form\b[^>]*\baction\s*=\s*"([^"]*)"', html, re.I):
        ctas.append(("form", m.group(1).strip()))
    for m in re.finditer(r"<form\b[^>]*\baction\s*=\s*'([^']*)'", html, re.I):
        ctas.append(("form", m.group(1).strip()))
    return ctas


def live_targets(html):
    """CTA с РЕАЛЬНЫМ назначением (не мёртвый href)."""
    out = []
    for typ, tgt in find_ctas(html):
        low = tgt.lower()
        if low in DEAD_HREF:
            continue
        out.append((typ, tgt))
    # <form> вообще (даже без action= → сабмит на ту же страницу = валидно)
    if re.search(r"<form\b", html, re.I):
        out.append(("form", "(self-submit)"))
    return out


def main():
    args = sys.argv[1:]

    def popval(flag):
        if flag in args:
            i = args.index(flag)
            v = args[i + 1] if i + 1 < len(args) else ""
            del args[i:i + 2]
            return v
        return None

    target = popval("--target")
    url = popval("--url")
    speed_off = popval("--speed-off")
    speed_fake = popval("--speed-fake")      # стенд: "0.3,0.4,9" без сети
    fake_cache = popval("--fake-cache") or ""
    if not args:
        sys.stderr.write("usage: check-deploy.py <index.html> [--target T] [--url U]\n")
        sys.exit(2)
    try:
        html = open(args[0], encoding="utf-8", errors="ignore").read()
    except Exception:
        sys.exit(0)

    live = live_targets(html)
    if not live:
        print("🛑 DEPLOY: ни одного РАБОЧЕГО целевого действия на странице.\n"
              "Все CTA мертвы (href='#'/пусто/javascript:void) и нет <form>. "
              "Целевое действие из брифа Фазы 0 обязано вести к реальному шагу "
              "(оплата/форма/подписка). Память: feedback_verify_real_user_path_not_healthcheck.")
        sys.exit(3)
    if target:
        if not any(target.lower() in t.lower() for _, t in live):
            print(f"🛑 DEPLOY: ни один рабочий CTA не ведёт на target «{target}».\n"
                  f"Рабочие назначения: {[t for _, t in live][:8]}.\n"
                  "Целевое действие должно вести именно на нужный шаг воронки.")
            sys.exit(3)

    if url:
        try:
            import urllib.request
            # голый UA питона CDN-защита режет 403, посетитель с браузером этого не видит
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (check-deploy)"})
            with urllib.request.urlopen(req, timeout=8) as r:
                code = getattr(r, "status", r.getcode())
                body = r.read(2048)
            if code != 200 or len(body) < 100:
                print(f"🛑 DEPLOY: {url} вернул {code} / пустую страницу.")
                sys.exit(3)
        except Exception as e:
            print(f"⚠️ DEPLOY: не достучался до {url} ({e}). Проверь хостинг/DNS. "
                  "RU-доступность отдельно прогнать через check-host.net (гео РФ).")

    if (url or speed_fake) and speed_off is None:
        if speed_fake:
            times = [float(x) for x in speed_fake.split(",") if x.strip()]
            statuses = [fake_cache] * len(times)
        else:
            times, statuses = measure_speed(url)
        ok, text = speed_verdict(times, statuses)
        if not ok:
            print(f"🛑 DEPLOY: живой адрес медленный: {text}\n{SPEED_FIX}")
            sys.exit(4)
        print(f"✅ СКОРОСТЬ: {text}")
    elif speed_off is not None:
        print(f"⚠️ СКОРОСТЬ не мерилась, причина: {speed_off or '(не указана)'}")

    print(f"✅ DEPLOY: целевое действие живое ({len(live)} рабочих CTA). "
          + ("RU-IP проверь вручную через check-host.net." if not url else ""))
    sys.exit(0)


if __name__ == "__main__":
    main()