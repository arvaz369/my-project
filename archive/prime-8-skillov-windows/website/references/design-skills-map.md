# Карта дизайн-скиллов website v3.0: кто, в какой фазе, по какому условию

> Зачем файл. Слово автора 05.10.2026: «Убедись, что мы там все скилы по дизайну используем внутри него». Здесь каждый установленный скилл, годный для сайта, с фазой, условием вызова, формой вызова и уликой. Скилл без условия = скилл, который никто не зовёт. Сводка по фазам живёт в `SKILL.md` («Оркестрация инструментов по фазам») и в `config.md` → `tools`, обе синхронны с этой картой
>
> Правило честности (`SKILL.md`, анти-паттерн «Пропуск ДИЗАЙН-подфаз»): «зовётся» = реальный вызов с уликой в ответе (строка запуска скилла или вывод команды). Пересказ правил скилла своими словами вызовом не считается
>
> Ключ вызова = имя папки скилла в `.agents/skills/` (так их показывает список скиллов). У части скиллов поле `name` во фронтматтере другое (`lp-*` без префикса, `wq-*` без префикса, `react-view-transitions` = `vercel-react-view-transitions`): зовём по имени папки

## Формы вызова
- `Skill('<имя>')` - скилл Claude Code
- `Skill('<имя>')` + режим (`impeccable` `audit`) - скилл с командой
- `codex-image:generate` / `codex-image:edit` - скилл плагина
- скрипт скилла (`scripts/...`) - вывод команды в ответе
- скилл ручного запуска (во фронтматтере скилла `disable-model-invocation: true`) - инструмент Skill его у агента НЕ запускает. Форма для агента: прочитать инструментом Read файл `.agents/skills/<имя>/SKILL.md` (и соседние файлы стандартов скилла) и пройти его пункты по своему коду; улика = пути прочитанных файлов и находки с номером или цитатой пункта. Автор может запустить такой скилл сам командой `/<имя>`. Сейчас их три: `prototype`, `pick-ui-library`, `review-animations`. Писать у них `Skill('<имя>')` нельзя: это обещание без исполнителя, стенд скилла проверяет это по фронтматтеру каждого вызываемого скилла

## Старшинство правил (две ступени по закону 4, действует при любом споре)

**Старшинство, ступень 1 (токены и вкус): токены ДНК 00b и принятого билда (цвет, шрифт, кегль, отступы) > пол ремесла `references/craft-floor.md` > решения фаз (структура Фазы 3, кузница и выбор автора Фазы 4, стратегия экрана 04b) > правила вызванных вкусовых скиллов.** **Старшинство, ступень 2 (запреты реализма): запреты `references/realism-standard.md` (закон 1 из `SKILL.md`) > любые приёмы и сигнатуры, включая взятые из `Design.md` и из принятого билда.** Ступени не спорят: первая решает, какой цвет, шрифт и отступ действует; вторая решает, что нарисованное окно, стикер-уведомление или 3D-деньги (запрещены законом 1) не переносятся в новый экран, даже если они стояли в принятом билде (та же строка в `workflow/06-build.md`, раздел «СТАРШИНСТВО при сборке экрана»). Идея и сигнатура из ядра оффера старше «плотности» и «планки жанра» (закон 4). Вкусовой скилл зовётся за тем, что перечислено у него в «берём». Его жёсткие правила из «не берём» не исполняются, даже если в самом скилле написано «всегда» и «без исключений»: скилл не знает ни ДНК проекта, ни уроков автора, ни гейта реализма. Спор, которого нет в таблице ниже, решается этой же строкой. Уточнение к первой ступени: `Design.md` расходится с живым билдом, который автор принял (`approved: true`), значит принятый билд старше, расхождение записывается строкой в `Design.md` (`workflow/06-build.md`)

