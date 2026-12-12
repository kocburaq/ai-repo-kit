#!/usr/bin/env python3
from pathlib import Path
import sys

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from ai_repo_kit.commands import validate_main

if __name__ == "__main__":
    raise SystemExit(validate_main(Path(__file__).resolve().parents[2]))
