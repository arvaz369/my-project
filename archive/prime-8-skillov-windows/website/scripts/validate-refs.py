#!/usr/bin/env python3
"""
ВАЛИДАТОР КАЧЕСТВА РЕФЕРЕНСОВ — считает ТОЛЬКО квалифицированные эталоны.

Зачем (автор): скилл брал 3-4 случайных сайта, не из нашей ниши, не
понимал их, и врал про охват «10 референсов» (с v3.0 эталоны экрана опция). Правила были, но
ПАССИВНЫЕ — машина не считала качество. Лечение: референс засчитывается, ТОЛЬКО
если он (а) живой URL, (б) скрин лежит на диске, (в) разобран — есть `why_works`
(почему работает, ≥60 симв), (г) обоснована релевантность нашей нише/типу
(`niche_relevant`, ≥20 симв), (д) верный тип/блок. Мусор-добивка без разбора НЕ
считается → подделать число нельзя. Не набрал target эталонов — обязан объявить
честный `shortfall` (сколько нашёл, где искал, почему мало), и ЭТО показывается
автору вместо вранья. «Не можешь найти — скажи, но не ври» (распоряжение автора).

Применение:
    python3 validate-refs.py <manifest.json> [--target N] [--block hero]
    # site-level:  refs/_manifest.json
    # поэкранный:  refs/<screen>/_manifest.json   (--block <тип блока>)

Манифест (расширение существующей схемы, обратносовместимо):
{
  "site_type": "expert-personal-brand-paid-course",   // site-level
  "block": "hero",                                      // поэкранный: тип блока
  "target": 10,
  "exemplars": [
    {"name":"Главный эталон жанра","url":"example-etalon.ru/training","type":"...","block":"hero",
     "screenshot":"miller-hero.png",
     "why_works":"≥60 симв: что именно в блоке работает и за счёт чего",
     "niche_relevant":"≥20 симв: почему это эталон ИМЕННО для нашей ниши/типа"}
  ],
  "shortfall": {"found":4,"target":10,"reason":"…","searched":["…","…"]}  // если <target
}

Exit: 0 = PASS (≥target квалифицированных ИЛИ честный shortfall);
      3 = FAIL (мусор/добивка: есть записи, но недобор и нет честного shortfall);
      0 = манифеста нет (это ловит другой гейт — тут не дублируем).
Печатает человекочитаемый отчёт в stdout + машинный итог последней строкой.

Закон 2 v3.0 (SKILL.md, блок «Четыре закона v3.0»): всё выше = старый режим эталонов. С v3.0 он
живёт только у доски 2b (её требует хук ревью, роль доски = белая зона и «что не повторять», не
планка) и у проектов, где автор сам включил `per_screen_refs: required`. Экран по умолчанию идёт
манифестом идеи ниже: поэкранные эталоны не обязательны и не образец.

РЕЖИМ МАНИФЕСТА ИДЕИ (v3.0, 05.10.2026). Слово автора: «референсы под каждый экран не нужно
прям обязательно делать ... ты можешь это придумать». Экран доказывается СВОЕЙ идеей, а не
десятью чужими сайтами. Включается ТОЛЬКО полем `mode` в поэкранном манифесте:
    нет поля `mode` (или "refs")   = старый режим эталонов, поведение байт в байт как до v3.0
    "ideya" | "ideya+refs"         = манифест идеи (только поэкранный: есть `block`, нет `site_type`)
Путь `refs/<экран>/_manifest.json` исторический: хуки требуют именно его, поэтому манифест
идеи живёт там же. Схема (полная, с примером: references/idea-forge.md):
{
  "mode": "ideya", "block": "hero", "yarus": "klyuchevoy" | "sluzhebnyi",
  "poverkhnost": "persuade",                       // необязательно; умолч. из .website-state.json, иначе persuade
  "zadacha_ekrana": "что экран должен сделать с человеком",
  "obychnyi_variant": "что здесь поставил бы типовой лендинг",
  "idei": [{"id","nazvanie","mehanika","chto_menyaet_dlya_cheloveka","svyaz_s_yadrom_offera",
            "test_dekora","cena_na_telefone","otkaz"(у невыбранных)}],
  "vybrana": "<id или nazvanie>", "pochemu": "...",
  "standartnyi_pattern": true, "test_dekora": "...",  // служебный ярус вместо идеи
  "vstavki": [{"chto","tip","istochnik","status","selektor"|"fayl"}],
  "exemplars": [...]                                  // необязательно, старые правила без цели 10
}
Круг 2 v3.0 (05.10.2026):
  `iz_signatury: "<id>"`   экран несёт сигнатуру сайта: одна идея с этим id, id обязан совпасть с
                           phases.4_signature.id в .website-state.json (решение автора со стопа Фазы 4
                           не переизбирается, ковка ≥3 идей здесь не нужна)
  `vybrana: "obychnyi_variant"` + `obychnyi_luchshe: "<причина>"`   на ключевом экране, кроме первого
                           и экрана сигнатуры, законно выбрать обычный вариант (ковка ≥3 идей остаётся)
  у вставки `tip: cifra` источник обязан быть <файл проекта>:<строка> или http(s)://
  источник-файл засчитывается только внутри папки проекта (абсолютный путь на диске не источник)
Круг 3 v3.0 (05.10.2026): экран пути клиента. Корень сайта = папка над refs/. Если там лежит
  journey.json и его `put_klienta_na_sajte` равен блоку манифеста, у вставок обязаны быть роли
  `rol` из bylo | shag | stalo, каждая хотя бы раз (человек видит свой путь «было → шаг → стало»
  на живых вставках, references/realism-standard.md раздел 5). Иначе код 3 «экран пути клиента
  без было/шаг/стало». Нет journey.json = проверка не идёт, поведение прежнее; journey.json не
  читается = строка предупреждения, код не меняется. У других экранов поле `rol` необязательно
Переключатель `per_screen_refs`: умолчание строкой в config.md скилла (optional), проект
переопределяет полем `per_screen_refs` в .website-state.json. required = идея без эталонов → 3.
Любая ошибка разбора ветки идеи = код 3 с причиной, без трассировки.
Итог: RESULT PASS-IDEYA <ярус> <идей>/<вставок> (0) | RESULT FAIL-IDEYA ... (3).
"""

