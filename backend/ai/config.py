from dataclasses import dataclass
import os
from pathlib import Path
from typing import Dict


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _read_dotenv_file(env_path: Path) -> Dict[str, str]:
    """Reads KEY=VALUE pairs from an optional local .env file without extra dependencies."""
    values: Dict[str, str] = {}
    if not env_path.is_file():
        return values
    try:
        for raw_line in env_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            key = key.strip()
            val = val.strip().strip('"').strip("'")
            if key:
                values[key] = val
    except OSError:
        return values
    return values


def _parse_bool(raw: str, default: bool = True) -> bool:
    val = (raw or "").strip().lower()
    if val in {"1", "true", "yes", "on"}:
        return True
    if val in {"0", "false", "no", "off"}:
        return False
    return default


def _parse_float(raw: str, default: float) -> float:
    try:
        parsed = float(raw)
        return parsed if parsed > 0 else default
    except (TypeError, ValueError):
        return default


def _parse_int(raw: str, default: int) -> int:
    try:
        return int(raw)
    except (TypeError, ValueError):
        return default


@dataclass(frozen=True)
class AISettings:
    ai_provider: str = "llama_cpp"
    ai_base_url: str = "http://127.0.0.1:8080"
    ai_model: str = "qwen3-4b"
    ai_enabled: bool = True
    ai_model_path: str = ""
    ai_n_gpu_layers: int = 99
    ai_ctx_size: int = 4096
    connect_timeout: float = 4.0
    read_timeout: float = 150.0
    max_retries: int = 1


def get_ai_settings() -> AISettings:
    """
    Loads AI runtime settings dynamically from environment variables with optional .env fallback.
    Explicit OS environment variables take priority over .env entries.
    """
    dotenv_vals = _read_dotenv_file(PROJECT_ROOT / ".env")

    def _get(key: str, default: str) -> str:
        if key in os.environ:
            return os.environ[key]
        return dotenv_vals.get(key, default)

    provider = (_get("AI_PROVIDER", "llama_cpp") or "llama_cpp").strip().lower()
    base_url = (_get("AI_BASE_URL", "http://127.0.0.1:8080") or "http://127.0.0.1:8080").strip().rstrip("/")
    model = (_get("AI_MODEL", "qwen3-4b") or "qwen3-4b").strip()
    enabled = _parse_bool(_get("AI_ENABLED", "true"), default=True)
    model_path = (_get("AI_MODEL_PATH", "") or "").strip()
    n_gpu_layers = max(0, _parse_int(_get("AI_N_GPU_LAYERS", "99"), 99))
    ctx_size = max(512, _parse_int(_get("AI_CTX_SIZE", "4096"), 4096))
    connect_timeout = _parse_float(_get("AI_CONNECT_TIMEOUT", "4.0"), 4.0)
    read_timeout = _parse_float(_get("AI_READ_TIMEOUT", "150.0"), 150.0)
    max_retries = max(0, _parse_int(_get("AI_MAX_RETRIES", "1"), 1))

    return AISettings(
        ai_provider=provider,
        ai_base_url=base_url,
        ai_model=model,
        ai_enabled=enabled,
        ai_model_path=model_path,
        ai_n_gpu_layers=n_gpu_layers,
        ai_ctx_size=ctx_size,
        connect_timeout=connect_timeout,
        read_timeout=read_timeout,
        max_retries=max_retries,
    )
