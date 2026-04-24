from __future__ import annotations

import os
from pathlib import Path


def get_env(name: str) -> str | None:
    """Read an environment variable, falling back to GeoLens/.env."""
    value = os.getenv(name)
    if value:
        return value
    return _read_dotenv().get(name)


def _read_dotenv() -> dict[str, str]:
    path = Path(__file__).resolve().parents[1] / ".env"
    if not path.exists():
        return {}

    values: dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key:
            values[key] = value
    return values
