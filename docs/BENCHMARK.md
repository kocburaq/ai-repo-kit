# Benchmark procedure

The goal is to measure context retrieval and task outcomes without inventing savings.

## Mechanical measurements

Use a clean, fixed repository revision and run:

```bash
python benchmarks/benchmark.py --repo /path/to/repo --query authentication --repeat 5 --output result.json
```

The harness copies the repository into a temporary directory, installs AI Repo Kit if necessary, removes the local index for each full-index sample, and records:

- full indexing time;
- no-change incremental indexing time;
- context search time;
- scanned/indexed/returned file counts;
- returned source lines;
- estimated context tokens.

The harness does not modify the source repository. Close heavy background processes and repeat enough times to report median values. Disk cache effects should be disclosed.

## Agent A/B task procedure

1. Select at least five representative tasks with objective acceptance tests.
2. Freeze the repository commit and dependency state.
3. Use the same model, model settings, task text, permissions, and time budget.
4. For baseline runs, do not expose AI Repo Kit memory/tools. For treatment runs, bootstrap memory once and expose the standard workflow.
5. Start each task from a clean worktree. Randomize run order when possible.
6. Record wall time, tool calls, files read, source lines retrieved, measured tokens if the platform exposes them, tests attempted/passed, and final task correctness.
7. Report raw results, median/range, failures, and bootstrap cost separately.

Do not convert approximate context tokens into billing claims. Do not claim a percentage improvement unless the raw comparable measurements support it.
