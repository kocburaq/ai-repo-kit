# Architecture

## Design constraints

The core is offline, CPU-only, standard-library Python 3.10+, cross-platform, and independent of the target application's language or runtime. Optional tools improve precision or speed but are not correctness prerequisites.

## Components

- `install.py`, `update.py`, and `uninstall.py` call `ai_repo_kit.install_ops` and use a SHA-256 ownership manifest.
- `indexer.py` discovers Git-tracked/untracked or filesystem files, applies exclusions, rejects symlinks/binary/oversize content, extracts symbols/imports, and stores SQLite rows.
- `search.py` combines symbol, import, path, and source matches, ranks them, attaches static dependencies/tests, and enforces output budgets.
- `sync.py` combines Git status, incremental indexing, stale-reference checks, and conservative memory-update suggestions.
- `validation.py` checks structure and memory correctness. `doctor.py` checks the execution environment.

Installed wrappers and the copied implementation are co-located under `.ai/scripts`, so target projects do not need `pip install ai-repo-kit`.

## Data model

SQLite contains `files`, `symbols`, `imports`, and `metadata`. Symbols/imports reference files with cascading deletes. Dependency confidence is stored as `static`; dynamic dependencies are never promoted to verified facts.

## Deliberate structural improvement

The requested skeleton listed standalone scripts only. This implementation adds the `ai_repo_kit/` package and installs a copy under `.ai/scripts/ai_repo_kit/`. Centralizing shared code avoids five divergent standalone implementations while preserving the requested script names and zero-install target experience.

## Extension points

Parsers, search providers, and output serializers are module boundaries. Future semantic search or MCP can read the same index/memory without changing target runtime code. Schema changes must increment `schema_version` and include migration tests.
