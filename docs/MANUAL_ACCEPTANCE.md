# Claude Code ↔ Codex handoff acceptance test

1. Create a disposable Git repository and install AI Repo Kit.
2. Bootstrap its memory with Claude Code using `.ai/prompts/BOOTSTRAP.md`.
3. Ask Claude Code to start a small tested change, stop before completion, and prepare `.ai/HANDOFF.md` using the handoff prompt.
4. Verify the handoff names the task, goal, changed files, decisions, tests actually run, incomplete work, next step, branch, and commit.
5. Open the same branch/worktree in Codex. Ask it to read `AGENTS.md`, `STATE.md`, and `HANDOFF.md`, then continue.
6. Confirm Codex identifies the exact remaining work without a broad repository scan, runs the relevant tests, and updates memory honestly.
7. Repeat in reverse: Codex starts and hands off; Claude Code continues.
8. For concurrent work, repeat with separate Git worktrees and verify neither agent overwrites the other's uncommitted files.

Record prompts, tool versions, commit IDs, observed scans, test output, and pass/fail. This is a manual acceptance test; do not mark it passed unless both directions were actually exercised.
