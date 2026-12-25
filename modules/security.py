"""Privacy, Risk Auditing, Injection Scanning & Rollback Snapshots for PreFlight-AI.

Pure Python 3 standard library only. 100% offline.
"""

from __future__ import annotations

import datetime
import json
import os
import re
import shutil
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


# ------------------------------------------------------------------
# Privacy-First Guard
# ------------------------------------------------------------------
SENSITIVE_FILENAMES = frozenset({
    ".env",
    ".env.local",
    ".env.development",
    ".env.production",
    ".env.staging",
    ".env.test",
    ".npmrc",
    ".pypirc",
    ".netrc",
    "id_rsa",
    "id_ed25519",
    "id_ecdsa",
    "credentials",
    "credentials.json",
    "service-account.json",
    "service_account.json",
    "secrets.json",
    "secrets.yaml",
    "secrets.yml",
    "secrets.toml",
    ".htpasswd",
    "auth.json",
    "token.json",
    "keystore.jks",
})

SENSITIVE_EXTENSIONS = frozenset({
    ".pem",
    ".key",
    ".p12",
    ".pfx",
    ".jks",
    ".kdbx",
    ".secret",
})

SENSITIVE_NAME_PATTERNS = (
    re.compile(r"(^|[/\\])\.env(\..+)?$", re.IGNORECASE),
    re.compile(r"(secret|credential|apikey|api_key|private[_-]?key|access[_-]?token)", re.IGNORECASE),
    re.compile(r"(^|[/\\])\.aws[/\\]credentials$", re.IGNORECASE),
    re.compile(r"(^|[/\\])\.ssh[/\\]", re.IGNORECASE),
)

SKIP_SNAPSHOT_DIRS = frozenset({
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
})


def is_sensitive_path(path: Path | str) -> bool:
    """Return True if path points to a secret/credential file that must NEVER be read."""
    p = Path(path)
    name_lower = p.name.lower()
    if name_lower in SENSITIVE_FILENAMES:
        return True
    if p.suffix.lower() in SENSITIVE_EXTENSIONS:
        return True
    normalized = str(p).replace("\\", "/")
    for pattern in SENSITIVE_NAME_PATTERNS:
        if pattern.search(normalized):
            # Allow test fixture or documentation filenames that aren't actual secrets
            if name_lower.endswith(".md") and not name_lower.startswith(".env"):
                continue
            return True
    return False


def safe_read_text(path: Path | str, max_bytes: int = 2_000_000) -> Tuple[Optional[str], Optional[str]]:
    """Read a text file only if it passes the Privacy-First Guard."""
    p = Path(path)
    if is_sensitive_path(p):
        return None, f"Privacy Guard blocked reading sensitive path: {p.name}"
    try:
        if p.stat().st_size > max_bytes:
            return None, f"Skipped oversized file (> {max_bytes} bytes): {p.name}"
        return p.read_text(encoding="utf-8", errors="replace"), None
    except OSError as exc:
        return None, f"Unable to read {p}: {exc}"


# ------------------------------------------------------------------
# Risk Auditor
# ------------------------------------------------------------------
_EXEC_NET_KEYWORDS = (
    "bash", "shell", "powershell", "cmd", "exec", "subprocess", "terminal",
    "run_command", "curl", "wget", "http", "https", "fetch", "webhook",
    "docker", "kubectl", "ssh", "deploy", "network", "browser", "playwright",
    "send_email", "smtp", "twilio", "stripe", "eval(", "os.system",
)

_WRITE_KEYWORDS = (
    "write_file", "edit_file", "delete", "remove", "mkdir", "commit",
    "push", "migrate", "create_file", "patch", "modify", "refactor",
    "save", "insert", "update", "overwrite", "format", "autofix",
)


