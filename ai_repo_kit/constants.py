from __future__ import annotations

from pathlib import Path

PACKAGE_ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = PACKAGE_ROOT.parent
TEMPLATE_ROOT = PROJECT_ROOT / "template"
VERSION = (PROJECT_ROOT / "VERSION").read_text(encoding="utf-8").strip() if (PROJECT_ROOT / "VERSION").exists() else "0.1.0"

MANIFEST_PATH = ".ai/install-manifest.json"
INDEX_PATH = ".ai/cache/index.sqlite3"

MEMORY_FILES = {
    ".ai/PROJECT.md",
    ".ai/ARCHITECTURE.md",
    ".ai/REPO_MAP.md",
    ".ai/DEPENDENCIES.json",
    ".ai/DECISIONS.md",
    ".ai/STATE.md",
    ".ai/TASKS.md",
    ".ai/TESTING.md",
    ".ai/HANDOFF.md",
    ".ai/CONFIG.json",
}

REQUIRED_FILES = {
    "AGENTS.md",
    "CLAUDE.md",
    *MEMORY_FILES,
    ".ai/prompts/BOOTSTRAP.md",
    ".ai/prompts/DEVELOP.md",
    ".ai/prompts/REVIEW.md",
    ".ai/prompts/HANDOFF.md",
    ".ai/scripts/index_repo.py",
    ".ai/scripts/find_context.py",
    ".ai/scripts/sync_context.py",
    ".ai/scripts/validate.py",
    ".ai/scripts/doctor.py",
}

DEFAULT_EXCLUDES = [
    ".git/", "node_modules/", ".venv/", "venv/", "__pycache__/", "dist/",
    "build/", "coverage/", "datasets/", "weights/", "checkpoints/", "runs/",
    ".ai/cache/", ".ai/archive/", ".ai/backups/", ".ai/scripts/", ".ai/prompts/",
    ".ai/install-manifest.json", ".env", ".env.*", "*.pt", "*.pth",
    "*.onnx", "*.engine", "*.safetensors", "*.gguf", "*.bin", "*.zip",
    "*.tar", "*.log", "*.pem", "*.key",
]

SOURCE_EXTENSIONS = {
    ".py": "python", ".pyi": "python", ".js": "javascript", ".jsx": "javascript",
    ".mjs": "javascript", ".cjs": "javascript", ".ts": "typescript",
    ".tsx": "typescript", ".c": "c", ".h": "c", ".cc": "cpp",
    ".cpp": "cpp", ".cxx": "cpp", ".hpp": "cpp", ".hh": "cpp",
    ".java": "java", ".go": "go", ".rs": "rust", ".rb": "ruby",
    ".php": "php", ".cs": "c_sharp", ".swift": "swift", ".kt": "kotlin",
    ".kts": "kotlin", ".scala": "scala", ".sh": "shell", ".bash": "shell",
    ".zsh": "shell", ".ps1": "powershell", ".sql": "sql", ".vue": "vue",
    ".svelte": "svelte", ".md": "markdown", ".json": "json", ".toml": "toml",
    ".yaml": "yaml", ".yml": "yaml", ".xml": "xml", ".html": "html",
    ".css": "css", ".scss": "scss", ".less": "less",
}
