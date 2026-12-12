# Architecture

## System overview

`install.py`, `update.py`, and `uninstall.py` delegate to `ai_repo_kit/install_ops.py`. Installation copies templates plus the implementation package into a target's `.ai/scripts/`, where wrappers run without a package installation.

`ai_repo_kit/indexer.py` discovers safe files, extracts metadata/symbols/imports, and persists `.ai/cache/index.sqlite3`. `ai_repo_kit/search.py` combines SQLite metadata with bounded source matching. `ai_repo_kit/sync.py` combines Git status, incremental indexing, and conservative memory suggestions. `ai_repo_kit/validation.py` and `ai_repo_kit/doctor.py` check repository and environment health.

## Data flow

Target files → exclusion/symlink/size checks → language parser (Python AST, optional Tree-sitter, regex fallback) → SQLite. Query → symbol/import/path/content matches → score and budgets → text/JSON context. Git status → affected paths → incremental index + mechanical sync report; no semantic claims are generated automatically.
