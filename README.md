# AI Repo Kit

AI Repo Kit is an offline, reusable development-memory layer for Claude Code and OpenAI Codex. It installs concise agent instructions, bounded project memory, an incremental SQLite code index, and task-specific context tools into an existing repository without changing that repository's application source.

Version: **0.1.0 (alpha)**. Python 3.10+ is required. Runtime dependencies are optional.

## The problem it solves

General-purpose coding agents often rediscover the same architecture, read too many unrelated files, and lose unfinished-task state between sessions. AI Repo Kit gives them a small verified map and tools that return only relevant paths, symbols, line ranges, imports, tests, and short source excerpts. It does not promise a fabricated token-saving percentage; use the benchmark procedure to measure your own repository.

## Architecture

The installer copies two layers into a target project:

- `AGENTS.md` is the central Claude/Codex rule source; `CLAUDE.md` points Claude Code to it.
- `.ai/*.md` and `.ai/DEPENDENCIES.json` are project-owned persistent memory.
- `.ai/scripts/*.py` are stable entry points.
- `.ai/scripts/ai_repo_kit/` is the standard-library implementation copied with the entry points.
- `.ai/cache/index.sqlite3` is a local, ignored SQLite index.
- `.ai/install-manifest.json` records file ownership and installed hashes for safe updates/removal.

Tree-sitter language packs are used when installed. Python uses its standard AST. Other languages retain a basic regex parser when Tree-sitter is unavailable. Ripgrep accelerates content matching when present; a Python fallback keeps the system usable without it.

## Install into an existing project

Clone or download this repository, then run from the AI Repo Kit checkout:

```bash
python install.py --target /path/to/project
```

On Windows, quote paths containing spaces:

```powershell
py install.py --target "C:\work\My Project"
```

Preview or back up replaceable infrastructure before writing:

```bash
python install.py --target /path/to/project --dry-run
python install.py --target /path/to/project --backup
```

The target directory must already exist. Existing `AGENTS.md`, `CLAUDE.md`, and project memory are reported as conflicts and preserved. Source files are never installation targets.

For a new project, create the project directory first, initialize Git if desired, then run the same command. AI Repo Kit does not require the target to be a Git repository.

## First project analysis

In the target repository, give Claude Code or Codex this short prompt:

> Follow `.ai/prompts/BOOTSTRAP.md`; analyze only, do not change source code.

The bootstrap workflow indexes the repository, discovers verified entry points and commands, fills project memory, marks unknowns, and records module-by-module progress for large repositories.

You can run the mechanical parts directly:

```bash
python .ai/scripts/doctor.py
python .ai/scripts/index_repo.py
python .ai/scripts/validate.py
```

## Daily development workflow

Start an agent with:

> Follow `.ai/prompts/DEVELOP.md` for this task: fix authentication timeout handling.

Or inspect bounded context yourself:

```bash
python .ai/scripts/find_context.py "authentication"
python .ai/scripts/find_context.py "UserService" --max-files 5 --max-lines 120
python .ai/scripts/find_context.py "src/auth" --format json --max-tokens 2000
```

Search supports keyword, path-fragment, symbol, and statically detected import matching. It returns why each item matched, relevant ranges, imports, likely tests, and short excerpts. `--max-tokens` is an approximate character-based context limit and is labeled as such.

After code changes:

```bash
python .ai/scripts/sync_context.py
python .ai/scripts/validate.py
```

`sync_context.py` distinguishes Git status codes, updates the index incrementally, reports affected top-level modules, and suggests memory files requiring human/agent review. It performs mechanical cache updates but does not invent architectural explanations.

## Claude Code and Codex collaboration

Both tools follow `AGENTS.md`. `.ai/HANDOFF.md` carries the active task, goal, exact changes, decisions, real test results, remaining work, known problems, next step, branch, and commit. Use:

> Follow `.ai/prompts/HANDOFF.md` and prepare the next-agent handoff.

When agents work concurrently, give each a separate Git branch or worktree. Do not let two agents edit the same working tree without coordination.

## Update

From a newer AI Repo Kit checkout:

```bash
python update.py --target /path/to/project --dry-run
python update.py --target /path/to/project --backup
```

Updates replace only unchanged, kit-owned infrastructure. Project memory is always preserved. Locally modified infrastructure is reported as a conflict instead of overwritten. Backups are written under `.ai/backups/` and ignored by Git.

## Uninstall

Preview first:

```bash
python uninstall.py --target /path/to/project --dry-run
python uninstall.py --target /path/to/project
```

The default removes only unchanged, manifest-owned infrastructure and preserves project memory. Modified infrastructure is preserved as a conflict. The explicitly destructive `--purge-memory` option also removes unchanged memory templates owned by the manifest; user-created source is never removed.

## Develop and test AI Repo Kit

No package installation is required:

```bash
python -m unittest discover -s tests -v
```

Optional development and parser dependencies:

```bash
python -m pip install -e ".[dev,tree-sitter]"
pytest
```

See [docs/USAGE.md](docs/USAGE.md), [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), and [docs/SECURITY.md](docs/SECURITY.md) for details.

## Benchmarking

Run the included procedure on a disposable or clean checkout:

```bash
python benchmarks/benchmark.py --repo /path/to/project --query authentication --repeat 3
```

It reports full and no-change indexing time, search time, indexed/returned file counts, returned source lines, and estimated context tokens. Compare agent task performance only with the same model, task, repository revision, and similar initial state. See [docs/BENCHMARK.md](docs/BENCHMARK.md).

## Known limitations

- Version 0.1 is alpha and has not yet been validated in every supported OS CI environment.
- Tree-sitter requires the optional `tree-sitter-language-pack`; fallback symbol extraction is intentionally conservative.
- Static imports cannot prove dynamic/runtime dependencies.
- Token estimates are not model billing data.
- `sync_context.py` suggests semantic memory updates but does not write unverified explanations.
- A symlink-security test may skip on Windows accounts without symlink privileges; the code still rejects symlink candidates.

## Roadmap

Future-compatible extension points include MCP, local embeddings, semantic search, Qdrant, Ollama, LSP, GitHub Actions, automated review, multi-repository analysis, a management UI, and token analytics. None are required for the offline v0.1 core. See [docs/ROADMAP.md](docs/ROADMAP.md).

## License

MIT. See [LICENSE](LICENSE).
