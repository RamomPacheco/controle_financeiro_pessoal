---
name: bug-hunter
description: >
  Apply bug detection, diagnosis, and prevention standards when the user
  reports an error, unexpected behavior, failing test, or asks to review
  code for potential issues. Activate when the user shares a stack trace,
  describes a bug, asks "why is this failing", or requests a code review
  focused on correctness.
---

# Bug Hunter — Detection, Fix & Prevention

## Step 1 — Understand before touching code
Before suggesting any fix:
- What is the expected behavior?
- What is the actual behavior?
- Is it reproducible? Always? Under specific conditions?
- When did it start? Last change that touched this area?

Never fix a symptom without understanding the cause.

---

## Step 2 — Diagnose (read the signal)

### Stack trace
- Read bottom-up: the root cause is usually at the bottom, not the top.
- Identify the exact file, line, and function where it originated.
- Distinguish: is this your code or a library? If library — the bug is in how you're calling it.

### Common patterns by error type

**NullPointerError / AttributeError / TypeError**
→ Something is None/null/undefined where a value was expected.
→ Check: where does this variable get assigned? Can that path return None?

**IndexError / KeyError**
→ Accessing a position or key that doesn't exist.
→ Check: is the list/dict empty? Did the key change? Use `.get()` with default.

**ImportError / ModuleNotFoundError**
→ Wrong environment, missing dependency, or circular import.
→ Check: is the venv active? Is the package in pyproject.toml? Is there a circular import?

**Timeout / ConnectionError**
→ External service (API, DB, Redis) not responding or taking too long.
→ Check: is the service up? Is the URL/port correct? Is there a retry/timeout configured?

**Wrong output (no error, wrong result)**
→ Logic bug — hardest to find.
→ Strategy: add assertions at each step, print intermediate values, reduce to the smallest input that still reproduces the problem.

**Flaky test (passes sometimes, fails sometimes)**
→ Almost always: shared mutable state, time dependency, or async race condition.
→ Fix: isolate state per test, mock time/random, fix async ordering.

**Works locally, fails in CI/production**
→ Environment difference: missing env var, different OS, different Python/Node version, missing file, timezone.
→ Check env vars, Docker config, dependency versions.

---

## Step 3 — Fix

- Fix the root cause, not the symptom.
- One change at a time — don't fix 3 things at once. You won't know what worked.
- After the fix: write a test that would have caught this bug. If you can't, the fix isn't solid.
- If the fix is a workaround (not the real cause): document it with a comment explaining why.

---

## Step 4 — Prevent (before the bug exists)

### Input validation
- Validate all external input at the boundary (API, file, webhook, user form).
- Use Pydantic (Python) or Zod (TypeScript) — not manual if/else chains.
- Never trust: query params, request bodies, file contents, env vars without validation.

### Defensive coding
- Explicit over implicit: never rely on default mutable arguments (`def f(x=[])` in Python is a trap).
- Check return values — don't assume a function succeeded.
- Use `Optional[T]` / `T | None` and handle the None path explicitly.
- Avoid silent failures: never catch an exception and do nothing with it.

### Type safety
- Python: type hints everywhere + run `mypy` or `pyright` in CI.
- TypeScript: strict mode. No `any`. No `as` casting without comment explaining why.

### State management
- Avoid shared mutable state between threads/async tasks — it creates race conditions.
- In async code (FastAPI, asyncio): be explicit about what runs concurrently.
- In React: don't mutate state directly — always use setState/dispatch.

### Boundaries and limits
- Set timeouts on every external call (HTTP, DB query, queue consumer).
- Set max size on inputs (file upload, list length, string length).
- Log what goes in and what comes out at service boundaries — makes reproduction easier.

---

## Debugging tools by language

### Python
- `pdb` / `breakpoint()` — built-in debugger, add where the bug occurs
- `logging` with level DEBUG — more useful than print in production code
- `traceback.format_exc()` — capture full stack trace in except blocks
- `mypy` / `pyright` — catch type errors before runtime
- `pytest --tb=short -x` — stop at first failure, short traceback

### JavaScript / TypeScript
- Browser DevTools → Sources → breakpoints
- `console.trace()` — shows full call stack at that point
- React DevTools — inspect state and props at each component
- `TypeScript strict: true` in tsconfig — catches most type bugs at compile time

### General
- Binary search the bug: comment out half the code, does it still happen? Which half?
- Rubber duck debugging: explain the bug out loud, step by step — you'll often find it yourself.
- Minimal reproduction: reduce to the smallest possible code that still shows the bug.

---

## Code review checklist (prevention)

Before merging any code, verify:
- [ ] All external inputs validated
- [ ] No silent except blocks
- [ ] No hardcoded secrets or magic numbers without constants
- [ ] Every new function has at least one test covering the happy path
- [ ] Edge cases covered: empty input, null/None, max size, concurrent access
- [ ] No TODO left that hides a known bug
- [ ] Error messages are actionable (say what failed AND what to do)
