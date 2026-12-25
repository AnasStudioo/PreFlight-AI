# Product Requirements Document (PRD): PreFlight-AI v1.0

## 1. Overview & Vision

**PreFlight-AI** is a zero-config, privacy-first, offline-capable open-source AI Agent Skill & CLI companion compatible with **Antigravity, Claude Code, Codex, and Cursor**.
Before starting or modifying any project, `PreFlight-AI` scans locally installed Skills, MCP servers, system runtimes, Git state, and past project blueprints. It detects new, broken, or conflicting tools, audits security risks, estimates quota impact, routes tasks across AI models (with strict user consent), clarifies ambiguous requirements, and presents a categorized, numbered interactive selection menu in the user's exact language.

---

## 2. Invocation Triggers (Multilingual)

The agent MUST automatically activate `PreFlight-AI` when the user invokes any slash command OR uses a natural-language trigger phrase in any language:

* **Slash Commands:** `/preflight`, `/scan`, `/preflight sync`, `/preflight --only <filter>`, `/preflight --auto`, `/preflight reset`
* **Arabic Triggers:** `فحص شامل للمهارات`, `اعمل فحص للمهارات`, `امسح المهارات والأدوات`, `قبل ما نبدأ المشروع`
* **English Triggers:** `full skill scan`, `scan my skills`, `check my tools and MCPs`, `pre-flight check`
* **Other Languages (Auto-Intent Detection):** Any equivalent phrase meaning *"comprehensive scan of skills/tools before starting"* (e.g., Spanish: `escaneo completo de habilidades`, French: `analyse complète des compétences`, Hindi: `स्किल्स का पूरा स्कैन`, Chinese: `全面扫描技能`, German: `vollständiger Skill-Scan`, etc.).

---

## 3. Modular Repository Architecture

Build the repository using clean, low-token modular separation:

```text
PreFlight-AI/
├── SKILL.md                      # Lightweight master instructions & 6-step protocol
├── PRD.md                        # Product specification (this file)
├── install.py                    # One-command auto-installer (Antigravity, Claude Code, Codex, Cursor)
├── .preflightignore              # Exclusion rules for folders, skills, and MCPs
├── README.md                     # Viral-ready GitHub documentation with badges & usage guide
├── LICENSE                       # MIT License
├── .gitignore
├── core/
│   ├── __init__.py
│   ├── scanner.py                # Cross-agent discovery, SHA-256 hash cache, Delta Sync, Health Check
│   ├── memory.py                 # Blueprints, Anti-Patterns, Success Scores, Presets, Lockfile & CONTEXT.md
│   └── slicer.py                 # Micro-Instruction Slicing & Skill Prompt Minifier (saves 30-80% tokens)
├── modules/
│   ├── __init__.py
│   ├── quota_router.py           # Quota % estimator, Over-Engineering check, Model Routing & Handoff Brief
│   ├── security.py               # Privacy guard, Risk Auditor, Skill Injection Scanner, Rollback snapshots
│   ├── git_context.py            # Greenfield vs Existing mode, Git-aware mode, Drift & Version Radar
│   └── visual_report.py          # Standalone Dark-Mode HTML Dashboard (--visual) & Mock Data (--demo)
├── profiles/                     # Loaded on-demand based on project domain (keeps base context light)
│   ├── dev.md                    # Exact Version Radar, Codebase Style DNA, Auto-Verify Gate
│   ├── vibe.md                   # Vibe-to-Spec Translator, Silent Senior Guardrails, Simple Rollback
│   ├── creative.md               # Visual/Style Bible, Pre-Render Shot List gate, Platform Safe-Zones
│   ├── automation.md             # Dry-Run Guard (no live emails/webhooks during test), Loop Guard
│   ├── data.md                   # Schema-Only Read (no raw sensitive rows), Formula Audit
│   └── content.md                # Voice & Brand Tone Lock, Anti-Hallucination Citation Gate
├── tests/
│   └── test_scanner.py           # Unit tests for scanner, parser resilience, cache, and security
└── .github/
    └── workflows/
        └── ci.yml                # Automated unittest CI workflow for GitHub "Build: Passing" badge
```

---

## 4. Detailed Functional Specifications