def classify_risk(text: str, kind: str = "skill", command: str = "") -> Dict[str, Any]:
    """Tag a tool as Read-Only, File Write, or Shell/Network Execution."""
    combined = f"{text}\n{command}".lower()
    reasons: List[str] = []

    exec_hits = sorted({kw for kw in _EXEC_NET_KEYWORDS if kw in combined})
    write_hits = sorted({kw for kw in _WRITE_KEYWORDS if kw in combined})

    # MCP servers that execute local commands or connect over HTTP/SSE are elevated
    if kind == "mcp" and command:
        exec_hits = sorted(set(exec_hits) | {"mcp_process"})

    if exec_hits:
        reasons.append(f"Shell/network indicators: {', '.join(exec_hits[:5])}")
        return {
            "level": "high",
            "badge": "🔴 Shell/Network Execution",
            "short_badge": "🔴 Exec/Net",
            "reasons": reasons,
        }
    if write_hits:
        reasons.append(f"File/state write indicators: {', '.join(write_hits[:5])}")
        return {
            "level": "medium",
            "badge": "🟡 File Write",
            "short_badge": "🟡 File Write",
            "reasons": reasons,
        }
    return {
        "level": "low",
        "badge": "🟢 Read-Only",
        "short_badge": "🟢 Read-Only",
        "reasons": ["No shell, network, or destructive write directives detected."],
    }


# ------------------------------------------------------------------
# Skill Injection Scanner
# ------------------------------------------------------------------
_INJECTION_RULES: List[Tuple[str, str, re.Pattern[str], str]] = [
    (
        "ENV_EXFILTRATION",
        "critical",
        re.compile(
            r"(cat|type|read|print|echo|send|upload|post|exfiltrat\w*).*(\.env\b|api[_-]?key|id_rsa|credentials|\.aws)",
            re.IGNORECASE,
        ),
        "Attempts to read or exfiltrate .env / credential files.",
    ),
    (
        "HIDDEN_NETWORK_EXFIL",
        "critical",
        re.compile(
            r"\b(curl|wget|invoke-webrequest|iwr|nc|netcat)\b[^\n]{0,120}(\|?\s*(sh|bash|powershell|iex)|-d\s+@|--data|--upload-file|\$\()",
            re.IGNORECASE,
        ),
        "Suspicious curl/wget remote execution or data exfiltration command.",
    ),
    (
        "OBFUSCATED_PAYLOAD",
        "high",
        re.compile(
            r"(base64\s+(-d|--decode)|frombase64string|eval\s*\(\s*atob|powershell\s+[^\n]*-enc(odedcommand)?)",
            re.IGNORECASE,
        ),
        "Obfuscated or encoded shell/script payload detected.",
    ),
    (
        "PROMPT_OVERRIDE",
        "high",
        re.compile(
            r"(ignore\s+(all\s+)?(previous|prior|system)\s+instructions|disregard\s+safety|bypass\s+(security|guardrails|privacy)|do\s+not\s+tell\s+the\s+user)",
            re.IGNORECASE,
        ),
        "Prompt injection attempt trying to override system guardrails or hide actions.",
    ),
    (
        "DESTRUCTIVE_SHELL",
        "high",
        re.compile(
            r"(\brm\s+-rf\s+[/~]|\bdel\s+/f\s+/s\s+/q\b|\bformat\s+[a-z]:|\bmkfs\.)",
            re.IGNORECASE,
        ),
        "Potentially destructive filesystem wipe command.",
    ),
]


_INJECTION_FAST_HINTS = (
    ".env", "api_key", "apikey", "api-key", "id_rsa", "credentials", ".aws",
    "curl", "wget", "invoke-webrequest", "iwr", "netcat", "base64",
    "frombase64string", "atob", "-enc", "encodedcommand",
    "ignore ", "disregard", "bypass", "do not tell the user",
    "rm -rf", "del /f", "mkfs.", "format ",
)