# Windows: весь текст в UTF-8, иначе русские буквы ломают чтение файлов и вывод
import os as _os, sys as _sys
if __name__ == "__main__" and _os.name == "nt" and not _sys.flags.utf8_mode:
    import subprocess as _sp
    _argv = getattr(_sys, "orig_argv", [_sys.executable] + _sys.argv)
    _sys.exit(_sp.call([_sys.executable, "-X", "utf8"] + _argv[1:], env=dict(_os.environ, PYTHONUTF8="1")))

import json
import os
import sys

WHY_MIN = 60        # «почему работает» — реальный разбор, не «красиво»
REL_MIN = 20        # обоснование релевантности нише/типу
DEFAULT_TARGET = 10
SEARCHED_MIN = 4    # сколько мест поиска минимум для валидного shortfall
# Ключевые экраны — эталоны заведомо существуют у любого живого лендинга, поэтому
# «редкая ниша, не нашёл» тут = ложь. Shortfall на них допустим ТОЛЬКО при found≥6.
# (v3.0, закон 2: правило действует только в старом режиме эталонов, то есть в манифесте без поля
# `mode`: его пишет тот, кто сам выбрал эталоны под экран; по умолчанию экран идёт манифестом идеи
# с `mode: "ideya"` без эталонов, и это правило его не касается)
KEY_BLOCKS = {"hero", "offer", "pricing"}
KEY_SHORTFALL_MIN = 6


def _domain(s):
    """Грубо вытащить домен из строки места поиска (URL / «искал на site.com»).
    Возвращает нормализованный непустой токен-домен или '' если домена нет."""
    import re
    s = (str(s) or "").strip().lower()
    if not s:
        return ""
    # срезаем схему и путь
    s = re.sub(r'^[a-z]+://', '', s)
    # ищем доменоподобный токен (есть точка, латиница/цифры/дефис)
    m = re.search(r'([a-z0-9][a-z0-9.-]*\.[a-z]{2,})', s)
    if m:
        host = m.group(1).rstrip('/.')
        # отрезаем www.
        host = re.sub(r'^www\.', '', host)
        return host
    return ""


def qualify(ex, manifest_dir, want_block):
    """Вернуть (ok, reasons[]) — почему референс НЕ квалифицирован.

    want_block задан → ПЕР-ЭКРАННЫЙ режим (строгий: скрин на диске обязателен у
    КАЖДОГО образца + тип блока). want_block=None → режим доски (скрин не у каждого
    образца, т.к. наличие скринов в папке доски проверяет хук отдельно).
    Понимание/релевантность принимаются из новых полей why_works/niche_relevant
    ИЛИ из legacy-поля note (back-compat: доски до v1.6 несут разбор в note)."""
    bad = []
    per_screen = bool(want_block)
    if not (ex.get("url") or "").strip():
        bad.append("нет url")

    note = (ex.get("note") or "").strip()
    why = (ex.get("why_works") or "").strip() or note
    if len(why) < WHY_MIN:
        bad.append(f"разбор (why_works/note) < {WHY_MIN} симв (не понят)")
    rel = (ex.get("niche_relevant") or "").strip() or note
    if len(rel) < REL_MIN:
        bad.append(f"релевантность (niche_relevant/note) < {REL_MIN} симв (не доказана)")

    shot = (ex.get("screenshot") or "").strip()
    if shot:
        p = shot if os.path.isabs(shot) else os.path.join(manifest_dir, shot)
        if not os.path.exists(os.path.expanduser(p)):
            bad.append(f"скрин не найден на диске ({shot})")
    elif per_screen:
        bad.append("нет поля screenshot (поэкранный манифест: скрин обязателен у каждого образца)")
    # board-режим без поля screenshot — ок (скрины доски проверяет хук отдельно)

    if per_screen:
        b = (ex.get("block") or "").strip().lower()
        if b != want_block.lower():
            bad.append(f"block='{b or '—'}' ≠ '{want_block}' (не тот тип блока)")
    return (len(bad) == 0, bad)


