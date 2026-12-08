import os


def _env_int(name: str, default: int) -> int:
    raw = os.environ.get(name, "").strip()
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError:
        raise RuntimeError(
            f"Environment variable {name} must be an integer, got {raw!r}"
        ) from None


bind = f"0.0.0.0:{os.environ.get('PORT', '8000')}"
workers = _env_int("GUNICORN_WORKERS", 2)
# Bulk emails are sent within the request.
timeout = _env_int("GUNICORN_TIMEOUT", 120)
accesslog = "-"
errorlog = "-"
# Trusting any source is safe because only Render's proxy can reach the container.
forwarded_allow_ips = "*"
# The control socket goes under the user's home directory,
# which the runtime user doesn't have.
control_socket_disable = True
max_requests = _env_int("GUNICORN_MAX_REQUESTS", 1000)
max_requests_jitter = _env_int("GUNICORN_MAX_REQUESTS_JITTER", 100)
