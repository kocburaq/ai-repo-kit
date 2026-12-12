# Usage

## Index

```bash
python .ai/scripts/index_repo.py
python .ai/scripts/index_repo.py --format json
```

The first run records eligible text files, language, bytes, SHA-256, line count, symbols, static imports, and symbol ranges. Later runs use size and nanosecond modification time to avoid re-hashing unchanged files. Changed content is re-parsed; matching hashes identify moves; deleted rows cascade to symbols/imports.

## Find task context

```bash
python .ai/scripts/find_context.py "authentication" \
  --limit 20 --max-files 10 --max-lines 240 --max-tokens 4000 --format text
```

All numeric limits must be positive. JSON output is stable enough for agent/tool consumption but the schema may expand during alpha releases. The token number is estimated at roughly four UTF-8 characters per token.

## Synchronize

```bash
python .ai/scripts/sync_context.py --format text
```

This reads staged, unstaged, renamed, deleted, and untracked Git status when Git is available. It then updates the index and writes `.ai/cache/last-sync.json`. Without Git, indexing still works; there is no fabricated change list.

## Validate and diagnose

`validate.py` checks required files, JSON, bootstrap markers, references, memory limits, likely secrets, and index freshness. Missing bootstrap content and a missing cache are warnings; missing infrastructure, bad JSON, or likely secrets are errors.

`doctor.py` checks Python, Git, ripgrep, optional Tree-sitter, permissions, SQLite integrity, manifest integrity, and installed version, with remedies.

## Memory maintenance

Keep `STATE.md`, `REPO_MAP.md`, and `HANDOFF.md` below configured byte limits. Replace current-state text rather than accumulating logs. Move genuinely useful history to `.ai/archive/`; caches and archives are excluded from context indexing by default.
