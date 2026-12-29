#!/usr/bin/env python3
"""
realism-audit.py - ГЕЙТ РЕАЛИЗМА рендера экрана или сайта (скилл website v3.0, 05.10.2026).

Зачем. Слово автора 05.10.2026: «Самое важное: реализм, реалистичность, наглядность вставки
... конкретика путь клиента». Идея экрана придумывается, а вставки только живые: настоящий
скрин, фото, цифра с источником, интерфейс с хромом, отзыв, документ. Гейт судит не вкус, а
ПРИСУТСТВИЕ и ПРОИСХОЖДЕНИЕ вставок по манифесту идеи экрана (refs/<экран>/_manifest.json,
схема в references/idea-forge.md, правила в references/realism-standard.md).

Что проверяет:
  (а) происхождение: каждый img / video / source / background-image во встроенном style
      сопоставлен вставке манифеста (по `fayl` или `selektor`) с резолвящимся источником,
      и каждая вставка со статусом `est` найдена в рендере
  (б) присутствие: ключевой экран продающей поверхности без вставки, несущей конкретику
      (любой тип кроме logotip), = красный
  (в) мусор: текст-заглушка (lorem, «Your Name», {{, TODO, <число), хосты-заглушки в
      src/href/srcset (placehold, picsum, dummyimage, placeholder как хост), битый src,
      нарисованный корпус техники по именам классов (notch, iphone, macbook, device-frame ...), запрещён.
      Атрибут placeholder= у полей форм НЕ трогается: это подсказка ввода, а не заглушка.
      Хост-заглушка ловится и без схемы (//picsum.photos/600). Нарисованное окно ловится
      по структуре: контейнер с классом win/window/term/terminal/titlebar/browser-bar/chrome,
      внутри которого три и более элемента dot/light/circle и нет img/video (окно из div-ов
      вокруг выдуманного содержимого); одиночные точки карусели не трогаются
  (г) нужно от автора. Вставка со статусом `nuzhno_ot_avtora` на показе = красный: без
      живой вставки экрана нет. Адрес целевого действия судится отдельно:
      - заглушка адреса = `href` ссылки или `action` формы внутри экрана идеи: пусто, `#`,
        `javascript:...`, имя-заглушка (заглавными латиницей или кириллицей: PAYMENT_URL,
        ССЫЛКА_НА_ОПЛАТУ; в угловых или квадратных скобках: <PAYMENT_URL>, [ссылка]), `{{`,
        example.com, TODO
      - якорь `#<id>` на существующий в документе `id` (или `name`) заглушкой не считается.
        Висячий якорь (цели в документе нет) = заглушка адреса. На экране-одиночке
        (screen-<имя>.html) якорь на соседний экран сайта, у которого есть папка манифеста
        refs/<id>/, не висячий: цель живёт в соседнем экране, на index.html он сверяется
        с настоящими id
      - заглушка есть, а `cta` в манифесте не объявлен или объявлен со статусом `est` =
        красный «заглушка адреса в целевой кнопке»
      - `cta` объявлен со статусом `nuzhno_ot_avtora` = ожидание, но прощается ТОЛЬКО своя
        заглушка: адрес, равный `cta.href`. У `cta` нет поля `href` = прощается только
        имя-заглушка. Любая другая заглушка адреса экрана (`#`, TODO, висячий якорь)
        остаётся красной и при объявленном `cta`
      - красных нет и объявлен `cta`: итог ZHDET-ADRES («готов, ждёт адрес автора»), код 4.
        Есть красный: обычный FAIL, код 3, ожидание печатается отдельной строкой
      - экран без манифеста идеи: заглушка адреса только предупреждением, код как раньше
  (д) выходы data-realism-ok="<причина>" печатаются списком с числом (элемент и его
      потомки освобождены от (а) и (в), причина видна автору на стопе дизайна)
  (е) конкретика текста: экран продающей поверхности без числа и без вставки-цифры,
      кейса или отзыва = ПРЕДУПРЕЖДЕНИЕ, не блок

Экран без манифеста идеи (старые билды до v3.0) = только часть (в) и только как
предупреждение, код 0: принятые билды не ломаются. Это совместимость, а не освобождение от
закона 1 (SKILL.md): запрет действует на всё, что ставится по v3.0. Новый или переделываемый
экран идёт манифестом идеи (его требует хук перевода экрана в концепцию) и судится красным,
а находки на принятых страницах печатаются предупреждением, чтобы автор видел, что править.

Сайт целиком (index.html) судится ПО ЭКРАНАМ: происхождение (а) и мусор (в) красным
только внутри контейнера экрана, у которого есть манифест идеи (секция с id="<block>",
data-ekran="<block>" или селектор из поля манифеста `kontejner`). Медиа и мусор экранов
без манифеста идеи (экран на манифесте эталонов, старый экран принятого билда) идут
предупреждением. Экран идеи, контейнер которого в index.html не найден, = красный:
иначе его картинки нечем проверить.

Источник вставки = файл ПРОЕКТА: абсолютный, ~-путь или ../ за пределы папки проекта
не засчитывается (вставка обязана ехать вместе с сайтом).

Запуск:
    python3 -B realism-audit.py <screen-<имя>.html | index.html> [--manifest PATH ...]
                                [--poverkhnost persuade|read|operate|experience] [--strogo]
    python3 -B realism-audit.py --selftest
--strogo (калибровка): мусорная часть (в) красным даже без манифеста идеи
Коды: 0 = чисто (или только предупреждения), 3 = красный (причины в stdout),
      4 = готов, ждёт адрес автора (красных нет, в манифесте объявлен `cta` со статусом
      `nuzhno_ot_avtora`): экран показывать можно, запускать сайт без адреса нельзя.
Последняя строка: RESULT REALIZM PASS|FAIL|ZHDET-ADRES krasnyh=N preduprezhdeniy=M vyhodov=K
"""

# Windows: весь текст в UTF-8, иначе русские буквы ломают чтение файлов и вывод
import os as _os, sys as _sys
if __name__ == "__main__" and _os.name == "nt" and not _sys.flags.utf8_mode:
    import subprocess as _sp
    _argv = getattr(_sys, "orig_argv", [_sys.executable] + _sys.argv)
    _sys.exit(_sp.call([_sys.executable, "-X", "utf8"] + _argv[1:], env=dict(_os.environ, PYTHONUTF8="1")))

import glob
import html as htmlmod
import json
import os
import re
import sys
import tempfile
from html.parser import HTMLParser
from urllib.parse import unquote, urlparse

sys.dont_write_bytecode = True

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta",
        "param", "source", "track", "wbr"}
