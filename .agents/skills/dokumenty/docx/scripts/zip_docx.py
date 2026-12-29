#!/usr/bin/env python3
"""Собрать .docx из распакованной папки одинаково на Mac и Windows (замена команды zip).
Вызов: python3 zip_docx.py unpacked out.docx      папка в новый файл, готовый файл не перезаписывает
       python3 zip_docx.py --bez-papok файл.docx  убрать из готового файла записи папок (из-за них Word иногда не открывает)"""

# Windows: весь текст в UTF-8, иначе русские буквы ломают чтение файлов и вывод
import os as _os, sys as _sys
if __name__ == "__main__" and _os.name == "nt" and not _sys.flags.utf8_mode:
    import subprocess as _sp
    _argv = getattr(_sys, "orig_argv", [_sys.executable] + _sys.argv)
    _sys.exit(_sp.call([_sys.executable, "-X", "utf8"] + _argv[1:], env=dict(_os.environ, PYTHONUTF8="1")))

import os, sys, zipfile


def zapisat(dst, pary):
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in sorted(pary, key=lambda x: (x[0] != "[Content_Types].xml", x[0])):
            z.writestr(name, data)


def main(a):
    if len(a) == 2 and a[0] == "--bez-papok":
        with zipfile.ZipFile(a[1]) as z:
            pary = [(i.filename, z.read(i)) for i in z.infolist() if not i.is_dir()]
        zapisat(a[1] + ".tmp", pary)
        os.replace(a[1] + ".tmp", a[1])
        return 0
    if len(a) != 2:
        print(__doc__)
        return 2
    src, dst = a
    if os.path.exists(dst):
        print(f"{dst} уже есть: назови новый файл")
        return 2
    pary = []
    for r, _, fs in os.walk(src):
        for f in fs:
            p = os.path.join(r, f)
            with open(p, "rb") as fh:
                pary.append((os.path.relpath(p, src).replace(os.sep, "/"), fh.read()))
    zapisat(dst, pary)
    print("готово:", dst, len(pary), "частей")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
