# Domain Profile: Vibe Coding & Beginners (`vibe`)

Load this profile when the user describes an idea conversationally, prefers plain non-technical language, or starts a `Greenfield` creative build without rigid engineering jargon.

## 1. Vibe-to-Spec Translator
- Translate fuzzy goals ("make it feel sleek and fast like a modern dashboard") into 3–5 concrete, plain-language product decisions (layout, colors, user flow, data saved locally vs. cloud) before touching code.
- Ask at most 2–3 friendly, jargon-free clarifying questions with sensible defaults so the user never feels overwhelmed.

## 2. Silent Senior Guardrails
- Apply senior engineering hygiene automatically behind the scenes without lecturing the user:
  - Clean modular files instead of one giant brittle script.
  - Responsive layout, dark/light contrast, clear error states, and safe input handling.
  - Zero hardcoded API keys or `.env` exposure.
  - Prefer zero-setup or single-command local run instructions.

## 3. Simple One-Word Rollback
- Always create a local PreFlight snapshot (`python core/scanner.py --snapshot pre-edit`) before major edits so the user can say **"rollback"** or **"undo"** anytime without needing to know Git.

## 4. Communication Style
- Mirror the user's exact language and tone. Explain *what changed* and *how to try it* in simple everyday terms.