SKIP_TEXT = {"script", "style", "noscript", "template"}
NESUSHCHIE_KONKRETIKU = {"skrin", "foto", "video", "cifra", "interfeys", "keys", "otzyv", "dokument"}
KONKRETIKA_TIPY = {"cifra", "keys", "otzyv", "dokument"}
ZAGLUSHKA_TEKST = [
    (re.compile(r"\blorem\b|\bipsum\b", re.I), "lorem ipsum"),
    (re.compile(r"\byour name\b|\bjohn doe\b|\bимя фамилия\b", re.I), "«Your Name» / имя-заглушка"),
    (re.compile(r"\{\{"), "незаполненный шаблон {{"),
    (re.compile(r"\bTODO\b|\bTBD\b|\bFIXME\b"), "TODO в видимом тексте"),
    (re.compile(r"<\s*(число|цифр|имя\b|сумма|кол-во)", re.I), "угловая заглушка <число ...>"),
    (re.compile(r"\b[XХ]{2,}\s*(₽|руб|%|\$)"), "число-заглушка XX"),
]
ZAGLUSHKA_HOST = re.compile(  # со схемой и без неё: //picsum.photos/600 тоже хост-заглушка
    r"(?:https?://|(?:^|[\s,])//)[^/\s\"']*(placehold|picsum|dummyimage|placeholder)\.", re.I)
KORPUS_KLASS = re.compile(
    r"(^|[-_])(notch|dynamic-island|bezel|iphone|macbook|imac|ipad|phone-?frame|phone-?body|"  # запрещённые корпуса
    r"phone-?shell|phone-?mock(up)?|mock(up)?-?phone|device-?frame|device-?mock(up)?|"
    r"laptop-?frame|laptop-?body|browser-?mock(up)?)($|[-_])", re.I)

# круг 2 v3.0: нарисованное окно (редактор, терминал, браузер из div-ов) по структуре классов
OKNO_KLASS = re.compile(r"(^|[-_])(win|window|term|terminal|titlebar|title-bar|browser-bar|chrome)($|[-_])", re.I)
TOCHKA_KLASS = re.compile(r"(^|[-_])(dots?|lights?|circles?)($|[-_])", re.I)
OKNO_MIN_TOCHEK = 3
# финальная волна круга 2: заглушка адреса в ссылке или форме (имя заглавными вида PAYMENT_URL)
# круг 3: то же кириллицей (ССЫЛКА_НА_ОПЛАТУ) и в скобках (<PAYMENT_URL>, [ссылка])
ADRES_IMYA_ZAGLUSHKA = re.compile(r"^(?:[A-ZА-ЯЁ][A-ZА-ЯЁ0-9_]{2,}|<[^>]+>|\[[^\]]+\])$")


class Node:
    __slots__ = ("tag", "attrs", "parent", "children", "text")

    def __init__(self, tag, attrs, parent):
        self.tag = tag
        self.attrs = attrs
        self.parent = parent
        self.children = []
        self.text = []

    def classes(self):
        return set((self.attrs.get("class") or "").split())

    def chain(self):
        n = self
        while n is not None:
            yield n
            n = n.parent


class Tree(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("#root", {}, None)
        self.cur = self.root
        self.nodes = []
        self.visible = []

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v if v is not None else "") for k, v in attrs}
        n = Node(tag.lower(), a, self.cur)
        self.cur.children.append(n)
        self.nodes.append(n)
        if tag.lower() not in VOID:
            self.cur = n

    def handle_startendtag(self, tag, attrs):
        a = {k.lower(): (v if v is not None else "") for k, v in attrs}
        n = Node(tag.lower(), a, self.cur)
        self.cur.children.append(n)
        self.nodes.append(n)

    def handle_endtag(self, tag):
        tag = tag.lower()
        n = self.cur
        while n is not None and n is not self.root:
            if n.tag == tag:
                self.cur = n.parent
                return
            n = n.parent

    def handle_data(self, data):
        if any(x.tag in SKIP_TEXT for x in self.cur.chain()):
            return
        if data.strip():
            self.cur.text.append(data)
            self.visible.append((data, self.cur))


# ── простой сопоставитель селекторов: tag#id.class[attr][attr="v"], списки через запятую ──
SEL_PART = re.compile(r'([a-z0-9-]+)?((?:[#.][\w-]+|\[[^\]]+\])*)', re.I)


def _match_simple(node, sel):
    sel = sel.strip()
    if not sel:
        return False
    m = SEL_PART.fullmatch(sel)
    if not m:
        return False
    tag, rest = m.group(1), m.group(2) or ""
    if tag and node.tag != tag.lower():
        return False
    for tok in re.findall(r'#[\w-]+|\.[\w-]+|\[[^\]]+\]', rest):
        if tok.startswith("#"):
            if node.attrs.get("id") != tok[1:]:
                return False
        elif tok.startswith("."):
            if tok[1:] not in node.classes():
                return False
        else:
            body = tok[1:-1]
            if "=" in body:
                k, v = body.split("=", 1)
                v = v.strip().strip('"\'')
                if node.attrs.get(k.strip().lower()) != v:
                    return False
            elif body.strip().lower() not in node.attrs:
                return False
    return True


def matches(node, selector):
    """Элемент или любой его предок подходит под селектор (селектор вставки = контейнер)."""
    sels = [s for s in str(selector).split(",") if s.strip()]
    for n in node.chain():
        if n.tag == "#root":
            break
        for s in sels:
            # потомковый селектор «a b»: берём последний простой, остальные ищем в предках
            parts = s.split()
            if _match_simple(n, parts[-1]):
                if len(parts) == 1:
                    return True
                anc = n.parent
                need = list(reversed(parts[:-1]))
                while anc is not None and need:
                    if anc.tag != "#root" and _match_simple(anc, need[0]):
                        need.pop(0)
                    anc = anc.parent
                if not need:
                    return True
    return False


def any_matches(nodes, selector):
    sels = [s.strip() for s in str(selector).split(",") if s.strip()]
    for n in nodes:
        for s in sels:
            parts = s.split()
            if _match_simple(n, parts[-1]):
                if len(parts) == 1:
                    return True
                anc, need = n.parent, list(reversed(parts[:-1]))
                while anc is not None and need:
                    if anc.tag != "#root" and _match_simple(anc, need[0]):
                        need.pop(0)
                    anc = anc.parent
                if not need:
                    return True
    return False


def media_refs(tree):
    """[(url, node, откуда)] для img/video/source/bg-image во встроенном style."""
    out = []
    for n in tree.nodes:
        a = n.attrs
        if n.tag in ("img", "video", "source", "audio", "image"):
            for k in ("src", "poster", "href", "xlink:href"):
                v = a.get(k)
                if v and v.strip():
                    if n.tag == "image" and k not in ("href", "xlink:href"):
                        continue
                    if n.tag != "image" and k in ("href", "xlink:href"):
                        continue
                    out.append((v.strip(), n, f"{n.tag}[{k}]"))
            ss = a.get("srcset")
            if ss:
                for part in ss.split(","):
                    u = part.strip().split(" ")[0]
                    if u:
                        out.append((u, n, f"{n.tag}[srcset]"))
        st = a.get("style") or ""
        for u in re.findall(r"url\(\s*['\"]?([^'\")]+)['\"]?\s*\)", st, re.I):
            if "background" in st.lower():
                out.append((u.strip(), n, "style[background-image]"))
    return out