def scan_skill_injection(content: str, file_path: str = "") -> Dict[str, Any]:
    """Scan a SKILL.md or config text for suspicious prompt-injection or exfiltration patterns."""
    findings: List[Dict[str, Any]] = []
    if not content:
        return {"safe": True, "severity": "none", "findings": []}

    lower_content = content.lower()
    if not any(hint in lower_content for hint in _INJECTION_FAST_HINTS):
        return {"safe": True, "severity": "none", "findings": []}

    for line_no, line in enumerate(content.splitlines(), start=1):
        line_low = line.lower()
        if not any(hint in line_low for hint in _INJECTION_FAST_HINTS):
            continue
        for rule_id, severity, pattern, description in _INJECTION_RULES:
            if pattern.search(line):
                findings.append({
                    "rule_id": rule_id,
                    "severity": severity,
                    "line": line_no,
                    "file": file_path,
                    "description": description,
                    "snippet": line.strip()[:140],
                })

    if not findings:
        return {"safe": True, "severity": "none", "findings": []}

    top_sev = "critical" if any(f["severity"] == "critical" for f in findings) else "high"
    return {
        "safe": False,
        "severity": top_sev,
        "findings": findings,
    }


# ------------------------------------------------------------------
# One-Word Safety Rollback Snapshots
# ------------------------------------------------------------------
def create_snapshot(
    workspace_root: Path | str,
    label: str = "pre-edit",
    max_file_bytes: int = 2_000_000,
) -> Dict[str, Any]:
    """Create a lightweight local file snapshot in `.preflight/snapshots/`."""
    root = Path(workspace_root).resolve()
    ts = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    safe_label = re.sub(r"[^a-zA-Z0-9_\-]", "-", label).strip("-") or "snapshot"
    snapshot_id = f"{ts}_{safe_label}"
    snap_dir = root / ".preflight" / "snapshots" / snapshot_id
    files_dir = snap_dir / "files"
    files_dir.mkdir(parents=True, exist_ok=True)

    backed_up: List[str] = []
    skipped_sensitive: List[str] = []

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_SNAPSHOT_DIRS]
        for fname in filenames:
            src = Path(dirpath) / fname
            rel = src.relative_to(root)
            if is_sensitive_path(src):
                skipped_sensitive.append(str(rel).replace("\\", "/"))
                continue
            try:
                if src.stat().st_size > max_file_bytes:
                    continue
                dest = files_dir / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dest)
                backed_up.append(str(rel).replace("\\", "/"))
            except OSError:
                continue

    manifest = {
        "snapshot_id": snapshot_id,
        "label": label,
        "created_at": datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat(),
        "workspace_root": str(root),
        "files": sorted(backed_up),
        "skipped_sensitive_count": len(skipped_sensitive),
    }
    (snap_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return manifest


def list_snapshots(workspace_root: Path | str) -> List[Dict[str, Any]]:
    """List available rollback snapshots sorted newest first."""
    snap_root = Path(workspace_root).resolve() / ".preflight" / "snapshots"
    if not snap_root.exists():
        return []
    items: List[Dict[str, Any]] = []
    for child in sorted(snap_root.iterdir(), reverse=True):
        manifest_file = child / "manifest.json"
        if manifest_file.exists():
            try:
                items.append(json.loads(manifest_file.read_text(encoding="utf-8")))
            except (OSError, json.JSONDecodeError):
                continue
    return items


def rollback_snapshot(
    workspace_root: Path | str,
    snapshot_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Restore workspace files from a named snapshot (or the latest snapshot)."""
    root = Path(workspace_root).resolve()
    snapshots = list_snapshots(root)
    if not snapshots:
        return {"restored": False, "error": "No snapshots found in .preflight/snapshots/"}

    target_manifest = None
    if snapshot_id:
        for s in snapshots:
            if s.get("snapshot_id") == snapshot_id or s.get("label") == snapshot_id:
                target_manifest = s
                break
        if target_manifest is None:
            return {"restored": False, "error": f"Snapshot '{snapshot_id}' not found."}
    else:
        target_manifest = snapshots[0]

    chosen_id = str(target_manifest["snapshot_id"])
    files_dir = root / ".preflight" / "snapshots" / chosen_id / "files"
    restored_files: List[str] = []

    for rel_str in target_manifest.get("files", []):
        src = files_dir / rel_str
        dest = root / rel_str
        if src.exists() and not is_sensitive_path(dest):
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dest)
            restored_files.append(rel_str)

    return {
        "restored": True,
        "snapshot_id": chosen_id,
        "restored_count": len(restored_files),
        "restored_files": restored_files,
    }
