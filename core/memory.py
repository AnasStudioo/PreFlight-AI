"""Persistent Intelligence Engine for PreFlight-AI.

Manages `.preflight/memory.json` (Project Blueprints, Anti-Patterns,
Tool Success Scores, Memory Aliasing, Named Presets, Portable Profile
export/import) and generates per-project `preflight.lock.json`, `CONTEXT.md`,
and optional `Powered by PreFlight-AI` README badges.
Pure Python 3 standard library only.
"""

from __future__ import annotations

import datetime
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional


DEFAULT_MEMORY_SCHEMA: Dict[str, Any] = {
    "version": "1.0",
    "updated_at": "",
    "blueprints": [],
    "anti_patterns": [],
    "tool_stats": {},
    "presets": {},
    "aliases": {},
    "session_history": [],
}


def _utc_now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()


class MemoryStore:
    """Local JSON-backed persistent memory for PreFlight-AI."""

    def __init__(self, workspace_root: Optional[Path] = None, memory_file: Optional[Path] = None) -> None:
        self.workspace_root = Path(workspace_root) if workspace_root else Path.cwd()
        self.preflight_dir = self.workspace_root / ".preflight"
        self.memory_file = Path(memory_file) if memory_file else (self.preflight_dir / "memory.json")
        self.data: Dict[str, Any] = self._load()

    def _load(self) -> Dict[str, Any]:
        if not self.memory_file.exists():
            return json.loads(json.dumps(DEFAULT_MEMORY_SCHEMA))
        try:
            loaded = json.loads(self.memory_file.read_text(encoding="utf-8"))
            if not isinstance(loaded, dict):
                return json.loads(json.dumps(DEFAULT_MEMORY_SCHEMA))
            merged = json.loads(json.dumps(DEFAULT_MEMORY_SCHEMA))
            merged.update(loaded)
            return merged
        except (OSError, json.JSONDecodeError):
            return json.loads(json.dumps(DEFAULT_MEMORY_SCHEMA))

    def save(self) -> Path:
        self.memory_file.parent.mkdir(parents=True, exist_ok=True)
        self.data["updated_at"] = _utc_now()
        self.memory_file.write_text(
            json.dumps(self.data, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        return self.memory_file

    # ------------------------------------------------------------------
    # Project Blueprints
    # ------------------------------------------------------------------
    def save_blueprint(
        self,
        name: str,
        domain: str,
        stack: List[str],
        structure: Optional[List[str]] = None,
        style_rules: Optional[List[str]] = None,
        tools_used: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        blueprint = {
            "name": name,
            "domain": domain,
            "stack": list(stack),
            "structure": list(structure or []),
            "style_rules": list(style_rules or []),
            "tools_used": list(tools_used or []),
            "saved_at": _utc_now(),
        }
        blueprints: List[Dict[str, Any]] = self.data.setdefault("blueprints", [])
        blueprints[:] = [bp for bp in blueprints if bp.get("name") != name]
        blueprints.append(blueprint)
        self.save()
        return blueprint

    def match_blueprints(self, domain: str = "", stack_keywords: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        """Return past blueprints ordered by relevance to domain and stack keywords."""
        keywords = {k.lower() for k in (stack_keywords or []) if k}
        matches: List[tuple[int, Dict[str, Any]]] = []
        for bp in self.data.get("blueprints", []):
            score = 0
            if domain and str(bp.get("domain", "")).lower() == domain.lower():
                score += 5
            bp_tokens = {
                t.lower()
                for t in (
                    list(bp.get("stack", []))
                    + list(bp.get("tools_used", []))
                    + [str(bp.get("name", ""))]
                )
            }
            score += 2 * len(keywords & bp_tokens)
            if score > 0 or (not domain and not keywords):
                matches.append((score, bp))
        matches.sort(key=lambda item: -item[0])
        return [bp for _, bp in matches]

    # ------------------------------------------------------------------
    # Anti-Patterns Memory
    # ------------------------------------------------------------------
    def add_anti_pattern(self, rule: str, category: str = "general", reason: str = "") -> Dict[str, Any]:
        entry = {
            "rule": rule.strip(),
            "category": category.strip() or "general",
            "reason": reason.strip(),
            "added_at": _utc_now(),
        }
        items: List[Dict[str, Any]] = self.data.setdefault("anti_patterns", [])
        if not any(i.get("rule", "").lower() == entry["rule"].lower() for i in items):
            items.append(entry)
            self.save()
        return entry

    def get_anti_patterns(self, category: Optional[str] = None) -> List[Dict[str, Any]]:
        items: List[Dict[str, Any]] = self.data.get("anti_patterns", [])
        if not category:
            return list(items)
        return [i for i in items if i.get("category", "").lower() in (category.lower(), "general")]

    # ------------------------------------------------------------------
    # Tool Success Scores & Memory Aliasing
    # ------------------------------------------------------------------
    def record_tool_outcome(
        self,
        tool_name: str,
        succeeded: bool = True,
        category: str = "General",
        tags: Optional[List[str]] = None,
        project_name: str = "",
    ) -> Dict[str, Any]:
        stats_map: Dict[str, Dict[str, Any]] = self.data.setdefault("tool_stats", {})
        rec = stats_map.get(
            tool_name,
            {
                "uses": 0,
                "successes": 0,
                "drops": 0,
                "success_rate": 0.0,
                "category": category,
                "tags": [],
                "last_used": "",
                "last_project": "",
            },
        )
        rec["uses"] = int(rec.get("uses", 0)) + 1
        if succeeded:
            rec["successes"] = int(rec.get("successes", 0)) + 1
        else:
            rec["drops"] = int(rec.get("drops", 0)) + 1
        rec["success_rate"] = round((rec["successes"] / max(1, rec["uses"])) * 100.0, 1)
        rec["category"] = category or rec.get("category", "General")
        merged_tags = sorted(set(rec.get("tags", [])) | set(tags or []))
        rec["tags"] = merged_tags
        rec["last_used"] = _utc_now()
        if project_name:
            rec["last_project"] = project_name
        stats_map[tool_name] = rec
        self.save()
        return rec

    def register_alias(self, phrase: str, tool_name: str) -> None:
        aliases: Dict[str, str] = self.data.setdefault("aliases", {})
        aliases[phrase.strip().lower()] = tool_name
        self.save()

    def resolve_alias(self, query: str) -> Optional[str]:
        """Resolve natural-language tool queries (e.g. 'the image tool I used yesterday')."""
        q = query.strip().lower()
        if not q:
            return None

        aliases: Dict[str, str] = self.data.get("aliases", {})
        if q in aliases:
            return aliases[q]
        for alias_key, tool_name in aliases.items():
            if alias_key in q or q in alias_key:
                return tool_name

        # Fuzzy match against tool_stats (name, category, tags, recency)
        q_tokens = set(re.findall(r"[a-zA-Z0-9_\-]+", q))
        best_tool: Optional[str] = None
        best_score = 0.0
        stats_map: Dict[str, Dict[str, Any]] = self.data.get("tool_stats", {})
        wants_recent = any(w in q for w in ("yesterday", "recent", "last", "earlier", "أمس", "الأخيرة"))

        for tool_name, rec in stats_map.items():
            searchable = " ".join(
                [tool_name, str(rec.get("category", "")), " ".join(rec.get("tags", []))]
            ).lower()
            t_tokens = set(re.findall(r"[a-zA-Z0-9_\-]+", searchable))
            overlap = len(q_tokens & t_tokens)
            if overlap == 0:
                continue
            score = float(overlap) * 3.0 + (float(rec.get("success_rate", 0.0)) / 100.0)
            if wants_recent and rec.get("last_used"):
                score += 1.5
            if score > best_score:
                best_score = score
                best_tool = tool_name

        return best_tool

    def get_used_tool_names(self) -> set[str]:
        used = {
            name for name, rec in self.data.get("tool_stats", {}).items() if int(rec.get("uses", 0)) > 0
        }
        for bp in self.data.get("blueprints", []):
            used.update(bp.get("tools_used", []))
        return used

    # ------------------------------------------------------------------
    # Presets & Portable Profile
    # ------------------------------------------------------------------
    def save_preset(self, name: str, tools: List[str], description: str = "") -> Dict[str, Any]:
        preset = {
            "name": name.strip(),
            "tools": list(dict.fromkeys(tools)),
            "description": description.strip(),
            "saved_at": _utc_now(),
        }
        self.data.setdefault("presets", {})[preset["name"]] = preset
        self.save()
        return preset

    def load_preset(self, name: str) -> Optional[Dict[str, Any]]:
        return self.data.get("presets", {}).get(name.strip())

    def list_presets(self) -> List[Dict[str, Any]]:
        return list(self.data.get("presets", {}).values())

    def export_profile(self, destination: Path) -> Path:
        destination = Path(destination)
        destination.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "format": "preflight-ai-profile",
            "version": "1.0",
            "exported_at": _utc_now(),
            "memory": self.data,
        }
        destination.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        return destination

    def import_profile(self, source: Path, merge: bool = True) -> Dict[str, Any]:
        source = Path(source)
        raw = json.loads(source.read_text(encoding="utf-8"))
        incoming = raw.get("memory", raw) if isinstance(raw, dict) else {}
        if not merge:
            merged = json.loads(json.dumps(DEFAULT_MEMORY_SCHEMA))
            merged.update(incoming)
            self.data = merged
        else:
            existing_bp = {bp.get("name"): bp for bp in self.data.get("blueprints", [])}
            for bp in incoming.get("blueprints", []):
                existing_bp[bp.get("name")] = bp
            self.data["blueprints"] = list(existing_bp.values())

            existing_ap = {a.get("rule", "").lower(): a for a in self.data.get("anti_patterns", [])}
            for a in incoming.get("anti_patterns", []):
                existing_ap[a.get("rule", "").lower()] = a
            self.data["anti_patterns"] = list(existing_ap.values())

            self.data.setdefault("tool_stats", {}).update(incoming.get("tool_stats", {}))
            self.data.setdefault("presets", {}).update(incoming.get("presets", {}))
            self.data.setdefault("aliases", {}).update(incoming.get("aliases", {}))
        self.save()
        return self.data

    # ------------------------------------------------------------------
    # Per-Project Artifacts: preflight.lock.json, CONTEXT.md, README Badge
    # ------------------------------------------------------------------
    def write_lockfile(
        self,
        selected_tools: List[Dict[str, Any]],
        domain: str = "dev",
        project_mode: str = "Existing",
        lock_path: Optional[Path] = None,
    ) -> Path:
        target = Path(lock_path) if lock_path else (self.workspace_root / "preflight.lock.json")
        locked_entries = []
        for tool in selected_tools:
            locked_entries.append({
                "name": tool.get("name"),
                "kind": tool.get("kind", "skill"),
                "category": tool.get("category", "General"),
                "source_agent": tool.get("source_agent", "local"),
                "path": tool.get("path", ""),
                "sha256": tool.get("sha256", ""),
                "status": tool.get("status", "healthy"),
                "risk_level": tool.get("risk", {}).get("level", "low"),
            })
        payload = {
            "preflight_version": "1.0.0",
            "generated_at": _utc_now(),
            "domain_profile": domain,
            "project_mode": project_mode,
            "tools": locked_entries,
        }
        target.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        return target

    def write_context_md(
        self,
        project_name: str,
        domain: str,
        selected_tools: List[Dict[str, Any]],
        handoff_lines: Optional[List[str]] = None,
        versions: Optional[Dict[str, str]] = None,
        context_path: Optional[Path] = None,
    ) -> Path:
        target = Path(context_path) if context_path else (self.workspace_root / "CONTEXT.md")
        anti_patterns = self.get_anti_patterns(domain)
        lines: List[str] = [
            f"# Project Context — {project_name}",
            "",
            f"- **Generated by:** PreFlight-AI v1.0 (`{_utc_now()}`)",
            f"- **Active Domain Profile:** `{domain}`",
            "",
            "## Active Tools & MCPs",
        ]
        if selected_tools:
            for t in selected_tools:
                lines.append(
                    f"- **{t.get('name')}** (`{t.get('category', 'General')}`, {t.get('weight', 'Light')}) — {t.get('summary', '')}"
                )
        else:
            lines.append("- None locked yet.")

        if versions:
            lines.extend(["", "## Locked Runtime & Framework Versions"])
            for pkg, ver in sorted(versions.items()):
                lines.append(f"- `{pkg}`: `{ver}`")

        if anti_patterns:
            lines.extend(["", "## Guardrails & Anti-Patterns (Avoid)"])
            for ap in anti_patterns:
                reason = f" ({ap['reason']})" if ap.get("reason") else ""
                lines.append(f"- Avoid: {ap['rule']}{reason}")

        if handoff_lines:
            lines.extend(["", "## Mid-Flight / Model Handoff Brief (10-Line Sync)"])
            for hl in handoff_lines[:10]:
                lines.append(f"- {hl}")

        target.write_text("\n".join(lines).strip() + "\n", encoding="utf-8")
        return target

    @staticmethod
    def powered_by_badge_markdown(repo_url: str = "https://github.com/PreFlight-AI/PreFlight-AI") -> str:
        """Return an optional Markdown badge for project READMEs."""
        return (
            "[![Powered by PreFlight-AI]"
            "(https://img.shields.io/badge/Powered%20by-PreFlight--AI-00E5FF?style=flat-square&logo=rocket)]"
            f"({repo_url})"
        )
