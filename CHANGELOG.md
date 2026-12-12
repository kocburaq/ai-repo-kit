# Changelog

All notable changes follow Keep a Changelog. This project uses semantic versioning.

## [0.1.0] - 2026-12-12

### Added

- Safe, repeatable install, update, dry-run, backup, and ownership-aware uninstall flows.
- Shared project memory templates and concise Claude Code/Codex instructions.
- Offline SQLite file, symbol, import, hash, and line-range index.
- Incremental add/change/delete/move detection with optional Tree-sitter parsing.
- Bounded keyword, path, and symbol context search with text and JSON output.
- Git-aware context synchronization, stale-reference reporting, validation, and diagnostics.
- Cross-platform unit tests, example projects, security guidance, and benchmark procedure.

### Known limitations

- Fallback regex parsers intentionally provide less precise symbols than Tree-sitter.
- Dependency detection is static and does not claim runtime resolution.
- Architectural prose remains an agent-assisted, evidence-based task.
