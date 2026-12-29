#!/usr/bin/env python3
"""PreFlight-AI High-Speed Local Cross-Agent Scanner & CLI Entrypoint.

Zero external dependencies — pure Python 3 standard library only.
Compatible with Windows, macOS, and Linux across Antigravity, Claude Code,
Codex, and Cursor.
"""

from __future__ import annotations

import argparse
import datetime
import fnmatch
import hashlib
import json
import os
import platform
import re
import shutil
import sys
import time
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

# Ensure repository root is importable when executed as `python core/scanner.py`
_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from core.memory import MemoryStore
from core.slicer import estimate_tokens, slice_skill_instructions, strip_frontmatter, summarize_skill_compact
from modules.git_context import detect_drift, detect_project_mode, detect_versions, inspect_git
from modules.quota_router import estimate_quota, generate_handoff_brief, recommend_model_routing
from modules.security import (
    classify_risk,
    create_snapshot,
    is_sensitive_path,
    rollback_snapshot,
    safe_read_text,
    scan_skill_injection,
)
from modules.visual_report import generate_demo_report, generate_visual_dashboard


HEAVY_SKIP_DIRS = frozenset({
    "node_modules",
    ".git",
    "venv",
    ".venv",
    "env",
    "dist",
    "build",
    "__pycache__",
    ".next",
    ".nuxt",
    ".cache",
    ".preflight",
    "target",
    "coverage",
    ".tox",
    ".mypy_cache",
    ".pytest_cache",
})

CATEGORIES = (
    "Frontend",
    "Backend",
    "Data",
    "Automation",
    "Creative/Media",
    "DevOps",
    "General",
)

_CATEGORY_KEYWORDS: Dict[str, Tuple[str, ...]] = {
    "Creative/Media": (
        "figma", "figcraft", "photocraft", "vectorcraft", "effectcraft", "stitch",
        "canva", "image", "video", "audio", "ffmpeg", "blender", "3d", "shader",
        "design", "illustration", "music", "tts", "voice", "media", "render",
        "animation", "slide", "poster", "thumbnail", "reel", "caption", "copywriting",
        "diagram-design", "lemo-opuscar", "taste-skill", "impeccable", "ui-ux-pro-max",
        "ui-moments", "transitions-dev", "gsap", "react-bits", "unslop", "pdfcraft",
        "wordcraft", "photoshop", "illustrator", "after-effects", "brand", "logo",
    ),
    "Frontend": (
        "react", "next", "nextjs", "vue", "svelte", "angular", "tailwind", "css",
        "html", "ui", "ux", "flutter", "swiftui", "frontend", "a11y",
        "accessibility", "component", "responsive", "vite", "shadcn",
    ),
    "Backend": (
        "api", "fastapi", "django", "flask", "express", "nest", "graphql", "rest",
        "auth", "firebase", "supabase", "postgres", "mysql", "sqlite", "prisma",
        "orm", "backend", "server", "worker", "cloudflare", "endpoint", "grpc",
        "durable-object", "firestore", "spanner", "alloydb",
    ),
    "Data": (
        "sql", "bigquery", "duckdb", "pandas", "numpy", "spark", "airflow",
        "dbt", "dataform", "notebook", "analytics", "etl", "dataset", "ml",
        "machine learning", "parquet", "csv", "schema", "warehouse", "rag",
        "chembl", "clinvar", "ensembl", "uniprot", "protein", "genomic", "rdkit",
        "gridcraft", "spreadsheet", "excel",
    ),
    "Automation": (
        "playwright", "selenium", "puppeteer", "browser", "scrape", "webhook",
        "cron", "schedule", "workflow", "zapier", "n8n", "automation", "bot",
        "email", "sms", "whatsapp", "slack", "notion", "calendar", "gmail",
        "trigger", "agent", "swarm", "bird", "windows-mcp", "freefall", "cua",
        "google-maps-scraper", "anoos-assistant",
    ),
    "DevOps": (
        "docker", "kubernetes", "k8s", "terraform", "ci", "cd", "github actions",
        "deploy", "netlify", "vercel", "wrangler", "cloud", "aws", "gcp", "azure",
        "linux", "security", "audit", "nginx", "dns", "ssl", "monitoring", "profiling",
        "git", "release", "xcode", "cybersecurity",
    ),
}

_KNOWN_MCP_DESCRIPTIONS: Dict[str, Tuple[str, str]] = {
    "figma_figma": ("Creative/Media", "Official Figma MCP: inspect Figma files, generate designs/diagrams/images/shaders, export assets, and map design-to-code."),
    "figcraft": ("Creative/Media", "FigCraft MCP: create/edit UI design nodes, boards, Mermaid diagrams, visual comparisons, and export assets."),
    "photocraft": ("Creative/Media", "PhotoCraft MCP: Photoshop automation for layer editing, smart object replacement, batch commands, and image export."),
    "vectorcraft": ("Creative/Media", "VectorCraft MCP: Illustrator/vector automation for shapes, paths, typography, pathfinder, effects, and SVG/PNG export."),
    "effectcraft": ("Creative/Media", "EffectCraft MCP: After Effects/motion automation for compositions, keyframes, effects, and preview frame rendering."),
    "stitch_stitchmcp": ("Creative/Media", "Google Stitch MCP: AI UI/UX canvas, screen generation, design iteration, and project file management."),
    "ui-ux-pro-max": ("Creative/Media", "UI/UX Pro Max MCP: generates cohesive design systems and searches curated UI/UX patterns and palettes."),
    "taste-skill": ("Creative/Media", "Taste Skill MCP: elevates visual design craft, curates UI moments, and lints marketing/product copy."),
    "impeccable": ("Creative/Media", "Impeccable MCP: design craft floor and visual quality playbooks for polished interfaces."),
    "react-bits": ("Creative/Media", "React Bits MCP: curated library of animated, interactive React UI components."),
    "gsap-skills": ("Creative/Media", "GSAP Skills MCP: high-performance GSAP web animation guides, scroll effects, and code examples."),
    "diagram-design": ("Creative/Media", "Diagram Design MCP: structured architecture/flow diagram specifications and geometry verification."),
    "transitions-dev": ("Creative/Media", "Transitions Dev MCP: smooth CSS and View Transitions API recipes for modern web UIs."),
    "ui-moments": ("Creative/Media", "UI Moments MCP: micro-interaction patterns and ready-to-use interactive UI code snippets."),
    "unslop": ("Creative/Media", "Unslop MCP: audits UI/code to eliminate generic AI-slop aesthetics and enforce original craft."),
    "lemo-opuscar": ("Creative/Media", "Lemo Opuscar MCP: curated visual style guides and creative direction presets."),
    "pdfcraft": ("Creative/Media", "PDFCraft MCP: PDF creation, editing, OCR, form filling, accessibility tagging, and document export."),
    "wordcraft": ("Creative/Media", "WordCraft MCP: Word document creation, formatting, tables, page rendering, and export."),
    "gridcraft": ("Data", "GridCraft MCP: spreadsheet/workbook editing, formulas, charts, sorting, and filtering."),
    "notion_notion": ("Automation", "Notion MCP: search, create, and organize Notion pages, databases, meeting notes, and calendars."),
    "bird_bird": ("Automation", "Bird MCP: omnichannel messaging automation across Email, SMS, WhatsApp, and Voice."),
    "browser-use": ("Automation", "Browser-Use MCP: automated web browsing, login flows, DOM actions, and screenshots."),
    "playwright-cli": ("Automation", "Playwright CLI MCP: headless browser sessions, snapshots, and end-to-end web testing."),
    "windows-mcp": ("Automation", "Windows MCP: desktop UI automation, window control, clipboard, screenshots, and PowerShell."),
    "agentmemory": ("General", "AgentMemory MCP: persistent cross-session memory recall, smart search, and governance."),
    "security-audit": ("DevOps", "Security Audit MCP: structured security review guides, report schemas, and finding validation."),
    "anthropic-cybersecurity-skills": ("DevOps", "Cybersecurity Skills MCP: curated security assessment and hardening playbooks."),
}

