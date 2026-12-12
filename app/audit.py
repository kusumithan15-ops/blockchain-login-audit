from datetime import datetime, timezone
from .db import get_conn
from .hashing import GENESIS_HASH, compute_hash
from .blockchain import anchor_hash


def record_event(username, event_type, success, ip_address="", user_agent=""):
    """Append one event to the hash chain. Returns (event_id, log_hash)."""
    record = {
        "username": (username or "")[:64],
        "event_type": event_type,
        "success": int(success),
        "ip_address": ip_address or "",
        "user_agent": (user_agent or "")[:200],
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    conn = get_conn()
    try:
        conn.execute("BEGIN IMMEDIATE")
        last = conn.execute(
            "SELECT log_hash FROM login_logs ORDER BY id DESC LIMIT 1"
        ).fetchone()
        record["prev_hash"] = last["log_hash"] if last else GENESIS_HASH

        cur = conn.execute(
            "INSERT INTO login_logs (username, event_type, success, ip_address,"
            " user_agent, timestamp, prev_hash, log_hash) VALUES (?,?,?,?,?,?,?,?)",
            (record["username"], record["event_type"], record["success"],
             record["ip_address"], record["user_agent"], record["timestamp"],
             record["prev_hash"], "pending"),
        )
        record["id"] = cur.lastrowid
        log_hash = compute_hash(record)
        conn.execute("UPDATE login_logs SET log_hash = ? WHERE id = ?",
                     (log_hash, record["id"]))
        conn.commit()
    except Exception:
        conn.rollback()
        conn.close()
        raise
    conn.close()

    # Anchor on-chain AFTER the local commit. If the chain is down, the
    # row stays anchored=0 and scripts/sync_chain.py retries it later.
    try:
        anchor_hash(record["id"], log_hash)
        with get_conn() as c2:
            c2.execute("UPDATE login_logs SET anchored=1 WHERE id=?", (record["id"],))
    except Exception as e:
        print(f"[audit] anchor pending for event {record['id']}: {e}")
    return record["id"], log_hash
