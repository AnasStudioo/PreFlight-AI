# Domain Profile: Automation, Workflows & Agents (`automation`)

Load this profile for browser automation, scheduled jobs, email/messaging bots, webhooks, API integrations, or multi-step agent pipelines.

## 1. Dry-Run Guard (Strict Safety Gate)
- NEVER fire live emails, SMS/WhatsApp messages, payment charges, social posts, or destructive production webhooks during development or testing.
- Build and verify every workflow in **Dry-Run / Preview Mode** first (logging exact payloads, recipients, and counts locally) and require explicit user confirmation before switching to live execution.

## 2. Loop & Idempotency Guard
- Every scheduled or iterative automation MUST include:
  - Explicit maximum iteration / pagination / retry caps (prevent infinite loops and runaway API bills).
  - Rate-limit backoff and idempotency keys so re-running a step does not duplicate side effects.
  - Clear failure logging with dead-letter or checkpoint state.

## 3. Security & Secret Isolation
- Never read or print `.env`, OAuth tokens, webhook signing secrets, or credential files.
- Reference secrets strictly via environment variable names or platform secret managers.
- Prefer read-only / preview calls when verifying external connectors.
