# AI Repo Kit development rules

This repository builds the installer and runtime copied into target projects.

- Keep Python 3.10 compatibility and standard-library operation.
- Treat Tree-sitter and ripgrep as optional accelerators.
- Preserve target source code and project-owned memory in install/update/uninstall flows.
- Add or update tests for behavioral changes.
- Never claim benchmark or token savings without measurements.
- Do not commit or push without explicit user instruction.
