#!/usr/bin/env python3
"""One-command cross-platform installer for PreFlight-AI v1.0.

Auto-detects Antigravity, Claude Code, Codex, and Cursor skill folders on
Windows, macOS, and Linux. Zero external dependencies (Python 3 stdlib only).
"""

from __future__ import annotations

import argparse
import os
import platform
import shutil
import sys
from pathlib import Path
from typing import Dict, List, Sequence


SKILL_SLUG = "preflight-ai"
REPO_ROOT = Path(__file__).resolve().parent

INSTALL_ITEMS = (
    "SKILL.md",
    ".preflightignore",
    "core",
    "modules",
    "profiles",
)

IGNORE_PATTERNS = shutil.ignore_patterns(
    "__pycache__",
    "*.pyc",
    "*.pyo",
    ".DS_Store",
    ".preflight",
)


def get_agent_targets(home: Path | None = None) -> Dict[str, Dict[str, object]]:
    """Return known agent base and skill destination paths."""
    base_home = Path(home) if home else Path.home()
    return {
        "antigravity": {
            "label": "Antigravity",
            "detect_root": base_home / ".gemini" / "antigravity",
            "skills_dir": base_home / ".gemini" / "antigravity" / "skills",
            "extra_skills_dirs": [base_home / ".gemini" / "config" / "skills"],
        },
        "claude": {
            "label": "Claude Code",
            "detect_root": base_home / ".claude",
            "skills_dir": base_home / ".claude" / "skills",
            "extra_skills_dirs": [],
        },
        "codex": {
            "label": "Codex",
            "detect_root": base_home / ".codex",
            "skills_dir": base_home / ".codex" / "skills",
            "extra_skills_dirs": [],
        },
        "cursor": {
            "label": "Cursor",
            "detect_root": base_home / ".cursor",
            "skills_dir": base_home / ".cursor" / "skills",
            "extra_skills_dirs": [],
        },
    }


def detect_installed_agents(home: Path | None = None) -> List[str]:
    """Auto-detect which supported AI coding agents exist on this machine."""
    targets = get_agent_targets(home)
    detected = [key for key, meta in targets.items() if meta["detect_root"].exists()]
    return detected


def _copy_skill_payload(destination: Path, use_symlink: bool = False) -> None:
    if destination.exists() or destination.is_symlink():
        if destination.is_symlink() or destination.is_file():
            destination.unlink()
        else:
            shutil.rmtree(destination)

    destination.parent.mkdir(parents=True, exist_ok=True)

    if use_symlink:
        try:
            os.symlink(str(REPO_ROOT), str(destination), target_is_directory=True)
            return
        except OSError:
            # Windows without Developer Mode / admin privileges falls back cleanly to copy
            pass

    destination.mkdir(parents=True, exist_ok=True)
    for item in INSTALL_ITEMS:
        src = REPO_ROOT / item
        dst = destination / item
        if not src.exists():
            continue
        if src.is_dir():
            shutil.copytree(src, dst, ignore=IGNORE_PATTERNS)
        else:
            shutil.copy2(src, dst)


def install_preflight(
    selected_agents: Sequence[str],
    home: Path | None = None,
    use_symlink: bool = False,
    dry_run: bool = False,
) -> List[Dict[str, str]]:
    """Install PreFlight-AI into the requested agent skill directories."""
    targets = get_agent_targets(home)
    results: List[Dict[str, str]] = []

    for agent_key in selected_agents:
        if agent_key not in targets:
            continue
        meta = targets[agent_key]
        dest_dirs = [Path(meta["skills_dir"]) / SKILL_SLUG]
        for extra_dir in meta.get("extra_skills_dirs", []):
            extra_path = Path(extra_dir)
            if extra_path.exists() or extra_path.parent.exists():
                dest_dirs.append(extra_path / SKILL_SLUG)

        for dest in dest_dirs:
            if not dry_run:
                _copy_skill_payload(dest, use_symlink=use_symlink)
            results.append({
                "agent": str(meta["label"]),
                "key": agent_key,
                "destination": str(dest),
                "mode": "dry-run" if dry_run else ("symlink" if dest.is_symlink() else "copy"),
            })
    return results


def uninstall_preflight(
    selected_agents: Sequence[str],
    home: Path | None = None,
    dry_run: bool = False,
) -> List[Dict[str, str]]:
    """Remove PreFlight-AI from the requested agent skill directories."""
    targets = get_agent_targets(home)
    removed: List[Dict[str, str]] = []
    for agent_key in selected_agents:
        if agent_key not in targets:
            continue
        meta = targets[agent_key]
        dest_dirs = [Path(meta["skills_dir"]) / SKILL_SLUG] + [
            Path(d) / SKILL_SLUG for d in meta.get("extra_skills_dirs", [])
        ]
        for dest in dest_dirs:
            if dest.exists() or dest.is_symlink():
                if not dry_run:
                    if dest.is_symlink() or dest.is_file():
                        dest.unlink()
                    else:
                        shutil.rmtree(dest)
                removed.append({
                    "agent": str(meta["label"]),
                    "destination": str(dest),
                    "status": "would-remove" if dry_run else "removed",
                })
    return removed


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="install.py",
        description="Install PreFlight-AI v1.0 skill into Antigravity, Claude Code, Codex, and Cursor.",
    )
    parser.add_argument(
        "--target",
        nargs="+",
        choices=["antigravity", "claude", "codex", "cursor"],
        help="Specific agent(s) to install into (default: auto-detect).",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Install into all 4 supported agents regardless of auto-detection.",
    )
    parser.add_argument(
        "--symlink",
        action="store_true",
        help="Attempt directory symlink instead of copying files (auto-falls back to copy on Windows).",
    )
    parser.add_argument(
        "--uninstall",
        action="store_true",
        help="Uninstall PreFlight-AI from target/all agent folders.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview installation paths without modifying disk.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    parser = build_parser()
    args = parser.parse_args(argv)

    print(f"PreFlight-AI v1.0 Installer ({platform.system()} · Python {platform.python_version()})")
    print("-" * 64)

    if args.uninstall:
        targets = args.target if args.target else list(get_agent_targets().keys())
        removed = uninstall_preflight(targets, dry_run=args.dry_run)
        if not removed:
            print("No existing PreFlight-AI installations found to remove.")
        else:
            for item in removed:
                print(f"  [{item['status']}] {item['agent']}: {item['destination']}")
        return 0

    if args.all:
        selected = ["antigravity", "claude", "codex", "cursor"]
    elif args.target:
        selected = list(args.target)
    else:
        selected = detect_installed_agents()
        if not selected:
            print("No existing agent config folders detected; installing defaults (Antigravity + Claude Code).")
            selected = ["antigravity", "claude"]
        else:
            print(f"Auto-detected agents: {', '.join(selected)}")

    installed = install_preflight(selected, use_symlink=args.symlink, dry_run=args.dry_run)
    for item in installed:
        print(f"  [OK · {item['mode']}] {item['agent']:<12} -> {item['destination']}")

    print("-" * 64)
    if args.dry_run:
        print("Dry run complete. Re-run without --dry-run to install.")
    else:
        print("PreFlight-AI v1.0 is ready! Trigger it in any chat with:")
        print("  /preflight   |   /scan   |   \"full skill scan\"   |   \"فحص شامل للمهارات\"")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
