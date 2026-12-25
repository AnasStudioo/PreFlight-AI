---
name: preflight-ai
description: Zero-config, offline-capable cross-agent pre-flight scanner, security auditor, quota router, and interactive tool selector for Antigravity, Claude Code, Codex, and Cursor.
version: 1.0.1
---

# PreFlight-AI v1.0 — Master Agent Protocol

Automatically activate this skill before starting or modifying a project whenever the user uses ANY trigger below:

- **Slash Commands:** `/preflight`, `/scan`, `/preflight sync`, `/preflight --only <filter>`, `/preflight --auto`, `/preflight reset`
- **Arabic Triggers:** `فحص شامل للمهارات`, `اعمل فحص للمهارات`, `امسح المهارات والأدوات`, `قبل ما نبدأ المشروع`
- **English Triggers:** `full skill scan`, `scan my skills`, `check my tools and MCPs`, `pre-flight check`
- **Other Languages (Auto-Intent):** Any equivalent phrase meaning *"comprehensive scan of skills/tools before starting"* (e.g., `escaneo completo de habilidades`, `analyse complète des compétences`, `स्किल्स का पूरा स्कैन`, `全面扫描技能`, `vollständiger Skill-Scan`).

---

## Rule 0 — Universal Language Mirroring & Adaptive Depth
1. **Language Mirroring:** Always respond in the exact language and dialect of the user's prompt (Arabic, English, Hindi, Chinese, Spanish, French, German, etc.).
2. **Adaptive Depth:** Match technical depth to the user — plain, jargon-free explanations for Vibe Coders/beginners; concise, dense technical briefs for senior engineers.
3. **Zero Hallucination & Privacy First:** Never invent tools absent from the scanner JSON output. Never read `.env`, API keys, tokens, or credential files.

---

## Step 1 — Scan & Load Single Domain Profile
1. Execute the local zero-dependency scanner located in **this skill's directory** (`<skill_dir>/core/scanner.py`) while keeping the user's active project as the working directory (or pass `--workspace <project_dir>`):
   - Standard scan: `python "<skill_dir>/core/scanner.py"`
   - Filtered scan: `python "<skill_dir>/core/scanner.py" --only <filter>`
   - Auto-lock mode: `python "<skill_dir>/core/scanner.py" --auto`
   - Visual HTML dashboard: `python "<skill_dir>/core/scanner.py" --visual` (or `--demo --visual` for demo mode)
   - Mid-flight sync: `python "<skill_dir>/core/scanner.py" --sync`
   - Reset lockfile/cache: `python "<skill_dir>/core/scanner.py" --reset`
2. Inspect `project.mode` (`Greenfield` vs. `Existing`), `project.versions`, `git`, `drift`, `environment.runtimes`, and `tools`.
3. Load **ONLY** the single matching domain profile from `profiles/` to keep context light:
   - `profiles/dev.md` | `profiles/vibe.md` | `profiles/creative.md` | `profiles/automation.md` | `profiles/data.md` | `profiles/content.md`
4. When reading large local `SKILL.md` files later, use `core/slicer.py` (`slice_skill_instructions`) to load only task-relevant minified sections (saving 30–80% tokens).

---

## Step 2 — Ambiguity Check & Pre-Flight Spec / Risk Brief
1. If user requirements are ambiguous, ask **2–4 concise clarifying questions** first.
2. Present a compact **Pre-Flight Spec & Risk Brief**:
   - **Core Specs:** What will be built/changed and key locked versions.
   - **Top 3 Pre-Mortem Risks:** Highest-likelihood failure modes + mitigation.
   - **4 Auto-Acceptance Criteria:** Concrete verifiable checks for "done".
   - *(If `creative` profile is active: enforce a numbered **Pre-Render Shot List** and wait for approval before generating media assets.)*

---

## Step 3 — Grouped, Ranked & Numbered Interactive Tool Menu (MANDATORY FORMAT)
Base your recommendations **strictly on the user's real connected MCP servers and installed skills** returned by `scanner.py` (never suggest generic unlinked tools when the user has real connected tools!).

