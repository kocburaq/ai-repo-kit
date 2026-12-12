# Repository map

| Path | Responsibility | Important symbols | Analysis status |
| --- | --- | --- | --- |
| `install.py`, `update.py`, `uninstall.py` | User-facing lifecycle CLIs | `main` | Verified |
| `ai_repo_kit/install_ops.py` | Ownership manifest, safe copy/update/removal | `install`, `update`, `uninstall` | Verified |
| `ai_repo_kit/indexer.py` | SQLite schema, parsing, incremental index | `index_repository`, `parse_source` | Verified |
| `ai_repo_kit/search.py` | Ranked bounded context retrieval | `find_context`, `render_text` | Verified |
| `ai_repo_kit/sync.py` | Git changes and memory suggestions | `sync_context` | Verified |
| `ai_repo_kit/validation.py` | Structural, reference, secret, freshness checks | `validate_repository` | Verified |
| `ai_repo_kit/doctor.py` | Environment/integrity diagnostics | `run_doctor` | Verified |
| `template/` | Target project memory, prompts, and wrappers | — | Verified |
| `tests/` | Cross-platform unit/integration tests | 34 tests | Verified locally |
| `benchmarks/` | Mechanical measurement harness | `benchmarks/benchmark.py` | Smoke-tested locally |
| `docs/` | Installation, usage, architecture, security, benchmark, roadmap | — | Verified |
