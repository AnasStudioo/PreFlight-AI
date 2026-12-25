"""Quota Meter, Over-Engineering Guardrail, Consent-First Model Router & Handoff Brief.

Pure Python 3 standard library only.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional


WEIGHT_TOKENS = {
    "Light": 350,
    "Medium": 1200,
    "Heavy": 3200,
}

# Reference budgets used for intuitive percentage gauges
FIVE_HOUR_TOKEN_BUDGET = 120_000
WEEKLY_TOKEN_BUDGET = 1_000_000


def estimate_quota(
    tools: List[Dict[str, Any]],
    task_complexity: str = "medium",
    slicer_enabled: bool = True,
    user_ceiling_5h_pct: float = 25.0,
) -> Dict[str, Any]:
    """Estimate session quota %, token footprint, complexity & rounds meter, and budget guardrail."""
    complexity = task_complexity.lower().strip()
    if complexity not in ("simple", "medium", "complex"):
        complexity = "medium"

    raw_tool_tokens = 0
    heavy_count = 0
    medium_count = 0
    light_count = 0

    for tool in tools:
        w = str(tool.get("weight", "Light"))
        tok = int(tool.get("token_estimate", WEIGHT_TOKENS.get(w, 500)))
        raw_tool_tokens += tok
        if w == "Heavy":
            heavy_count += 1
        elif w == "Medium":
            medium_count += 1
        else:
            light_count += 1

    # Slicing & prompt minification typically saves ~55% of loaded skill prompt tokens
    effective_tool_tokens = int(raw_tool_tokens * (0.45 if slicer_enabled else 1.0))

    base_session_tokens = {"simple": 2800, "medium": 8500, "complex": 22000}[complexity]
    estimated_turns = {
        "simple": max(2, 2 + heavy_count),
        "medium": max(5, 5 + heavy_count * 2 + medium_count // 2),
        "complex": max(10, 10 + heavy_count * 2 + len(tools) // 2),
    }[complexity]
    estimated_phases = {"simple": 2, "medium": 4, "complex": 6}[complexity]

    total_session_tokens = base_session_tokens + (effective_tool_tokens * max(1, min(estimated_turns, 6)))
    five_hour_pct = round(min(100.0, (total_session_tokens / FIVE_HOUR_TOKEN_BUDGET) * 100.0), 1)
    weekly_pct = round(min(100.0, (total_session_tokens / WEEKLY_TOKEN_BUDGET) * 100.0), 1)

    warnings: List[str] = []
    over_engineered = False
    if complexity == "simple" and (heavy_count >= 2 or len(tools) > 5):
        over_engineered = True
        warnings.append(
            f"Over-Engineering Alert: {len(tools)} tools ({heavy_count} Heavy) selected for a simple task. "
            "Trim heavy tools to keep responses fast and save quota."
        )
    elif heavy_count >= 4:
        over_engineered = True
        warnings.append(
            f"Heavy Stack Alert: {heavy_count} Heavy tools active simultaneously. Consider slicing or disabling unused MCPs."
        )

    budget_exceeded = five_hour_pct >= user_ceiling_5h_pct
    if budget_exceeded:
        warnings.append(
            f"Budget Guardrail: Estimated 5-hour quota ({five_hour_pct}%) meets/exceeds ceiling ({user_ceiling_5h_pct}%). "
            "Consider switching minor phases to an efficient model (with your approval)."
        )

    meter_summary = f"~{five_hour_pct}% of 5-hour quota | ~{weekly_pct}% of weekly quota"
    rounds_summary = f"{estimated_phases} phases · ~{estimated_turns} turns ({complexity.title()} complexity)"

    return {
        "estimated_tokens": total_session_tokens,
        "raw_tool_tokens": raw_tool_tokens,
        "effective_tool_tokens": effective_tool_tokens,
        "slicer_enabled": slicer_enabled,
        "five_hour_quota_pct": five_hour_pct,
        "weekly_quota_pct": weekly_pct,
        "meter_summary": meter_summary,
        "complexity": complexity,
        "estimated_phases": estimated_phases,
        "estimated_turns": estimated_turns,
        "rounds_summary": rounds_summary,
        "tool_weights": {"Light": light_count, "Medium": medium_count, "Heavy": heavy_count},
        "over_engineered": over_engineered,
        "budget_ceiling_5h_pct": user_ceiling_5h_pct,
        "budget_exceeded": budget_exceeded,
        "warnings": warnings,
    }


def recommend_model_routing(
    task_complexity: str = "medium",
    five_hour_quota_pct: float = 8.0,
    low_quota_threshold_pct: float = 20.0,
) -> Dict[str, Any]:
    """Recommend consent-first model allocation across phases.

    STRICT RULE: NEVER switch models automatically without explicit user consent.
    """
    low_quota = five_hour_quota_pct >= low_quota_threshold_pct
    phases = [
        {
            "phase": "Architecture, Spec & Risk Planning",
            "recommended_models": "Carbon 4 / Claude Opus",
            "rationale": "Deep reasoning for edge cases, pre-mortem risks, and clean module boundaries.",
        },
        {
            "phase": "Core Implementation & Debugging",
            "recommended_models": "Neon 4 / Claude Sonnet",
            "rationale": "Optimal speed-to-accuracy balance for multi-file coding and test iteration.",
        },
        {
            "phase": "Docs, Formatting, Boilerplate & Minor Edits",
            "recommended_models": "Hydrogen 4 / Gemini Flash / Haiku",
            "rationale": "Ultra-low quota footprint for mechanical edits, README updates, and quick formatting.",
        },
    ]

    consent_prompt = (
        "Would you like to use this phase-based model plan? "
        "(I will never switch models automatically without your explicit approval.)"
    )
    low_quota_notice: Optional[str] = None
    if low_quota:
        low_quota_notice = (
            f"Quota Notice: Estimated usage is ~{five_hour_quota_pct}% of your 5-hour window. "
            "With your permission, we can route routine steps to Hydrogen 4 / Flash to preserve quota."
        )

    return {
        "auto_switch": False,
        "requires_user_consent": True,
        "task_complexity": task_complexity,
        "low_quota_alert": low_quota,
        "low_quota_notice": low_quota_notice,
        "phases": phases,
        "consent_prompt": consent_prompt,
    }


def generate_handoff_brief(
    project_name: str,
    goal: str,
    domain_profile: str,
    active_tools: List[str],
    completed_items: Optional[List[str]] = None,
    next_steps: Optional[List[str]] = None,
    constraints: Optional[List[str]] = None,
    current_branch: str = "",
) -> List[str]:
    """Generate a compressed <=10-line Model Handoff / Mid-Flight Sync Brief."""
    lines: List[str] = [
        f"Project: {project_name} | Profile: {domain_profile}" + (f" | Git: {current_branch}" if current_branch else ""),
        f"Goal: {goal[:160]}",
        f"Active Tools ({len(active_tools)}): {', '.join(active_tools[:8])}" + (" ..." if len(active_tools) > 8 else ""),
    ]
    if completed_items:
        lines.append("Done: " + "; ".join(completed_items[:4]))
    else:
        lines.append("Done: Pre-flight scan & workspace lock completed.")

    if next_steps:
        lines.append("Next: " + "; ".join(next_steps[:4]))
    else:
        lines.append("Next: Execute approved implementation steps and verify tests.")

    if constraints:
        lines.append("Guardrails: " + "; ".join(constraints[:3]))
    else:
        lines.append("Guardrails: Respect locked versions, anti-patterns, and privacy rules.")

    lines.append("Consent Rule: Confirm with user before any model switch or destructive edit.")
    lines.append("Rollback: Snapshot saved in .preflight/snapshots/ prior to edits.")
    lines.append("Sync Trigger: Run /preflight sync after major milestones to refresh CONTEXT.md.")
    lines.append("Status: Ready for seamless continuation without context rot.")
    return lines[:10]
