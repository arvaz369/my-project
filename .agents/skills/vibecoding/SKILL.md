---
name: vibecoding
description: "Use when building a feature, refactoring, fixing a complex bug, changing architecture, or starting any non-trivial coding task. 12-stage verified dev workflow from research to deploy."
---

> **Windows.** Команды в этом скилле записаны для PowerShell: Python вызывается `py -3`, Node-команды `npm.cmd` и `npx.cmd`. Нет `py` или `py -3` открывает Microsoft Store: Python не установлен, предложи `winget install Python.Python.3.13` и жди «да» (Python из Microsoft Store не подходит: в нём нет `py`). Только что поставил программу, а команда не находится: перезапусти программу или вызови её по полному пути. Текстовые файлы пиши в UTF-8 без BOM

# Вайбкодинг — Adaptive Development Workflow


## Core Principle

**Code to solve problems, not code for code's sake.**

Before EVERY change ask: "Does this actually solve our problem? Is this the most efficient solution?"
If the answer isn't clear — stop, research alternatives, pick the best one.

### 4 Behavioral Rules (Karpathy)

The 12 stages enforce these behaviors. Internalize them — they apply to every change.

1. **Think Before Coding** — State assumptions explicitly. Present multiple interpretations instead of picking silently. Push back when a simpler approach exists. Stop and ask when something is unclear. *(Enforced by Stage 1 Research + Stage 3 Challenge Loop.)*

2. **Simplicity First** — No features beyond what was asked. No abstractions for single-use code. No "flexibility" or "configurability" not requested. No error handling for impossible scenarios. If 200 lines could be 50, rewrite. *(Enforced by Core Principle + Stage 3 Challenge Q3 "code for code's sake".)*

3. **Surgical Changes** — Touch only what the user asked for. Don't refactor adjacent code. Match existing style even if you'd do it differently. Drive-by improvements = separate task. Remove only orphans YOUR changes created. *(Enforced by Stage 5 Self-Audit + Stage 7 Impact Analysis.)*

4. **Goal-Driven Execution** — Transform tasks into verifiable success criteria (write tests that fail → make them pass). Loop until verified. Weak criteria like "make it work" require constant clarification. *(Enforced by Stage 4 TDD + Stage 6 Verification.)*