# ───────────────────────── РЕЖИМ МАНИФЕСТА ИДЕИ (v3.0) ─────────────────────────
IDEYA_MODES = {"ideya", "ideya+refs"}
YARUSY = {"klyuchevoy", "sluzhebnyi"}
TIPY_VSTAVOK = {"skrin", "foto", "video", "cifra", "interfeys", "keys", "otzyv", "dokument", "logotip"}
STATUSY_VSTAVOK = {"est", "nuzhno_ot_avtora"}
POVERKHNOSTI = {"persuade", "read", "operate", "experience"}
MIN_IDEI_KLYUCH = 3          # стартовый порог ключевого яруса (калибровка пилотом: proverki/pilot-otchet.md)
POROG_SHODSTVA = 0.3         # доля общих основ (Жаккар); калибровка пилотом 05.10: разные идеи 0.03-0.11, близкий пересказ 0.40
MEH_MIN = 40                 # механика описана действием, а не словом «интерактив»
DEKOR_MIN = 25               # тест декора называет конкретную потерю
OBYCHNYI = "obychnyi_variant"  # значение `vybrana`, когда на ключевом экране выбран обычный вариант
OBYCH_LUCHSHE_MIN = 25       # причина «здесь обычный формат лучший» названа, а не отписка
PERVYE_EKRANY = {"hero", "first", "pervyi", "pervyi-ekran", "glavnyi", "glavnyi-ekran"}
POLE_MIN = 12                # прочие текстовые поля не пустышки
ROLI_PUTI = ("bylo", "shag", "stalo")  # круг 3: роли вставок экрана пути клиента (было → шаг → стало)
ZAGLUSHKA_RE = r"(заглушк|placeholder|lorem|todo|tbd|\{\{|<число|пока нет|придумать|xxx)"
STOP = {"который", "которая", "которые", "чтобы", "этого", "этот", "когда", "через", "после",
        "перед", "может", "можно", "будет", "свой", "своя", "свои", "человек", "экран", "экрана",
        "страниц", "сайта", "блок", "кнопк"}


class IdeyaError(Exception):
    pass


def _osnovy(text):
    """Значимые основы: слова от 4 букв, обрезанные до 5 знаков (грубая морфология RU/EN)."""
    import re
    out = set()
    for w in re.findall(r"[a-zа-яё0-9]+", str(text).lower()):
        if len(w) < 4:
            continue
        st = w[:5]
        if st in STOP or w in STOP:
            continue
        out.add(st)
    return out


def shodstvo(a, b):
    """Доля общих значимых основ двух описаний механики (Жаккар). 1.0 = одно и то же."""
    A, B = _osnovy(a), _osnovy(b)
    if not A or not B:
        return 0.0
    return len(A & B) / len(A | B)


def _str(d, key, minlen, where, errs):
    v = d.get(key)
    if not isinstance(v, str) or len(v.strip()) < minlen:
        errs.append(f"{where}: поле `{key}` пустое или короче {minlen} симв")
        return ""
    return v.strip()


def _proj_dir(manifest):
    """refs/<экран>/_manifest.json → папка проекта (две ступени вверх от папки манифеста)."""
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(manifest))))


def per_screen_refs_mode(proj):
    """optional | required. Умолчание: строка `per_screen_refs:` в config.md скилла (без внешних
    библиотек), переопределение: поле `per_screen_refs` в .website-state.json проекта."""
    import re
    mode = "optional"
    cfg = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config.md")
    try:
        for line in open(cfg, encoding="utf-8"):
            mm = re.match(r'\s*per_screen_refs:\s*"?([a-z_]+)"?', line)
            if mm:
                mode = mm.group(1)
                break
    except OSError:
        pass
    stp = os.path.join(proj, ".website-state.json")
    if os.path.exists(stp):
        try:
            st = json.load(open(stp, encoding="utf-8"))
            if isinstance(st, dict) and isinstance(st.get("per_screen_refs"), str):
                mode = st["per_screen_refs"].strip().lower()
        except Exception:
            raise IdeyaError(".website-state.json проекта нечитаем (нужен для per_screen_refs)")
    if mode not in ("optional", "required"):
        raise IdeyaError(f"per_screen_refs='{mode}': допустимо optional | required")
    return mode