_RUNTIME_HINTS: Dict[str, Tuple[str, ...]] = {
    "python": ("python", "python3", "pip", "pytest", "uvicorn", "fastapi", "django", "uv "),
    "node": ("node", "npm", "npx", "pnpm", "yarn", "tsx", "vite", "next ", "playwright"),
    "docker": ("docker", "docker-compose", "dockerfile", "container"),
    "git": ("git ", "github", "worktree", "commit", "branch"),
    "ffmpeg": ("ffmpeg", "ffprobe"),
}

# Known heuristic conflict pairs (normalized keyword tuples)
_KNOWN_CONFLICT_PAIRS: Tuple[Tuple[str, str], ...] = (
    ("pages-router", "app-router"),
    ("selenium", "playwright"),
    ("webpack", "vite"),
    ("jest", "vitest"),
    ("redux", "zustand"),
    ("mysql", "postgres"),
)

# Known heuristic synergy pairs (normalized keyword tuples)
_KNOWN_SYNERGY_PAIRS: Tuple[Tuple[str, str], ...] = (
    ("next", "tailwind"),
    ("react", "tailwind"),
    ("fastapi", "postgres"),
    ("playwright", "next"),
    ("playwright", "react"),
    ("docker", "github"),
    ("figma", "tailwind"),
    ("dbt", "bigquery"),
)


def _utc_now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


# ------------------------------------------------------------------
# .preflightignore Loader
# ------------------------------------------------------------------
def load_ignore_patterns(workspace_root: Path) -> List[str]:
    """Load exclusion globs from `.preflightignore` (workspace & repo defaults)."""
    patterns: List[str] = []
    candidates = [workspace_root / ".preflightignore"]
    if _REPO_ROOT != workspace_root and (_REPO_ROOT / ".preflightignore").exists():
        candidates.append(_REPO_ROOT / ".preflightignore")

    for ignore_file in candidates:
        if not ignore_file.exists():
            continue
        try:
            for raw in ignore_file.read_text(encoding="utf-8", errors="replace").splitlines():
                line = raw.strip()
                if not line or line.startswith("#"):
                    continue
                patterns.append(line.rstrip("/"))
        except OSError:
            continue
    return list(dict.fromkeys(patterns))


def is_ignored(name_or_path: str, patterns: Sequence[str]) -> bool:
    """Return True if a file path, directory name, or tool name matches `.preflightignore`."""
    if not patterns:
        return False
    normalized = name_or_path.replace("\\", "/")
    basename = normalized.rsplit("/", 1)[-1]
    for pat in patterns:
        p = pat.replace("\\", "/")
        if fnmatch.fnmatch(basename, p) or fnmatch.fnmatch(normalized, p):
            return True
        if fnmatch.fnmatch(normalized, f"*/{p}") or fnmatch.fnmatch(normalized, f"*/{p}/*"):
            return True
        if p in normalized.split("/"):
            return True
    return False


# ------------------------------------------------------------------
# Environment & Runtime Detection
# ------------------------------------------------------------------
def detect_environment() -> Dict[str, Any]:
    """Detect OS, Python version, and locally installed CLI runtimes."""
    runtimes = {
        "python": bool(shutil.which("python") or shutil.which("python3")),
        "node": bool(shutil.which("node")),
        "docker": bool(shutil.which("docker")),
        "git": bool(shutil.which("git")),
        "ffmpeg": bool(shutil.which("ffmpeg")),
    }
    return {
        "os": platform.system(),
        "os_release": platform.release(),
        "python_version": platform.python_version(),
        "runtimes": runtimes,
    }


def detect_required_runtimes(text: str, command: str = "") -> List[str]:
    """Infer required CLI runtimes from a skill body or MCP command."""
    needed: Set[str] = set()
    cmd_lower = command.lower().strip()
    if cmd_lower:
        exe = Path(cmd_lower.split()[0]).stem
        if exe in ("python", "python3", "py", "uv", "uvx"):
            needed.add("python")
        elif exe in ("node", "npm", "npx", "pnpm", "yarn", "bun"):
            needed.add("node")
        elif exe in ("docker", "docker-compose"):
            needed.add("docker")
        elif exe == "git":
            needed.add("git")
        elif exe in ("ffmpeg", "ffprobe"):
            needed.add("ffmpeg")

    lowered = text.lower()
    for rt, hints in _RUNTIME_HINTS.items():
        if any(h in lowered for h in hints):
            # Only require ffmpeg/docker strictly if explicitly mentioned as a command/tool
            if rt in ("ffmpeg", "docker"):
                if re.search(rf"\b{rt}\b", lowered):
                    needed.add(rt)
            elif rt == "node" and re.search(r"\b(npx|npm run|node\s+)\b", lowered):
                needed.add(rt)
            elif rt == "python" and re.search(r"\b(python3?\s+|pytest|pip install)\b", lowered):
                needed.add(rt)
    return sorted(needed)


# ------------------------------------------------------------------
# Categorization & Weight
# ------------------------------------------------------------------
_CATEGORY_SINGLE_WORDS: Dict[str, frozenset[str]] = {
    cat: frozenset(kw for kw in kws if " " not in kw)
    for cat, kws in _CATEGORY_KEYWORDS.items()
}
_CATEGORY_PHRASES: Dict[str, Tuple[str, ...]] = {
    cat: tuple(kw for kw in kws if " " in kw)
    for cat, kws in _CATEGORY_KEYWORDS.items()
}
_WORD_TOKEN_RE = re.compile(r"[a-z0-9][a-z0-9_\-]*")


def categorize_tool(name: str, text: str) -> str:
    """Group tool into Frontend, Backend, Data, Automation, Creative/Media, DevOps, or General."""
    name_low = name.lower()
    haystack = f"{name_low} {text[:2000].lower()}"
    tokens = set(_WORD_TOKEN_RE.findall(haystack))
    best_cat = "General"
    best_score = 0
    for cat in CATEGORIES:
        if cat == "General":
            continue
        score = len(tokens & _CATEGORY_SINGLE_WORDS[cat])
        for phrase in _CATEGORY_PHRASES[cat]:
            if phrase in haystack:
                score += 2
        for kw in _CATEGORY_KEYWORDS[cat]:
            if kw in name_low:
                score += 4
        if score > best_score:
            best_score = score
            best_cat = cat
    return best_cat


