# Installation

## Requirements

- Python 3.10 or newer.
- A pre-existing target directory.
- Git and ripgrep are recommended but optional.
- Tree-sitter is optional.

Run `python install.py --target <project>`. Use `--dry-run` to preview and `--backup` to preserve replaceable infrastructure before an overwrite. The installer resolves the target, refuses non-directories, writes only inside it, never follows target symlinks during indexing, and records owned files in `.ai/install-manifest.json`.

Existing project instructions and memory win over templates. A conflict is informational and does not make a safe installation fail.

After installation, run from the target project:

```bash
python .ai/scripts/doctor.py
python .ai/scripts/index_repo.py
```

Optional enhanced parsers can be installed in the environment used to run the tools:

```bash
python -m pip install tree-sitter tree-sitter-language-pack
```

The installed scripts remain fully functional without them.
