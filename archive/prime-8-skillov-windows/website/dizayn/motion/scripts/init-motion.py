#!/usr/bin/env python3
"""init-motion.py - Motion Setup Script (Python-порт init-motion.sh).

Automates installation and initial setup for React + Vite + Next.js projects.
Запуск из корня проекта (там, где package.json):
    python3 init-motion.py          (macOS / Linux)
    py init-motion.py               (Windows PowerShell)

Что делает, как оригинал: определяет фреймворк по package.json (Next.js, Vite, Cloudflare
Workers), ставит пакет motion (или framer-motion по выбору при Wrangler) через pnpm, yarn
или npm (что найдётся первым), создаёт src/components, src/hooks и примеры компонентов.
Коды: 1 - нет package.json или сбой записи/ввода; код менеджера пакетов при его сбое;
127 - не найден ни pnpm, ни yarn, ни npm (поставь Node.js: https://nodejs.org).
"""
# Windows: весь текст в UTF-8, иначе русские буквы ломают чтение файлов и вывод
import os as _os, sys as _sys
if __name__ == "__main__" and _os.name == "nt" and not _sys.flags.utf8_mode:
    import subprocess as _sp
    _argv = getattr(_sys, "orig_argv", [_sys.executable] + _sys.argv)
    _sys.exit(_sp.call([_sys.executable, "-X", "utf8"] + _argv[1:], env=dict(_os.environ, PYTHONUTF8="1")))

import os
import shutil
import subprocess
import sys

PROG = os.path.basename(sys.argv[0]) if sys.argv and sys.argv[0] else "init-motion.py"

MOTION_CLIENT_TSX = '''"use client"

// Optimized import for Next.js (reduces client JS bundle)
import * as motion from "motion/react-client"

export { motion }

// Also export commonly used components
export {
  AnimatePresence,
  MotionConfig,
  LazyMotion,
  LayoutGroup,
  useMotionValue,
  useTransform,
  useScroll,
  useSpring,
  useAnimate,
  useInView,
  useDragControls,
} from "motion/react-client"
'''

MOTION_PROVIDER_TSX = '''"use client"

import { MotionConfig } from "motion/react-client"
import { ReactNode } from "react"

export function MotionProvider({ children }: { children: ReactNode }) {
  return (
    <MotionConfig reducedMotion="user">
      {children}
    </MotionConfig>
  )
}
'''

ANIMATED_BUTTON_TSX = '''"use client"

import { motion } from "motion/react-client"

export function AnimatedButton() {
  return (
    <motion.button
      whileHover={{ scale: 1.1 }}
      whileTap={{ scale: 0.95 }}
      className="px-6 py-3 bg-blue-600 text-white rounded-lg font-semibold"
    >
      Hover and Click Me
    </motion.button>
  )
}
'''

ANIMATED_EXAMPLE_TSX = '''import { motion } from "motion/react"

export function AnimatedExample() {
  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5 }}
      className="p-6 bg-blue-100 rounded-lg"
    >
      <h2 className="text-xl font-bold">Motion Animation</h2>
      <p>This component fades in and slides up on mount.</p>
    </motion.div>
  )
}
'''


def say(*lines):
    for line in lines:
        sys.stdout.write(line + "\n")
    sys.stdout.flush()


def err(msg):
    sys.stdout.flush()
    sys.stderr.write(msg + "\n")
    sys.stderr.flush()


def file_contains(path, needles):
    """Как grep -q: True, если хоть одна строка содержит хоть одну из подстрок.
    Нечитаемый файл = сообщение grep в stderr и False (как в оригинале)."""
    try:
        with open(path, "rb") as fh:
            text = fh.read().decode("utf-8", errors="surrogateescape")
    except OSError as exc:
        err("grep: %s: %s" % (path, exc.strerror or exc))
        return False
    return any(n in text for n in needles)


def read_line_like_bash(prompt):
    """Как `read -p PROMPT var` (без -r): подсказка в stderr только при вводе с терминала,
    обратная косая экранирует символ, пробелы по краям срезаются. Конец ввода без перевода
    строки = сбой read, оригинал под set -e завершается кодом 1."""
    if sys.stdin is None:
        sys.exit(1)
    if sys.stdin.isatty():
        sys.stdout.flush()
        sys.stderr.write(prompt)
        sys.stderr.flush()
    buf = []
    while True:
        line = sys.stdin.readline()
        if not line.endswith("\n"):
            sys.exit(1)
        body = line[:-1]
        cont = False
        i = 0
        while i < len(body):
            ch = body[i]
            if ch == "\\":
                if i + 1 < len(body):
                    buf.append(body[i + 1])
                    i += 2
                    continue
                cont = True  # обратная косая в конце строки = продолжение на следующей
                i += 1
                continue
            buf.append(ch)
            i += 1
        if not cont:
            break
    return "".join(buf).strip(" \t\n")


def run_pkg(pm, args):
    exe = shutil.which(pm)
    if not exe:
        err("%s: %s: command not found (поставь Node.js с https://nodejs.org, вместе с ним придёт npm)" % (PROG, pm))
        sys.exit(127)
    sys.stdout.flush()
    sys.stderr.flush()
    rc = subprocess.call([exe] + args)
    if rc != 0:
        sys.exit(128 - rc if rc < 0 else rc)