def is_decor_data_uri(u):
    return u.lower().startswith("data:image/svg+xml")


def local_path(u, base_dir):
    pu = urlparse(u)
    if pu.scheme in ("http", "https", "data", "blob", "mailto", "tel", "javascript") or u.startswith("//"):
        return None
    if pu.scheme == "file":
        return unquote(pu.path)
    path = unquote(pu.path)
    if not path:
        return None
    # «/assets/x.jpg» в вебе = от корня сайта, а корень сайта = папка рендера, не корень диска
    return os.path.normpath(os.path.join(base_dir, path.lstrip("/")))


def exempt(node):
    for n in node.chain():
        if "data-realism-ok" in n.attrs:
            return True
    return False


def load_manifests(html_path, explicit):
    """Список (путь, манифест) идеи. Явные --manifest, иначе по имени рендера:
    screen-<имя>.html → refs/<имя>/_manifest.json; index.html → все refs/*/_manifest.json."""
    paths = list(explicit)
    d = os.path.dirname(os.path.abspath(html_path))
    if not paths:
        b = os.path.basename(html_path).lower()
        m = re.match(r"screen-(.+)\.html?$", b)
        if m:
            paths = [os.path.join(d, "refs", m.group(1), "_manifest.json")]
        else:
            paths = sorted(glob.glob(os.path.join(d, "refs", "*", "_manifest.json")))
    out, bad = [], []
    for p in paths:
        if not os.path.exists(p):
            continue
        try:
            mm = json.load(open(p, encoding="utf-8"))
        except Exception as e:
            bad.append(f"{p}: нечитаем ({type(e).__name__})")
            continue
        if isinstance(mm, dict) and str(mm.get("mode", "")).lower() in ("ideya", "ideya+refs"):
            out.append((p, mm))
    return out, bad


def vnutri_proekta(path, proj):
    """Файл лежит внутри папки проекта (после раскрытия ~, .. и симлинков)."""
    try:
        rp, rproj = os.path.realpath(path), os.path.realpath(proj)
        return os.path.commonpath([rp, rproj]) == rproj
    except ValueError:
        return False


def istochnik_ok(src, proj):
    """Источник вставки резолвится: http(s)://, файл ПРОЕКТА или <текстовый файл проекта>:<строка>.
    Абсолютный, ~-путь или ../ за пределы проекта не засчитывается (/etc/hosts не источник)."""
    src = str(src or "").strip()
    if not src:
        return False
    if re.match(r"https?://[^\s/]+\.[^\s/]+", src):
        return True
    m = re.match(r"^([^\s:]+\.(?:md|txt|json|csv|html?)):(\d+)$", src)  # строка любого текстового канона проекта
    if m:
        f = os.path.expanduser(m.group(1))
        f = f if os.path.isabs(f) else os.path.join(proj, f)
        if not os.path.exists(f) or not vnutri_proekta(f, proj):
            return False
        n = sum(1 for _ in open(f, encoding="utf-8", errors="replace"))
        return 1 <= int(m.group(2)) <= n
    p = os.path.expanduser(src)
    if not os.path.isabs(p):
        p = os.path.join(proj, p)
    return os.path.exists(p) and vnutri_proekta(p, proj)


def zaglushki_adresa(tree, sosedi=()):
    """[(узел, атрибут, значение)]: ссылки и формы с адресом-заглушкой. Якорь #<id> на
    существующий id (или name) заглушкой не считается, висячий якорь считается (круг 3).
    `sosedi` = имена соседних экранов сайта с папкой манифеста: якорь на них с
    экрана-одиночки не висячий. Ссылка без атрибута href не судится."""
    ids = {n.attrs.get("id") for n in tree.nodes if n.attrs.get("id")}
    ids |= {n.attrs.get("name") for n in tree.nodes if n.tag in ("a", "map") and n.attrs.get("name")}
    ids |= set(sosedi)
    out = []
    for n in tree.nodes:
        if n.tag == "a" and "href" in n.attrs:
            attr = "href"
        elif n.tag == "form" and "action" in n.attrs:
            attr = "action"
        else:
            continue
        v = (n.attrs.get(attr) or "").strip()
        low = v.lower()
        if v.startswith("#") and len(v) > 1 and "{{" not in v:
            if unquote(v[1:]) not in ids and v[1:] not in ids:
                out.append((n, attr, v))  # висячий якорь: цели с таким id в документе нет
            continue
        if (v == "" or v == "#" or low.startswith("javascript:") or ADRES_IMYA_ZAGLUSHKA.match(v)
                or "{{" in v or "example.com" in low or "TODO" in v):
            out.append((n, attr, v))
    return out


def visyachiy_yakor(v):
    return v.startswith("#") and len(v) > 1


def narisovannye_okna(tree):
    """[(контейнер, число точек)]: самый внешний контейнер-окно без img/video с ≥3 «точками»."""
    out = []
    for n in tree.nodes:
        if not any(OKNO_KLASS.search(t) for t in n.classes()):
            continue
        if any(a is not n and a.tag != "#root" and any(OKNO_KLASS.search(t) for t in a.classes())
               for a in n.chain()):
            continue  # судим самый внешний контейнер: рамка вокруг живого скрина законна целиком
        stack, tochek, media = list(n.children), 0, False
        while stack:
            c = stack.pop()
            if c.tag in ("img", "video", "picture", "canvas", "iframe"):
                media = True
            if any(TOCHKA_KLASS.search(t) for t in c.classes()):
                tochek += 1
            stack.extend(c.children)
        if tochek >= OKNO_MIN_TOCHEK and not media:
            out.append((n, tochek))
    return out