| Вкусовой скилл | Берём | Не берём (поимённо) |
|---|---|---|
| design-taste-frontend | анти-слоп проход концепта и экрана: срезанные AI-признаки, запреты дефолтов | не берём, когда спорит с ДНК 00b и `Design.md` по строке старшинства: обязательную тёмную тему, бан кремово-латунной палитры, запрет Playfair, H1 не больше 2 строк, запрет Google Fonts через `<link>`, запрет подписи под кнопкой |
| high-end-visual-design | отступы и воздух, слоистые тени, структуру карточек дорогого вида, запреты дефолтов | кикер-пилюли перед заголовками («Eyebrow Tags»: запрещены `craft-floor.md`, правила `hero-eyebrow-chip` и `kicker-above-heading`); его список шрифтов, когда шрифт заперт ДНК 00b и `Design.md`; его готовые миры стиля поверх выбранного концепта |
| imagegen-frontend-web | серый набросок композиции ОДНОГО ключевого экрана до кода | правило «one image per section. Always. No exceptions» (у нас один набросок на экран, которому он нужен); картинки с людьми и с изображением наших артефактов; набросок в рендер не идёт |
| image-to-code | разбор серого наброска как подсказки композиции | правило «match as closely as possible» (набросок не макет: экран строится по стратегии 04b, копи 3b и `Design.md`, а не подгоняется под картинку); сгенерированная картинка как вставка |
| minimalist-ui | редакционную сетку, типографический контраст, сдержанную палитру для режима Read | правило «no heavy shadows» там, где `Design.md` и уроки автора задают слоистую тень; его палитру поверх запертой ДНК |
| gpt-taste | вариативность раскладки, скролл-хореографию для выбранной идеи | строгую структуру AIDA (структурой владеет Фаза 3); бегущие ленты и плотные bento-сетки как самоцель (движение и сетка служат идее, `craft-floor.md` правило `marquee`) |

## Карта