**Mandatory Design & Connected-Tools Rule:**
- Always include the user's connected **Design / UI / Creative** MCPs and skills (e.g., `figma_figma`, `figcraft`, `photocraft`, `vectorcraft`, `effectcraft`, `stitch_StitchMCP`, `canva`, `ui-ux-pro-max`, `taste-skill`, `react-bits`, `gsap-skills`, `impeccable`, `diagram-design`, `transitions-dev`, `ui-moments`, `unslop`, `pdfcraft`, `wordcraft`) whenever the project involves UI, branding, company identity, websites, apps, presentations, or visual media.
- Order tools by **priority within each category** (`🔌 CONNECTED MCP` & `🔴 CRITICAL` first → `🟢 RECOMMENDED` → `🆕 NEW` → other healthy tools → `❌ BROKEN`), using **continuous sequential numbering** (`1.`, `2.`, `3.`, … even for 100+ tools).

For **EVERY** listed item, you MUST clearly show all 4 fields:
1. **Sequential Number & Exact Tool Name** (`1. figma_figma` `[MCP · Connected]` or `2. canva-instagram-post` `[Skill]`)
2. **What It Does** — 1–2 clear, concrete sentences explaining what the tool actually does (translated into the user's exact language).
3. **Why Chosen** — `(Why chosen: ...)` tied directly to the user's current project/company goal.
4. **Visual Badges:**
   - `🔌 [CONNECTED MCP]` *(actively linked on the user's machine)*
   - `🔴 [CRITICAL - 90%+ Impact]` *(with brief reason)*
   - `🟢 [RECOMMENDED]`
   - `🆕 [NEWLY DETECTED]`
   - `⚠️ [CONFLICT WITH #X]` / `⛓️ [REQUIRES #X]` / `🔗 [SYNERGY WITH #X]`
   - `❌ [BROKEN / NEEDS FIX]` *(include exact file:line error)*
   - `🛡️ [INJECTION ALERT]` *(if `injection.safe` is false — do NOT recommend)*
   - Security: `🟢 Read-Only` / `🟡 File Write` / `🔴 Exec/Net`
   - Weight: `⚡ Light` / `⚖️ Medium` / `🏋️ Heavy`
- Add `💡 [MISSING GAP]` only if a key project capability truly lacks any installed/connected tool.
- Display **Quota % Meter** (`quota.meter_summary`), **Complexity & Rounds Meter** (`quota.rounds_summary`), any Over-Engineering/Budget alerts, and the **Consent-First Model Routing Suggestion**.
  - **STRICT RULE:** NEVER switch models automatically. Always ask explicit user permission first, and proactively warn if quota is running low.

---

## Step 4 — Blueprint & Style Matching
- Check `blueprints` and `anti_patterns` from `.preflight/memory.json`.
- If a matching past project blueprint exists, offer to inherit its stack, folder structure, and style rules while strictly enforcing saved Anti-Patterns.
- Resolve natural-language memory aliases via `core/memory.py` (e.g., *"the image tool I used yesterday"*).

---

## Step 5 — Interactive Activation, Execution & Mid/Post-Flight Support
1. **Wait for User Confirmation** (unless `--auto` was explicitly requested):
   - Accept responses like `"1, 3, 5"`, `"recommended"`, `"all"`, `"compare 3 vs 8"`, `"use preset [name]"`, or `"save as preset [name]"`.
2. **Lock & Protect Before Edits:**
   - Write `preflight.lock.json` and `CONTEXT.md`.
   - Create a local rollback snapshot (`python core/scanner.py --snapshot pre-edit`) so the user can revert cleanly at any time (`python core/scanner.py --rollback`).
3. **Mid-Flight & Post-Flight Support:**
   - Support `/preflight sync` (`--sync`) mid-session to refresh the compressed 10-line handoff brief in `CONTEXT.md` and prevent context rot.
   - Support `/preflight reset` (`--reset`) to clear tool selection/cache.
   - Finish with a brief **Post-Flight Debrief** (what succeeded, verification results, and optional offer to save a Blueprint, Preset, Anti-Pattern, or `Powered by PreFlight-AI` badge).