Derived from [Andrej Karpathy's observations](https://x.com/karpathy/status/2015883857489522876) on LLM coding pitfalls.

---

## Pick Your Mode

Not every task needs the full pipeline.

| Size | Examples | Mode | Stages |
|------|----------|------|--------|
| **мелко** (S) | Баг-фикс, мелкая правка, 1-2 файла | Lightweight | 1 → 4 → 5 → 6 → 7 → Gates (skip spec/plan) |
| **средне** (M) | Новая фича, рефактор, 3-10 файлов | Standard | Stages 1-10 |
| **масштабно** (L) | Архитектура, новый сервис, 10+ файлов | Full | Stages 1-12 (all) |

**How stages relate:** Stages 5-6-7 (Self-Audit, Verification, Impact) run **inside each implementation phase** as an inner loop. Stages 8-12 run **once after all phases complete** as an outer loop.

---

## Context Management (ALWAYS applies)

### Context Discipline (rescaled for our stack)
Quality still degrades when context is overloaded ("Dumb Zone"), but do NOT copy the old "40% / compact at 50%" numbers: they were tuned for ~200K windows. Окно контекста задаёт твоя программа, жёстких порогов в процентах не фиксируем: контекст держим тонким через Progressive Disclosure и сводки сабагентов. So:
- Keep working context lean via Progressive Disclosure (below) and sub-agent summaries, not a fixed % trigger
- Manual `/compact` only before a heavy fresh stage (research → plan → implement) or when answer quality visibly drops, not on a threshold
- If a stage's context got polluted: save a handoff artifact → `/clear` → restart pointed at the artifact

### Fresh Context Between Stages
Every major stage = clean context window:
1. Save stage artifact (research / spec / plan / handoff)
2. `/clear`
3. Start new stage pointing the agent to the artifact path

### Handoff Protocol
Before `/clear` always create `progress/<task>-handoff.md`.
See `templates/handoff.md` for format.

### Progressive Disclosure
Don't dump the entire codebase into context:
- Research: sub-agents → compact summary
- Planning: summary + key interfaces only
- Implementation: only files for current phase
- In AGENTS.md: `"For details, see path/to/docs.md"` (not @file)

---

## Stage 1: Deep Research

**Mode: Read-Only. No code. No changes.**

- Launch parallel Explore agents (1 per area: structure, patterns, deps, tests)
- **WebSearch: Who has already solved this problem? How did they solve it? What is the most efficient known solution?** Don't reinvent — find the best existing approach first.
- **Analyze all findings and make a conclusion: which solution is the BEST and why.** The research artifact must end with a clear recommendation, not just a list of options.
  (see `templates/research.md` for format)

**→ `/clear`**

---

## Stage 2: Spec / PRD

**Mode: Read + Write only in specs/. No code.**

**Spec = WHAT and WHY. Not how. Spec = contract.**

- Create `specs/YYYY-MM-DD-<name>.md`
  (see `templates/spec.md` for format)
- Key sections: Problem, Goal, Scope, Acceptance Criteria, Constraints, Non-Goals

**Skip for size S tasks.**
**→ `/clear`**

---

## Stage 3: Planning + Questions

**Mode: Read + Write only in plans/. No code yet.**

- Launch Plan agents to check the approach
- Find gaps: what's unthought? What edge cases? What could break?
- **Be creative and proactive: anticipate ALL possible problems BEFORE writing code.** Think several steps ahead. What could go wrong in a week? A month? Under load? With unexpected user behavior? Solve problems before they exist.
- **WebSearch: How have others solved this exact problem? What libraries/patterns exist? What's the proven best practice?** Choose the most efficient solution, not the first one that comes to mind.
- After Plan agents verify the approach — **rewrite the plan into an improved version** incorporating all findings, edge cases, and research results. Not just patch it — rewrite it better.

### Challenge Loop (mandatory before finalizing plan)

```
Before finalizing the plan, answer 3 questions:

1. DOES THIS SOLVE THE PROBLEM?
   Compare every plan item against acceptance criteria from spec.
   If any criterion is uncovered — the plan is incomplete.

2. IS THIS THE MOST EFFICIENT SOLUTION?
   Search: who has already solved this problem? What approach did they use?
   Name 2-3 alternative approaches (including ones found via research).
   For each: pros, cons, effort.
   Justify why the chosen approach is better than all alternatives.

3. IS THERE "CODE FOR CODE'S SAKE"?
   Every change must directly serve acceptance criteria.
   If a change isn't tied to solving the problem — remove it.
   Drive-by refactoring = separate task, not part of this one.
```

### Annotation Cycle
1. Агент набрасывает план отдельным файлом в `plans/`
2. Ты открываешь этот файл в редакторе
3. Прямо в файле оставляешь пометки строками `> NOTE:`
4. Говоришь агенту: «отработай все пометки, код пока не пиши»
5. Повторяешь, пока пометок не останется

### Questions for User
- Only for real forks where there's a genuine decision to make
- Use AskUserQuestion with options
- For each question: **recommend which option you think is best and why**
- Don't ask the obvious

### Final Plan
Create `plans/YYYY-MM-DD-<name>.md`
(see `templates/plan.md` for full template with Challenge Log, phases, prompts)

**→ `/clear`**

---

## Stage 4: Phased Implementation

**Each phase = separate session, fresh context, feature branch.**

Phases can be run **in parallel** via separate agent sessions/terminals when they don't depend on each other. Check the plan for dependencies before parallelizing.

**Guard phrase to start coding (scoped):** For L-size tasks (architecture / new service / irreversible) present the plan, get explicit approval, then start; the trigger `"Implement Phase N according to plan."` applies here. For S/M tasks, and ALWAYS in autonomous / ЭФИР mode ("делай сам / доведи сам"), approval is implicit: do NOT idle waiting for a trigger phrase (Rule #1: drive to result). The guard disciplines big irreversible work, it must never stall autonomous execution.

Order within each phase:
1. Create/switch to feature branch: `feature/<task>`
2. Update status → `in_progress`
3. **TDD**: tests FIRST (red)
4. **Implement**: code to make tests pass (green)
5. **Refactor** (if needed)
6. **Self-Audit** (Stage 5)
7. **Verification** (Stage 6)
8. **Impact Analysis** (Stage 7)
9. **Gates** (see Gates section)
10. **Commit** (checkpoint)
11. Status → `completed`, write to Changelog
12. **Handoff** → `/clear`

### Parallel Dispatch Discipline

Когда фазы независимы (нет shared state, нет file conflicts), запускать subagent'ы параллельно. Правила prompt structure для каждого subagent:

1. **Focused** - один subagent = один problem domain. Не «fix all tests», а «fix agent-tool-abort.test.ts».
2. **Self-contained** - paste все нужные ошибки / file paths / test names прямо в prompt. Не отсылать subagent читать сессионный контекст.
3. **Constraints** - явно «Do NOT change production code» или «Fix tests only». Без этого agent рефакторит лишнее.
4. **Specific output contract** - «Return: summary of root cause + changes made». Vague output = ты не знаешь что изменилось.

**When NOT parallel:**
- Failures related (fix one might fix others) - investigate together first
- Need full system context to understand
- Exploratory debugging (не знаешь ещё что сломано)
- Shared state (agents would edit same files)

**Real fragility:** 3+ параллельных subagent на >5 мин tasks падают по network. Решение - chunked WebSearch с immediate Write, не один большой research subagent.

### Implementer Status Protocol

Каждый dispatched subagent рапортует одним из 4 статусов:

- **DONE** - задача выполнена, всё зелёное. Proceed к review.
- **DONE_WITH_CONCERNS** - выполнено, но subagent flagнул сомнения. Прочитать concerns ДО review. Если про correctness/scope - fix перед review. Если observations («файл большой») - note и proceed.
- **NEEDS_CONTEXT** - subagent'у не хватает информации. Дать missing context + re-dispatch.
- **BLOCKED** - subagent не может выполнить. Оценить blocker:
  1. Context problem → больше context + re-dispatch тем же model
  2. Reasoning required → подробнее спека и постановка, потом re-dispatch
  3. Task слишком большая → разбить на части
  4. План неверен → escalate к юзеру

**Never** игнорить escalation или force тот же model retry без изменений. Subagent сказал stuck = что-то должно измениться.

### Model Selection Heuristic

Модель выбирается твоей программой, выбирать её под задачу не нужно. Под сложность подстраивается
не модель, а подход: чем шире затрагиваемая площадь кода, тем подробнее спека и мельче шаги.

Сигналы, что задача сложная и агента стоит попросить рассуждать тщательнее (подробнее спека, мельче шаги, отдельный проход review):
- Touches >5 файлов с integration concerns
- Требует design judgment, не mechanical mapping
- Cross-cutting refactor с unclear scope

---

## Stage 5: Self-Audit (after each phase)

**Mandatory BEFORE marking `completed`:**

```
Check the phase implementation:

1. SPEC COMPLIANCE
   Open spec. Walk through every acceptance criterion.
   For each: implemented? Where exactly in code?
   If any not covered — finish it.

2. CHALLENGE THE SOLUTION
   Look at the written code with fresh eyes.
   Does this actually solve the problem from spec?
   Is there a simpler/more efficient way?
   Any "code for code's sake" — changes unrelated to the task?
```

---

## Stage 5.5: Systematic Debugging Protocol

**Применяется когда:** test failure / unexpected behavior / production bug / build failure / performance issue.

### The Iron Law

```
NO FIXES WITHOUT ROOT CAUSE INVESTIGATION FIRST
```

Quick patches маскируют underlying issues. Random fixes создают новые баги. Если Phase 1 не пройдена, fix не предлагать.

### 4 Phases

**Phase 1. Root Cause Investigation**

1. Прочитать error messages полностью (stack traces, line numbers, error codes). Не «X failed», а точная цитата.
2. Reproduce consistently. Если не reproducible, gather more data, не guess.
3. Check recent changes (git diff, new deps, config changes, env diffs).
4. **Multi-component evidence gathering** (для систем с layers - CI → build → sign / API → service → DB):
   - Добавить логи на КАЖДОЙ component boundary
   - Прогнать раз для evidence WHERE breaks
   - Анализ → identify failing layer → investigate именно его
   - Пример (CI signing):
     ```powershell
     # Layer 1: workflow secrets
     "IDENTITY: " + $(if ($env:IDENTITY) { 'SET' } else { 'UNSET' })
     # Layer 2: build env
     if (-not (Get-ChildItem Env: | Where-Object Name -like '*IDENTITY*')) { "IDENTITY not in env" }
     # Layer 3: certificate store
     Get-ChildItem Cert:\CurrentUser\My -CodeSigningCert
     # Layer 4: actual signing
     signtool sign /a /fd SHA256 /v "$env:APP"
     ```
5. Trace data flow backward от bad output до source. Fix at source, не at symptom.

**Phase 2. Pattern Analysis**

- Найти working examples похожего кода в codebase
- Прочитать reference implementation ПОЛНОСТЬЮ (не skim)
- Идентифицировать differences между working и broken
- Понять dependencies / assumptions / config required

**Phase 3. Hypothesis Testing**

- Сформулировать ОДНУ гипотезу: «Я думаю X = root cause потому что Y»
- Test минимально - smallest possible change, one variable at a time
- Сработало → Phase 4. Не сработало → новая гипотеза, НЕ добавлять fixes поверх.
- Не знаешь, скажи «I don't understand X», не притворяйся.

**Phase 4. Implementation**

1. Failing test case (simplest reproduction). MUST exist before fix.
2. ONE fix at a time. Никаких «while I'm here» improvements.
3. Verify: test passes? Other tests intact? Issue actually resolved?

### 3+ Fix Failed = Architectural Problem

Если 3+ attempts провалились, STOP. Это НЕ failed hypothesis, это wrong architecture.

Pattern:
- Каждый fix вскрывает новый shared state / coupling в другом месте
- Fix требует «massive refactoring»
- Fix создаёт новые symptoms elsewhere

Действие: НЕ attempt fix #4. Поставить под вопрос fundamentals - is this pattern sound, or sticking through inertia? Discuss с пользователем architecture vs continue fixing symptoms.

### Red Flags - STOP and Return to Phase 1

Если ловишь себя на:
- «Quick fix for now, investigate later»
- «Just try changing X and see if it works»
- «Skip the test, manually verify»
- «It's probably X, let me fix that»
- «Don't fully understand but this might work»
- Предлагаю solutions ДО tracing data flow
- «One more fix attempt» (уже 2+ tried)

ВСЕ эти = STOP, вернуться в Phase 1.

### Common Rationalizations

- «Issue simple, не нужен процесс» → simple issues тоже имеют root causes. Процесс быстрый для simple.
- «Emergency, нет времени» → systematic FASTER чем guess-and-check thrashing.
- «Сначала try, потом investigate» → first fix задаёт pattern. Делай правильно сразу.
- «Multiple fixes сразу saves time» → не можешь изолировать что сработало. Causes new bugs.
- «Я вижу проблему, фикшу» → seeing symptoms ≠ understanding root cause.

Memory cross- - первопричина + параллельный sweep похожих мест.

---

## Stage 6: Verification — Deep Bug Hunt

**Not just linting. Thoughtful review with false-positive filtering.**

### Step 1: Find errors
```
Check ALL code from this phase for:
- Logic errors (wrong conditions, off-by-one, race conditions)
- Data handling (null/undefined, type mismatches)
- Security (injection, auth bypass, exposed secrets)
- Performance (N+1 queries, memory leaks, unnecessary re-renders)
```

### Step 2: Verify bugs are REAL
```
For EACH found bug:
1. Is this a REAL bug or a false positive?
2. Can you prove this bug is reproducible?
3. If you can't prove it — it's NOT a bug. Don't touch it.

RULE: Don't fix code "for beauty" or "just in case".
Fix ONLY proven bugs that actually affect functionality.
Every "fix" without proof = risk of introducing a new bug.
```

### Step 3: Logic and efficiency check
```
Final code cleanliness check:
- Logic: is the data flow correct from input to output?
- Efficiency: any redundant operations?
- Readability: is the code understandable without comments?
BUT: don't refactor "for beauty". Only if it affects correctness.
```

---

## Stage 7: Impact Analysis — "Did we break anything?"

**The most underestimated stage. 75% of AI agents break previously working code.**

```
MANDATORY CHECK BEFORE MERGE:

1. REGRESSION
   What other modules/functions depend on changed files?
   Run ALL project tests (not just current phase).
   If anything broke — this is priority #1.

2. SIDE EFFECTS
   Did any contracts/interfaces change (API, props, types)?
   If yes — who uses them? Are all consumers updated?

3. THINK AHEAD
   What problems could these changes cause in a week/month?
   Edge cases we haven't tested?
   What happens with: zero data? Huge data? Concurrent requests?
   What if the user does something unexpected?

4. COMPATIBILITY
   Backward compatibility preserved?
   Data migrations needed?
   Feature flags needed for gradual rollout?
```

---

## Stage 8: Integration Check

- All phases `completed` → run gates across entire project
- Explore agents for audit: everything from spec implemented?
- Every acceptance criterion → fulfilled?

---

## Stage 9: Two-Stage Review (fresh context)

**New session. No implementation bias.** Не одну review, а две последовательно, разные lenses.

### Stage 9a: Spec Compliance Review

Цель: проверить что код соответствует spec / acceptance criteria. Не качество, а полнота.

- Открыть spec, пройти каждый acceptance criterion
- Для каждого: implemented? где именно в коде?
- Flag: missing requirements / extra functionality not in spec
- Approve только когда ВСЕ criteria covered, НИЧЕГО extra

**Spec reviewer found issues = NOT done.** Implementer fixes, спек reviewer пересматривает. Repeat до ✅.

### Stage 9b: Code Quality Review

ТОЛЬКО после 9a ✅. Цель: качество, не полнота.

- Launch a fresh reviewer with `agents/code-reviewer.md` as its instructions (Claude Code: a subagent; Antigravity and Codex: a new chat in the same folder)
- Checklist: edge cases, race conditions, backward compat, security, error handling, performance
- Magic numbers, unclear naming, missing tests for edge cases
- If possible: cross-model review (different model checks Claude's work)
- **Warning:** AI reviewing AI has shared blind spots. For critical code, human review is mandatory.

**Never** start 9b пока 9a с open issues. Wrong order = quality review на коде который не делает что должен.

---

## Защити мой сервер

По команде «защити мой сервер» открой server.md рядом с этим скиллом и выполни шаги с владельцем сервера

## Stage 10: Security Scan (for M and L)

```powershell
semgrep --config=auto .
# or
# security-review прогоняй отдельным свежим агентом в новом чате
```

**Manual self-pentest "become the hacker yourself"** — after the automated scan, run 4 quick checks by hand on the running app, then a final OWASP audit prompt:
1. Register with a weak password `123456` → must be rejected.
2. Change another user's id in the URL → must return 403, not someone else's data (IDOR).
3. Click submit 10–15 times fast → must hit 429 (rate-limit).
4. Open `/admin` without logging in → must require auth.
Then: ask the agent — *"do a final security audit of this project as an OWASP expert"*.
> After this manual layer, run the Stage 10 security review once more in a fresh chat.

---

## Stage 11: Fixes + Re-verification

If review/scan found issues:
1. Fix (only proven bugs — rule from Stage 6)
2. Re-run gates
3. Repeat Impact Analysis (Stage 7) — fixes didn't break anything else?
4. Re-review if major changes were made

---

## Stage 12: Cleanup + Deploy

- Archive plan: `Move-Item plans/<file> plans/archive/`
- Keep spec as documentation
- Squash merge → main
- **Deploy — ONLY on explicit user request**

---

## Deterministic Gates

A phase CANNOT be `completed` without passing ALL required gates.

### Tier 1: Required (block the phase)
```powershell
# Frontend
Set-Location frontend
npx.cmd tsc --noEmit          # 0 type errors
npm.cmd run lint              # 0 lint errors
npm.cmd test                  # all tests green
Set-Location ..

# Backend
Set-Location backend
py -3 -m py_compile app/main.py
py -3 -m pytest --tb=short -q
ruff check .
Set-Location ..
```

### Tier 2: Recommended (for M and L)
```powershell
npx.cmd madge --circular src/         # circular dependencies
npm.cmd audit --audit-level=high      # dependency vulnerabilities
py -3 -m pip_audit
```

### Tier 3: Deep Security (for Security Scan stage)
```powershell
semgrep --config=auto .
# or a security review in a fresh chat (in Claude Code the /security-review command)
```

If a gate fails - fix and re-run. Never skip.

---

## Git Discipline

- Each task = `feature/<task>` branch
- Commit after each passed gate (checkpoint for rollback)
- NEVER push to main directly
- Squash merge on completion

---

## Model Recommendations

Модель выбирается твоей программой, отдельной таблицы моделей нет.

---

## Project Structure

```
project/                        # в папке проекта - только его файлы
├── AGENTS.md                   # project brain
├── specs/                      # WHAT and WHY
├── plans/                      # HOW
│   └── archive/                # completed plans
└── progress/                   # handoff files

my-project/<папка скиллов твоей программы>/vibecoding/   # стоит после Промпта 1 урока 1.4
├── SKILL.md                    # ← this file
├── templates/
│   ├── research.md
│   ├── spec.md
│   ├── plan.md
│   └── handoff.md
└── agents/
    └── code-reviewer.md
```