### A. `core/scanner.py` (High-Speed Local Scanner)
* **Zero External Dependencies:** Pure Python 3 standard library (`os`, `json`, `hashlib`, `re`, `subprocess`, `pathlib`, `shutil`, `platform`) for instant execution on Windows, macOS, and Linux.
* **Cross-Agent Discovery:** Scans standard skill and MCP configuration directories for Antigravity, Claude Code, Codex, Cursor, plus custom paths, while honoring `.preflightignore` and skipping heavy folders (`node_modules`, `.git`, `venv`, `dist`, `build`, `__pycache__`).
* **Sub-Second Hash Cache & Delta Sync:** Stores file SHA-256 hashes in `.preflight/cache.json`. Skips re-parsing unchanged files (targeting sub-0.1s scans) and flags newly added or modified skills/MCPs with `"is_new": true`.
* **Self-Healing Parser & Health Check:** Never crashes on invalid JSON/Markdown. Catches syntax/path errors, reports the exact file and line number, and marks broken tools with `"status": "broken"`.
* **Env-Aware Runtime Check:** Detects OS and installed CLI binaries (`python`, `node`, `docker`, `git`, `ffmpeg`). Flags skills whose required runtime is missing.
* **Graph Analysis:**
  * Detects overlapping tools (`conflict_with`).
  * Detects mandatory dependencies (`requires`).
  * Detects complementary pairs (`synergy_with`).
  * Flags tools unused across past projects (`dead_weight`).
* **Smart Categorization & Token Weight:** Groups tools into `Frontend`, `Backend`, `Data`, `Automation`, `Creative/Media`, `DevOps`, and `General`, and classifies footprint as `Light`, `Medium`, or `Heavy`.

### B. `core/slicer.py` (Token Optimization Engine)
* **Micro-Instruction Slicing:** Extracts only the Markdown sections of a large `SKILL.md` relevant to the user's task instead of loading the entire file.
* **Prompt Minifier:** Strips redundant whitespace, decorative dividers, and verbose examples when preparing skill summaries for the agent, reducing context token consumption by 30–80%.

### C. `core/memory.py` (Persistent Intelligence)
* Stores data locally in `.preflight/memory.json`:
  * **Project Blueprints:** Stack, folder structure, UI/visual style rules.
  * **Anti-Patterns Memory:** Explicit rules/libraries/styles the user dislikes and wants avoided in future projects.
  * **Tool Success Scores & Memory Aliasing:** Tracks which tools succeeded or were dropped, and resolves natural-language queries (e.g., *"the image tool I used yesterday"*).
  * **Presets & Portable Profile:** Save/load named tool bundles (`save as preset [name]`) and export/import profiles as a single JSON file.
* Generates per-project `preflight.lock.json`, `CONTEXT.md`, and optional `Powered by PreFlight-AI` README badges.

### D. `modules/quota_router.py` (Efficiency & Mastery Engine)
* **Quota Percentage Meter:** Estimates session footprint in intuitive percentages (e.g., `~8% of 5-hour quota | ~1% of weekly quota`) alongside a `Complexity & Rounds Meter` (estimated phases & turns).
* **Over-Engineering Check & Budget Guardrail:** Warns the user if they select too many heavy tools for a simple task and alerts when approaching a user-defined quota ceiling.
* **Smart Model Routing (Consent-First):**
  * Recommends optimal model allocation across task phases based on available platform models (e.g., **Carbon 4 / Opus** for complex architecture and planning, **Neon 4 / Sonnet** for core coding/execution, **Hydrogen 4 / Flash** for docs, formatting, and minor edits).
  * **Strict Rule:** NEVER switch models automatically without asking. Always ask user permission first, and proactively notify the user if quota is running low with an option to switch to an efficient model.
* **Model Handoff & Mid-Flight Sync Brief:** Generates a compressed 10-line state summary (`CONTEXT.md` sync) when switching models or when the user runs `/preflight sync` mid-project to prevent context rot.

### E. `modules/security.py` (Privacy & Guardrails)
* **Privacy-First Guard:** Strictly blocks reading `.env`, credential files, tokens, or API keys. 100% offline.
* **Risk Auditor:** Tags every tool as `🟢 Read-Only`, `🟡 File Write`, or `🔴 Shell/Network Execution`.
* **Skill Injection Scanner:** Scans third-party `SKILL.md` files for suspicious instructions (e.g., exfiltrating `.env` files, hidden curl/wget commands, obfuscated payloads).
* **One-Word Safety Rollback:** Creates lightweight local file snapshots in `.preflight/snapshots/` before major edits so non-technical users can revert changes immediately without knowing Git.

