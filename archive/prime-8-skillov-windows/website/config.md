---
name: website-config
version: "1.0"
last_reviewed: 2026-05-29
description: Конфиг скила website. Точка адаптации процесса создания сайта под конкретного автора - пути к .business/, хостинг, домен, ESP. Сам процесс (workflow) общий.
---

# website config

> Точка адаптации под автора. Скилл `website` одинаков у автора и у учеников. Различие - только этот файл и данные проекта.

## Subject
```yaml
subject:
  name: "<Твоё имя>"
  market: ru            # ru | en | both (EN основной с июня 2026)
  main_site: null       # домен основного сайта (правило «один сайт для всего контента»)
```

## Paths (source of truth для Фазы 0-1)
```yaml
paths:
  funnel: ".business/INDEX.md"
  avatar: ".business/AUDIENCE.md"
  segments: ".business/audience/segments.md"
  objections: ".business/AUDIENCE.md"
  journey: ".business/audience/journey.md"
  products_dir: ".business/products.md"
  project_tasks: "tasks/projects/"           # tasks/projects/<site>.md при старте сайта
```

## Экран: идея или референсы (v3.0)
```yaml
per_screen_refs: optional   # optional = экран доказывается своей идеей (манифест идеи), эталоны по желанию
                            # required = на каждый экран эталоны обязательны; проект переопределяет полем
                            # "per_screen_refs" в .website-state.json. Читает scripts/validate-refs.py
```

## Личный пакет автора (необязательный)
```yaml
owner_pack: ".business/config/website/owner-pack.yml"   # личное: своя дизайн-система, свод уроков, принятые билды
# Переопределение путём в переменной окружения WEBSITE_OWNER_PACK. Файла нет = молчаливый пропуск:
# скилл работает без личного пакета, ничего не падает. Ключи пакета: design_system_skill,
# design_lessons, home_bar (см. references/design-skills-map.md, раздел «Личный пакет»)
```

## Tools per phase (общие, не трогать; синхронно с references/design-skills-map.md и SKILL.md)
```yaml
tools:
  phase_00_brief: ["lp-traffic-temperature-match-review (всегда)", "redesign-existing-projects (сайт уже есть)", "lp-trial-vs-demo-path-decision (SaaS)"]
  phase_00b_blueprint: ["design_system_skill из owner_pack (если есть)", "brandkit (ДНК не из чего запереть)"]
  phase_02_reference: ["extract-design-system (на каждый взятый референс)", "доска 2b собирается агентом, home_bar головой"]
  phase_03_structure: ["lp-objection-map-builder (продающая)", "lp-comparison-page-positioning-review (страница сравнения)", "lp-landing-page-copy-readability-pass (до humaniser)", "journey.json + journey-map-audit.py --journey"]
  phase_04_visual: ["кузница идей references/idea-forge.md", "impeccable init/shape", "stitch-design-taste + stitch (MCP+stitch-loop)", "frontend-design", "design-taste-frontend", "high-end-visual-design (Persuade/Experience)", "minimalist-ui (Read)", "industrial-brutalist-ui (технический мир, утверждён)", "gpt-taste (ломка стопки, хореография)", "emil-design-eng"]
  phase_04b_screen: ["манифест идеи refs/<экран>/_manifest.json", "imagegen-frontend-web / imagegen-frontend-mobile / image-to-code (серые наброски, codex-image)", "финалисты: 2-3 html-варианта + изолированный критик (prototype запускает только автор)", "lp-offer-clarity-diagnosis", "lp-pricing-page-clarity-review"]
  phase_05_tokens: ["design_system_skill из owner_pack (если есть)", "ui-ux-pro-max search.py"]
  phase_06_build: ["21st.dev MCP", "frontend-design", "design-taste-frontend", "impeccable audit/polish/layout/typeset", "pick-ui-library (ручной запуск: читать его SKILL.md)", "mobile-native", "high-end-visual-design", "full-output-enforcement (>300 строк, склейка)", "вставки: ui-record / visual-research (живые); post-image / codex-image только атмосфера без людей и без доказательной нагрузки", "realism-audit.py"]
  phase_07_motion: ["find-animation-opportunities", "animate", "apple-design", "review-animations (ручной запуск: читать его SKILL.md и STANDARDS.md)", "impeccable animate", "motion (React)", "gsap-core/timeline/scrolltrigger/plugins/performance/react", "gsap-utils (пересчёт величин)", "gsap-frameworks (Vue/Nuxt/Svelte)", "react-view-transitions", "animation-vocabulary (расплывчато)", "gpt-taste (хореография)", "emil-design-eng"]
  phase_08_launch: ["wq-web-quality-audit", "lp-page-speed-impact-review", "check-deploy.py", "_shared/put-klienta-gate.md"]
  phase_09_review: ["web-design-guidelines", "impeccable critique/audit", "review-animations (ручной запуск: читать его SKILL.md и STANDARDS.md)", "realism-audit.py", "lp-accessibility-conversion-blocker-check (форма/CTA)", "studio-bar.md + home_bar"]
  phase_10_site: ["lp-landing-page-triage → lp-*", "landing-page-conversion-audit", "impeccable harden/polish", "improve-animations", "journey-map-audit.py --journey --perenos"]
  not_for_web: ["gsap", "three", "lottie", "css-animations", "waapi", "animejs", "typegpu", "tailwind", "single-image"]
  copy_humaniser: "Skill('humaniser') на публичной копи (Фаза 3) - mandatory"
```

## Deploy
```yaml
deploy:
  default: vercel
  ru_hosting_check: "check-host.net IP routing для РФ"
  rule_no_vps_mixing: true        # каждый прод на свой VPS
```

**Для ученика:** заменить `subject`, `main_site`, при необходимости `deploy`. Пути `.business/` — под свой проект. Workflow и правила фаз НЕ трогать.