def audit(html_path, explicit_manifests=(), poverkhnost=None, out=print, strogo=False):
    red, warn, exits, zhdet = [], [], [], []
    try:
        raw = open(html_path, encoding="utf-8", errors="replace").read()
    except OSError as e:
        out(f"🛑 рендер не читается: {e}")
        out("RESULT REALIZM FAIL krasnyh=1 preduprezhdeniy=0 vyhodov=0")
        return 3
    tree = Tree()
    try:
        tree.feed(raw)
        tree.close()
    except Exception as e:  # битый HTML не роняет гейт трассировкой
        out(f"🛑 рендер не разобран ({type(e).__name__})")
        out("RESULT REALIZM FAIL krasnyh=1 preduprezhdeniy=0 vyhodov=0")
        return 3
    base_dir = os.path.dirname(os.path.abspath(html_path))
    manifests, bad = load_manifests(html_path, explicit_manifests)
    for b in bad:
        red.append(f"манифест идеи {b}")
    rezhim_ideya = bool(manifests)
    # круг 2 v3.0: сайт целиком судится по экранам. Зона = контейнер экрана с манифестом идеи
    eto_sajt = not re.match(r"screen-(.+)\.html?$", os.path.basename(html_path).lower())
    zony = {}  # id(node) -> block
    if rezhim_ideya and eto_sajt:
        for p, mm in manifests:
            block = str(mm.get("block") or "").strip()
            kont = str(mm.get("kontejner") or "").strip()
            nashli = [n for n in tree.nodes
                      if block and (n.attrs.get("id") == block or n.attrs.get("data-ekran") == block
                                    or n.attrs.get("data-screen") == block)]
            if not nashli and kont:
                nashli = [n for n in tree.nodes if any(_match_simple(n, s.split()[-1])
                                                       for s in kont.split(",") if s.strip())]
            if not nashli:
                red.append(f"экран идеи «{block}» не найден в {os.path.basename(html_path)}: секции нужен "
                           f"id=\"{block}\" (или data-ekran, или поле `kontejner` в манифесте экрана), "
                           "иначе происхождение её картинок нечем проверить")
            for n in nashli:
                zony[id(n)] = block

    def v_zone(node):
        """Узел судится красным: экран (screen-*.html) целиком, на сайте только внутри экрана идеи."""
        if not eto_sajt:
            return True
        return any(id(x) in zony for x in node.chain())

    # (д) выходы
    for n in tree.nodes:
        if "data-realism-ok" in n.attrs:
            why = n.attrs.get("data-realism-ok", "").strip()
            sel = n.tag + ("#" + n.attrs["id"] if n.attrs.get("id") else "") + \
                "".join("." + c for c in list(n.classes())[:2])
            if len(why) < 8:
                red.append(f"выход data-realism-ok без причины у <{sel}> (нужна причина от 8 симв)")
            exits.append(f"<{sel}>: {why or '(пусто)'}")

    # (в) мусор
    junk = []  # (сообщение, узел)
    for data, node in tree.visible:
        if exempt(node):
            continue
        for rx, label in ZAGLUSHKA_TEKST:
            if rx.search(data):
                junk.append((f"текст-заглушка ({label}): «{data.strip()[:60]}»", node))
    for n in tree.nodes:
        if exempt(n):
            continue
        for k in ("src", "href", "srcset", "poster"):
            v = n.attrs.get(k) or ""
            if ZAGLUSHKA_HOST.search(v):
                junk.append((f"хост-заглушка в <{n.tag} {k}>: {v[:80]}", n))
        if n.tag in ("img", "picture", "video", "source"):
            continue  # фотореал-мокап картинкой = законная рамка, корпус рисуют div-ами
        cls = " ".join(sorted(n.classes())) + " " + (n.attrs.get("id") or "")
        for tok in cls.split():
            if KORPUS_KLASS.search(tok):
                junk.append((f"нарисованный корпус техники: класс/id «{tok}» у <{n.tag}> "
                             "(рамка устройства = фотореал-мокап со скрином целиком, references/realism-standard.md)", n))
                break
    for n, tochek in narisovannye_okna(tree):
        if exempt(n):
            continue
        kl = " ".join(sorted(n.classes()))[:50]
        junk.append((f"нарисованное окно: <{n.tag} class=\"{kl}\"> с {tochek} «точками» и без живого скрина внутри "
                     "(окно, терминал, браузер из div-ов вокруг выдуманного содержимого запрещены: "
                     "ставь скрин настоящего окна целиком, references/realism-standard.md п. 5 и 9)", n))
    for u, n, kind in media_refs(tree):
        if exempt(n) or is_decor_data_uri(u):
            continue
        lp = local_path(u, base_dir)
        if lp and not os.path.exists(lp):
            junk.append((f"битый {kind}: {u[:80]} (файла нет)", n))
    seen, uniq = set(), []
    for msg, n in junk:
        if msg not in seen:
            seen.add(msg)
            uniq.append((msg, n))
    junk = uniq

    # заглушки адреса: без манифеста идеи только предупреждение (и в --strogo тоже: код как раньше)
    sosedi = set()
    if not eto_sajt:  # экран-одиночка: якорь на соседний экран сайта с папкой манифеста не висячий
        for mp in glob.glob(os.path.join(base_dir, "refs", "*", "_manifest.json")):
            sosedi.add(os.path.basename(os.path.dirname(mp)))
    adresa = [(n, attr, v) for n, attr, v in zaglushki_adresa(tree, sosedi) if not exempt(n)]
    if not rezhim_ideya and adresa:
        po_znach = {}
        for n, attr, v in adresa:
            po_znach[(attr, v)] = po_znach.get((attr, v), 0) + 1
        for (attr, v), k in po_znach.items():
            if visyachiy_yakor(v):
                warn.append(f"висячий якорь: {attr}=\"{v}\" ({k} шт.): раздела с таким id в документе нет "
                            "(билд без манифеста идеи: предупреждение)")
                continue
            warn.append(f"заглушка адреса в ссылке или форме: {attr}=\"{v}\" ({k} шт.): перед запуском нужен "
                        "настоящий адрес (билд без манифеста идеи: предупреждение)")

    if not rezhim_ideya and not strogo:
        out("РЕАЛИЗМ: манифеста идеи нет (билд до v3.0): мусорная часть только как предупреждение "
            "(совместимость принятых страниц; новый экран идёт манифестом идеи и судится красным)")
        warn.extend(msg for msg, _ in junk)
    elif strogo:
        red.extend(msg for msg, _ in junk)
    else:
        for msg, n in junk:
            if v_zone(n):
                red.append(msg)
            else:
                warn.append(msg + " (экран без манифеста идеи: предупреждение)")

    if rezhim_ideya:
        vstavki = []
        proj = base_dir
        pov_list = []
        for p, mm in manifests:
            pov = (poverkhnost or mm.get("poverkhnost") or "").strip().lower()
            if not pov:
                try:
                    st = json.load(open(os.path.join(proj, ".website-state.json"), encoding="utf-8"))
                    pov = str(st.get("poverkhnost") or "persuade").lower()
                except Exception:
                    pov = "persuade"
            pov_list.append(pov)
            for v in (mm.get("vstavki") or []):
                if isinstance(v, dict):
                    vstavki.append((p, mm, pov, v))
        # (г) нужно от автора: вставки и целевое действие без адреса
        # объявленный блокер автора по адресу = ожидание, а не красный (финальная волна круга 2)
        # круг 3: объявленный `cta` прощает только СВОЮ заглушку (адрес, равный cta.href; без поля
        # href только имя-заглушку), а не все мёртвые ссылки экрана
        obyavleno = {}  # block -> (что ждём, cta.href или None)
        for p, mm in manifests:
            cta = mm.get("cta")
            if isinstance(cta, dict) and str(cta.get("status", "")).lower() == "nuzhno_ot_avtora":
                href = cta.get("href")
                href = href.strip() if isinstance(href, str) and href.strip() else None
                obyavleno[str(mm.get("block") or "")] = (str(cta.get("chto") or "кнопка целевого действия"), href)
        for blk, (chto, _) in obyavleno.items():
            zhdet.append(f"{chto} (экран «{blk}»)")

        def proshchena(blk, v):
            """Заглушка `v` прощена объявленным `cta` экрана `blk`."""
            if blk not in obyavleno:
                return False
            href = obyavleno[blk][1]
            if href is not None:
                return v == href
            return bool(ADRES_IMYA_ZAGLUSHKA.match(v))
        # заглушка адреса в кнопке экрана идеи без объявления в манифесте = красный
        ne_obyavleno = {}
        vne = 0
        for n, attr, v in adresa:
            if eto_sajt:
                blk = next((zony[id(x)] for x in n.chain() if id(x) in zony), None)
                if blk is None:
                    vne += 1
                    continue
            else:
                blk = str(manifests[0][1].get("block") or "")
            if proshchena(blk, v):
                continue
            ne_obyavleno[(blk, attr, v)] = ne_obyavleno.get((blk, attr, v), 0) + 1
        for (blk, attr, v), k in ne_obyavleno.items():
            if visyachiy_yakor(v):
                red.append(f"заглушка адреса в целевой кнопке экрана «{blk}»: висячий якорь ({attr}=\"{v}\", {k} шт.), "
                           "раздела с таким id в документе нет: поставь id цели или настоящий адрес")
            elif blk in obyavleno:
                red.append(f"заглушка адреса в целевой кнопке экрана «{blk}»: {attr}=\"{v}\" ({k} шт.) не равна "
                           f"объявленному `cta.href` ({obyavleno[blk][1] or 'поля href нет: прощается только имя-заглушка'}): "
                           "объявленный блокер автора прощает только свой адрес, остальные ссылки обязаны вести по делу")
            else:
                red.append(f"заглушка адреса в целевой кнопке экрана «{blk}»: адрес не объявлен в манифесте "
                           f"({attr}=\"{v}\", {k} шт.): поставь настоящий адрес или объяви в манифесте `cta` "
                           "со статусом nuzhno_ot_avtora")
        if vne:
            warn.append(f"заглушка адреса вне экранов с манифестом идеи: {vne} шт. (предупреждение)")
        for p, mm, pov, v in vstavki:
            if str(v.get("status", "")).lower() == "nuzhno_ot_avtora":
                red.append(f"вставка «{v.get('chto', '?')}» ({mm.get('block')}) ещё нужна от автора: "
                           "на показ экран идёт только с живой вставкой")
        # (а) происхождение: каждая картинка сопоставлена вставке
        def vst_for(u, node):
            name = os.path.basename(urlparse(u).path or u)
            for p, mm, pov, v in vstavki:
                f = str(v.get("fayl") or "").strip()
                if f and (os.path.basename(f) == name or u.endswith(f)):
                    return v
                sel = str(v.get("selektor") or "").strip()
                if sel and matches(node, sel):
                    return v
            return None
        vne_zon = 0
        for u, n, kind in media_refs(tree):
            if exempt(n) or is_decor_data_uri(u):
                continue
            v = vst_for(u, n)
            if v is None:
                if not v_zone(n):
                    vne_zon += 1  # экран без манифеста идеи (эталоны или старый экран): происхождение не судится
                    continue
                red.append(f"картинка неизвестного происхождения: {kind} {u[:70]} "
                           "(впиши вставку в манифест экрана с источником; выход data-realism-ok с причиной только для атмосферы без "
                           "доказательной нагрузки: скрин, отзыв, цифра, лицо, интерфейс выходом не закрываются)")
            elif not istochnik_ok(v.get("istochnik"), proj):
                red.append(f"вставка «{v.get('chto', '?')}»: источник «{v.get('istochnik')}» не резолвится "
                           "(нет файла, нет такой строки или файл лежит вне папки проекта)")
        if vne_zon:
            warn.append(f"медиа вне экранов с манифестом идеи: {vne_zon} (экраны на манифесте эталонов или "
                        "принятые до v3.0): происхождение не судится, мусор только предупреждением")
        # каждая est-вставка найдена в рендере
        refs_all = media_refs(tree)
        found = []
        for p, mm, pov, v in vstavki:
            if str(v.get("status", "")).lower() != "est":
                continue
            f = str(v.get("fayl") or "").strip()
            sel = str(v.get("selektor") or "").strip()
            ok = False
            if f:
                ok = any(os.path.basename(urlparse(u).path or u) == os.path.basename(f) or u.endswith(f)
                         for u, _, _ in refs_all)
            if not ok and sel:
                ok = any_matches(tree.nodes, sel)
            if ok:
                found.append((mm, v))
            else:
                red.append(f"вставка «{v.get('chto', '?')}» ({mm.get('block')}) есть в манифесте, но не найдена "
                           f"в рендере (fayl={f or '-'}, selektor={sel or '-'})")
        # (б) присутствие на ключевом экране продающей поверхности
        for (p, mm), pov in zip(manifests, pov_list):
            if str(mm.get("yarus", "")).lower() == "klyuchevoy" and pov == "persuade":
                nes = [v for (m2, v) in found if m2 is mm and
                       str(v.get("tip", "")).lower() in NESUSHCHIE_KONKRETIKU]
                if not nes:
                    red.append(f"ключевой экран «{mm.get('block')}» продающей поверхности без живой вставки, "
                               "несущей конкретику (скрин, фото, цифра с источником, интерфейс, кейс, отзыв, документ)")
            # (е) конкретика текста
            if pov == "persuade":
                txt = " ".join(d for d, nd in tree.visible)
                has_num = bool(re.search(r"\d", txt))
                has_tip = any(str(v.get("tip", "")).lower() in KONKRETIKA_TIPY for (m2, v) in found if m2 is mm)
                if not has_num and not has_tip:
                    warn.append(f"экран «{mm.get('block')}»: в тексте нет ни числа, ни вставки-цифры, кейса или "
                                "отзыва; конкретика несёт доверие (предупреждение, не блок)")

    out(f"━━ Гейт реализма · {os.path.basename(html_path)} · манифестов идеи: {len(manifests)} ━━")
    if exits:
        out(f"ВЫХОДЫ data-realism-ok: {len(exits)}")
        for e in exits:
            out("   ↪ " + e)
    else:
        out("ВЫХОДЫ data-realism-ok: 0")
    for w in warn:
        out("  ⚠️  " + w)
    for r in red:
        out("  🛑 " + r)
    if red:
        for z in zhdet:
            out("  ⏳ ждёт адрес автора: " + z + " (объявлено в манифесте, это не красный)")
        out(f"RESULT REALIZM FAIL krasnyh={len(red)} preduprezhdeniy={len(warn)} vyhodov={len(exits)}")
        return 3
    if zhdet:
        for z in zhdet:
            out("  ⏳ готов, ждёт адрес автора: " + z)
        out(f"RESULT REALIZM ZHDET-ADRES krasnyh=0 preduprezhdeniy={len(warn)} vyhodov={len(exits)}")
        return 4
    out(f"RESULT REALIZM PASS krasnyh=0 preduprezhdeniy={len(warn)} vyhodov={len(exits)}")
    return 0