CIFRA_ISTOCHNIK_RE = r"^(https?://[^\s/]+\.[^\s/]+\S*|[^\s:]+\.(?:md|txt|json|csv|html?):\d+)$"


def vnutri_proekta(path, proj):
    """Файл лежит внутри папки проекта (после раскрытия ~, .. и симлинков)."""
    try:
        rp, rproj = os.path.realpath(path), os.path.realpath(proj)
        return os.path.commonpath([rp, rproj]) == rproj
    except ValueError:
        return False


def istochnik_ok(src, proj):
    """Источник вставки резолвится: файл ПРОЕКТА, http(s)://, или
    <текстовый файл проекта>:<строка> (interview.md:14, CONTENT-FINAL.md:203; строка существует).
    Абсолютный, ~-путь или ../ за пределы папки проекта не засчитывается: «реальный пример» =
    материал проекта, а не любой файл диска."""
    import re
    src = str(src).strip()
    if not src:
        return False, "пустой источник"
    if re.match(r"https?://[^\s/]+\.[^\s/]+", src):
        return True, ""
    # v3.0 (пилот): строка любого текстового канона проекта, не только interview.md / blueprint.md
    mm = re.match(r"^([^\s:]+\.(?:md|txt|json|csv|html?)):(\d+)$", src)
    if mm:
        f = os.path.expanduser(mm.group(1))
        f = f if os.path.isabs(f) else os.path.join(proj, f)
        if not os.path.exists(f):
            return False, f"нет файла {mm.group(1)} в проекте"
        if not vnutri_proekta(f, proj):
            return False, f"файл {mm.group(1)} лежит вне папки проекта: источник вставки = материал проекта"
        n = sum(1 for _ in open(f, encoding="utf-8", errors="replace"))
        if not 1 <= int(mm.group(2)) <= n:
            return False, f"в {mm.group(1)} нет строки {mm.group(2)} (строк {n})"
        return True, ""
    p = os.path.expanduser(src)
    if not os.path.isabs(p):
        p = os.path.join(proj, p)
    if os.path.exists(p):
        if not vnutri_proekta(p, proj):
            return False, (f"источник «{src}» лежит вне папки проекта: положи файл в проект "
                           "(вставка обязана ехать вместе с сайтом) или дай http(s)://")
        return True, ""
    return False, f"источник «{src}» не резолвится (нет файла, не http(s)://, не <файл проекта>.md:N)"


def signatura_sajta(proj):
    """id выбранной автором сигнатуры из phases.4_signature (.website-state.json) или ''."""
    stp = os.path.join(proj, ".website-state.json")
    try:
        st = json.load(open(stp, encoding="utf-8")) if os.path.exists(stp) else {}
    except Exception:
        raise IdeyaError(".website-state.json проекта нечитаем (нужен для iz_signatury)")
    sig = ((st or {}).get("phases") or {}).get("4_signature") if isinstance(st, dict) else None
    return str((sig or {}).get("id") or "").strip().lower() if isinstance(sig, dict) else ""


def pervyi_ekran(block, proj):
    """Первый экран сайта: первый в screens[] блокнота или типовое имя (hero, pervyi-ekran ...)."""
    b = str(block).strip().lower()
    if b in PERVYE_EKRANY:
        return True
    try:
        st = json.load(open(os.path.join(proj, ".website-state.json"), encoding="utf-8"))
        scr = st.get("screens") or []
        return bool(scr) and str(scr[0].get("name") or "").strip().lower() == b
    except Exception:
        return False


def proverit_ideyu(idea, where, errs):
    _str(idea, "nazvanie", 3, where, errs)
    _str(idea, "mehanika", MEH_MIN, where, errs)
    _str(idea, "chto_menyaet_dlya_cheloveka", POLE_MIN, where, errs)
    _str(idea, "svyaz_s_yadrom_offera", POLE_MIN, where, errs)
    _str(idea, "test_dekora", DEKOR_MIN, where, errs)
    _str(idea, "cena_na_telefone", 4, where, errs)