| Скилл | Фаза (файл) | Условие вызова | Форма вызова | Улика |
|---|---|---|---|---|
| impeccable | 04 `workflow/04-visual.md` (init, shape) · 06 `workflow/06-build.md` (audit, polish, layout, typeset) · 07 `workflow/07-motion.md` (animate) · 09 `workflow/09-self-review.md` (audit, critique) · 10 `workflow/10-site-review.md` (harden, polish) | всегда | `Skill('impeccable')` + команда | запуск скилла, PRODUCT.md в папке сайта, вывод audit |
| frontend-design | 04, 06 | по решающему правилу Фазы 4 (визуал понятен, есть Design.md, редизайн, мелкая страница) | `Skill('frontend-design')` | запуск скилла |
| design-taste-frontend | 04 (анти-слоп концепта, реальным вызовом), 06 (поэкранный pre-flight) | всегда | `Skill('design-taste-frontend')` | запуск скилла, список срезанных AI-признаков |
| high-end-visual-design | 04 `04-visual.md` (контракт направления), 06 `06-build.md` | поверхность Persuade или Experience; на Operate не зовётся | `Skill('high-end-visual-design')` | запуск скилла |
| gpt-taste | 04 кузница идей сайта `04-visual.md`, 07 `07-motion.md` | идея ломает «секции стопкой» или требует сложной скролл-хореографии; правило строгой AIDA не применяется | `Skill('gpt-taste')` | запуск скилла |
| stitch-design-taste | 04 `04-visual.md` перед Stitch | решающее правило выбрало Stitch; кормит промпт Stitch, `Design.md` не заменяет | `Skill('stitch-design-taste')` | запуск скилла |
| stitch-loop | 04, 06 | ветка Stitch | `Skill('stitch-loop')` + Stitch MCP | запуск скилла, макеты Stitch |
| minimalist-ui | 04 `04-visual.md` | направление редакционное, режим Read | `Skill('minimalist-ui')` | запуск скилла |
| industrial-brutalist-ui | 04 `04-visual.md` | выбран технический мир ЦА и автор утвердил его на стопе дизайна | `Skill('industrial-brutalist-ui')` | запуск скилла, «ок» автора на стопе дизайна |
| redesign-existing-projects | 00 `workflow/00-brief.md` | сайт уже существует и задача «сделать лучше» | `Skill('redesign-existing-projects')` | запуск скилла, аудит живого сайта |
| image-to-code | 04b `workflow/04b-screen-strategy.md` (кузница экрана), 06 `06-build.md` | ключевой экран, композицию дешевле увидеть до кода; только серая композиция без людей и без изображения наших артефактов | `Skill('image-to-code')` | запуск скилла, серый набросок в папке экрана |
| imagegen-frontend-web | 04b `04b-screen-strategy.md` | нет референсов и идею нужно увидеть до кода; серая композиция, в рендер не идёт; для 2-3 финалистов предпочесть `prototype` | `Skill('imagegen-frontend-web')` | набросок + запуск скилла |
| imagegen-frontend-mobile | 04b `04b-screen-strategy.md` | главное взаимодействие идеи жестовое на телефоне; серая композиция | `Skill('imagegen-frontend-mobile')` | набросок + запуск скилла |
| brandkit | 00b `workflow/00b-blueprint.md` | ДНК не из чего запереть: нет живого билда, `Design.md` и личной системы | `Skill('brandkit')` | бренд-набор, «ок» автора на стопе 00b |
| full-output-enforcement | 06 `06-build.md`, стадия C склейка | файл длиннее 300 строк или склейка экранов | `Skill('full-output-enforcement')` | файл целиком, без «остальное без изменений» |
| ui-ux-pro-max (папка `ui-ux-pro-max-skill`) | 05 `workflow/05-tokens.md` | всегда | `search.py` скилла | команда и вывод |
| extract-design-system | 02 `workflow/02-reference.md`, кузница экрана при необязательном эталоне | на каждый реально взятый референс | `Skill('extract-design-system')` | `tokens.json` референса |
| личная дизайн-система (ключ `design_system_skill`) | 00b `00b-blueprint.md`, 05 `05-tokens.md` | только из личного пакета (`owner_pack` в `config.md`); нет пакета = не зовётся; при расхождении с ДНК живого билда побеждает ДНК 00b | вызов скилла с именем из ключа `design_system_skill` | запуск скилла, токены в `Design.md` |
| web-design-guidelines | 09 `09-self-review.md` | всегда | `Skill('web-design-guidelines')` | находки file:line |
| pick-ui-library | 06 `workflow/06-build.md` | выбор библиотеки компонентов | скилл ручного запуска: агент читает его `SKILL.md` и берёт библиотеку из его списка; автор может запустить `/pick-ui-library` | путь прочитанного файла и названная строка списка |
| mobile-native | 06 | жесты, safe-area, мобильные паттерны | `Skill('mobile-native')` | запуск скилла |
| prototype | 04b `04b-screen-strategy.md` | автор хочет сам полистать 2-3 варианта экрана в браузере | запускает автор командой `/prototype`, агентом не вызывается (ручной запуск). Финалистов агент решает без него: сам собирает 2-3 html-варианта и отдаёт изолированному критику скринами 390 и 1280 (`references/idea-forge.md`, раздел 3.4) | файлы вариантов, скрины, вердикт критика |
| emil-design-eng | 04 (моушен-сигнатура 5b), 07 | всегда для сигнатуры и микроинтеракций | `Skill('emil-design-eng')` | запуск скилла, рамка частота→цель→кривая→длительность |
| apple-design | 07 `07-motion.md` | физика жестов и пружин | `Skill('apple-design')` | запуск скилла |
| animate | 07 | на каждую точку движения | `Skill('animate')` | запуск скилла |
| find-animation-opportunities | 07 | всегда, до движка: фильтр по элементам выбранной идеи (какие двигать, где движение запрещено) | `Skill('find-animation-opportunities')` | список отобранных элементов идеи с `data-vau` и список отклонённых |
| review-animations | 07 `workflow/07-motion.md`, 09 `workflow/09-self-review.md` | всегда | скилл ручного запуска: агент читает его `SKILL.md` и `STANDARDS.md` и проходит пункты по коду движения; автор может запустить `/review-animations` | пути прочитанных файлов и находки с номером пункта |
| improve-animations | 10 `10-site-review.md` | всегда | `Skill('improve-animations')` | план по всему моушену |
| animation-vocabulary | 07 `07-motion.md` | автор описал движение расплывчато | `Skill('animation-vocabulary')` | точный термин в плане движения |
| motion (Framer Motion, веб) | 06, 07 | React и эффект класса «появление, жест, пружина» | `Skill('motion')` | запуск скилла |
| gsap-core, gsap-timeline, gsap-scrolltrigger, gsap-plugins, gsap-performance, gsap-react | 07 `07-motion.md` | веб-движок движения (React = gsap-react, перед показом gsap-performance) | `Skill('gsap-core')` и др. | запуск скиллов |
| gsap-utils | 07 | эффект требует пересчёта величин (скролл в прогресс, счётчики, привязка к сетке) | `Skill('gsap-utils')` | запуск скилла |
| gsap-frameworks | 07 | сайт на Vue, Nuxt, Svelte | `Skill('gsap-frameworks')` | запуск скилла |
| react-view-transitions | 07 | смена страниц или состояний в React | `Skill('react-view-transitions')` | запуск скилла |
| visual-research | 04b `04b-screen-strategy.md` (вставки в манифесте идеи экрана, `vstavki[]`) и 06 `06-build.md` (шаг вставок), `references/realism-standard.md` | нужна настоящая фотография публичного лица, события, площадки | `Skill('visual-research')` | фото с источником в манифесте экрана |
| ui-record | 04b `04b-screen-strategy.md` (вставка добывается на подфазе идеи экрана) и 06 `06-build.md` (шаг вставок) | продукт = программа с живым веб-интерфейсом; терминал только с утверждения автора | `Skill('ui-record')` | запись или скрин интерфейса во `vstavki[]` |
| post-image | 04b `04b-screen-strategy.md` (атмосфера названа в манифесте идеи экрана) и 06 `06-build.md` (шаг вставок) | атмосферная фотография без людей и без доказательной нагрузки; никогда для пруфа, лица, интерфейса | `Skill('post-image')` | картинка + `data-realism-ok` с причиной или вставка-атмосфера |
| codex-image (плагин: generate, edit) | 04b кузница (наброски), 06 вставки | движок картинок для `imagegen-frontend-web`, `image-to-code`, `post-image`; `edit` только чистит живой скрин, содержание не перерисовывает | `codex-image:generate`, `codex-image:edit` | файл картинки + запись во `vstavki[]` |
| landing-page-conversion-audit | 10 `10-site-review.md` | всегда | `Skill('landing-page-conversion-audit')` | список утечек |
| lp-landing-page-triage | 10 | всегда, первым из `lp-*` | `Skill('lp-landing-page-triage')` | до 3 названных диагностик |
| lp-hero-section-diagnosis, lp-above-the-fold-clarity-review, lp-cta-clarity-check, lp-form-friction-finder, lp-trust-signal-audit, lp-social-proof-strength-audit, lp-mobile-conversion-review, lp-thank-you-page-opportunity-audit, lp-page-length-fit-check | 10 | по выбору сортировщика `lp-landing-page-triage` | `Skill('<имя>')` | вывод диагностики |
| lp-objection-map-builder | 03 `workflow/03-structure.md` | продающая страница: карта возражений до раскладки экранов | `Skill('lp-objection-map-builder')` | карта возражений, строки в `journey.json` |
| lp-offer-clarity-diagnosis | 04b `04b-screen-strategy.md` | есть экран оффера или тарифов | `Skill('lp-offer-clarity-diagnosis')` | вывод диагностики |
| lp-pricing-page-clarity-review | 04b, 10 | есть экран цены | `Skill('lp-pricing-page-clarity-review')` | вывод диагностики |
| lp-traffic-temperature-match-review | 00 `00-brief.md` | всегда: температура трафика определяет длину и порядок экранов | `Skill('lp-traffic-temperature-match-review')` | температура в брифе и `journey.json` |
| lp-landing-page-copy-readability-pass | 3b `03-structure.md` | всегда, ДО humaniser; правки текста только post/longform + humaniser | `Skill('lp-landing-page-copy-readability-pass')` | находки по читаемости |
| lp-accessibility-conversion-blocker-check | 09 `09-self-review.md` | экран с формой или кнопкой целевого действия | `Skill('lp-accessibility-conversion-blocker-check')` | вывод диагностики |
| lp-page-speed-impact-review | 08 `workflow/08-launch.md` | всегда перед деплоем | `Skill('lp-page-speed-impact-review')` | вывод диагностики |
| lp-popup-and-overlay-timing-review | 10 | на сайте есть всплывающее окно | `Skill('lp-popup-and-overlay-timing-review')` | вывод диагностики |
| lp-lead-form-sales-handoff-check | 10 | форма уходит в продажи | `Skill('lp-lead-form-sales-handoff-check')` | вывод диагностики |
| lp-paid-traffic-message-match-audit | 10 | трафик платный | `Skill('lp-paid-traffic-message-match-audit')` | вывод диагностики |
| lp-google-ads-landing-page-experience-review | 10 | трафик из Google Ads | `Skill('lp-google-ads-landing-page-experience-review')` | вывод диагностики |
| lp-comparison-page-positioning-review | 03, 10 | тип сайта = страница сравнения | `Skill('lp-comparison-page-positioning-review')` | вывод диагностики |
| lp-trial-vs-demo-path-decision | 00 `00-brief.md` | SaaS | `Skill('lp-trial-vs-demo-path-decision')` | решение «пробный период или демо» в брифе |
| lp-landing-page-ab-test-readout | после запуска (`10-site-review.md`, блок «после запуска») | есть данные A/B-теста | `Skill('lp-landing-page-ab-test-readout')` | вывод диагностики |
| lp-landing-page-scale-readiness-check | после запуска (`10-site-review.md`) | перед масштабированием трафика | `Skill('lp-landing-page-scale-readiness-check')` | вывод диагностики |
| lp-conversion-leak-finder | после запуска (`10-site-review.md`) | есть аналитика живого сайта | `Skill('lp-conversion-leak-finder')` | вывод диагностики |
| wq-web-quality-audit, wq-core-web-vitals, wq-performance, wq-accessibility, wq-seo, wq-best-practices | 08 `08-launch.md` | всегда перед деплоем | `Skill('wq-web-quality-audit')` (зовёт остальные) | отчёт аудита |
| gsap, three, lottie, css-animations | не подключается | адаптеры видео-движка HyperFrames; на сайте дают перемотку кадров вместо живого интерфейса. Веб закрыт `gsap-*` и `motion`, WebGL = three.js по документации, векторная анимация = dotlottie по документации | - | - |
| waapi, animejs, typegpu, tailwind | не подключается | адаптеры HyperFrames для видео | - | - |
| single-image | не подключается | движок идёт через платный генератор, который зовётся только по явному «да» автора; бесплатный путь картинок закрыт `codex-image` и `post-image` | - | - |

Вне класса (видео, не дизайн сайта): `hyperframes*`, `motion-graphics`, `motion-element`, `motion-storyboard`, `motion-design-prompter`, `website-to-video`, `website-to-hyperframes`, `before-after`, `ui-inventory`, платные генераторы

## Личный пакет автора (`owner_pack`)

Раздаваемый скилл не знает личных имён. Всё личное живёт в файле пакета, путь к нему строкой `owner_pack` в `config.md` (переопределение переменной `WEBSITE_OWNER_PACK`). Файла нет = молчаливый пропуск, ни одна команда не падает. Ключи:

| Ключ | Что | Кто читает |
|---|---|---|
| `design_system_skill` | имя скилла личной дизайн-системы автора | 00b, 05 |
| `design_lessons` | путь к своду дизайн-уроков автора | 04, 09, `references/realism-standard.md` |
| `home_bar` | принятые билды автора (`path`, `rol`) | 02 (голова доски 2b), 09 и `benchmark-standard.md` (домашняя планка), `scripts/selftest.py` (поиск рабочего playwright в их `node_modules`) |
