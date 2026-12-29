---
name: preflight-ai
description: Zero-config, offline-capable cross-agent pre-flight scanner, direct skill loader (bypasses slash-menu limits), security auditor, quota router, human status reporter, and interactive tool selector for Antigravity, Claude Code, Codex, and Cursor.
version: 1.0.2
---

# PreFlight-AI v1.0.2 — Master Agent Protocol

Automatically activate this skill before starting or modifying a project, when asked for a status report, or when asked to invoke ANY local skill directly:

- **Slash Commands:** `/preflight`, `/scan`, `/preflight sync`, `/preflight --only <filter>`, `/preflight --auto`, `/preflight reset`, `/preflight use <skill>`
- **Arabic Triggers:** `فحص شامل للمهارات`, `اعمل فحص للمهارات`, `امسح المهارات والأدوات`, `قبل ما نبدأ المشروع`, `استدعي مهارة <اسم>`, `شغّل مهارة <اسم>`, `الشغل ماشي إزاي`, `إديني تقرير`
- **English Triggers:** `full skill scan`, `scan my skills`, `check my tools and MCPs`, `pre-flight check`, `use skill <name>`, `load skill <name>`, `status report`
- **Other Languages (Auto-Intent):** Any equivalent phrase meaning *"comprehensive scan of skills/tools before starting"*, *"invoke/load a local skill"*, or *"give me a human progress report"*.

---

## Rule 0 — Universal Language Mirroring, Direct Skill Loading & Human Reporter
1. **Language Mirroring:** Always respond in the exact language and dialect of the user's prompt (Arabic, English, Hindi, Chinese, Spanish, French, German, etc.).
2. **Adaptive Depth:** Match technical depth to the user — plain, jargon-free explanations for Vibe Coders/beginners; concise, dense technical briefs for senior engineers.
3. **Direct Skill Invocation (NO Slash-Menu Required):**
   - If the user asks to invoke or use ANY local skill or MCP by name (e.g., `"استدعي مهارة impeccable"`, `"شغّل مهارة taste"`, `"use skill canva"`, `"/preflight use <name>"`), **NEVER refuse or stop just because the skill is missing from the `/` slash dropdown!**
   - Immediately run:
     ```bash
     python "<skill_dir>/core/scanner.py" --load "<skill_name>" --task "<current_task>"
     ```
   - Read the returned `instructions` directly from disk and execute the skill immediately. (Use `--full` if the full unsliced `SKILL.md` is needed.)
4. **Human Status Reporter ("موظف التقارير"):**
   - Whenever the user asks *"الشغل ماشي إزاي؟"*, *"إديني تقرير"*, or *"status report"*, load `profiles/reporter.md` and respond like a **normal, friendly human teammate** (plain language, zero robotic jargon: Done, In Progress, Decisions Needed, Next Step).
5. **Zero Hallucination & Privacy First:** Never invent tools absent from the scanner JSON output. Never read `.env`, API keys, tokens, or credential files.

---

## Step 1 — Scan & Load Single Domain Profile
1. Execute the local zero-dependency scanner located in **this skill's directory** (`<skill_dir>/core/scanner.py`) while keeping the user's active project as the working directory (or pass `--workspace <project_dir>`):
   - Standard scan: `python "<skill_dir>/core/scanner.py"`
   - Ranked numbered menu view: `python "<skill_dir>/core/scanner.py" --menu`
   - Filtered scan: `python "<skill_dir>/core/scanner.py" --only <filter>` *(supports `design`, `connected`, `frontend`, `backend`, `data`, `automation`, `devops`, `new`, `broken`)*
   - Direct skill load (bypasses `/` slash menu): `python "<skill_dir>/core/scanner.py" --load "<skill_name>"`
   - Auto-lock mode: `python "<skill_dir>/core/scanner.py" --auto`
   - Visual HTML dashboard: `python "<skill_dir>/core/scanner.py" --visual` (or `--demo --visual` for demo mode)
   - Mid-flight sync: `python "<skill_dir>/core/scanner.py" --sync`
   - Reset lockfile/cache: `python "<skill_dir>/core/scanner.py" --reset`