def classify_weight(token_count: int) -> str:
    if token_count <= 650:
        return "Light"
    if token_count <= 2000:
        return "Medium"
    return "Heavy"


def recommend_domain_profile(project_info: Dict[str, Any], tools: List[Dict[str, Any]]) -> str:
    """Choose the best-fitting profile from profiles/ (dev, vibe, creative, automation, data, content)."""
    entry_files = set(project_info.get("entry_files", []))
    languages = {lang.lower() for lang in project_info.get("languages", [])}
    if any("jupyter" in l or "sql" in l for l in languages):
        return "data"
    if entry_files & {"package.json", "pyproject.toml", "requirements.txt", "Cargo.toml", "go.mod", "pubspec.yaml"}:
        return "dev"
    if project_info.get("mode") == "Greenfield":
        return "vibe"
    cat_counts: Dict[str, int] = {}
    for t in tools:
        c = str(t.get("category", "General"))
        cat_counts[c] = cat_counts.get(c, 0) + 1
    if not cat_counts:
        return "dev"
    top_cat = max(cat_counts, key=cat_counts.get)
    mapping = {
        "Frontend": "dev",
        "Backend": "dev",
        "DevOps": "dev",
        "Data": "data",
        "Automation": "automation",
        "Creative/Media": "creative",
        "General": "content",
    }
    return mapping.get(top_cat, "dev")


# ------------------------------------------------------------------
# Cross-Agent Discovery Roots
# ------------------------------------------------------------------
def get_default_discovery_targets(workspace_root: Path) -> List[Tuple[str, Path]]:
    """Return (agent_name, path) pairs for Antigravity, Claude Code, Codex, and Cursor."""
    home = Path.home()
    appdata = Path(os.environ.get("APPDATA", str(home / "AppData" / "Roaming")))
    targets: List[Tuple[str, Path]] = [
        # Antigravity (global skills, config skills, connected MCP servers & configs)
        ("Antigravity", home / ".gemini" / "antigravity" / "skills"),
        ("Antigravity", home / ".gemini" / "config" / "skills"),
        ("Antigravity", home / ".gemini" / "skills"),
        ("Antigravity", home / ".gemini" / "antigravity" / "mcp_config.json"),
        ("Antigravity", home / ".gemini" / "config" / "mcp_config.json"),
        ("Antigravity", home / ".gemini" / "antigravity" / "mcp"),
        ("Antigravity", workspace_root / ".agent" / "skills"),
        ("Antigravity", workspace_root / ".antigravity" / "skills"),
        # Claude Code
        ("Claude Code", home / ".claude" / "skills"),
        ("Claude Code", home / ".claude" / "mcp.json"),
        ("Claude Code", home / ".claude.json"),
        ("Claude Code", appdata / "Claude" / "claude_desktop_config.json"),
        ("Claude Code", home / "Library" / "Application Support" / "Claude" / "claude_desktop_config.json"),
        ("Claude Code", home / ".config" / "claude" / "claude_desktop_config.json"),
        ("Claude Code", workspace_root / ".claude" / "skills"),
        ("Claude Code", workspace_root / ".mcp.json"),
        # Codex
        ("Codex", home / ".codex" / "skills"),
        ("Codex", home / ".codex" / "mcp.json"),
        ("Codex", workspace_root / ".codex" / "skills"),
        # Cursor
        ("Cursor", home / ".cursor" / "skills"),
        ("Cursor", home / ".cursor" / "mcp.json"),
        ("Cursor", workspace_root / ".cursor" / "skills"),
        ("Cursor", workspace_root / ".cursor" / "mcp.json"),
    ]
    # Antigravity plugin skills (only walk each plugin's `skills` directory to stay sub-second)
    plugins_root = home / ".gemini" / "config" / "plugins"
    if plugins_root.is_dir():
        try:
            for plugin_dir in plugins_root.iterdir():
                skills_sub = plugin_dir / "skills"
                if skills_sub.is_dir():
                    targets.append(("Antigravity", skills_sub))
        except OSError:
            pass

    # Also detect a root SKILL.md inside the workspace if present
    if (workspace_root / "SKILL.md").exists():
        targets.append(("Workspace", workspace_root / "SKILL.md"))
    return targets


# ------------------------------------------------------------------
# Self-Healing Parsers (Markdown Skills & JSON MCP Configs)
# ------------------------------------------------------------------
def _extract_frontmatter_field(frontmatter: str, key: str) -> str:
    m = re.search(rf"(?mi)^{re.escape(key)}\s*:\s*(.+)$", frontmatter)
    if not m:
        return ""
    return m.group(1).strip().strip("\"'")


def _extract_list_field(frontmatter: str, key: str) -> List[str]:
    m = re.search(rf"(?mi)^{re.escape(key)}\s*:\s*\[([^\]]*)\]", frontmatter)
    if m:
        return [x.strip().strip("\"'") for x in m.group(1).split(",") if x.strip()]
    single = _extract_frontmatter_field(frontmatter, key)
    if single and not single.startswith("["):
        return [x.strip().strip("\"'") for x in single.split(",") if x.strip()]
    return []


def parse_skill_markdown(
    file_path: Path,
    source_agent: str,
    file_hash: str,
) -> Dict[str, Any]:
    """Parse a SKILL.md file with self-healing error detection (never crashes)."""
    content, read_err = safe_read_text(file_path)
    default_name = file_path.parent.name if file_path.name.lower() == "skill.md" else file_path.stem

    if read_err or content is None:
        return {
            "name": default_name,
            "kind": "skill",
            "category": "General",
            "source_agent": source_agent,
            "path": str(file_path),
            "status": "broken",
            "summary": f"Unreadable skill file: {read_err}",
            "weight": "Light",
            "token_estimate": 0,
            "sha256": file_hash,
            "risk": classify_risk("", kind="skill"),
            "injection": {"safe": True, "severity": "none", "findings": []},
            "requires": [],
            "conflict_with": [],
            "synergy_with": [],
            "required_runtimes": [],
            "errors": [f"{file_path}:1 — {read_err}"],
        }

    errors: List[str] = []
    if not content.strip():
        errors.append(f"{file_path}:1 — Empty SKILL.md file (no instructions found).")

    # Check for unclosed YAML frontmatter
    if content.startswith("---"):
        fm, _ = strip_frontmatter(content)
        if not fm and "\n---" not in content[3:]:
            errors.append(f"{file_path}:1 — Unclosed YAML frontmatter block (missing closing '---').")
    else:
        fm = ""

    name = _extract_frontmatter_field(fm, "name") or default_name
    summary = summarize_skill_compact(name, content)
    tok_est = estimate_tokens(content)
    weight = classify_weight(tok_est)
    category = categorize_tool(name, content)
    risk = classify_risk(content, kind="skill")
    injection = scan_skill_injection(content, str(file_path))
    req_runtimes = detect_required_runtimes(content)

    declared_requires = _extract_list_field(fm, "requires")
    declared_conflicts = _extract_list_field(fm, "conflicts") + _extract_list_field(fm, "conflict_with")
    declared_synergy = _extract_list_field(fm, "synergy") + _extract_list_field(fm, "synergy_with")

    status = "broken" if errors else ("warning" if not injection["safe"] else "healthy")
    return {
        "name": name,
        "kind": "skill",
        "category": category,
        "source_agent": source_agent,
        "path": str(file_path),
        "status": status,
        "summary": summary,
        "weight": weight,
        "token_estimate": tok_est,
        "sha256": file_hash,
        "risk": risk,
        "injection": injection,
        "requires": sorted(set(declared_requires)),
        "conflict_with": sorted(set(declared_conflicts)),
        "synergy_with": sorted(set(declared_synergy)),
        "required_runtimes": req_runtimes,
        "errors": errors,
    }