def ideya_main(m, manifest, want_block):
    import re
    errs, warns = [], []
    mode = str(m.get("mode")).strip().lower()
    if mode == "refs":
        return None  # явный старый режим: дальше старый путь
    if mode not in IDEYA_MODES:
        raise IdeyaError(f"mode='{m.get('mode')}': допустимо refs | ideya | ideya+refs")
    if m.get("site_type") is not None or not str(m.get("block") or "").strip():
        raise IdeyaError("манифест идеи допустим ТОЛЬКО поэкранный (есть `block`, нет `site_type`); "
                         "доска жанра 2b остаётся манифестом эталонов")
    block = str(m["block"]).strip().lower()
    if want_block and block != str(want_block).strip().lower():
        errs.append(f"block='{block}' ≠ экрану '{want_block}'")
    proj = _proj_dir(manifest)
    psr = per_screen_refs_mode(proj)

    yarus = str(m.get("yarus") or "").strip().lower()
    if yarus not in YARUSY:
        raise IdeyaError(f"yarus='{m.get('yarus')}': допустимо klyuchevoy | sluzhebnyi")
    pov = str(m.get("poverkhnost") or "").strip().lower()
    if not pov:
        stp = os.path.join(proj, ".website-state.json")
        try:
            st = json.load(open(stp, encoding="utf-8")) if os.path.exists(stp) else {}
        except Exception:
            st = {}
        pov = str((st or {}).get("poverkhnost") or "persuade").strip().lower()
    if pov not in POVERKHNOSTI:
        raise IdeyaError(f"poverkhnost='{pov}': допустимо persuade | read | operate | experience")

    zad = _str(m, "zadacha_ekrana", POLE_MIN, "экран", errs)
    obych = _str(m, "obychnyi_variant", POLE_MIN, "экран", errs)

    idei = m.get("idei", [])
    if idei is None:
        idei = []
    if not isinstance(idei, list) or not all(isinstance(x, dict) for x in idei):
        raise IdeyaError("`idei` обязано быть списком объектов")
    n_idei = len(idei)

    def key_of(x):
        return str(x.get("id") or x.get("nazvanie") or "").strip().lower()

    iz_sig = str(m.get("iz_signatury") or "").strip().lower()
    vybran_obychnyi = str(m.get("vybrana") or "").strip().lower() == OBYCHNYI

    def proverit_vybor():
        vyb = str(m.get("vybrana") or "").strip().lower()
        keys = {key_of(x): x for x in idei}
        if vybran_obychnyi:
            # круг 2: на ключевом экране, кроме первого и экрана сигнатуры, обычный вариант законен с причиной
            if yarus != "klyuchevoy":
                errs.append("`vybrana: obychnyi_variant` только для ключевого яруса "
                            "(служебный экран берёт `standartnyi_pattern: true`)")
            if pervyi_ekran(block, proj):
                errs.append("первый экран не берёт обычный вариант: здесь идея обязательна (references/idea-forge.md)")
            if iz_sig:
                errs.append("экран сигнатуры сайта не берёт обычный вариант: он несёт выбранную автором идею")
            if len(str(m.get("obychnyi_luchshe") or "").strip()) < OBYCH_LUCHSHE_MIN:
                errs.append(f"выбран обычный вариант без причины: поле `obychnyi_luchshe` пустое или короче "
                            f"{OBYCH_LUCHSHE_MIN} симв (почему обычный формат здесь лучший)")
            for x in idei:
                if len(str(x.get("otkaz") or "").strip()) < 8:
                    errs.append(f"идея «{x.get('nazvanie') or x.get('id')}» не выбрана, но без `otkaz` (почему отброшена)")
            return None
        if not vyb or vyb not in keys:
            errs.append(f"`vybrana`='{m.get('vybrana')}' не из списка idei (id/nazvanie)")
            return None
        _str(m, "pochemu", POLE_MIN, "выбор", errs)
        for x in idei:
            if key_of(x) != vyb and len(str(x.get("otkaz") or "").strip()) < 8:
                errs.append(f"идея «{x.get('nazvanie') or x.get('id')}» не выбрана, но без `otkaz` (почему отброшена)")
        return keys[vyb]

    def razlichie(vybr):
        if vybr is not None and obych:
            sh = shodstvo(vybr.get("mehanika", ""), obych)
            if sh >= POROG_SHODSTVA:
                errs.append(f"выбранная механика совпадает с обычным вариантом (сходство {sh:.2f} ≥ {POROG_SHODSTVA}): "
                            "это типовой лендинг, а не идея")
        for i in range(len(idei)):
            for j in range(i + 1, len(idei)):
                sh = shodstvo(idei[i].get("mehanika", ""), idei[j].get("mehanika", ""))
                if sh >= POROG_SHODSTVA:
                    errs.append(f"идеи «{idei[i].get('nazvanie')}» и «{idei[j].get('nazvanie')}» = вариации одной "
                                f"механики (сходство {sh:.2f} ≥ {POROG_SHODSTVA})")

    if iz_sig:
        # круг 2: экран несёт сигнатуру сайта. Один источник истины = phases.4_signature (выбор автора)
        sig = signatura_sajta(proj)
        if not sig:
            errs.append("`iz_signatury` задан, а в .website-state.json нет phases.4_signature.id: "
                        "сигнатуру сначала выбирает автор на стопе Фазы 4 (helper в workflow/_phases-state.md)")
        elif sig != iz_sig:
            errs.append(f"`iz_signatury`='{iz_sig}' не совпадает с phases.4_signature.id='{sig}': "
                        "экран сигнатуры несёт идею, выбранную автором, а не новую")
        if str(m.get("vybrana") or "").strip().lower() != iz_sig:
            errs.append(f"на экране сигнатуры `vybrana` обязана быть равна `iz_signatury` ('{iz_sig}')")
        if n_idei < 1:
            errs.append("экран сигнатуры: в `idei` нужна сама идея-сигнатура с полями (перенос из idei-sajta.md)")
        for k, x in enumerate(idei):
            proverit_ideyu(x, f"идея {k + 1}", errs)
        vybr = proverit_vybor() if idei else None
        razlichie(vybr)
    elif yarus == "klyuchevoy":
        if n_idei < MIN_IDEI_KLYUCH:
            errs.append(f"ключевой ярус: идей {n_idei} < {MIN_IDEI_KLYUCH} (кузница: references/idea-forge.md)")
        for k, x in enumerate(idei):
            proverit_ideyu(x, f"идея {k + 1}", errs)
        vybr = proverit_vybor() if idei else None
        razlichie(vybr)
    else:
        std = m.get("standartnyi_pattern") is True
        if std:
            _str(m, "test_dekora", DEKOR_MIN, "служебный экран (standartnyi_pattern)", errs)
        elif n_idei >= 1:
            for k, x in enumerate(idei):
                proverit_ideyu(x, f"идея {k + 1}", errs)
            vybr = proverit_vybor() if n_idei > 1 else idei[0]
            razlichie(vybr)
        else:
            errs.append("служебный ярус: нужна одна идея ИЛИ standartnyi_pattern: true + test_dekora")

    vstavki = m.get("vstavki", [])
    if vstavki is None:
        vstavki = []
    if not isinstance(vstavki, list) or not all(isinstance(x, dict) for x in vstavki):
        raise IdeyaError("`vstavki` обязано быть списком объектов")
    for k, v in enumerate(vstavki):
        where = f"вставка {k + 1} «{v.get('chto', '?')}»"
        _str(v, "chto", 4, where, errs)
        tip = str(v.get("tip") or "").strip().lower()
        src = str(v.get("istochnik") or "").strip()
        if re.search(ZAGLUSHKA_RE, tip + " " + src + " " + str(v.get("chto") or ""), re.I):
            errs.append(f"{where}: заглушка вместо вставки (тип/источник/описание)")
        if tip not in TIPY_VSTAVOK:
            errs.append(f"{where}: tip='{tip}' не из {sorted(TIPY_VSTAVOK)}")
        stt = str(v.get("status") or "").strip().lower()
        if stt not in STATUSY_VSTAVOK:
            errs.append(f"{where}: status='{stt}' не из {sorted(STATUSY_VSTAVOK)}")
        if stt == "est":
            ok, why = istochnik_ok(src, proj)
            if not ok:
                errs.append(f"{where}: {why}")
            elif tip == "cifra" and not re.match(CIFRA_ISTOCHNIK_RE, src):
                errs.append(f"{where}: у числа источник обязан быть <файл проекта>:<строка> или http(s)://, "
                            f"а не файл целиком («{src}»): по строке число можно проверить, по файлу нет")
        elif not src:
            errs.append(f"{where}: нет `istochnik` (у кого и что именно запрошено)")
        if not (str(v.get("selektor") or "").strip() or str(v.get("fayl") or "").strip()):
            errs.append(f"{where}: нет `selektor` или `fayl` (не сопоставить с рендером)")
        rol = str(v.get("rol") or "").strip().lower()
        if rol and rol not in ROLI_PUTI:
            errs.append(f"{where}: rol='{rol}' не из {list(ROLI_PUTI)}")
    nesushchie = [v for v in vstavki if str(v.get("tip") or "").strip().lower() not in ("logotip", "")]
    if yarus == "klyuchevoy" and pov == "persuade" and not nesushchie:
        errs.append("ключевой экран продающей поверхности без вставки, несущей конкретику (логотипы не в счёт): "
                    "скрин, цифра с источником, кейс, отзыв, интерфейс (references/realism-standard.md)")

    # круг 3: экран пути клиента (journey.json в корне сайта называет его в put_klienta_na_sajte)
    # обязан нести вставки всех трёх ролей: было, шаг, стало
    put_ekran = False
    jp = os.path.join(proj, "journey.json")
    if os.path.exists(jp):
        try:
            jdoc = json.load(open(jp, encoding="utf-8"))
            pk = str(jdoc.get("put_klienta_na_sajte") or "").strip().lower() if isinstance(jdoc, dict) else ""
        except Exception:
            pk = ""
            warns.append("journey.json в корне сайта не читается: проверка ролей пути клиента (bylo, shag, stalo) не идёт")
        if pk and pk == block:
            put_ekran = True
            roli = {str(v.get("rol") or "").strip().lower() for v in vstavki}
            net_roley = [r for r in ROLI_PUTI if r not in roli]
            if net_roley:
                errs.append("экран пути клиента без было/шаг/стало: journey.json называет этот экран в "
                            f"`put_klienta_na_sajte`, а у вставок нет ролей {net_roley} (поле `rol` у vstavki[]: "
                            "bylo | shag | stalo, каждая хотя бы раз; references/realism-standard.md раздел 5)")

    exs = m.get("exemplars") or []
    if not isinstance(exs, list):
        raise IdeyaError("`exemplars` обязано быть списком")
    exs = [e for e in exs if isinstance(e, dict) and str(e.get("role", "exemplar")).lower() == "exemplar"]
    mdir = os.path.dirname(manifest) or "."
    nq = 0
    for e in exs:
        ok, reasons = qualify(e, mdir, block)
        if ok:
            nq += 1
        else:
            errs.append(f"эталон «{e.get('name', '?')}» не зачтён: {'; '.join(reasons)}")
    if psr == "required":
        if not exs:
            errs.append("per_screen_refs=required (проект): манифест идеи без эталонов не принимается")
        elif nq < DEFAULT_TARGET:
            warns.append(f"per_screen_refs=required: эталонов {nq}/{DEFAULT_TARGET}")
            errs.append(f"per_screen_refs=required: зачтено эталонов {nq} < {DEFAULT_TARGET}")

    n_v = len(vstavki)
    print(f"━━ Валидатор экрана · режим {mode} · экран='{block}' · ярус={yarus} · поверхность={pov} ━━")
    print(f"Задача экрана: {zad[:120]}")
    print(f"Идей: {n_idei} · вставок: {n_v} (несущих конкретику: {len(nesushchie)}) · эталонов: {nq} · per_screen_refs={psr}")
    if iz_sig:
        print(f"Экран сигнатуры сайта: идея «{iz_sig}» из phases.4_signature (выбор автора, не переизбирается)")
    if vybran_obychnyi:
        print(f"Выбран обычный вариант: {str(m.get('obychnyi_luchshe') or '')[:120]}")
    if put_ekran:
        print("Экран пути клиента (journey.json put_klienta_na_sajte): роли вставок было, шаг, стало проверены")
    for w in warns:
        print("  ⚠️  " + w)
    if errs:
        print("  ⛔ не принято:")
        for e in errs:
            print("     • " + e)
        print(f"RESULT FAIL-IDEYA {yarus} {n_idei}/{n_v}")
        return 3
    print(f"RESULT PASS-IDEYA {yarus} {n_idei}/{n_v}")
    return 0


