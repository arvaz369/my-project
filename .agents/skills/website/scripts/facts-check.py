#!/usr/bin/env python3
"""Реестр фактов страницы (закон первой версии, правило 5): каждое число на странице имеет хозяина и источник.

Зачем: на сайте события 31 правка из 151 была про цифры и факты «не те»: сегменты из головы,
личные рекорды автора, поданные как обещание участнику, цифры из прошлого лендинга. Число без строки
в реестре = выдумка или чужой факт, показ и выкладка запрещены.

Реестр: facts.json рядом с index.html, список записей
  {"chislo": "10 000", "tip": "obeshchanie|fakt_avtora|cena|data|uchenik|prochee", "kontekst": "(опц.) кусок текста рядом,
   "istochnik": "файл:строка или https://...", "kak_podano": "строка, как стоит на странице"}
  tip=obeshchanie: результат, который обещан участнику. Если в личном пакете автора стоит
  cifry_v_obeshchaniyah: "usrednennye", такая запись обязана иметь "usrednennoe": true
  (не личный рекорд автора, а усреднённый достижимый ориентир, согласованный с автором).

Запуск:
  python3 facts-check.py <index.html>            проверка: код 0 чисто, 1 есть числа без записи или без источника
  python3 facts-check.py <index.html> --init     черновик facts.json из чисел страницы (источники заполнить руками)
"""

# Windows: весь текст в UTF-8, иначе русские буквы ломают чтение файлов и вывод
import os as _os, sys as _sys
if __name__ == "__main__" and _os.name == "nt" and not _sys.flags.utf8_mode:
    import subprocess as _sp
    _argv = getattr(_sys, "orig_argv", [_sys.executable] + _sys.argv)
    _sys.exit(_sp.call([_sys.executable, "-X", "utf8"] + _argv[1:], env=dict(_os.environ, PYTHONUTF8="1")))

import json, os, re, sys, html as H

def visible_text(src):
    s = re.sub(r'(?is)<(script|style|noscript|template)\b.*?</\1>', ' ', src)
    s = re.sub(r'(?is)<!--.*?-->', ' ', s)
    s = re.sub(r'(?s)<[^>]+>', ' ', s)
    return H.unescape(s).replace(' ', ' ')

NUM = re.compile(r'(?<![\w.])(\d{1,3}(?:[  ]\d{3})+|\d+(?:[.,]\d+)?)(?![\w])')

def norm(n):
    return re.sub(r'[\s ]', ' ', n).strip()

def owner_policy():
    p = os.environ.get('WEBSITE_OWNER_PACK') or os.path.expanduser('~/.business/config/website/owner-pack.yml')
    try:
        t = open(p, encoding='utf-8').read()
        m = re.search(r'^cifry_v_obeshchaniyah:\s*"?([\w-]+)', t, re.M)
        return m.group(1) if m else ''
    except Exception:
        return ''

def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if not args:
        print(__doc__); sys.exit(2)
    index = os.path.abspath(args[0]); d = os.path.dirname(index)
    raw = open(index, encoding='utf-8').read()
    text = visible_text(raw)
    # суммы, проценты и «N человек/подписчиков» внутри данных скриптов (подписи лент, карточек) тоже факты страницы
    for blk in re.findall(r'(?is)<script\b[^>]*>(.*?)</script>', raw):
        for lit in re.findall(r'"([^"\\]{6,200})"', blk):
            if re.search(r'\d[\d\s\u00a0]*\s?(?:₽|₸|\$|%|тыс|млн|подписчик|человек|учени|статей|гайд)', lit):
                text += ' \n ' + lit
    found, allctx = {}, {}
    for m in NUM.finditer(text):
        n = norm(m.group(1))
        ctx = re.sub(r'\s+', ' ', text[max(0, m.start() - 40):m.end() + 40].replace('\n', ' ')).strip()
        found.setdefault(n, ctx); allctx.setdefault(n, []).append((ctx, m.start(), m.end()))
    reg_path = os.path.join(d, 'facts.json')
    if '--init' in sys.argv:
        if os.path.exists(reg_path):
            print('facts.json уже есть, не перезаписываю:', reg_path); sys.exit(1)
        rows = [{"chislo": n, "tip": "", "istochnik": "", "kak_podano": c} for n, c in sorted(found.items())]
        json.dump(rows, open(reg_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print(f'черновик реестра: {reg_path}, чисел {len(rows)}; заполни tip и istochnik у каждого'); sys.exit(0)
    if not os.path.exists(reg_path):
        print(f'FAIL нет реестра фактов {reg_path}: python3 facts-check.py {index} --init, потом заполнить'); sys.exit(1)
    # одно число может значить разное («2» = номер агента и «2 оплаты»): несколько записей с полем kontekst (кусок текста рядом)
    allreg = json.load(open(reg_path, encoding='utf-8'))
    reg = {}
    for r in allreg: reg.setdefault(norm(r.get('chislo', '')), []).append(r)
    pol = owner_policy(); fails = []
    for n in sorted(found):
        rs = reg.get(n)
        if not rs:
            fails.append(f'число «{n}» без записи в реестре: …{found[n]}…'); continue
        for ctx, a0, a1 in allctx[n]:
            # запись с kontekst подходит, только если её текст накрывает именно это вхождение числа
            def covers(k):
                k = k.replace('\u00a0', ' ')
                for mm in re.finditer(re.escape(k), text):
                    if mm.start() <= a0 and mm.end() >= a1: return True
                return False
            hit = [r for r in rs if r.get('kontekst') and covers(r['kontekst'])] or [r for r in rs if not r.get('kontekst')]
            if not hit:
                fails.append(f'число «{n}» в новом смысле без записи (нет kontekst под «…{ctx}…»)'); continue
            r = hit[0]
            if not r.get('tip') or not r.get('istochnik'):
                fails.append(f'число «{n}»: нет типа или источника в реестре')
            if r.get('tip') == 'obeshchanie' and pol == 'usrednennye' and not r.get('usrednennoe'):
                fails.append(f'число «{n}» подано как обещание участнику, а автор требует усреднённый ориентир, не личный рекорд (usrednennoe: true после согласования)')
            if len(rs) > 1 and not any(x.get('kontekst') for x in rs):
                pass
    fails = list(dict.fromkeys(fails))
    for f in fails: print('FAIL', f)
    print(f'facts-check: чисел на странице {len(found)}, записей в реестре {len(allreg)}, FAIL {len(fails)}')
    sys.exit(1 if fails else 0)

if __name__ == '__main__':
    main()