2. Inspect `project.mode` (`Greenfield` vs. `Existing`), `project.versions`, `git`, `drift`, `environment.runtimes`, and `tools`.
3. Load **ONLY** the single matching domain profile from `profiles/` to keep context light:
   - `profiles/dev.md` | `profiles/vibe.md` | `profiles/creative.md` | `profiles/automation.md` | `profiles/data.md` | `profiles/content.md` | `profiles/reporter.md`
4. When reading large local `SKILL.md` files later, use `core/slicer.py` (`slice_skill_instructions`) to load only task-relevant minified sections (saving 30–80% tokens).

---

## Step 2 — Ambiguity Check & Pre-Flight Spec / Risk Brief
1. If user requirements are ambiguous, ask **2–4 concise clarifying questions** first.
2. **Modern Chic UI, Google Fonts & Redesign Gate (when building/redesigning websites, dashboards, or Arabic/company portals):**
   - Propose **2–3 curated Google Fonts pairings** (e.g., *IBM Plex Sans Arabic*, *Cairo*, *Alexandria*, *Readex Pro*, *Tajawal* + *Inter* / *Plus Jakarta Sans*) and **ask the user which pairing they prefer** before locking typography.
   - Plan tasteful transitions/micro-interactions and upgraded menus while guaranteeing **zero layout breakage** (strict responsive + RTL/LTR spacing check).
   - Surface connected redesign & QA tools (`impeccable`, `taste-skill`, `unslop`, `ui-ux-pro-max`, `transitions-dev`, `gsap-skills`, `react-bits`, `ui-moments`, `a11y-debugging`, `playwright-cli`) for a full content & visual polish audit.
3. Present a compact **Pre-Flight Spec & Risk Brief**:
   - **Core Specs:** What will be built/changed and key locked versions.
   - **Top 3 Pre-Mortem Risks:** Highest-likelihood failure modes + mitigation.
   - **4 Auto-Acceptance Criteria:** Concrete verifiable checks for "done".

---

## Step 3 — Grouped, Ranked & Numbered Interactive Tool Menu (MANDATORY FORMAT)
Base your recommendations **strictly on the user's real connected MCP servers and installed skills** returned by `scanner.py` (never suggest generic unlinked tools when the user has real connected tools!).

**Mandatory Design & Connected-Tools Rule:**
- Always include the user's connected **Design / UI / Creative / Redesign** MCPs and skills (`figma_figma`, `figcraft`, `photocraft`, `vectorcraft`, `effectcraft`, `stitch_StitchMCP`, `canva`, `ui-ux-pro-max`, `taste-skill`, `react-bits`, `gsap-skills`, `impeccable`, `diagram-design`, `transitions-dev`, `ui-moments`, `unslop`, `pdfcraft`, `wordcraft`) whenever the project involves UI, branding, company identity, websites, apps, presentations, or visual media.
- Order tools by **priority within each category** (`🔌 CONNECTED MCP` & `🔴 CRITICAL` first → `🟢 RECOMMENDED` → `🆕 NEW` → other healthy tools → `❌ BROKEN`), using **continuous sequential numbering** (`1.`, `2.`, `3.`, … even for 100+ tools).

For **EVERY** listed item, you MUST clearly show all 4 fields:
1. **Sequential Number & Exact Tool Name** (`1. figma_figma` `[MCP · Connected]` or `2. impeccable` `[MCP · Connected]`)
2. **What It Does** — 1–2 clear, concrete sentences explaining what the tool actually does (in the user's exact language).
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
   - Create a local rollback snapshot (`python "<skill_dir>/core/scanner.py" --snapshot pre-edit`) so the user can revert cleanly at any time (`python "<skill_dir>/core/scanner.py" --rollback`).
3. **Mid-Flight & Post-Flight Support:**
   - Support `/preflight sync` (`--sync`) mid-session to refresh the compressed 10-line handoff brief in `CONTEXT.md` and prevent context rot.
   - Support `/preflight reset` (`--reset`) to clear tool selection/cache.
   - Support natural human check-ins via `profiles/reporter.md` anytime the user asks how work is going.
   - Finish with a brief **Post-Flight Debrief** (what succeeded, verification results, and optional offer to save a Blueprint, Preset, Anti-Pattern, or `Powered by PreFlight-AI` badge).
