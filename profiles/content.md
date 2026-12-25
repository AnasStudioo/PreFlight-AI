# Domain Profile: Content, Docs & Research (`content`)

Load this profile for technical documentation, marketing copy, reports, research synthesis, tutorials, or localization.

## 1. Voice & Brand Tone Lock
- Mirror the user's exact language, dialect, and target audience register (executive brief, developer docs, friendly social post, academic paper).
- Respect saved tone rules and forbidden clichés/anti-patterns from `.preflight/memory.json`.
- Keep structure scannable: strong opening, concrete specifics, zero filler fluff.

## 2. Anti-Hallucination Citation Gate
- Never fabricate statistics, paper titles, URLs, benchmark numbers, API flags, or quotes.
- Distinguish clearly between:
  - **Verified facts** (directly read from local files, tool outputs, or retrieved sources — cite path or URL).
  - **Assumptions / Draft placeholders** (explicitly marked `[TBD]` or `[Verify]` for the user to confirm).

## 3. Deliverable Quality Gate
- Check accuracy of every file path, code snippet, and command mentioned in docs against the actual workspace before finishing.
