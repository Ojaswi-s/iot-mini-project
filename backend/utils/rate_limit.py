import time
from collections import defaultdict, deque
from functools import wraps
from typing import Deque, Dict
from flask import current_app, request
from .responses import error_response

_REQUEST_LOG: Dict[str, Deque[float]] = defaultdict(deque)


def rate_limit(endpoint_key: str):
    """Simple in-memory sliding-window rate limiter (requests per minute per client IP)."""

    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            limit = current_app.config.get("RATE_LIMIT_PER_MINUTE", 20)
            if limit <= 0:
                return func(*args, **kwargs)

            client_ip = request.remote_addr or "unknown"
            bucket_key = f"{endpoint_key}:{client_ip}"
            now = time.monotonic()
            window_start = now - 60.0

            timestamps = _REQUEST_LOG[bucket_key]
            while timestamps and timestamps[0] < window_start:
                timestamps.popleft()

            if len(timestamps) >= limit:
                return error_response(
                    "Rate limit exceeded. Please wait a moment before retrying.",
                    status_code=429,
                )

            timestamps.append(now)
            return func(*args, **kwargs)

        return wrapper

    return decorator