# ───────────────────────────── стенд ─────────────────────────────
def selftest():
    tmp = tempfile.mkdtemp(prefix="realism-selftest-")
    res = []
    PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 40

    def proj(name, html, manifest=None, extra_files=()):
        d = os.path.join(tmp, name)
        os.makedirs(os.path.join(d, "refs", "hero"), exist_ok=True)
        open(os.path.join(d, "interview.md"), "w", encoding="utf-8").write("строка 1\nстрока 2\nстрока 3\n")
        for f in extra_files:
            open(os.path.join(d, f), "wb").write(PNG)
        open(os.path.join(d, "screen-hero.html"), "w", encoding="utf-8").write(html)
        if manifest is not None:
            json.dump(manifest, open(os.path.join(d, "refs", "hero", "_manifest.json"), "w", encoding="utf-8"),
                      ensure_ascii=False)
        return os.path.join(d, "screen-hero.html")

    def man(vstavki, yarus="klyuchevoy"):
        return {"mode": "ideya", "block": "hero", "yarus": yarus, "poverkhnost": "persuade",
                "vstavki": vstavki}

    good_v = [{"chto": "скрин кабинета с 214 заявками", "tip": "skrin", "istochnik": "kab.png",
               "status": "est", "fayl": "kab.png"}]
    clean = ('<html><body><section id="hero"><h1>214 заявок за 9 дней</h1>'
             '<img src="kab.png" alt="кабинет"></section></body></html>')

    def run(path, *a):
        lines = []
        code = audit(path, *a, out=lines.append)
        return code, "\n".join(lines)

    c, _ = run(proj("clean", clean, man(good_v), ["kab.png"]))
    res.append(("чистый ключевой экран с живой вставкой → 0", c == 0))
    c, _ = run(proj("novst", '<section><h1>Курс по продуктам</h1><p>Научим всему</p></section>', man([])))
    res.append(("ключевой продающий без живой вставки → 3", c == 3))
    c, _ = run(proj("lorem", clean.replace("214 заявок за 9 дней", "Lorem ipsum dolor"), man(good_v), ["kab.png"]))
    res.append(("текст-заглушка lorem → 3", c == 3))
    c, _ = run(proj("ugl", clean.replace("214 заявок", "&lt;число учеников&gt; заявок"), man(good_v), ["kab.png"]))
    res.append(("угловая заглушка <число ...> → 3", c == 3))
    c, _ = run(proj("host", clean.replace('src="kab.png"', 'src="https://via.placeholder.com/300"'),
                    man(good_v), ["kab.png"]))
    res.append(("хост-заглушка placeholder.com → 3", c == 3))
    form = clean.replace("</section>", '<form><input placeholder="Твоё имя"><input placeholder="Телефон"></form></section>')
    c, _ = run(proj("form", form, man(good_v), ["kab.png"]))
    res.append(("форма с placeholder= у полей → 0 (не заглушка)", c == 0))
    c, _ = run(proj("notch", clean.replace("<section id=\"hero\">", '<section id="hero"><div class="phone-frame"><div class="notch"></div></div>'),  # запрещённый корпус
                    man(good_v), ["kab.png"]))
    res.append(("нарисованный корпус (notch, phone-frame) запрещён → 3", c == 3))
    c, _ = run(proj("broken", clean.replace("</section>", '<img src="net-takogo.png" alt=""></section>'),
                    man(good_v + [{"chto": "фото автора", "tip": "foto", "istochnik": "net-takogo.png",
                                   "status": "est", "fayl": "net-takogo.png"}]), ["kab.png"]))
    res.append(("битый src → 3", c == 3))
    c, _ = run(proj("orphan", clean.replace("</section>", '<img src="gen.png" alt=""></section>'),
                    man(good_v), ["kab.png", "gen.png"]))
    res.append(("картинка без вставки в манифесте (неизвестное происхождение) → 3", c == 3))
    c, _ = run(proj("nuzhno", clean, man(good_v + [{"chto": "скрин оплаты", "tip": "skrin",
                                                    "istochnik": "автор пришлёт скрин оплаты", "status": "nuzhno_ot_avtora",
                                                    "selektor": "#pay"}]), ["kab.png"]))
    res.append(("вставка nuzhno_ot_avtora на показе → 3", c == 3))
    c, out_ = run(proj("vyhod", clean.replace("</section>", '<img src="atmo.png" data-realism-ok="атмосфера без людей, без доказательной нагрузки"></section>'),
                       man(good_v), ["kab.png", "atmo.png"]))
    res.append(("выход data-realism-ok печатается с числом и не краснит → 0", c == 0 and "ВЫХОДЫ data-realism-ok: 1" in out_))
    c, out_ = run(proj("staryi", '<section><h1>Lorem ipsum</h1><div class="notch"></div></section>', None))  # запрещённый корпус, старый билд
    res.append(("без манифеста идеи (старый билд): мусор только предупреждением → 0", c == 0 and "⚠️" in out_))
    c, _ = run(proj("srcfail", clean, man([{"chto": "скрин кабинета", "tip": "skrin", "istochnik": "nigde.png",
                                            "status": "est", "fayl": "kab.png"}]), ["kab.png"]))
    res.append(("источник вставки не резолвится → 3", c == 3))
    c, _ = run(proj("sluzh", '<section><h2>Вопросы</h2><p>Ответы на 6 вопросов</p></section>',
                    {"mode": "ideya", "block": "hero", "yarus": "sluzhebnyi", "poverkhnost": "persuade", "vstavki": []}))
    res.append(("служебный ярус без вставок → 0", c == 0))
    mc = man(good_v)
    mc["cta"] = {"chto": "кнопка оплаты", "href": "#oplata", "status": "nuzhno_ot_avtora"}
    c, _ = run(proj("cta", clean, mc, ["kab.png"]))
    res.append(("целевое действие без адреса объявлено (cta nuzhno_ot_avtora), других красных нет → 4, не 3", c == 4))
    c, _ = run(proj("kanon", clean, man([{"chto": "число заявок", "tip": "cifra", "istochnik": "interview.md:2",
                                          "status": "est", "fayl": "kab.png"}]), ["kab.png"]))
    res.append(("источник строкой текстового канона проекта (файл.md:N) → 0", c == 0))

    # ── круг 2 v3.0 ──
    # источник вне папки проекта (абсолютный путь на диске) не засчитывается
    c, _ = run(proj("vne", clean, man([{"chto": "скрин кабинета", "tip": "skrin", "istochnik": "/etc/hosts",
                                        "status": "est", "fayl": "kab.png"}]), ["kab.png"]))
    res.append(("источник вне папки проекта (/etc/hosts) → 3", c == 3))
    # хост-заглушка без схемы: с манифестом красный, без манифеста предупреждение
    bez_shemy = clean.replace('src="kab.png"', 'src="//picsum.photos/600"')
    c, _ = run(proj("picsum-man", bez_shemy, man(good_v), ["kab.png"]))
    res.append(("хост-заглушка без схемы (//picsum.photos) с манифестом идеи → 3", c == 3))
    c, out_ = run(proj("picsum-staryi", bez_shemy, None))
    res.append(("хост-заглушка без схемы на билде без манифеста → предупреждение, код 0",
                c == 0 and "хост-заглушка" in out_ and "⚠️" in out_))
    # нарисованное окно из div-ов
    okno = ('<div class="win"><div class="win-bar"><span class="dot r"></span><span class="dot y"></span>'
            '<span class="dot g"></span><b>~/moy-produkt</b></div><pre>plan.md\nklienty.md</pre></div>')
    c, out_ = run(proj("okno", clean.replace("</section>", okno + "</section>"), man(good_v), ["kab.png"]))
    res.append(("нарисованное окно (контейнер win + три .dot, без скрина) → 3", c == 3 and "нарисованное окно" in out_))
    karusel = '<div class="slider"><i class="dot"></i><i class="dot"></i><i class="dot"></i><i class="dot"></i></div>'
    c, _ = run(proj("karusel", clean.replace("</section>", karusel + "</section>"), man(good_v), ["kab.png"]))
    res.append(("точки карусели без контейнера-окна → 0", c == 0))
    ramka = ('<div class="window"><div class="titlebar"><span class="dot"></span><span class="dot"></span>'
             '<span class="dot"></span></div><img src="kab.png" alt="кабинет"></div>')
    c, _ = run(proj("ramka", clean.replace('<img src="kab.png" alt="кабинет">', ramka), man(good_v), ["kab.png"]))
    res.append(("рамка окна вокруг живого скрина (img внутри контейнера) → 0", c == 0))
    c, out_ = run(proj("okno-staryi", "<section>" + okno + "</section>", None))
    res.append(("нарисованное окно на билде без манифеста → предупреждение, код 0", c == 0 and "нарисованное окно" in out_))

    # сайт целиком судится по экранам: экран идеи + экран на манифесте эталонов
    def sajt(name, html, hero_manifest, extra_files=(), vtoroy="method"):
        d = os.path.join(tmp, name)
        os.makedirs(os.path.join(d, "refs", "hero"), exist_ok=True)
        os.makedirs(os.path.join(d, "refs", vtoroy), exist_ok=True)
        for f in extra_files:
            open(os.path.join(d, f), "wb").write(PNG)
        json.dump(hero_manifest, open(os.path.join(d, "refs", "hero", "_manifest.json"), "w", encoding="utf-8"),
                  ensure_ascii=False)
        json.dump({"block": vtoroy, "exemplars": []},
                  open(os.path.join(d, "refs", vtoroy, "_manifest.json"), "w", encoding="utf-8"))
        open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(html)
        return os.path.join(d, "index.html")

    hero_s = '<section id="hero"><h1>214 заявок за 9 дней</h1><img src="kab.png" alt="кабинет"></section>'
    method_s = '<section id="method"><h2>Метод в 3 шага</h2><img src="shema.png" alt="схема"></section>'
    c, out_ = run(sajt("smesh", "<html><body>" + hero_s + method_s + "</body></html>", man(good_v), ["kab.png", "shema.png"]))
    res.append(("сайт: экран идеи + экран эталонов с картинкой → 0, медиа вне экранов идеи предупреждением",
                c == 0 and "медиа вне экранов с манифестом идеи: 1" in out_))
    c, _ = run(sajt("smesh-orphan", "<html><body>" + hero_s.replace("</section>", '<img src="gen.png" alt=""></section>')
                    + method_s + "</body></html>", man(good_v), ["kab.png", "shema.png", "gen.png"]))
    res.append(("сайт: картинка неизвестного происхождения ВНУТРИ экрана идеи → 3", c == 3))
    c, out_ = run(sajt("smesh-bezid", "<html><body>" + hero_s.replace(' id="hero"', "") + method_s + "</body></html>",
                       man(good_v), ["kab.png", "shema.png"]))
    res.append(("сайт: контейнер экрана идеи не найден (нет id секции) → 3", c == 3 and "не найден" in out_))
    c, out_ = run(sajt("smesh-musor", "<html><body>" + hero_s + method_s.replace("Метод в 3 шага", "Lorem ipsum dolor")
                       + "</body></html>", man(good_v), ["kab.png", "shema.png"]))
    res.append(("сайт: заглушка на экране без манифеста идеи → предупреждение, код 0", c == 0 and "lorem" in out_.lower()))

    # ── финальная волна круга 2: заглушка адреса и итог «готов, ждёт адрес автора» (код 4) ──
    knopka = clean.replace("</section>", '<a class="btn" href="PAYMENT_URL">Забрать курс</a></section>')
    zhdu = {"chto": "кнопка оплаты", "href": "PAYMENT_URL", "status": "nuzhno_ot_avtora"}
    ma = man(good_v)
    ma["cta"] = zhdu
    c, out_ = run(proj("adres-a", knopka, ma, ["kab.png"]))
    res.append(("(а) объявленный cta nuzhno_ot_avtora при href=PAYMENT_URL → 4, ZHDET-ADRES krasnyh=0",
                c == 4 and "RESULT REALIZM ZHDET-ADRES krasnyh=0" in out_ and "готов, ждёт адрес автора: кнопка оплаты" in out_))
    c, out_ = run(proj("adres-b1", knopka, man(good_v), ["kab.png"]))
    res.append(("(б) href=PAYMENT_URL без объявленного cta → 3, причина «заглушка адреса в целевой кнопке»",
                c == 3 and "заглушка адреса в целевой кнопке" in out_))
    mb = man(good_v)
    mb["cta"] = {"chto": "кнопка оплаты", "href": "PAYMENT_URL", "status": "est"}
    c, out_ = run(proj("adres-b2", knopka, mb, ["kab.png"]))
    res.append(("(б) href=PAYMENT_URL при cta.status est → 3", c == 3 and "заглушка адреса в целевой кнопке" in out_))
    vse = True
    for k, zn in enumerate(['href=""', 'href="#"', 'href="javascript:void(0)"', 'href="{{pay_url}}"',
                            'href="https://example.com/pay"', 'href="TODO"']):
        c, out_ = run(proj(f"adres-b3-{k}", clean.replace("</section>", f'<a {zn}>Забрать</a></section>'),
                           man(good_v), ["kab.png"]))
        vse = vse and c == 3 and "заглушка адреса в целевой кнопке" in out_
    res.append(("(б) пусто, #, javascript:, {{, example.com, TODO в ссылке без объявления → 3", vse))
    c, out_ = run(proj("adres-b4", clean.replace("</section>", '<form action="PAYMENT_URL"><button>Оплатить</button></form></section>'),
                       man(good_v), ["kab.png"]))
    res.append(("(б) form action=PAYMENT_URL без объявления → 3", c == 3 and "заглушка адреса в целевой кнопке" in out_))
    c, out_ = run(proj("adres-v", knopka.replace("214 заявок за 9 дней", "Lorem ipsum dolor"), ma, ["kab.png"]))
    res.append(("(в) объявленный cta nuzhno_ot_avtora плюс другой красный → 3, ожидание отдельной строкой",
                c == 3 and "RESULT REALIZM FAIL" in out_ and "ждёт адрес автора" in out_))
    c, out_ = run(proj("adres-g", '<section><h1>Курс</h1><a href="PAYMENT_URL">Купить</a></section>', None))
    res.append(("(г) экран без манифеста идеи с PAYMENT_URL → 0 и строка предупреждения",
                c == 0 and "заглушка адреса" in out_ and "⚠️" in out_))
    c, out_ = run(proj("adres-d", clean.replace("</section>", '<a href="#hero">Наверх</a></section>'), man(good_v), ["kab.png"]))
    res.append(("(д) якорь #<id> на существующий id не заглушка → 0", c == 0))
    mv = man(good_v + [{"chto": "скрин оплаты", "tip": "skrin", "istochnik": "автор пришлёт скрин оплаты",
                        "status": "nuzhno_ot_avtora", "selektor": "#pay"}])
    mv["cta"] = zhdu
    c, out_ = run(proj("adres-vst", knopka, mv, ["kab.png"]))
    res.append(("вставка nuzhno_ot_avtora (не адрес) остаётся красной даже при объявленном cta → 3", c == 3))

    # ── круг 3: прощается только своя заглушка, висячий якорь, имя-заглушка кириллицей и в скобках ──
    dve = knopka.replace("</section>", '<a href="#">Подробнее</a></section>')
    c, out_ = run(proj("k3-cta-plus-reshetka", dve, ma, ["kab.png"]))
    res.append(("(в, круг 3) объявлен cta на PAYMENT_URL + href=\"#\" → 3, чужая заглушка не прощена",
                c == 3 and "не равна объявленному `cta.href`" in out_ and "ждёт адрес автора" in out_))
    c, out_ = run(proj("k3-cta-plus-todo", knopka.replace("</section>", '<a href="TODO">Тарифы</a></section>'), ma, ["kab.png"]))
    res.append(("(в, круг 3) объявлен cta на PAYMENT_URL + href=\"TODO\" → 3", c == 3))
    mbh = man(good_v)
    mbh["cta"] = {"chto": "кнопка оплаты", "status": "nuzhno_ot_avtora"}
    c, out_ = run(proj("k3-cta-bez-href-imya", knopka, mbh, ["kab.png"]))
    res.append(("(круг 3) cta без поля href прощает имя-заглушку PAYMENT_URL → 4", c == 4))
    c, out_ = run(proj("k3-cta-bez-href-reshetka", clean.replace("</section>", '<a href="#">Забрать</a></section>'), mbh, ["kab.png"]))
    res.append(("(круг 3) cta без поля href не прощает href=\"#\" → 3", c == 3))
    visyak = clean.replace("</section>", '<a href="#oplata">К оплате</a></section>')
    c, out_ = run(proj("k3-yakor-visyachiy", visyak, man(good_v), ["kab.png"]))
    res.append(("(д, круг 3) висячий якорь #oplata (такого id нет) → 3", c == 3 and "висячий якорь" in out_))
    c, out_ = run(proj("k3-yakor-est", visyak.replace("</section>", '</section><section id="oplata"><h2>Оплата</h2></section>'),
                       man(good_v), ["kab.png"]))
    res.append(("(д, круг 3) тот же якорь #oplata при существующем id=\"oplata\" → 0 (парный случай)", c == 0))
    sosed = proj("k3-yakor-sosed", visyak, man(good_v), ["kab.png"])
    os.makedirs(os.path.join(os.path.dirname(sosed), "refs", "oplata"), exist_ok=True)
    json.dump({"block": "oplata", "exemplars": []},
              open(os.path.join(os.path.dirname(sosed), "refs", "oplata", "_manifest.json"), "w", encoding="utf-8"))
    c, out_ = run(sosed)
    res.append(("(д, круг 3) якорь на соседний экран с папкой манифеста refs/oplata/ на экране-одиночке → 0", c == 0))
    c, out_ = run(proj("k3-yakor-staryi", '<section><h1>Курс</h1><a href="#oplata">К оплате</a></section>', None))
    res.append(("(д, круг 3) висячий якорь на билде без манифеста идеи → предупреждение, код 0",
                c == 0 and "висячий якорь" in out_ and "⚠️" in out_))
    kir = clean.replace("</section>", '<a href="ССЫЛКА_НА_ОПЛАТУ">Забрать</a></section>')
    c, out_ = run(proj("k3-imya-kirillica", kir, man(good_v), ["kab.png"]))
    res.append(("(круг 3) href=\"ССЫЛКА_НА_ОПЛАТУ\" на экране идеи без объявления → 3",
                c == 3 and "заглушка адреса в целевой кнопке" in out_))
    vse = True
    for k, zn in enumerate(['href="&lt;PAYMENT_URL&gt;"', 'href="[ссылка на оплату]"']):
        c, out_ = run(proj(f"k3-imya-skobki-{k}", clean.replace("</section>", f'<a {zn}>Забрать</a></section>'),
                           man(good_v), ["kab.png"]))
        vse = vse and c == 3 and "заглушка адреса в целевой кнопке" in out_
    res.append(("(круг 3) имя-заглушка в угловых и квадратных скобках (<PAYMENT_URL>, [ссылка]) → 3", vse))
    hero_k = hero_s.replace("</section>", '<a href="PAYMENT_URL">Забрать</a><a href="#">Подробнее</a></section>')
    c, out_ = run(sajt("k3-sajt-cta-plus", "<html><body>" + hero_k + method_s + "</body></html>", ma, ["kab.png", "shema.png"]))
    res.append(("(круг 3) сайт: в экране с объявленным cta вторая ссылка href=\"#\" → 3", c == 3))

    ok = sum(1 for _, x in res if x)
    print(f"━━ realism-audit selftest: {ok}/{len(res)} ━━")
    for name, x in res:
        print(f"  {'OK  ' if x else 'FAIL'}  {name}")
    return 0 if ok == len(res) else 1


def main():
    a = sys.argv[1:]
    if "--selftest" in a:
        sys.exit(selftest())
    if not a or a[0].startswith("--"):
        print(__doc__)
        sys.exit(2)
    html_path = os.path.abspath(os.path.expanduser(a[0]))
    mans, pov = [], None
    strogo = "--strogo" in a  # калибровка: мусорная часть красным и без манифеста идеи
    i = 1
    while i < len(a):
        if a[i] == "--manifest" and i + 1 < len(a):
            mans.append(os.path.abspath(os.path.expanduser(a[i + 1])))
            i += 2
            continue
        if a[i] == "--poverkhnost" and i + 1 < len(a):
            pov = a[i + 1].strip().lower()
            if pov not in ("persuade", "read", "operate", "experience"):
                print(f"неизвестная поверхность {pov}")
                sys.exit(2)
            i += 2
            continue
        i += 1
    sys.exit(audit(html_path, mans, pov, strogo=strogo))


if __name__ == "__main__":
    main()
