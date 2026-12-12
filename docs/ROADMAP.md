# Roadmap

## 0.1 stabilization

- Run CI across Windows, Linux, and macOS on Python 3.10–3.14.
- Add more language fixtures and Tree-sitter compatibility tests.
- Exercise install/update migrations on real pilot repositories.
- Publish benchmark results only with reproducible raw data.

## Later, not part of v0.1

- MCP server exposing index and memory operations.
- Local embedding models and semantic code search.
- Optional Qdrant and Ollama adapters.
- LSP-assisted symbol/reference precision.
- GitHub Actions and evidence-based pull request review.
- Multi-repository dependency analysis.
- Project-management and token-analytics interfaces.

New capabilities must remain optional, preserve offline/basic operation, and avoid sending repository content externally without explicit configuration and consent.