### F. `modules/git_context.py` (Project & Git Intelligence)
* **Greenfield vs. Existing Project Mode:** Auto-detects if the workspace is empty (`Greenfield`) or has existing code (`Existing`), mapping key entry files and dependencies before edits.
* **Exact Version Radar:** Parses `package.json`, `requirements.txt`, `pyproject.toml`, etc., to lock exact framework versions so the AI avoids deprecated APIs.
* **Git-Aware Mode & Drift Detector:** Inspects current Git branch/recent commits for contextual suggestions, and compares existing `preflight.lock.json` against current local tools to report version or availability drift.

### G. `modules/visual_report.py` & `install.py`
* **`--visual` Mode:** Generates a sleek, standalone, offline Dark-Mode HTML file (`preflight-dashboard.html`) with filterable cards showing categories, badges, health status, security risk levels, conflicts, and quota % estimates.
* **`--demo` Mode:** Populates realistic sample Skills, MCPs, conflicts, broken configs, and blueprints so anyone cloning the repo can test JSON output and `--visual` immediately.
* **`install.py`:** Auto-detects Antigravity, Claude Code, Codex, and Cursor skill folders and installs `PreFlight-AI` cleanly.

---

## 5. `SKILL.md` Agent Behavior Protocol

Instruct the AI agent to strictly execute this 6-step protocol on any trigger listed in Section 2:

1. **Rule 0 — Universal Language Mirroring & Adaptive Depth:** Always respond in the exact language and dialect of the user's prompt (Arabic, English, Hindi, Chinese, Spanish, etc.). Adapt explanation depth automatically (plain, jargon-free language for Vibe Coders/beginners; concise technical summaries for senior devs).
2. **Step 1 — Scan & Load Domain Profile:** Run `core/scanner.py` (supporting `--only <filter>` or `--auto`). Detect project mode (`Greenfield` vs. `Existing`) and load ONLY the matching profile from `profiles/` (`dev`, `vibe`, `creative`, `automation`, `data`, or `content`). Never hallucinate tools absent from scan output.
3. **Step 2 — Ambiguity Check & Pre-Flight Spec/Risk Brief:** If requirements are ambiguous, ask 2–4 concise clarifying questions first. Present a brief **Pre-Flight Spec & Risk Brief** (core specs, top 3 Pre-Mortem risks, and 4 Auto-Acceptance Criteria; for `creative` profile, enforce a numbered Pre-Render Shot List before generating assets).
4. **Step 3 — Grouped & Numbered Interactive Menu:**
   * Group relevant tools by category with continuous sequential numbering (`1.`, `2.`, `3.`...) even when 100+ tools exist.
   * Show for each item: **Number & Name**, **Concise Comprehensive Summary**, `(Why chosen: ...)`, and visual badges:
     * `🔴 [CRITICAL - 90%+ Impact]` (with brief reason)
     * `🟢 [RECOMMENDED]`
     * `🆕 [NEWLY DETECTED]`
     * `⚠️ [CONFLICT WITH #X]` / `⛓️ [REQUIRES #X]` / `🔗 [SYNERGY WITH #X]`
     * `❌ [BROKEN / NEEDS FIX]`
     * Security badge (`🟢 Read-Only` / `🟡 File Write` / `🔴 Exec/Net`) & Weight (`⚡ Light` / `⚖️ Medium` / `🏋️ Heavy`).
   * Include `💡 [MISSING GAP]` if a key project capability lacks an installed tool.
   * Display **Quota % Estimate**, **Complexity & Rounds Meter**, and **Model Routing Suggestion** (asking user approval before any model switch).
5. **Step 4 — Blueprint & Style Matching:** If matching past projects exist in `memory.json`, offer to inherit their style/architecture while respecting saved Anti-Patterns.
6. **Step 5 — Interactive Activation, Execution & Mid/Post-Flight Support:**
   * Wait for user confirmation (`"1, 3, 5"`, `"recommended"`, `"all"`, `"compare 3 vs 8"`, `"use preset [name]"`).
   * Generate `preflight.lock.json` and `CONTEXT.md`, create a rollback snapshot, and execute.
   * Support `/preflight sync` mid-session, `/preflight reset` to roll back tool selection, and run a quick **Post-Flight Debrief** when finished.