def write_file(path, content):
    try:
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(content)
    except OSError as exc:
        err("%s: %s: %s" % (PROG, path, exc.strerror or exc))
        sys.exit(1)


def make_dir(path):
    """Как mkdir -p: при сбое называет первый мешающий компонент пути."""
    try:
        os.makedirs(path, exist_ok=True)
    except OSError as exc:
        bad = path
        prefix = ""
        for part in path.replace("\\", "/").split("/"):
            prefix = os.path.join(prefix, part) if prefix else part
            if os.path.exists(prefix) and not os.path.isdir(prefix):
                bad = prefix
                break
        err("mkdir: %s: %s" % (bad, exc.strerror or exc))
        sys.exit(1)


def main():
    say("🎬 Motion Setup", "===============", "")

    # Check if package.json exists
    if not os.path.isfile("package.json"):
        say("❌ Error: package.json not found", "   Run this script from your project root")
        return 1

    # Detect framework
    using_nextjs = False
    using_vite = False
    using_cloudflare = False

    if file_contains("package.json", ['"next"']):
        using_nextjs = True
        say("✅ Detected: Next.js project")
    elif file_contains("package.json", ['"vite"']):
        using_vite = True
        say("✅ Detected: Vite project")
    else:
        say("⚠️  Could not detect framework (Next.js or Vite)", "   Will proceed with generic setup")

    # Check for Cloudflare Workers
    if file_contains("package.json", ["@cloudflare/vite-plugin", "wrangler"]):
        using_cloudflare = True
        say("🔍 Detected: Cloudflare Workers project", "",
            "⚠️  WARNING: Motion has build compatibility issues with Wrangler",
            "   Recommendation: Use framer-motion v12.23.24 instead", "")
        choice = read_line_like_bash(
            "Continue with Motion (may cause build errors) or use framer-motion? [motion/framer]: ")
        package = "framer-motion" if choice == "framer" else "motion"
    else:
        package = "motion"

    say("")

    # Detect package manager
    if shutil.which("pnpm"):
        pkg_manager = "pnpm"
    elif shutil.which("yarn"):
        pkg_manager = "yarn"
    else:
        pkg_manager = "npm"

    # Install Motion
    say("📦 Installing %s using %s..." % (package, pkg_manager))
    if pkg_manager == "pnpm":
        run_pkg("pnpm", ["add", package])
    elif pkg_manager == "yarn":
        run_pkg("yarn", ["add", package])
    else:
        run_pkg("npm", ["install", package])

    say("✅ Package installed", "")

    # Create directories
    make_dir(os.path.join("src", "components"))
    make_dir(os.path.join("src", "hooks"))

    # Next.js specific setup
    if using_nextjs:
        say("📝 Creating Next.js App Router Client Component wrapper...")
        write_file(os.path.join("src", "components", "motion-client.tsx"), MOTION_CLIENT_TSX)
        say("✅ Created: src/components/motion-client.tsx", "")
        write_file(os.path.join("src", "components", "MotionProvider.tsx"), MOTION_PROVIDER_TSX)
        say("✅ Created: src/components/MotionProvider.tsx", "")
        write_file(os.path.join("src", "components", "AnimatedButton.tsx"), ANIMATED_BUTTON_TSX)
        say("✅ Created: src/components/AnimatedButton.tsx", "")

    # Vite specific setup
    if using_vite:
        say("📝 Creating Vite example component...")
        write_file(os.path.join("src", "components", "AnimatedExample.tsx"), ANIMATED_EXAMPLE_TSX)
        say("✅ Created: src/components/AnimatedExample.tsx", "")

    # Summary
    say("✨ Setup complete!", "", "Next steps:", "")

    if using_nextjs:
        say("1. Add MotionProvider to your root layout:",
            "   // src/app/layout.tsx",
            "   import { MotionProvider } from '@/components/MotionProvider'",
            "   ",
            "   export default function RootLayout({ children }) {",
            "     return (",
            "       <html>",
            "         <body>",
            "           <MotionProvider>",
            "             {children}",
            "           </MotionProvider>",
            "         </body>",
            "       </html>",
            "     )",
            "   }",
            "",
            "2. Use Motion in any component:",
            "   import { motion } from '@/components/motion-client'",
            "   ",
            "   <motion.div animate={{ opacity: 1 }}>Content</motion.div>",
            "",
            "3. See example:",
            "   import { AnimatedButton } from '@/components/AnimatedButton'",
            "")
    elif using_vite:
        say("1. Import the example component:",
            "   import { AnimatedExample } from '@/components/AnimatedExample'",
            "",
            "2. Use it in your app:",
            "   <AnimatedExample />",
            "")

    say("4. Check templates/ folder for more examples:",
        "   - Modal dialogs",
        "   - Accordions",
        "   - Carousels",
        "   - Scroll animations",
        "   - Layout transitions",
        "")

    if using_cloudflare:
        say("⚠️  IMPORTANT (Cloudflare Workers):",
            "   Monitor GitHub issue #2918 for Motion + Wrangler compatibility",
            "   Consider using framer-motion v12.23.24 if build errors occur",
            "")

    say("📚 Documentation:",
        "   - Official: https://motion.dev/docs/react",
        "   - Skill docs: ../SKILL.md",
        "")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