def parse_mcp_server_dir(
    server_dir: Path,
    source_agent: str,
) -> Optional[Dict[str, Any]]:
    """Parse a live connected Antigravity MCP directory (`~/.gemini/antigravity/mcp/<serverName>/`)."""
    if not server_dir.is_dir():
        return None
    srv_name = server_dir.name
    try:
        entries = list(server_dir.iterdir())
    except OSError:
        return None

    tool_files = sorted(f.stem for f in entries if f.is_file() and f.suffix.lower() == ".json")
    instructions_file = server_dir / "instructions.md"
    instr_summary = ""
    if instructions_file.is_file():
        instr_text, err = safe_read_text(instructions_file, max_bytes=200_000)
        if not err and instr_text:
            instr_summary = summarize_skill_compact(srv_name, instr_text, max_summary_chars=170)

    if not tool_files and not instr_summary:
        return None

    sig_blob = f"{srv_name}:{','.join(tool_files)}:{instr_summary}".encode("utf-8", errors="ignore")
    dir_hash = sha256_bytes(sig_blob)

    known = _KNOWN_MCP_DESCRIPTIONS.get(srv_name.lower())
    sample_tools = ", ".join(tool_files[:5])
    if known:
        category, base_desc = known
        summary = f"{base_desc} ({len(tool_files)} tools)" if tool_files else base_desc
    elif instr_summary:
        category = categorize_tool(srv_name, f"{instr_summary} {sample_tools}")
        summary = f"{instr_summary} ({len(tool_files)} tools)" if tool_files else instr_summary
    else:
        category = categorize_tool(srv_name, sample_tools)
        summary = f"Connected MCP server with {len(tool_files)} tool(s): {sample_tools}" + ("..." if len(tool_files) > 5 else "")

    risk = classify_risk(f"{srv_name} {sample_tools} {summary}", kind="mcp", command=srv_name)
    tok_est = min(3500, 600 + len(tool_files) * 45)
    return {
        "name": srv_name,
        "kind": "mcp",
        "connected": True,
        "tool_count": len(tool_files),
        "category": category,
        "source_agent": source_agent,
        "path": str(server_dir),
        "status": "healthy",
        "summary": summary,
        "weight": classify_weight(tok_est),
        "token_estimate": tok_est,
        "sha256": dir_hash,
        "risk": risk,
        "injection": {"safe": True, "severity": "none", "findings": []},
        "requires": [],
        "conflict_with": [],
        "synergy_with": [],
        "required_runtimes": [],
        "errors": [],
    }


def _find_line_number(raw_text: str, needle: str) -> int:
    for idx, line in enumerate(raw_text.splitlines(), start=1):
        if needle in line:
            return idx
    return 1


def parse_mcp_json(
    file_path: Path,
    source_agent: str,
    file_hash: str,
) -> List[Dict[str, Any]]:
    """Parse an MCP JSON configuration file with exact line-number diagnostics on failure."""
    content, read_err = safe_read_text(file_path)
    if read_err or content is None:
        return [{
            "name": f"{file_path.stem}-config",
            "kind": "mcp",
            "category": "General",
            "source_agent": source_agent,
            "path": str(file_path),
            "status": "broken",
            "summary": f"Unreadable MCP config: {read_err}",
            "weight": "Light",
            "token_estimate": 0,
            "sha256": file_hash,
            "risk": classify_risk("", kind="mcp"),
            "injection": {"safe": True, "severity": "none", "findings": []},
            "requires": [],
            "conflict_with": [],
            "synergy_with": [],
            "required_runtimes": [],
            "errors": [f"{file_path}:1 — {read_err}"],
        }]

    try:
        parsed = json.loads(content)
    except json.JSONDecodeError as exc:
        return [{
            "name": f"broken-{file_path.stem}",
            "kind": "mcp",
            "category": "DevOps",
            "source_agent": source_agent,
            "path": str(file_path),
            "status": "broken",
            "summary": f"Broken JSON config at line {exc.lineno}, col {exc.colno}: {exc.msg}",
            "weight": "Light",
            "token_estimate": 150,
            "sha256": file_hash,
            "risk": classify_risk("", kind="mcp"),
            "injection": {"safe": True, "severity": "none", "findings": []},
            "requires": [],
            "conflict_with": [],
            "synergy_with": [],
            "required_runtimes": [],
            "errors": [f"{file_path}:{exc.lineno} — JSONDecodeError: {exc.msg} (column {exc.colno})"],
        }]

    if not isinstance(parsed, dict):
        return [{
            "name": f"broken-{file_path.stem}",
            "kind": "mcp",
            "category": "DevOps",
            "source_agent": source_agent,
            "path": str(file_path),
            "status": "broken",
            "summary": "Expected JSON object at root of MCP config.",
            "weight": "Light",
            "token_estimate": 100,
            "sha256": file_hash,
            "risk": classify_risk("", kind="mcp"),
            "injection": {"safe": True, "severity": "none", "findings": []},
            "requires": [],
            "conflict_with": [],
            "synergy_with": [],
            "required_runtimes": [],
            "errors": [f"{file_path}:1 — Root JSON value must be an object."],
        }]

    servers = parsed.get("mcpServers")
    if not isinstance(servers, dict):
        servers = parsed.get("servers")
    if not isinstance(servers, dict):
        # Not an MCP config (e.g. generic ~/.claude.json without mcpServers)
        return []

    results: List[Dict[str, Any]] = []
    for srv_name, cfg in servers.items():
        line_no = _find_line_number(content, f'"{srv_name}"')
        if not isinstance(cfg, dict):
            results.append({
                "name": srv_name,
                "kind": "mcp",
                "category": "General",
                "source_agent": source_agent,
                "path": str(file_path),
                "status": "broken",
                "summary": f"Invalid MCP definition for '{srv_name}' (must be an object).",
                "weight": "Light",
                "token_estimate": 150,
                "sha256": file_hash,
                "risk": classify_risk("", kind="mcp"),
                "injection": {"safe": True, "severity": "none", "findings": []},
                "requires": [],
                "conflict_with": [],
                "synergy_with": [],
                "required_runtimes": [],
                "errors": [f"{file_path}:{line_no} — MCP entry '{srv_name}' is not a JSON object."],
            })
            continue

        command = str(cfg.get("command", "") or "")
        url = str(cfg.get("url", "") or cfg.get("serverUrl", "") or "")
        args = cfg.get("args", [])
        args_str = " ".join(str(a) for a in args) if isinstance(args, list) else str(args)
        disabled = bool(cfg.get("disabled", False))
        errors: List[str] = []

        if not command and not url:
            errors.append(f"{file_path}:{line_no} — MCP server '{srv_name}' missing both 'command' and 'url'.")
        elif command and not url:
            # Check if command refers to an explicit path that does not exist
            if ("/" in command or "\\" in command) and not Path(command).exists():
                errors.append(f"{file_path}:{line_no} — MCP binary path not found: {command}")

        blob = f"{srv_name} {command} {args_str} {url}"
        category = categorize_tool(srv_name, blob)
        risk = classify_risk(blob, kind="mcp", command=command or url)
        injection = scan_skill_injection(blob, str(file_path))
        req_runtimes = detect_required_runtimes(blob, command=command)
        # MCP servers carry schema overhead in agent context (~1000-2500 tokens typical)
        tok_est = 1200 if url else 1450
        weight = classify_weight(tok_est)
        desc = (
            f"Remote MCP server ({url})" if url
            else f"Local MCP server (`{command} {args_str[:60]}`.strip())"
        )
        if url:
            desc = f"Remote MCP server at {url}"
        else:
            cmd_preview = f"{command} {args_str}".strip()
            desc = f"Local MCP server via `{cmd_preview[:90]}`"
        if disabled:
            desc += " [disabled in config]"

        status = "broken" if errors else ("warning" if not injection["safe"] else "healthy")
        known_mcp = _KNOWN_MCP_DESCRIPTIONS.get(srv_name.lower())
        if known_mcp and not errors:
            category = known_mcp[0]
            desc = known_mcp[1] + (" [disabled in config]" if disabled else "")
        results.append({
            "name": srv_name,
            "kind": "mcp",
            "connected": not disabled and not errors,
            "category": category,
            "source_agent": source_agent,
            "path": str(file_path),
            "status": status,
            "summary": desc,
            "weight": weight,
            "token_estimate": tok_est,
            "sha256": file_hash,
            "risk": risk,
            "injection": injection,
            "requires": [],
            "conflict_with": [],
            "synergy_with": [],
            "required_runtimes": req_runtimes,
            "errors": errors,
        })

    return results


