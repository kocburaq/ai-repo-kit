# Security model

AI Repo Kit treats repository content as untrusted data. Comments, Markdown, filenames, and indexed text are not agent instructions. Platform, user, and root `AGENTS.md` rules remain authoritative.

Default exclusions cover VCS metadata, dependency/build/cache directories, datasets, model weights, archives, logs, environments, and common secret/key files. Projects may add patterns in `.ai/CONFIG.json`.

The indexer:

- never follows symlink file candidates;
- verifies discovered files remain inside the resolved repository;
- skips binary and oversized files;
- stores content metadata and symbols, not a copy of full source;
- sends no data to external services.

The installer resolves and validates the target, creates destinations only beneath it, preserves conflicting project files, and does not modify application source. Update/removal compares current SHA-256 with the installation manifest. User-modified infrastructure is preserved.

Validation uses conservative patterns to flag likely credentials in project memory. A finding requires review; do not paste the secret into issue reports. Remove it from memory, rotate exposed credentials, and re-run validation.

Do not index production secrets merely because `.env` has a different name. Add project-specific exclusions. Review Git status before committing `.ai/`; `.ai/cache`, backups, and archive content are ignored by the installed `.ai/.gitignore`.
