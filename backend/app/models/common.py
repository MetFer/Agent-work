from __future__ import annotations

import uuid
from datetime import datetime, timezone


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def uuid7_str() -> str:
    # Python stdlib has no uuid7 yet; use uuid4 for MVP but keep API stable.
    return str(uuid.uuid4())