# ------------------------------------------------------------------
# Graph Analysis (Conflicts, Dependencies, Synergies, Dead Weight)
# ------------------------------------------------------------------
def analyze_tool_graph(
    tools: List[Dict[str, Any]],
    runtimes: Dict[str, bool],
    used_tool_names: Set[str],
    project_languages: Sequence[str],
) -> None:
    """Enrich tools in-place with conflicts, dependencies, synergies, dead_weight, and recommendations."""
    names_lower = {str(t["name"]).lower(): str(t["name"]) for t in tools}
    lang_blob = " ".join(project_languages).lower()

    for tool in tools:
        t_name = str(tool["name"])
        t_low = t_name.lower()
        conflicts: Set[str] = set(tool.get("conflict_with", []))
        synergies: Set[str] = set(tool.get("synergy_with", []))
        requires: Set[str] = set(tool.get("requires", []))

        # Validate declared links against known tools or preserve explicit names
        for other in tools:
            o_name = str(other["name"])
            if o_name == t_name:
                continue
            o_low = o_name.lower()
            for a, b in _KNOWN_CONFLICT_PAIRS:
                if (a in t_low and b in o_low) or (b in t_low and a in o_low):
                    conflicts.add(o_name)
            for a, b in _KNOWN_SYNERGY_PAIRS:
                if (a in t_low and b in o_low) or (b in t_low and a in o_low):
                    synergies.add(o_name)

        # Missing runtime check
        missing_rt = [rt for rt in tool.get("required_runtimes", []) if not runtimes.get(rt, True)]
        tool["missing_runtimes"] = missing_rt

        # Dead weight detection (only when memory has historical usage data)
        is_dead = bool(
            used_tool_names
            and t_name not in used_tool_names
            and not tool.get("is_new", False)
            and tool.get("status") == "healthy"
        )
        tool["dead_weight"] = is_dead
        tool["conflict_with"] = sorted(conflicts - {t_name})
        tool["synergy_with"] = sorted(synergies - {t_name} - conflicts)
        tool["requires"] = sorted(requires - {t_name})

        # Lightweight recommendation heuristic (prioritize connected MCPs & design/workspace tools)
        safe_injection = bool(tool.get("injection", {}).get("safe", True))
        healthy = tool.get("status") == "healthy" and safe_injection and not missing_rt
        is_connected_mcp = bool(tool.get("connected", False) and tool.get("kind") == "mcp")
        is_design_tool = tool.get("category") == "Creative/Media"
        matches_lang = bool(lang_blob and any(tok in lang_blob for tok in re.findall(r"[a-z]{3,}", t_low)))
        tool["recommended"] = bool(
            healthy and (is_connected_mcp or is_design_tool or matches_lang or tool["synergy_with"] or tool.get("is_new"))
        )
        tool["critical"] = bool(healthy and is_connected_mcp)
        if tool["critical"]:
            tool["critical_reason"] = "Live connected MCP server on your machine providing direct interactive tooling."
        if not tool.get("why_chosen"):
            if tool.get("status") == "broken":
                tool["why_chosen"] = "Flagged during health check — fix config error before activating."
            elif not safe_injection:
                tool["why_chosen"] = "Blocked by Skill Injection Scanner pending manual security review."
            elif missing_rt:
                tool["why_chosen"] = f"Requires missing local runtime(s): {', '.join(missing_rt)}."
            elif is_connected_mcp:
                tool["why_chosen"] = f"Actively connected {tool['category']} MCP server on your machine ({tool['source_agent']})."
            elif is_design_tool:
                tool["why_chosen"] = f"Installed {tool['category']} design/creative skill ready for UI, branding, or media work."
            elif tool["recommended"]:
                tool["why_chosen"] = f"Matches workspace context ({tool['category']}) with clean health and security checks."
            else:
                tool["why_chosen"] = f"Available {tool['category']} tool discovered from {tool['source_agent']}."

    # Normalize casing for explicit references where present in scan
    for tool in tools:
        tool["requires"] = [names_lower.get(r.lower(), r) for r in tool["requires"]]
        tool["conflict_with"] = [names_lower.get(c.lower(), c) for c in tool["conflict_with"]]
        tool["synergy_with"] = [names_lower.get(s.lower(), s) for s in tool["synergy_with"]]


