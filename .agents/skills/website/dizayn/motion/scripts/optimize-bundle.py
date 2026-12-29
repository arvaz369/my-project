#!/usr/bin/env python3
"""optimize-bundle.py - Motion Bundle Optimizer (Python-порт optimize-bundle.sh).

Shows how to convert the full motion component to LazyMotion for a smaller bundle
(34 KB -> 4.6 KB). Код проекта НЕ меняет, только печатает инструкцию.
Запуск из корня проекта (там, где package.json):
    python3 optimize-bundle.py      (macOS / Linux)
    py optimize-bundle.py           (Windows PowerShell)

Вопрос "Continue? [y/N]" читает ОДНУ клавишу, как `read -n 1`: y/Y - продолжить, иное - выход 0.
Коды: 0 - успех или отказ; 1 - нет package.json, нет motion/framer-motion в нём,
или ввод закончился, не дав ни одного символа (как оригинал под set -e).
"""
# Windows: весь текст в UTF-8, иначе русские буквы ломают чтение файлов и вывод
import os as _os, sys as _sys
if __name__ == "__main__" and _os.name == "nt" and not _sys.flags.utf8_mode:
    import subprocess as _sp
    _argv = getattr(_sys, "orig_argv", [_sys.executable] + _sys.argv)
    _sys.exit(_sp.call([_sys.executable, "-X", "utf8"] + _argv[1:], env=dict(_os.environ, PYTHONUTF8="1")))

import os
import re
import sys

STEP1_PROVIDER = '''// src/components/MotionProvider.tsx (or app/providers.tsx for Next.js)
"use client" // Add this for Next.js App Router

import { LazyMotion, domAnimation } from "motion/react"
import { ReactNode } from "react"

export function MotionProvider({ children }: { children: ReactNode }) {
  return (
    <LazyMotion features={domAnimation}>
      {children}
    </LazyMotion>
  )
}
'''

STEP1_WRAP = '''// For Vite: src/main.tsx or src/App.tsx
import { MotionProvider } from "@/components/MotionProvider"

function App() {
  return (
    <MotionProvider>
      <YourApp />
    </MotionProvider>
  )
}

// For Next.js: app/layout.tsx
import { MotionProvider } from "@/components/MotionProvider"

export default function RootLayout({ children }) {
  return (
    <html>
      <body>
        <MotionProvider>
          {children}
        </MotionProvider>
      </body>
    </html>
  )
}
'''

STEP2_CONVERT = '''// BEFORE:
import { motion } from "motion/react"

<motion.div animate={{ x: 100 }} />

// AFTER:
import { m } from "motion/react"

<m.div animate={{ x: 100 }} />
'''

STEP4_BUILD = '''# Vite
pnpm build
# Check dist/ folder size

# Next.js
pnpm build
# Check .next/ folder size or use @next/bundle-analyzer
'''

STEP5_DOMMAX = '''import { LazyMotion, domMax } from "motion/react"

<LazyMotion features={domMax}>
  {/* Now includes SVG */}
</LazyMotion>
'''


def say(*lines):
    for line in lines:
        sys.stdout.write(line + "\n")
    sys.stdout.flush()


def raw(block):
    sys.stdout.write(block)
    sys.stdout.flush()


def file_contains(path, needles):
    """Как grep -q: True, если хоть одна подстрока есть в файле; нечитаемый файл = False."""
    try:
        with open(path, "rb") as fh:
            text = fh.read().decode("utf-8", errors="surrogateescape")
    except OSError as exc:
        sys.stderr.write("grep: %s: %s\n" % (path, exc.strerror or exc))
        return False
    return any(n in text for n in needles)


def read_one_char(prompt):
    """Как `read -p PROMPT -n 1 -r`: одна клавиша без Enter. Подсказка в stderr только
    при вводе с терминала. None = конец ввода без единого символа (сбой read)."""
    stdin = sys.stdin
    if stdin is None:
        return None
    if not stdin.isatty():
        ch = stdin.read(1)
        if ch == "":
            return None
        return "" if ch == "\n" else ch
    sys.stdout.flush()
    sys.stderr.write(prompt)
    sys.stderr.flush()
    if os.name == "nt":
        import msvcrt
        ch = msvcrt.getwche()  # с эхом, как терминал при read -n
        if ch == "\x03":
            raise KeyboardInterrupt
        return "" if ch in ("\r", "\n") else ch
    import termios
    fd = stdin.fileno()
    old = termios.tcgetattr(fd)
    new = termios.tcgetattr(fd)
    new[3] = new[3] & ~termios.ICANON  # без ожидания Enter, эхо остаётся как у bash
    new[6][termios.VMIN] = 1
    new[6][termios.VTIME] = 0
    try:
        termios.tcsetattr(fd, termios.TCSANOW, new)
        data = os.read(fd, 4)
    finally:
        termios.tcsetattr(fd, termios.TCSANOW, old)
    if not data:
        return None
    ch = data.decode("utf-8", errors="replace")[:1]
    return "" if ch == "\n" else ch


