"""Controles básicos para la demo local; el límite es por proceso gateway."""
from __future__ import annotations

import hmac
import time
from collections import defaultdict, deque
from threading import Lock

from fastapi import Header, HTTPException

from backend.app.core.config import get_settings

_hits: dict[str, deque[float]] = defaultdict(deque)
_lock = Lock()


def require_admin(x_admin_token: str | None = Header(default=None)) -> None:
    expected = get_settings().admin_token
    if not expected or not x_admin_token or not hmac.compare_digest(x_admin_token, expected):
        raise HTTPException(status_code=403, detail={"code": "FORBIDDEN"})


def allow_request(client: str, now: float | None = None) -> bool:
    current = time.monotonic() if now is None else now
    limit = get_settings().rate_limit_per_minute
    with _lock:
        # Expira también las claves inactivas para que la tabla no crezca indefinidamente.
        for key in list(_hits):
            window = _hits[key]
            while window and window[0] <= current - 60:
                window.popleft()
            if not window:
                del _hits[key]
        window = _hits[client]
        if len(window) >= limit:
            return False
        window.append(current)
    return True
