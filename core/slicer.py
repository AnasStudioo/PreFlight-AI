"""Micro-Instruction Slicing & Skill Prompt Minifier for PreFlight-AI.

Extracts only the Markdown sections of large SKILL.md files relevant to the
user's task and minifies redundant prose/formatting to save 30-80% context tokens.
Pure Python 3 standard library only.
"""

from __future__ import annotations

import re
from typing import Dict, List, Optional, Tuple


_STOPWORDS = frozenset({
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "has",
    "have", "in", "is", "it", "of", "on", "or", "that", "the", "this", "to",
    "use", "using", "with", "when", "will", "your", "you", "can", "all",
    "not", "but", "into", "only", "make", "build", "create", "add", "run",
})

_ALWAYS_KEEP_HEADERS = (
    "overview",
    "summary",
    "rules",
    "constraints",
    "critical",
    "prerequisites",
    "safety",
    "security",
    "protocol",
    "triggers",
    "when to use",
)


def estimate_tokens(text: str) -> int:
    """Fast heuristic token estimator (~4 chars per token for mixed text/code)."""
    if not text:
        return 0
    return max(1, (len(text) + 3) // 4)


def strip_frontmatter(markdown: str) -> Tuple[str, str]:
    """Split optional YAML frontmatter from Markdown body."""
    if not markdown.startswith("---"):
        return "", markdown
    match = re.match(r"^---\s*\r?\n(.*?)\r?\n---\s*(?:\r?\n|$)", markdown, flags=re.DOTALL)
    if not match:
        return "", markdown
    return match.group(1), markdown[match.end():]


def parse_markdown_sections(markdown: str) -> List[Dict[str, object]]:
    """Split a Markdown document into ordered heading-delimited sections."""
    _, body = strip_frontmatter(markdown)
    lines = body.splitlines()
    sections: List[Dict[str, object]] = []
    current_title = "Introduction"
    current_level = 0
    current_lines: List[str] = []
    in_code_block = False

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            in_code_block = not in_code_block
            current_lines.append(line)
            continue

        if not in_code_block:
            heading_match = re.match(r"^(#{1,6})\s+(.+?)\s*#*\s*$", line)
            if heading_match:
                content = "\n".join(current_lines).strip()
                if content or sections:
                    sections.append({
                        "title": current_title,
                        "level": current_level,
                        "content": content,
                    })
                current_level = len(heading_match.group(1))
                current_title = heading_match.group(2).strip()
                current_lines = []
                continue

        current_lines.append(line)

    trailing = "\n".join(current_lines).strip()
    if trailing or not sections:
        sections.append({
            "title": current_title,
            "level": current_level,
            "content": trailing,
        })

    return sections


def _tokenize(text: str) -> List[str]:
    words = re.findall(r"[a-zA-Z0-9_\-\u0600-\u06FF]+", text.lower())
    return [w for w in words if len(w) > 1 and w not in _STOPWORDS]


def minify_prompt(markdown: str, strip_examples: bool = True, max_code_lines: int = 8) -> str:
    """Minify skill Markdown while preserving actionable rules and commands.

    Removes decorative rules, HTML comments, excessive blank lines, verbose
    example blocks (when strip_examples=True), and trailing whitespace.
    """
    if not markdown:
        return ""

    _, body = strip_frontmatter(markdown)
    # Remove HTML comments
    text = re.sub(r"<!--.*?-->", "", body, flags=re.DOTALL)
    # Remove horizontal decorative dividers (---, ***, ___, ===)
    text = re.sub(r"(?m)^\s*([-*_=`])\1{2,}\s*$", "", text)
    # Remove badge images / decorative markdown images
    text = re.sub(r"\[!\[[^\]]*\]\([^\)]*\)\]\([^\)]*\)", "", text)
    text = re.sub(r"!\[[^\]]*\]\([^\)]*\)", "", text)

    out_lines: List[str] = []
    in_code_block = False
    code_lines_kept = 0
    code_omitted = False
    skip_example_section = False
    example_heading_level = 99

    for raw_line in text.splitlines():
        line = raw_line.rstrip()
        stripped = line.strip()

        if stripped.startswith("```") or stripped.startswith("~~~"):
            if not in_code_block:
                in_code_block = True
                code_lines_kept = 0
                code_omitted = False
                if not skip_example_section:
                    out_lines.append(stripped)
            else:
                in_code_block = False
                if not skip_example_section:
                    if code_omitted:
                        out_lines.append("# ... (abbreviated)")
                    out_lines.append("```")
            continue

        if in_code_block:
            if skip_example_section:
                continue
            if stripped == "":
                continue
            if code_lines_kept < max_code_lines:
                out_lines.append(line)
                code_lines_kept += 1
            else:
                code_omitted = True
            continue

        heading_match = re.match(r"^(#{1,6})\s+(.+?)\s*$", stripped)
        if heading_match:
            level = len(heading_match.group(1))
            title_lower = heading_match.group(2).lower()
            if strip_examples and any(
                k in title_lower for k in ("example", "sample output", "walkthrough", "changelog", "history")
            ):
                skip_example_section = True
                example_heading_level = level
                continue
            if skip_example_section and level <= example_heading_level:
                skip_example_section = False
                example_heading_level = 99

        if skip_example_section:
            continue

        if not stripped:
            if out_lines and out_lines[-1] != "":
                out_lines.append("")
            continue

        # Collapse repetitive spaces outside code blocks, normalize bullet markers
        collapsed = re.sub(r"[ \t]{2,}", " ", stripped)
        collapsed = re.sub(r"^[\*\+]\s+", "- ", collapsed)
        out_lines.append(collapsed)

    result = "\n".join(out_lines).strip()
    result = re.sub(r"\n{3,}", "\n\n", result)
    return result


def slice_skill_instructions(
    markdown: str,
    task_query: str = "",
    max_sections: int = 4,
    minify: bool = True,
    max_chars: Optional[int] = None,
) -> Dict[str, object]:
    """Slice only task-relevant sections of a SKILL.md and minify them.

    Returns a dictionary containing the sliced text, selected section titles,
    token counts, and exact savings percentage.
    """
    original_tokens = estimate_tokens(markdown)
    if not markdown.strip():
        return {
            "sliced_text": "",
            "selected_sections": [],
            "original_tokens": 0,
            "sliced_tokens": 0,
            "savings_percent": 0.0,
        }

    sections = parse_markdown_sections(markdown)
    query_terms = set(_tokenize(task_query))

    scored: List[Tuple[float, int, Dict[str, object]]] = []
    for idx, sec in enumerate(sections):
        title = str(sec["title"])
        content = str(sec["content"])
        title_lower = title.lower()
        score = 0.0

        if any(k in title_lower for k in _ALWAYS_KEEP_HEADERS):
            score += 2.5

        if query_terms:
            title_terms = set(_tokenize(title))
            body_terms = set(_tokenize(content))
            score += 4.0 * len(query_terms & title_terms)
            score += 1.5 * len(query_terms & body_terms)
        else:
            # Without a query, prefer concise top-level operational sections
            if idx == 0:
                score += 2.0
            if int(sec["level"]) in (1, 2):
                score += 1.0

        # Penalize verbose example/changelog sections when slicing
        if any(k in title_lower for k in ("example", "changelog", "appendix", "faq", "license")):
            score -= 3.0

        scored.append((score, idx, sec))

    # Pick top-scoring sections while preserving original document order
    scored_sorted = sorted(scored, key=lambda item: (-item[0], item[1]))
    chosen = scored_sorted[: max(1, max_sections)]
    chosen_in_order = sorted(chosen, key=lambda item: item[1])

    rendered_parts: List[str] = []
    selected_titles: List[str] = []
    for _, _, sec in chosen_in_order:
        title = str(sec["title"])
        level = int(sec["level"])
        content = str(sec["content"])
        if not content and level == 0:
            continue
        selected_titles.append(title)
        heading_prefix = "#" * max(1, min(level or 2, 4))
        block = f"{heading_prefix} {title}\n{content}".strip()
        rendered_parts.append(block)

    combined = "\n\n".join(rendered_parts)
    if minify:
        combined = minify_prompt(combined, strip_examples=True)

    if max_chars is not None and max_chars > 0 and len(combined) > max_chars:
        combined = combined[: max_chars - 3].rstrip() + "..."

    sliced_tokens = estimate_tokens(combined)
    savings = 0.0
    if original_tokens > 0:
        savings = round(max(0.0, (1.0 - (sliced_tokens / original_tokens)) * 100.0), 1)

    return {
        "sliced_text": combined,
        "selected_sections": selected_titles,
        "original_tokens": original_tokens,
        "sliced_tokens": sliced_tokens,
        "savings_percent": savings,
    }


def summarize_skill_compact(name: str, markdown: str, max_summary_chars: int = 180) -> str:
    """Extract a clean one-line summary from a SKILL.md for low-token listings."""
    fm, body = strip_frontmatter(markdown)
    if fm:
        fm_lines = fm.splitlines()
        for i, line in enumerate(fm_lines):
            desc_match = re.match(r"^description\s*:\s*(.*)$", line, flags=re.IGNORECASE)
            if not desc_match:
                continue
            raw_desc = desc_match.group(1).strip().strip("\"'")
            # Handle YAML multi-line block scalars (>, >-, |, |-)
            if raw_desc in ("", ">", ">-", ">+", "|", "|-", "|+"):
                block_parts: List[str] = []
                for next_line in fm_lines[i + 1 :]:
                    if next_line.startswith((" ", "\t")):
                        stripped_part = next_line.strip()
                        if stripped_part:
                            block_parts.append(stripped_part)
                    elif next_line.strip() == "":
                        continue
                    else:
                        break
                raw_desc = " ".join(block_parts).strip()
            if raw_desc:
                if len(raw_desc) > max_summary_chars:
                    return raw_desc[: max_summary_chars - 3].rstrip() + "..."
                return raw_desc
            break

    minified = minify_prompt(body, strip_examples=True, max_code_lines=0)
    for line in minified.splitlines():
        clean = line.strip()
        if not clean or clean.startswith("#") or clean.startswith("```"):
            continue
        clean = re.sub(r"^[-*]\s+", "", clean)
        clean = re.sub(r"\*\*([^*]+)\*\*", r"\1", clean)
        if len(clean) >= 12:
            if len(clean) > max_summary_chars:
                return clean[: max_summary_chars - 3].rstrip() + "..."
            return clean
    return f"Local skill '{name}'."
