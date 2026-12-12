# Bootstrap repository memory

Analyze this repository without modifying its source code.

1. Read `AGENTS.md`, `.ai/CONFIG.json`, and current memory files.
2. Run `python .ai/scripts/doctor.py` and `python .ai/scripts/index_repo.py`.
3. Inspect the top-level tree, manifests, build files, entry points, tests, and configuration. Use `find_context.py` and targeted reads rather than loading the whole repo.
4. Identify verified languages, frameworks, module responsibilities, API endpoints, data stores, data flow, build/run/test commands, and important dependencies.
5. Update `PROJECT.md`, `ARCHITECTURE.md`, `REPO_MAP.md`, `DEPENDENCIES.json`, `STATE.md`, and `TESTING.md`. Cite paths and symbols. Mark unknown or inferred facts explicitly.
6. Record which modules were analyzed and which remain. For a large repo, stop at a coherent boundary and leave an exact continuation step in `HANDOFF.md`.
7. Run `python .ai/scripts/validate.py`. Do not claim source behavior you did not verify.

Short start prompt for an agent: **“Follow `.ai/prompts/BOOTSTRAP.md`; analyze only, do not change source code.”**