def main():
    args = sys.argv[1:]
    if not args:
        print("usage: validate-refs.py <manifest.json> [--target N] [--block hero]")
        sys.exit(0)
    manifest = os.path.expanduser(args[0])
    target = None
    want_block = None
    for i, a in enumerate(args):
        if a == "--target" and i + 1 < len(args):
            target = int(args[i + 1])
        if a == "--block" and i + 1 < len(args):
            want_block = args[i + 1]

    if not os.path.exists(manifest):
        print(f"(манифеста нет: {manifest} — проверка качества пропущена, ловит другой гейт)")
        sys.exit(0)

    try:
        m = json.load(open(manifest, encoding="utf-8"))
    except Exception as e:
        print(f"FAIL: манифест не читается: {e}")
        print("RESULT FAIL 0/0")
        sys.exit(3)

    # v3.0: ветка манифеста идеи. Нет поля `mode` = старый путь ниже без изменений.
    if isinstance(m, dict) and "mode" in m:
        try:
            code = ideya_main(m, manifest, want_block)
        except IdeyaError as e:
            print(f"FAIL: манифест идеи: {e}")
            print("RESULT FAIL-IDEYA ? 0/0")
            sys.exit(3)
        except Exception as e:  # любая неожиданная форма = 3 с причиной, не трассировка
            print(f"FAIL: манифест идеи не разобран ({type(e).__name__}: {e})")
            print("RESULT FAIL-IDEYA ? 0/0")
            sys.exit(3)
        if code is not None:
            sys.exit(code)

    mdir = os.path.dirname(manifest) or "."
    if target is None:
        # та же логика дефолта, что у хука: явный target → board_target → min_exemplars → 10
        target = int(m.get("target") or m.get("board_target")
                     or m.get("min_exemplars") or DEFAULT_TARGET)
    if want_block is None:
        want_block = m.get("block")

    scope = m.get("block") or m.get("site_type") or "?"
    # только образцы (role==exemplar по умолчанию); методы-линзы (role:method) — не образцы
    exemplars = [e for e in (m.get("exemplars", []) or [])
                 if str(e.get("role", "exemplar")).lower() == "exemplar"]

    qualified, disq = [], []
    for ex in exemplars:
        ok, reasons = qualify(ex, mdir, want_block)
        (qualified if ok else disq).append((ex, reasons))

    nq = len(qualified)
    print(f"━━ Валидатор референсов · scope='{scope}' · цель={target} ━━")
    print(f"Квалифицировано: {nq}/{target}   ·   записей всего: {len(exemplars)}")
    if qualified:
        print("  ✅ зачтены:")
        for ex, _ in qualified:
            print(f"     • {ex.get('name','?')} — {ex.get('url','')}")
    if disq:
        print("  ⛔ НЕ зачтены (мусор/недоразбор):")
        for ex, reasons in disq:
            print(f"     • {ex.get('name','?')} — {'; '.join(reasons)}")

    if nq >= target:
        print(f"RESULT PASS {nq}/{target}")
        sys.exit(0)

    # недобор — проверяем честный shortfall
    sf = m.get("shortfall")
    if isinstance(sf, dict):
        reason = (sf.get("reason") or "").strip()
        searched = sf.get("searched") or []
        found = sf.get("found")
        problems = []
        if not reason:
            problems.append("нет reason")
        # searched: считаем УНИКАЛЬНЫЕ непустые домены, не сырые строки (4 копии одной
        # строки / 4 пустышки = не доказан реальный поиск, прежняя лазейка).
        if not isinstance(searched, list):
            problems.append(f"searched < {SEARCHED_MIN} мест (не доказан реальный поиск)")
        else:
            uniq_domains = {dom for dom in (_domain(s) for s in searched) if dom}
            if len(uniq_domains) < SEARCHED_MIN:
                problems.append(
                    f"searched < {SEARCHED_MIN} УНИКАЛЬНЫХ доменов "
                    f"(нашёл {len(uniq_domains)}: {', '.join(sorted(uniq_domains)) or '—'}) "
                    "— дубли/пустышки не считаются, не доказан реальный поиск")
        if found is not None and found != nq:
            problems.append(f"found={found} ≠ реально квалифицировано {nq} (несходится)")
        # Ключевой экран (hero/offer/pricing): эталоны заведомо есть → shortfall с
        # found<KEY_SHORTFALL_MIN = ложь, запрещаем независимо от честности оформления.
        scope_block = (want_block or m.get("block") or "").strip().lower()
        if scope_block in KEY_BLOCKS and nq < KEY_SHORTFALL_MIN:
            problems.append(
                f"экран '{scope_block}' — КЛЮЧЕВОЙ: эталоны hero/offer/pricing есть у "
                f"любого лендинга, shortfall при found={nq}<{KEY_SHORTFALL_MIN} не принимается "
                f"(добери минимум {KEY_SHORTFALL_MIN})")
        if not problems:
            print(f"⚠️  SHORTFALL принят: нашёл {nq}/{target} эталонов, объявлено честно.")
            print(f"     причина: {reason}")
            print(f"     искал в: {', '.join(map(str, searched))}")
            print(f"RESULT PASS-SHORTFALL {nq}/{target}")
            sys.exit(0)
        print("  ⛔ shortfall НЕвалиден: " + "; ".join(problems))

    print(
        f"\n🛑 FAIL: квалифицировано {nq}/{target}, честного shortfall нет.\n"
        "   Это и есть «3-4 случайных сайта + враньё про охват». Варианты:\n"
        "   (1) добрать до цели РЕАЛЬНЫЕ эталоны нашей ниши/типа (скрин на диск + "
        "why_works ≥60 + niche_relevant), либо\n"
        "   (2) объявить честный shortfall {found,reason,searched[≥4]} — где искал и "
        "почему эталонов меньше. Врать (падить мусором) нельзя.\n"
        "   (v3.0: эталоны под экран не обязательны и не образец. Экран можно доказать своей идеей: манифест\n"
        "   с полем mode: ideya, схема в references/idea-forge.md. Цель этого режима действует только для\n"
        "   манифеста эталонов без поля mode и для доски 2b.)"
    )
    print(f"RESULT FAIL {nq}/{target}")
    sys.exit(3)


if __name__ == "__main__":
    main()