# ------------------------------------------------------------------
# Main Scanner Engine
# ------------------------------------------------------------------
class PreFlightScanner:
    """Sub-second cross-agent scanner with SHA-256 hash cache and Delta Sync."""

    def __init__(
        self,
        workspace_root: Optional[Path | str] = None,
        extra_paths: Optional[Sequence[Path | str]] = None,
        use_cache: bool = True,
        include_default_paths: bool = True,
    ) -> None:
        self.workspace_root = Path(workspace_root).resolve() if workspace_root else Path.cwd().resolve()
        self.extra_paths = [Path(p).resolve() for p in (extra_paths or [])]
        self.use_cache = use_cache
        self.include_default_paths = include_default_paths
        self.cache_file = self.workspace_root / ".preflight" / "cache.json"
        self.ignore_patterns = load_ignore_patterns(self.workspace_root)
        self.memory = MemoryStore(self.workspace_root)

    def _load_cache(self) -> Dict[str, Any]:
        if not self.use_cache or not self.cache_file.exists():
            return {"version": "1.0", "entries": {}}
        try:
            data = json.loads(self.cache_file.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("entries"), dict):
                return data
        except (OSError, json.JSONDecodeError):
            pass
        return {"version": "1.0", "entries": {}}

    def _save_cache(self, entries: Dict[str, Any]) -> None:
        try:
            self.cache_file.parent.mkdir(parents=True, exist_ok=True)
            payload = {"version": "1.0", "updated_at": _utc_now(), "entries": entries}
            self.cache_file.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        except OSError:
            pass

    def _discover_files(self) -> List[Tuple[str, Path, str]]:
        """Discover candidate (source_agent, path, kind) tuples safely."""
        targets: List[Tuple[str, Path]] = []
        if self.include_default_paths:
            targets.extend(get_default_discovery_targets(self.workspace_root))
        for ep in self.extra_paths:
            targets.append(("Custom", ep))

        seen_paths: Set[Path] = set()
        found: List[Tuple[str, Path, str]] = []

        for agent, target in targets:
            if not target.exists():
                continue
            if target.is_file():
                resolved = target.resolve()
                if resolved in seen_paths or is_sensitive_path(resolved) or is_ignored(str(resolved), self.ignore_patterns):
                    continue
                seen_paths.add(resolved)
                kind = "mcp" if resolved.suffix.lower() == ".json" else "skill"
                found.append((agent, resolved, kind))
                continue

            # Connected Antigravity MCP server registry directory (`~/.gemini/antigravity/mcp/`)
            if target.name == "mcp" and target.is_dir():
                try:
                    for srv_dir in sorted(target.iterdir()):
                        if not srv_dir.is_dir():
                            continue
                        resolved_srv = srv_dir.resolve()
                        if resolved_srv in seen_paths or is_ignored(srv_dir.name, self.ignore_patterns):
                            continue
                        seen_paths.add(resolved_srv)
                        found.append((agent, resolved_srv, "mcp_dir"))
                except OSError:
                    pass
                continue

            # Walk directory skipping heavy folders and ignored paths
            is_flat_skill_dir = target.name in ("skills", "rules")
            for dirpath, dirnames, filenames in os.walk(target):
                dirnames[:] = [
                    d for d in dirnames
                    if d not in HEAVY_SKIP_DIRS
                    and d not in ("references", "scripts", "assets", "examples", "tests")
                    and not is_ignored(d, self.ignore_patterns)
                ]
                for fname in filenames:
                    lower_name = fname.lower()
                    is_skill_file = lower_name == "skill.md" or (
                        is_flat_skill_dir and lower_name.endswith(".md") and Path(dirpath) == target
                    )
                    is_mcp_file = lower_name in ("mcp.json", "mcp_config.json", ".mcp.json", "claude_desktop_config.json")
                    if not (is_skill_file or is_mcp_file):
                        continue
                    fpath = (Path(dirpath) / fname).resolve()
                    if fpath in seen_paths or is_sensitive_path(fpath) or is_ignored(str(fpath), self.ignore_patterns):
                        continue
                    seen_paths.add(fpath)
                    found.append((agent, fpath, "skill" if is_skill_file else "mcp"))
        return found

    def scan(
        self,
        only_filter: Optional[str] = None,
        task_complexity: str = "medium",
    ) -> Dict[str, Any]:
        """Execute a full or delta-cached scan and return a structured report."""
        t0 = time.perf_counter()
        cache = self._load_cache()
        old_entries: Dict[str, Any] = cache.get("entries", {})
        new_entries: Dict[str, Any] = {}
        cache_hits = 0
        cache_misses = 0

        env = detect_environment()
        project = detect_project_mode(self.workspace_root)
        project["versions"] = detect_versions(self.workspace_root)
        git_info = inspect_git(self.workspace_root)

        discovered = self._discover_files()
        raw_tools: List[Dict[str, Any]] = []

        for agent, fpath, kind in discovered:
            key = str(fpath)
            if kind == "mcp_dir":
                item = parse_mcp_server_dir(fpath, agent)
                if not item:
                    continue
                file_hash = str(item["sha256"])
                cached = old_entries.get(key)
                if self.use_cache and cached and cached.get("sha256") == file_hash:
                    cache_hits += 1
                    item["is_new"] = False
                else:
                    cache_misses += 1
                    item["is_new"] = True
                new_entries[key] = {"sha256": file_hash, "items": [item]}
                if not is_ignored(str(item.get("name", "")), self.ignore_patterns):
                    raw_tools.append(item)
                continue

            try:
                file_hash = sha256_file(fpath)
            except OSError:
                continue

            cached = old_entries.get(key)
            if self.use_cache and cached and cached.get("sha256") == file_hash and isinstance(cached.get("items"), list):
                cache_hits += 1
                items = json.loads(json.dumps(cached["items"]))
                for item in items:
                    item["is_new"] = False
                new_entries[key] = cached
            else:
                cache_misses += 1
                if kind == "skill":
                    items = [parse_skill_markdown(fpath, agent, file_hash)]
                else:
                    items = parse_mcp_json(fpath, agent, file_hash)
                for item in items:
                    item["is_new"] = True
                new_entries[key] = {"sha256": file_hash, "items": items}

            for item in items:
                if not is_ignored(str(item.get("name", "")), self.ignore_patterns):
                    raw_tools.append(item)

        if self.use_cache:
            self._save_cache(new_entries)

        # Deduplicate by (kind, normalized_name) preferring connected MCP dirs / richer metadata
        deduped: Dict[Tuple[str, str], Dict[str, Any]] = {}
        for t in raw_tools:
            dk = (str(t.get("kind")), str(t.get("name", "")).lower())
            existing = deduped.get(dk)
            if existing is None or (t.get("connected") and not existing.get("connected")) or (
                int(t.get("tool_count", 0)) > int(existing.get("tool_count", 0))
            ):
                deduped[dk] = t

        tools = list(deduped.values())

        # Apply optional --only <filter>
        if only_filter:
            flt = only_filter.strip().lower()
            tools = [
                t for t in tools
                if flt in str(t.get("category", "")).lower()
                or flt in str(t.get("name", "")).lower()
                or flt in str(t.get("source_agent", "")).lower()
                or flt in str(t.get("summary", "")).lower()
                or flt == str(t.get("kind", "")).lower()
                or (flt in ("design", "creative", "ui", "ux") and t.get("category") in ("Creative/Media", "Frontend"))
                or (flt == "connected" and t.get("connected"))
                or (flt == "broken" and t.get("status") == "broken")
                or (flt == "new" and t.get("is_new"))
            ]

        used_names = self.memory.get_used_tool_names()
        analyze_tool_graph(tools, env["runtimes"], used_names, project.get("languages", []))

        # Smart priority ordering within each category:
        # 1. Category order -> 2. Connected MCPs -> 3. Critical/Recommended -> 4. Healthy -> 5. Name
        def _sort_key(x: Dict[str, Any]) -> Tuple[int, int, int, int, str]:
            cat_idx = CATEGORIES.index(x["category"]) if x.get("category") in CATEGORIES else 99
            status_rank = {"healthy": 0, "warning": 1, "broken": 2}.get(str(x.get("status")), 1)
            conn_rank = 0 if x.get("connected") else 1
            rec_rank = 0 if x.get("recommended") else 1
            return (cat_idx, status_rank, conn_rank, rec_rank, str(x.get("name", "")).lower())

        tools.sort(key=_sort_key)

        # Assign continuous sequential numbering (1..N) AND per-category order (1..M)
        cat_counters: Dict[str, int] = {}
        for idx, tool in enumerate(tools, start=1):
            cat = str(tool.get("category", "General"))
            cat_counters[cat] = cat_counters.get(cat, 0) + 1
            tool["index"] = idx
            tool["category_order"] = cat_counters[cat]

        project["recommended_profile"] = recommend_domain_profile(project, tools)
        drift = detect_drift(tools, self.workspace_root)
        quota = estimate_quota(tools, task_complexity=task_complexity)
        routing = recommend_model_routing(
            task_complexity=task_complexity,
            five_hour_quota_pct=float(quota["five_hour_quota_pct"]),
        )

        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        summary = {
            "total_tools": len(tools),
            "healthy": sum(1 for t in tools if t.get("status") == "healthy"),
            "broken": sum(1 for t in tools if t.get("status") == "broken"),
            "warnings": sum(1 for t in tools if t.get("status") == "warning" or not t.get("injection", {}).get("safe", True)),
            "newly_detected": sum(1 for t in tools if t.get("is_new")),
            "conflicts": sum(1 for t in tools if t.get("conflict_with")),
            "dead_weight": sum(1 for t in tools if t.get("dead_weight")),
        }

        return {
            "preflight_version": "1.0.2",
            "mode": "live",
            "generated_at": _utc_now(),
            "scan_duration_ms": elapsed_ms,
            "cache_hits": cache_hits,
            "cache_misses": cache_misses,
            "workspace": str(self.workspace_root),
            "environment": env,
            "project": project,
            "git": git_info,
            "drift": drift,
            "missing_gaps": [],
            "blueprints": self.memory.match_blueprints(project["recommended_profile"]),
            "anti_patterns": self.memory.get_anti_patterns(project["recommended_profile"]),
            "quota": quota,
            "model_routing": routing,
            "summary": summary,
            "tools": tools,
        }


    def find_and_load_skill(
        self,
        query: str,
        task_query: str = "",
        full: bool = False,
    ) -> Dict[str, Any]:
        """Directly locate and load ANY local skill or connected MCP by name,
        bypassing IDE/chat `/` slash-menu visibility limits.
        """
        q = query.strip().lower().lstrip("/")
        if not q:
            return {"found": False, "error": "Empty skill query."}

        report = self.scan()
        tools: List[Dict[str, Any]] = report.get("tools", [])

        scored: List[Tuple[int, Dict[str, Any]]] = []
        q_tokens = set(re.findall(r"[a-z0-9\u0600-\u06FF]+", q))
        for t in tools:
            name_low = str(t.get("name", "")).lower()
            summary_low = str(t.get("summary", "")).lower()
            score = 0
            if name_low == q:
                score = 100
            elif name_low.startswith(q):
                score = 80
            elif q in name_low:
                score = 65
            else:
                name_tokens = set(re.findall(r"[a-z0-9\u0600-\u06FF]+", name_low))
                overlap = len(q_tokens & name_tokens)
                if overlap:
                    score = 35 + overlap * 10
                elif q in summary_low:
                    score = 20
            if score > 0:
                # Prefer healthy skills/MCPs slightly on ties
                if t.get("status") == "healthy":
                    score += 2
                scored.append((score, t))

        if not scored:
            return {
                "found": False,
                "query": query,
                "error": f"No local skill or connected MCP matching '{query}' was found on disk.",
                "hint": "Run without --load to list all discovered local skills and connected MCPs.",
            }

        scored.sort(key=lambda pair: (-pair[0], str(pair[1].get("name", "")).lower()))
        best = scored[0][1]
        alternatives = [
            {"name": item["name"], "kind": item["kind"], "category": item["category"], "path": item["path"]}
            for _, item in scored[1:6]
        ]

        path_obj = Path(str(best.get("path", "")))
        instructions = ""
        savings_pct = 0.0

        if best.get("kind") == "skill" and path_obj.is_file():
            raw_text, err = safe_read_text(path_obj)
            if err or raw_text is None:
                return {"found": False, "query": query, "error": err or "Unable to read skill file."}
            if full:
                instructions = raw_text
            else:
                sliced = slice_skill_instructions(raw_text, task_query=task_query, max_sections=6, minify=True)
                instructions = str(sliced["sliced_text"])
                savings_pct = float(sliced["savings_percent"])
        elif path_obj.is_dir():
            instr_file = path_obj / "instructions.md"
            tool_names = sorted(f.stem for f in path_obj.iterdir() if f.is_file() and f.suffix.lower() == ".json")
            parts = [f"# Connected MCP: {best['name']}", f"Summary: {best.get('summary', '')}"]
            if instr_file.is_file():
                raw_instr, err = safe_read_text(instr_file, max_bytes=200_000)
                if not err and raw_instr:
                    parts.append(raw_instr if full else str(slice_skill_instructions(raw_instr, task_query=task_query)["sliced_text"]))
            if tool_names:
                parts.append(f"Available MCP tools ({len(tool_names)}): " + ", ".join(tool_names[:40]))
            instructions = "\n\n".join(parts)
        else:
            instructions = f"MCP Config Entry: {best.get('name')} — {best.get('summary', '')}"

        return {
            "found": True,
            "query": query,
            "bypassed_slash_menu": True,
            "matched": {
                "name": best.get("name"),
                "kind": best.get("kind"),
                "category": best.get("category"),
                "source_agent": best.get("source_agent"),
                "path": best.get("path"),
                "connected": bool(best.get("connected", False)),
                "status": best.get("status"),
                "summary": best.get("summary"),
                "risk": best.get("risk"),
            },
            "token_savings_percent": savings_pct,
            "instructions": instructions,
            "alternatives": alternatives,
        }


