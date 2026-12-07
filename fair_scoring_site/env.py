import os
from email.utils import getaddresses

_TRUE = {"1", "true", "yes", "on"}
_FALSE = {"0", "false", "no", "off", ""}


def env_required(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(f"Required environment variable {name} is not set")
    return value


def env_bool(name: str, default: bool) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    value = raw.strip().lower()
    if value in _TRUE:
        return True
    if value in _FALSE:
        return False
    raise RuntimeError(f"Environment variable {name} must be a boolean, got {raw!r}")


def env_int(name: str, default: int) -> int:
    raw = os.environ.get(name)
    if raw is None or not raw.strip():
        return default
    try:
        return int(raw.strip())
    except ValueError:
        raise RuntimeError(
            f"Environment variable {name} must be an integer, got {raw!r}"
        ) from None


def env_list(name: str) -> list[str]:
    return [
        item.strip() for item in os.environ.get(name, "").split(",") if item.strip()
    ]


def env_admins(name: str) -> list[tuple[str, str]]:
    raw = os.environ.get(name, "")
    parsed = [
        (display, addr) for display, addr in getaddresses([raw]) if display or addr
    ]
    for display, addr in parsed:
        if "@" not in addr:
            entry = f"{display} <{addr}>" if display and addr else display or addr
            raise RuntimeError(
                f"Environment variable {name} has an invalid address: {entry!r}"
            )
    return parsed
