# Domain Profile: Software Engineering (`dev`)

Load this profile only for software development, backend/frontend engineering, APIs, mobile apps, or DevOps tasks.

## 1. Exact Version Radar
- Read `project.versions` from the scanner output (`package.json`, `requirements.txt`, `pyproject.toml`, `Cargo.toml`, `go.mod`, `pubspec.yaml`).
- Lock all code generation strictly to those exact major/minor versions. Never emit deprecated APIs or v-mismatch syntax (e.g., Next.js Pages Router when App Router is installed, Pydantic v1 when v2 is locked).

## 2. Codebase Style DNA
- Before modifying an `Existing` repository, inspect 2–3 representative neighbor files to match naming conventions, folder boundaries, error-handling style, typing strictness, and formatter rules.
- Never introduce a new third-party dependency when the standard library or an already-installed package solves the task cleanly.

## 3. Auto-Verify Gate
- Every non-trivial change MUST pass an explicit verification gate before completion:
  1. Static/type check or syntax validation (`py_compile`, `tsc --noEmit`, `dart analyze`, `ruff`, etc.).
  2. Unit/integration tests relevant to the changed files.
  3. Zero regression check on existing test suites.
- Report exact command outcomes; never claim tests pass without executing them.

## 4. Pre-Mortem Focus
- Prioritize: breaking schema/contract changes, missing error paths, race conditions/concurrency, and secret leakage (never read `.env` or credential files).
