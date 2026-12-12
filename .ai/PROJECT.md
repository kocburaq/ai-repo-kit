# Project

## Purpose and scope

- Purpose: Provide an offline, reusable repository-memory and bounded code-context layer for Claude Code and OpenAI Codex.
- Scope: safe installation lifecycle, persistent Markdown/JSON memory, SQLite indexing, targeted search, Git-aware synchronization, validation, diagnosis, tests, examples, and benchmark procedure.
- Out of scope for 0.1: MCP, embeddings, vector databases, hosted services, and automatic semantic architecture writing.

## Technology

- Runtime: Python 3.10+ standard library.
- Storage: Markdown, JSON, and SQLite.
- Optional tools: Git, ripgrep, `tree-sitter-language-pack`.
- Entry points: `install.py`, `update.py`, `uninstall.py`, and installed `.ai/scripts/*.py` wrappers.