def main():
    say("📦 Motion Bundle Optimizer", "==========================", "")

    # Check if we're in a project with Motion
    if not os.path.isfile("package.json"):
        say("❌ Error: package.json not found")
        return 1

    if not file_contains("package.json", ['"motion"', '"framer-motion"']):
        say("❌ Error: Motion or Framer Motion not found in package.json")
        return 1

    say("✅ Motion detected", "")

    # Estimate current bundle impact
    say("📊 Current bundle impact: ~34 KB (full motion component)",
        "📊 After optimization: ~4.6 KB (LazyMotion + domAnimation)",
        "📊 Savings: ~29.4 KB (~86% reduction)",
        "")

    say("⚠️  This script will:",
        "   1. Show you how to set up LazyMotion",
        "   2. Provide conversion examples",
        "   3. NOT automatically modify your code (manual conversion required)",
        "")

    reply = read_one_char("Continue? [y/N]: ")
    if reply is None:
        return 1  # read не получил ни символа: оригинал под set -e выходит с кодом 1
    say("")
    if not re.fullmatch(r"[Yy]", reply):
        return 0

    say("", "====================", "STEP 1: Add LazyMotion Provider", "====================", "",
        "Create a LazyMotion wrapper component:", "")
    raw(STEP1_PROVIDER)
    say("", "Then wrap your app:", "")
    raw(STEP1_WRAP)

    say("", "====================", "STEP 2: Convert Components", "====================", "",
        "Change all 'motion' imports to 'm':", "")
    raw(STEP2_CONVERT)

    say("", "====================", "STEP 3: Find and Replace", "====================", "",
        "Use find-and-replace in your editor:", "",
        "1. Find:    import { motion",
        "   Replace: import { m",
        "",
        "2. Find:    from \"motion/react\"",
        "   Keep as is (or use motion/react-client for Next.js)",
        "",
        "3. Find:    <motion.",
        "   Replace: <m.",
        "",
        "4. Find:    </motion.",
        "   Replace: </m.",
        "")

    say("====================", "STEP 4: Verify Bundle Size", "====================", "",
        "After converting, build your project and check bundle size:", "")
    raw(STEP4_BUILD)

    say("", "Expected results:",
        "  Before: ~34 KB for motion",
        "  After:  ~4.6 KB for LazyMotion + domAnimation",
        "")

    say("====================", "STEP 5: Features Included", "====================", "",
        "domAnimation includes:",
        "  ✅ Transform animations (x, y, scale, rotate)",
        "  ✅ Opacity animations",
        "  ✅ Gestures (hover, tap, drag, pan)",
        "  ✅ Layout animations",
        "  ✅ useScroll, useTransform hooks",
        "  ❌ SVG path animations (use domMax instead)",
        "",
        "If you need SVG animations, use domMax:",
        "")
    raw(STEP5_DOMMAX)

    say("", "Bundle size with domMax: ~6 KB (still better than 34 KB)", "")

    say("====================", "TROUBLESHOOTING", "====================", "",
        "Issue: Animations not working after conversion",
        "Solution: Verify LazyMotion wrapper is at root of component tree",
        "",
        "Issue: SVG animations not working",
        "Solution: Use domMax instead of domAnimation",
        "",
        "Issue: Still seeing large bundle",
        "Solution: Clear cache and rebuild",
        "")

    say("====================", "OPTIMIZATION COMPLETE", "====================", "",
        "Summary:",
        "  1. ✅ Wrap app in <LazyMotion features={domAnimation}>",
        "  2. ✅ Change all motion.* to m.*",
        "  3. ✅ Rebuild and verify bundle size",
        "",
        "Expected bundle reduction: ~86% (34 KB → 4.6 KB)",
        "",
        "📚 Full guide: ../references/performance-optimization.md",
        "")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
