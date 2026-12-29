# ✈️ PreFlight-AI (`v1.0.0`)

[![CI](https://github.com/AnasStudioo/PreFlight-AI/actions/workflows/ci.yml/badge.svg)](https://github.com/AnasStudioo/PreFlight-AI/actions/workflows/ci.yml)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-Zero%20(Python%203%20Stdlib)-00E5FF?style=flat-square&logo=python&logoColor=white)](#architecture)
[![Offline & Privacy-First](https://img.shields.io/badge/Privacy-100%25%20Offline-818cf8?style=flat-square&logo=shield&logoColor=white)](#4-privacy--security-guardrails-modulessecuritypy)
[![Agents](https://img.shields.io/badge/Agents-Antigravity%20%7C%20Claude%20Code%20%7C%20Codex%20%7C%20Cursor-f59e0b?style=flat-square)](#supported-agents)
[![License: MIT](https://img.shields.io/badge/License-MIT-22c55e?style=flat-square)](LICENSE)

> **Zero-config, offline-first AI agent skill & pre-project scanner for Antigravity, Claude Code, Codex & Cursor.**

---

## 🎯 The Idea & Problem It Solves

As developers and creators install dozens of AI skills and MCP servers across tools, they quickly lose track of what's installed, burn tokens/quota loading massive `SKILL.md` files, hit broken configs or conflicting tools, and risk running untrusted third-party instructions.

**PreFlight-AI** acts like a pilot's pre-flight checklist before every project: it scans everything locally in a fraction of a second, flags risks and conflicts, slices prompt bloat, estimates quota %, and gets your approval before writing a single line of code.

<!-- Visual Dashboard Screenshot / Demo GIF Placeholder -->
> 🖼️ **Visual Dark-Mode Dashboard Preview:** Run `python core/scanner.py --demo --visual` and open `preflight-dashboard.html` in any browser to inspect the interactive offline dashboard *(screenshot / demo GIF coming soon)*.

---

## 🚀 Core v1.0 Features

1. **Zero-Dependency Local Scanner (`core/scanner.py`):** Pure Python 3 standard library (Windows/macOS/Linux). Discovers skills & MCP configs across **Antigravity, Claude Code, Codex, and Cursor**; respects `.preflightignore`; uses **SHA-256 hash caching** for sub-0.1s scans; **Delta Sync** (`🆕 [NEWLY DETECTED]`); self-healing parser (`❌ [BROKEN]`); runtime checks (`python`, `node`, `docker`, `git`, `ffmpeg`); graph analysis (`⚠️ CONFLICT`, `⛓️ REQUIRES`, `🔗 SYNERGY`, dead-weight detection); and token weight classification (`Light` / `Medium` / `Heavy`).
2. **Token Optimization Engine (`core/slicer.py`):** Micro-instruction slicing & prompt minifier that extracts only relevant sections of large `SKILL.md` files, cutting context token usage by **~30–80%**.
3. **Quota Estimator & Smart Model Routing (`modules/quota_router.py`):** Intuitive quota % estimates (e.g., 5-hour & weekly windows), Complexity & Rounds Meter, over-engineering checks, **consent-first model routing** (never switches models without asking), and `/preflight sync` mid-project handoff summaries.
4. **Privacy & Security Guardrails (`modules/security.py`):** 100% offline, strictly blocks reading `.env`/keys/tokens, tags risk levels (`🟢 Read-Only`, `🟡 File Write`, `🔴 Exec/Net`), scans third-party skills for prompt injection, and creates lightweight rollback snapshots in `.preflight/snapshots/`.
5. **Project & Git Intelligence (`modules/git_context.py`):** Auto-detects **Greenfield vs. Existing Project** mode, parses exact framework/package versions (`package.json`, `requirements.txt`, `pyproject.toml`), reads Git branch/commit context, and detects lockfile drift.
6. **Persistent Memory & Blueprints (`core/memory.py`):** Local `memory.json` storing Project Blueprints, Anti-Patterns (what to avoid), tool success scores, natural-language aliasing, named Presets, portable JSON export/import, `preflight.lock.json`, and `CONTEXT.md`.
7. **6 On-Demand Domain Profiles (`profiles/`):** `dev`, `vibe`, `creative` (enforces Pre-Render Shot List), `automation` (Dry-Run & Loop guards), `data` (Schema-Only reads), and `content` (voice lock & citation gate).
8. **Visual Dashboard, Demo & One-Command Installer:** Offline Dark-Mode HTML dashboard (`--visual`), realistic mock demo (`--demo`), auto-installer (`python install.py`), and GitHub Actions CI (`tests/test_scanner.py`).

---

## ⚡ Quick Start

> 💡 **macOS / Linux tip:** Use `python3` instead of `python` if your shell does not alias `python` to Python 3.

```bash
# 1. Clone the repository
git clone https://github.com/AnasStudioo/PreFlight-AI.git
cd PreFlight-AI

# 2. Install into Antigravity, Claude Code, Codex & Cursor (auto-detected)
python install.py

# 3. Try the instant offline Dark-Mode demo dashboard
python core/scanner.py --demo --visual

# 4. Run the full unit test suite
python -m unittest discover tests
```

Optional installer flags:
- `python install.py --all` — install into all 4 supported agents
- `python install.py --target antigravity claude` — install into specific agent(s)
- `python install.py --dry-run` — preview destinations without writing files
- `python install.py --uninstall` — cleanly remove installed skill copies

---

## 🌍 Multilingual Triggers

PreFlight-AI works in the user's exact language and dialect (**Arabic, English, Hindi, Chinese, Spanish, French, German**, and more). Once installed, trigger it in any chat:

| Trigger Type | Examples |
| :--- | :--- |
| **Slash Commands** | `/preflight`, `/scan`, `/preflight sync`, `/preflight --only <filter>`, `/preflight --auto`, `/preflight reset` |
| **Arabic** | `"فحص شامل للمهارات"`, `"اعمل فحص للمهارات"`, `"امسح المهارات والأدوات"`, `"قبل ما نبدأ المشروع"` |
| **English** | `"run a full skill scan"`, `"full skill scan"`, `"scan my skills"`, `"check my tools and MCPs"`, `"pre-flight check"` |
| **Other Languages** | `"escaneo completo de habilidades"` (ES), `"analyse complète des compétences"` (FR), `"स्किल्स का पूरा स्कैन"` (HI), `"全面扫描技能"` (ZH), `"vollständiger Skill-Scan"` (DE) |

---

## 💻 CLI Reference

```bash
# Live cross-agent scan of local Skills & MCPs
python core/scanner.py

# Clean categorized & sequentially numbered menu output
python core/scanner.py --menu

# Directly invoke/load ANY local skill or MCP by name (bypasses `/` slash-menu limits!)
python core/scanner.py --load impeccable
python core/scanner.py --load taste --task "audit landing page UI"

# Filter by category, 'design', 'connected', kind, agent, 'new', or 'broken'
python core/scanner.py --only design
python core/scanner.py --only connected
python core/scanner.py --only broken

# Generate offline interactive dark-mode HTML dashboard
python core/scanner.py --visual

# Auto-select healthy recommended tools and write preflight.lock.json
python core/scanner.py --auto

# Refresh CONTEXT.md mid-session with a compressed 10-line handoff brief
python core/scanner.py --sync

# Create a local rollback snapshot & revert safely without Git
python core/scanner.py --snapshot pre-edit
python core/scanner.py --rollback

# Export / import portable blueprints, presets, and anti-patterns
python core/scanner.py --export-profile my-profile.json
python core/scanner.py --import-profile my-profile.json

# Reset lockfile and scan cache
python core/scanner.py --reset
```

---

## 🏗️ Architecture

Zero external Python dependencies — 100% Python 3 standard library.

```text
PreFlight-AI/
├── SKILL.md                      # Lightweight master protocol & multilingual triggers
├── install.py                    # Cross-platform auto-installer (Antigravity/Claude/Codex/Cursor)
├── .preflightignore              # Exclusion globs for folders, skills, and MCPs
├── core/
│   ├── scanner.py                # Cross-agent discovery, SHA-256 hash cache, Delta Sync, Health Check
│   ├── memory.py                 # Blueprints, Anti-Patterns, Success Scores, Presets, Lockfile & CONTEXT.md
│   └── slicer.py                 # Micro-Instruction Slicing & Prompt Minifier (saves 30-80% tokens)
├── modules/
│   ├── quota_router.py           # Quota % estimator, Over-Engineering check, Consent-First Model Router
│   ├── security.py               # Privacy guard, Risk Auditor, Skill Injection Scanner, Rollback snapshots
│   ├── git_context.py            # Greenfield vs Existing mode, Exact Version Radar, Git & Drift Detector
│   └── visual_report.py          # Standalone Dark-Mode HTML Dashboard (--visual) & Demo Mode (--demo)
├── profiles/                     # On-demand domain guardrails (loaded one at a time)
│   ├── dev.md                    # Exact Version Radar, Codebase Style DNA, Auto-Verify Gate
│   ├── vibe.md                   # Vibe-to-Spec Translator, Silent Senior Guardrails, Simple Rollback
│   ├── creative.md               # Style Bible, Pre-Render Shot List Gate, Platform Safe-Zones
│   ├── automation.md             # Dry-Run Guard, Loop & Idempotency Guard
│   ├── data.md                   # Schema-Only Read, Formula & Metric Audit
│   └── content.md                # Voice & Brand Tone Lock, Anti-Hallucination Citation Gate
├── tests/
│   └── test_scanner.py           # Comprehensive unittest suite
└── .github/workflows/ci.yml      # Cross-OS GitHub Actions CI
```

---

## 🤝 Supported Agents

- **Google Antigravity** (`~/.gemini/antigravity/skills/`)
- **Claude Code** (`~/.claude/skills/`)
- **Codex** (`~/.codex/skills/`)
- **Cursor** (`~/.cursor/skills/`)

---

## 📄 License

Released under the [MIT License](LICENSE).
