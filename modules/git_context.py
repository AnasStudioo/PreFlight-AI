"""Project Mode, Exact Version Radar, Git-Aware Mode & Drift Detector for PreFlight-AI.

Pure Python 3 standard library only.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional


IGNORED_PROJECT_DIRS = frozenset({
    ".git",
    ".preflight",
    "node_modules",
    "venv",
    ".venv",
    "__pycache__",
    "dist",
    "build",
    ".next",
    "target",
    ".idea",
    ".vscode",
})

ENTRY_FILE_CANDIDATES = (
    "package.json",
    "pyproject.toml",
    "requirements.txt",
    "Cargo.toml",
    "go.mod",
    "pubspec.yaml",
    "Makefile",
    "Dockerfile",
    "docker-compose.yml",
    "index.html",
    "main.py",
    "app.py",
    "src/main.py",
    "src/index.ts",
    "src/index.tsx",
    "src/App.tsx",
    "src/main.ts",
    "SKILL.md",
    "README.md",
)


def detect_project_mode(workspace_root: Path | str) -> Dict[str, Any]:
    """Detect whether the workspace is Greenfield (empty/minimal) or Existing."""
    root = Path(workspace_root).resolve()
    if not root.exists():
        return {"mode": "Greenfield", "file_count": 0, "entry_files": [], "languages": []}

    code_files = 0
    ext_counts: Dict[str, int] = {}
    entry_files: List[str] = []

    for candidate in ENTRY_FILE_CANDIDATES:
        if (root / candidate).exists():
            entry_files.append(candidate)

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in IGNORED_PROJECT_DIRS]
        for fname in filenames:
            if fname.startswith(".") and fname not in (".env.example", ".preflightignore"):
                continue
            code_files += 1
            ext = Path(fname).suffix.lower()
            if ext:
                ext_counts[ext] = ext_counts.get(ext, 0) + 1
            if code_files >= 500:
                break
        if code_files >= 500:
            break

    ext_to_lang = {
        ".py": "Python",
        ".ts": "TypeScript",
        ".tsx": "TypeScript/React",
        ".js": "JavaScript",
        ".jsx": "JavaScript/React",
        ".go": "Go",
        ".rs": "Rust",
        ".dart": "Dart/Flutter",
        ".java": "Java",
        ".cs": "C#",
        ".rb": "Ruby",
        ".php": "PHP",
        ".html": "HTML/CSS",
        ".sql": "SQL",
        ".ipynb": "Jupyter Notebook",
    }
    languages = sorted(
        {ext_to_lang[ext] for ext in ext_counts if ext in ext_to_lang},
        key=lambda lang: -sum(c for e, c in ext_counts.items() if ext_to_lang.get(e) == lang),
    )

    # Consider Greenfield if there are 0 code files or only a lone PRD/README/LICENSE
    non_doc_files = sum(
        count for ext, count in ext_counts.items() if ext not in (".md", ".txt", "")
    )
    mode = "Greenfield" if (code_files <= 2 and non_doc_files == 0) else "Existing"

    return {
        "mode": mode,
        "file_count": code_files,
        "entry_files": entry_files,
        "languages": languages[:6],
    }


def detect_versions(workspace_root: Path | str) -> Dict[str, str]:
    """Exact Version Radar: parse manifests to lock exact framework/library versions."""
    root = Path(workspace_root).resolve()
    versions: Dict[str, str] = {}

    # 1. package.json
    pkg_json = root / "package.json"
    if pkg_json.exists():
        try:
            data = json.loads(pkg_json.read_text(encoding="utf-8", errors="replace"))
            for section in ("dependencies", "devDependencies"):
                deps = data.get(section, {})
                if isinstance(deps, dict):
                    for name, ver in deps.items():
                        if isinstance(ver, str):
                            versions[f"npm:{name}"] = ver.strip()
        except (OSError, json.JSONDecodeError):
            pass

    # 2. requirements.txt
    req_txt = root / "requirements.txt"
    if req_txt.exists():
        try:
            for line in req_txt.read_text(encoding="utf-8", errors="replace").splitlines():
                clean = line.split("#", 1)[0].strip()
                if not clean or clean.startswith("-"):
                    continue
                match = re.match(r"^([A-Za-z0-9_.\-]+)\s*([=<>!~]=.+)?$", clean)
                if match:
                    pkg = match.group(1)
                    spec = (match.group(2) or "unpinned").strip()
                    versions[f"pypi:{pkg}"] = spec
        except OSError:
            pass

    # 3. pyproject.toml (pure regex fallback works across Python 3.8-3.14)
    pyproject = root / "pyproject.toml"
    if pyproject.exists():
        try:
            raw = pyproject.read_text(encoding="utf-8", errors="replace")
            py_req = re.search(r'requires-python\s*=\s*["\']([^"\']+)["\']', raw)
            if py_req:
                versions["python"] = py_req.group(1).strip()
            dep_block = re.search(r"dependencies\s*=\s*\[(.*?)\]", raw, flags=re.DOTALL)
            if dep_block:
                for item in re.findall(r'["\']([^"\']+)["\']', dep_block.group(1)):
                    m = re.match(r"^([A-Za-z0-9_.\-]+)\s*([=<>!~]=.+)?", item.strip())
                    if m:
                        versions[f"pypi:{m.group(1)}"] = (m.group(2) or "unpinned").strip()
        except OSError:
            pass

    # 4. go.mod
    go_mod = root / "go.mod"
    if go_mod.exists():
        try:
            raw = go_mod.read_text(encoding="utf-8", errors="replace")
            m = re.search(r"(?m)^go\s+([0-9.]+)", raw)
            if m:
                versions["go"] = m.group(1)
        except OSError:
            pass

    # 5. Cargo.toml
    cargo_toml = root / "Cargo.toml"
    if cargo_toml.exists():
        try:
            raw = cargo_toml.read_text(encoding="utf-8", errors="replace")
            ed = re.search(r'edition\s*=\s*["\']([0-9]+)["\']', raw)
            if ed:
                versions["rust:edition"] = ed.group(1)
        except OSError:
            pass

    # 6. pubspec.yaml
    pubspec = root / "pubspec.yaml"
    if pubspec.exists():
        try:
            raw = pubspec.read_text(encoding="utf-8", errors="replace")
            sdk = re.search(r"(?m)^\s*sdk\s*:\s*['\"]?([^'\"\n]+)", raw)
            if sdk:
                versions["dart:sdk"] = sdk.group(1).strip()
        except OSError:
            pass

    return versions


def _run_git(args: List[str], cwd: Path) -> Optional[str]:
    if not shutil.which("git"):
        return None
    try:
        proc = subprocess.run(
            ["git", *args],
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )
        if proc.returncode == 0:
            return proc.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None
    return None


def inspect_git(workspace_root: Path | str) -> Dict[str, Any]:
    """Inspect current Git branch, cleanliness, and recent commits."""
    root = Path(workspace_root).resolve()
    inside = _run_git(["rev-parse", "--is-inside-work-tree"], root)
    if inside != "true":
        return {
            "is_git_repo": False,
            "branch": None,
            "dirty": False,
            "changed_files": 0,
            "recent_commits": [],
            "suggestions": ["Initialize Git (`git init`) or rely on PreFlight local snapshots for safe rollback."],
        }

    branch = _run_git(["rev-parse", "--abbrev-ref", "HEAD"], root) or "HEAD"
    status_out = _run_git(["status", "--porcelain"], root) or ""
    changed_lines = [ln for ln in status_out.splitlines() if ln.strip()]
    log_out = _run_git(["log", "-n", "5", "--pretty=format:%h %s"], root) or ""
    commits = [ln.strip() for ln in log_out.splitlines() if ln.strip()]

    suggestions: List[str] = []
    if changed_lines:
        suggestions.append(
            f"Working tree has {len(changed_lines)} uncommitted change(s) on `{branch}` — create a snapshot or commit before broad edits."
        )
    if branch in ("main", "master"):
        suggestions.append("You are on the default branch — consider creating a feature branch for risky changes.")

    return {
        "is_git_repo": True,
        "branch": branch,
        "dirty": bool(changed_lines),
        "changed_files": len(changed_lines),
        "recent_commits": commits,
        "suggestions": suggestions,
    }


def detect_drift(
    current_tools: List[Dict[str, Any]],
    workspace_root: Path | str,
    lock_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """Compare existing `preflight.lock.json` against currently scanned tools."""
    target = Path(lock_path) if lock_path else (Path(workspace_root).resolve() / "preflight.lock.json")
    if not target.exists():
        return {
            "has_lockfile": False,
            "drifted": False,
            "missing_tools": [],
            "changed_tools": [],
            "broken_tools": [],
            "summary": "No preflight.lock.json found yet.",
        }

    try:
        lock_data = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return {
            "has_lockfile": True,
            "drifted": True,
            "missing_tools": [],
            "changed_tools": [],
            "broken_tools": [],
            "summary": f"preflight.lock.json is unreadable: {exc}",
        }

    current_by_name = {str(t.get("name")): t for t in current_tools}
    missing: List[str] = []
    changed: List[Dict[str, str]] = []
    broken: List[str] = []

    for locked in lock_data.get("tools", []):
        name = str(locked.get("name", ""))
        if not name:
            continue
        cur = current_by_name.get(name)
        if cur is None:
            missing.append(name)
            continue
        if cur.get("status") == "broken":
            broken.append(name)
        locked_hash = str(locked.get("sha256", ""))
        cur_hash = str(cur.get("sha256", ""))
        if locked_hash and cur_hash and locked_hash != cur_hash:
            changed.append({
                "name": name,
                "locked_sha256": locked_hash[:12],
                "current_sha256": cur_hash[:12],
            })

    drifted = bool(missing or changed or broken)
    if not drifted:
        summary = "All locked tools match local environment with zero drift."
    else:
        parts = []
        if missing:
            parts.append(f"{len(missing)} missing")
        if changed:
            parts.append(f"{len(changed)} modified")
        if broken:
            parts.append(f"{len(broken)} broken")
        summary = "Lockfile drift detected: " + ", ".join(parts) + "."

    return {
        "has_lockfile": True,
        "drifted": drifted,
        "missing_tools": missing,
        "changed_tools": changed,
        "broken_tools": broken,
        "summary": summary,
    }
