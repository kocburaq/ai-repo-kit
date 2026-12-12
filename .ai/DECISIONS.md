# Technical decisions

## 2026-12-12 — Shared installed implementation

- Status: accepted.
- Decision: Keep shared logic in `ai_repo_kit/` and copy it under `.ai/scripts/ai_repo_kit/` during installation.
- Rationale: avoids divergent standalone scripts while retaining zero-install target usage and requested entry-point names.

## 2026-12-12 — Ownership by manifest hashes

- Status: accepted.
- Decision: update/remove only manifest-owned infrastructure whose current SHA-256 matches the recorded installed hash.
- Rationale: preserves user customizations and project memory across reinstalls.

## 2026-12-12 — Conservative static knowledge

- Status: accepted.
- Decision: label imports as static, keep Tree-sitter optional, and never generate semantic architecture claims in mechanical sync.
- Rationale: offline fallback must work without presenting dynamic behavior as verified fact.
