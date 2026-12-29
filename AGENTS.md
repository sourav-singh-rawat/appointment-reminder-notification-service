# Project Rules

## 0. Mandatory Execution & Approval Gate (CRITICAL)
Before writing, editing, or deleting ANY code, follow this 3-step loop:

1. **Plan & Guardrail Check (Concise):**
   - List the exact files you will create or modify.
   - Reference the planned architecture and confirm compliance:
     - **Stack:** Python, FastAPI, Pydantic, `uv`, `pytest`.
     - **Pattern:** Pragmatic Clean Architecture, feature-based.
     - **Core / Shared Split:** `core/` for external services,amenities & I/O (e.g., `db`, `notifications`, `logger`, `config`); `shared/` for pure utilities (e.g., `clock`, `id_generator`).
   - Call out any assumptions (e.g., UTC handling, edge cases, API contract).
2. **Brief Trade-offs (Bullet Points Only):**
   - State 1–3 concise trade-offs or risks for the proposed approach.
   - Do **NOT** over-explain, lecture, or write essays. Keep the proposal scannable (under ~15–20 lines).
3. **STOP and Wait for Approval:**
   - End with: *"Approve this plan to proceed with implementation?"*
   - **NEVER** write code, run file-modifying commands, or install packages until the user explicitly approves.

**Anti-Hallucination Rules:**
- Do **NOT** invent endpoints, fields, dependencies, or files that were not requested or agreed upon.
- Strictly skip out-of-scope items (real SMTP/WhatsApp, auth, frontend UI, full DB, cloud infra).
- If a requirement is ambiguous, ask **one** direct clarifying question before planning—do not guess.
- Only implement the exact approved step; no unrequested refactoring.
- Only update README.md when an endpoint contract, run command, or architectural decision changes—not on internal refactors.