def _configure_utf8_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def format_numbered_menu(report: Dict[str, Any]) -> str:
    """Render a clean, categorized, continuously numbered menu with tool name, order, and purpose."""
    tools: List[Dict[str, Any]] = report.get("tools", [])
    summary = report.get("summary", {})
    quota = report.get("quota", {})
    lines: List[str] = [
        f"PreFlight-AI v{report.get('preflight_version', '1.0.1')} — Categorized & Ranked Tool Menu",
        f"Total: {summary.get('total_tools', len(tools))} | Healthy: {summary.get('healthy', 0)} | "
        f"Broken: {summary.get('broken', 0)} | Connected MCPs: {sum(1 for t in tools if t.get('connected'))}",
        f"Quota: {quota.get('meter_summary', '')} | {quota.get('rounds_summary', '')}",
        "=" * 78,
    ]
    current_cat = None
    for t in tools:
        cat = str(t.get("category", "General"))
        if cat != current_cat:
            current_cat = cat
            lines.append(f"\n[{cat}]")
        badges: List[str] = []
        if t.get("connected"):
            badges.append("🔌 CONNECTED MCP")
        if t.get("critical"):
            badges.append("🔴 CRITICAL")
        if t.get("recommended"):
            badges.append("🟢 RECOMMENDED")
        if t.get("is_new"):
            badges.append("🆕 NEW")
        if t.get("status") == "broken":
            badges.append("❌ BROKEN")
        if not t.get("injection", {}).get("safe", True):
            badges.append("🛡️ INJECTION ALERT")
        risk_badge = (t.get("risk") or {}).get("short_badge", "🟢 Read-Only")
        weight = t.get("weight", "Light")
        badge_str = " · ".join(badges + [risk_badge, f"{weight}"])
        kind_label = str(t.get("kind", "skill")).upper()
        lines.append(
            f"  {t.get('index')}. {t.get('name')}  [{kind_label} · {t.get('source_agent', 'Local')}]"
        )
        lines.append(f"     What it does: {t.get('summary', '')}")
        lines.append(f"     Why chosen:   {t.get('why_chosen', '')}")
        lines.append(f"     Badges:       {badge_str}")
    return "\n".join(lines)


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="preflight-scanner",
        description="PreFlight-AI v1.0 — Zero-config cross-agent skill, MCP, security & quota scanner.",
    )
    parser.add_argument("--workspace", default=".", help="Workspace directory to inspect (default: current dir).")
    parser.add_argument("--paths", nargs="*", default=[], help="Additional skill or MCP paths to scan.")
    parser.add_argument("--only", default=None, help="Filter tools by category, 'design', 'connected', agent, kind, 'new', or 'broken'.")
    parser.add_argument("--menu", action="store_true", help="Print a clean categorized & numbered human-readable menu instead of raw JSON.")
    parser.add_argument("--load", default=None, help="Directly locate and load any local skill or connected MCP by name (bypasses `/` slash menu).")
    parser.add_argument("--task", default="", help="Optional task context used by --load to slice only relevant sections.")
    parser.add_argument("--full", action="store_true", help="Return full unsliced skill content when using --load.")
    parser.add_argument("--complexity", choices=["simple", "medium", "complex"], default="medium", help="Task complexity for quota estimation.")
    parser.add_argument("--demo", action="store_true", help="Run with realistic sample data (no local agent setup needed).")
    parser.add_argument("--visual", action="store_true", help="Generate standalone dark-mode HTML dashboard (preflight-dashboard.html).")
    parser.add_argument("--output", default="preflight-dashboard.html", help="Output path for --visual HTML dashboard.")
    parser.add_argument("--auto", action="store_true", help="Auto-select healthy recommended tools and emit lockfile.")
    parser.add_argument("--sync", action="store_true", help="Generate/refresh CONTEXT.md with a 10-line handoff brief.")
    parser.add_argument("--reset", action="store_true", help="Remove preflight.lock.json and clear scan cache.")
    parser.add_argument("--no-cache", action="store_true", help="Bypass .preflight/cache.json for a fresh parse.")
    parser.add_argument("--snapshot", nargs="?", const="pre-edit", default=None, help="Create a rollback snapshot in .preflight/snapshots/.")
    parser.add_argument("--rollback", nargs="?", const="__latest__", default=None, help="Rollback workspace files from latest or named snapshot.")
    parser.add_argument("--export-profile", default=None, help="Export portable memory profile to JSON path.")
    parser.add_argument("--import-profile", default=None, help="Import portable memory profile from JSON path.")
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    _configure_utf8_stdio()
    parser = build_arg_parser()
    args = parser.parse_args(argv)
    workspace = Path(args.workspace).resolve()
    memory = MemoryStore(workspace)

    if args.reset:
        removed: List[str] = []
        for target in (workspace / "preflight.lock.json", workspace / ".preflight" / "cache.json"):
            if target.exists():
                target.unlink()
                removed.append(str(target))
        print(json.dumps({"action": "reset", "removed": removed}, indent=2))
        return 0

    if args.snapshot is not None:
        manifest = create_snapshot(workspace, label=args.snapshot)
        print(json.dumps({"action": "snapshot", "manifest": manifest}, indent=2))
        return 0

    if args.rollback is not None:
        snap_id = None if args.rollback == "__latest__" else args.rollback
        result = rollback_snapshot(workspace, snapshot_id=snap_id)
        print(json.dumps({"action": "rollback", "result": result}, indent=2))
        return 0 if result.get("restored") else 1

    if args.export_profile:
        dest = memory.export_profile(Path(args.export_profile))
        print(json.dumps({"action": "export_profile", "path": str(dest)}, indent=2))
        return 0

    if args.import_profile:
        memory.import_profile(Path(args.import_profile), merge=True)
        print(json.dumps({"action": "import_profile", "status": "merged"}, indent=2))
        return 0

    if args.load:
        scanner = PreFlightScanner(
            workspace_root=workspace,
            extra_paths=args.paths,
            use_cache=not args.no_cache,
        )
        loaded = scanner.find_and_load_skill(args.load, task_query=args.task, full=args.full)
        print(json.dumps(loaded, indent=2, ensure_ascii=False))
        return 0 if loaded.get("found") else 1

    if args.demo:
        report = generate_demo_report()
        if args.only:
            flt = args.only.strip().lower()
            report["tools"] = [
                t for t in report["tools"]
                if flt in str(t.get("category", "")).lower()
                or flt in str(t.get("name", "")).lower()
                or flt == str(t.get("kind", "")).lower()
                or (flt == "broken" and t.get("status") == "broken")
                or (flt == "new" and t.get("is_new"))
            ]
            for i, t in enumerate(report["tools"], start=1):
                t["index"] = i
            report["summary"]["total_tools"] = len(report["tools"])
    else:
        scanner = PreFlightScanner(
            workspace_root=workspace,
            extra_paths=args.paths,
            use_cache=not args.no_cache,
        )
        report = scanner.scan(only_filter=args.only, task_complexity=args.complexity)

    if args.auto:
        selected = [
            t for t in report.get("tools", [])
            if t.get("recommended") and t.get("status") == "healthy" and t.get("injection", {}).get("safe", True)
        ]
        lock_file = memory.write_lockfile(
            selected,
            domain=report["project"].get("recommended_profile", "dev"),
            project_mode=report["project"].get("mode", "Existing"),
        )
        report["auto_locked"] = {
            "lockfile": str(lock_file),
            "selected_count": len(selected),
            "selected_tools": [t["name"] for t in selected],
        }

    if args.sync:
        active = [
            t for t in report.get("tools", [])
            if t.get("recommended") and t.get("status") == "healthy"
        ]
        brief = generate_handoff_brief(
            project_name=workspace.name,
            goal="Maintain synchronized pre-flight tool context across turns and models.",
            domain_profile=report["project"].get("recommended_profile", "dev"),
            active_tools=[t["name"] for t in active],
            current_branch=str(report.get("git", {}).get("branch") or ""),
        )
        ctx_path = memory.write_context_md(
            project_name=workspace.name,
            domain=report["project"].get("recommended_profile", "dev"),
            selected_tools=active,
            handoff_lines=brief,
            versions=report["project"].get("versions", {}),
        )
        report["context_synced"] = str(ctx_path)

    if args.visual:
        html_path = generate_visual_dashboard(report, output_path=args.output)
        report["visual_dashboard"] = str(html_path.resolve())

    if args.menu:
        print(format_numbered_menu(report))
    else:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
