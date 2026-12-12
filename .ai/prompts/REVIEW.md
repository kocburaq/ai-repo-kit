# Review a change

1. Identify the requested diff and its intended behavior.
2. Read relevant memory, changed code, direct callers, configuration, and tests.
3. Look for correctness, security, data loss, compatibility, concurrency, error handling, and missing tests.
4. Report findings by severity with file and line evidence. Do not invent failures.
5. Run focused checks when safe. Distinguish verified results from analysis.
6. Do not modify code unless the user asks for a fix.

Short start prompt: **“Follow `.ai/prompts/REVIEW.md` and review <branch/diff/files>.”**
