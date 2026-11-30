from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _env(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


def _load_dotenv(path: Path) -> None:
    if not path.is_file():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip("'").strip('"')
        if key and key not in os.environ:
            os.environ[key] = value


_load_dotenv(ROOT / ".env")

DEFAULT_WORKSPACE = ROOT / "workspace"
DATA_DIR = Path(_env("CODING_AGENT_DATA", str(ROOT / "data"))).expanduser()

# UI helpers read CODING_AGENT_OLLAMA; deepagents-code reads OLLAMA_HOST.
# Keep them aligned so Docker (host.docker.internal) and local both work.
_ollama = _env("CODING_AGENT_OLLAMA") or _env("OLLAMA_HOST") or "http://127.0.0.1:11434"
OLLAMA_HOST = _ollama.rstrip("/")
if "OLLAMA_HOST" not in os.environ:
    os.environ["OLLAMA_HOST"] = OLLAMA_HOST
if "CODING_AGENT_OLLAMA" not in os.environ:
    os.environ["CODING_AGENT_OLLAMA"] = OLLAMA_HOST
# Bare Ollama tag; bridge prefixes with ollama:
MODEL_NAME = _env("CODING_AGENT_MODEL", "gemma4:31b")
MAX_TOOL_ROUNDS = int(_env("CODING_AGENT_MAX_ROUNDS", "12") or "12")
MAX_FILE_CHARS = int(_env("CODING_AGENT_MAX_FILE_CHARS", "24000") or "24000")
# Team / Docker web gate. Empty = no login (local convenience).
APP_PASSWORD = _env("CODING_AGENT_APP_PASSWORD", "")

# Excel Analyzer subprocess integration (validated at tool-call time, not import).
EXCEL_ROOT_ENV = "CODING_AGENT_EXCEL_ROOT"
EXCEL_PYTHON_ENV = "CODING_AGENT_EXCEL_PYTHON"
EXCEL_TIMEOUT_ENV = "CODING_AGENT_EXCEL_TIMEOUT"
EXCEL_OUTPUT_ROOT_ENV = "CODING_AGENT_EXCEL_OUTPUT_ROOT"
EXCEL_MODEL_ENV = "CODING_AGENT_EXCEL_MODEL"
EXCEL_OLLAMA_ENV = "CODING_AGENT_EXCEL_OLLAMA"
DEFAULT_EXCEL_TIMEOUT_SECONDS = 180.0
MIN_EXCEL_TIMEOUT_SECONDS = 1.0
MAX_EXCEL_TIMEOUT_SECONDS = 86_400.0
# Visible under Files explorer (dot-dirs are hidden). Unique request subdirs refuse overwrite.
DEFAULT_EXCEL_OUTPUT_DIRNAME = "outputs/excel_agent"
# Same default Ollama tag as the coding agent unless CODING_AGENT_EXCEL_MODEL is set.
DEFAULT_EXCEL_MODEL = MODEL_NAME
DEFAULT_EXCEL_OLLAMA = "http://localhost:11434"
EXCEL_CLI_MODULE_RELATIVE = Path("core") / "application" / "cli.py"

SHELL_DENY = (
    "rm -rf /",
    "mkfs",
    ":(){",
    "shutdown",
    "reboot",
    "dd if=",
    "> /dev/",
)

IGNORE_DIR_NAMES = {
    "__pycache__",
    ".git",
    ".venv",
    "venv",
    "node_modules",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".deepagents",
    ".streamlit",
    "data",
}
IGNORE_SUFFIXES = {".pyc", ".pyo", ".pyd", ".so", ".dll", ".egg"}


def resolve_workspace(path: str | Path | None = None) -> Path:
    raw = path or os.environ.get("CODING_AGENT_WORKSPACE") or DEFAULT_WORKSPACE
    ws = Path(raw).expanduser().resolve()
    ws.mkdir(parents=True, exist_ok=True)
    return ws
