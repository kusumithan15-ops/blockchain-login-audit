import hashlib
import json

GENESIS_HASH = "0" * 64

HASHED_FIELDS = (
    "id", "username", "event_type", "success",
    "ip_address", "user_agent", "timestamp", "prev_hash",
)


def canonical_string(record: dict) -> str:
    """Turn a log record into one fixed, unambiguous string."""
    data = {k: record[k] for k in HASHED_FIELDS}
    data["success"] = int(data["success"])
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def compute_hash(record: dict) -> str:
    return hashlib.sha256(canonical_string(record).encode("utf-8")).hexdigest()
