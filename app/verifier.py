from .db import get_conn
from .hashing import GENESIS_HASH, compute_hash
from .blockchain import _contract


def verify_all():
    """Compare every DB record with the blockchain. Returns (results, summary)."""
    with get_conn() as conn:
        rows = [dict(r) for r in conn.execute("SELECT * FROM login_logs ORDER BY id")]

    w3, c, _ = _contract()
    total = c.functions.totalEntries().call()
    max_id = max([r["id"] for r in rows], default=0)

    # Read every on-chain hash we might care about
    onchain = {}
    for i in range(1, max(max_id, total) + 1):
        try:
            h, _ts, _rec = c.functions.getLog(i).call()
            onchain[i] = h.hex()
        except Exception:
            pass  # not recorded on-chain

    results, prev_hash = [], GENESIS_HASH
    for r in rows:
        status, detail = "VERIFIED", "All checks passed"
        if compute_hash(r) != r["log_hash"]:
            status, detail = "TAMPERED", "Record content does not match its stored hash"
        elif r["id"] in onchain and onchain[r["id"]] != r["log_hash"]:
            status, detail = "TAMPERED", "Stored hash differs from the on-chain hash"
        elif r["id"] not in onchain:
            status, detail = "NOT_ANCHORED", "No matching hash on the blockchain"
        elif r["prev_hash"] != prev_hash:
            status, detail = "CHAIN_BROKEN", "Previous-record link is broken (row removed or inserted?)"
        results.append({**r, "status": status, "detail": detail})
        prev_hash = r["log_hash"]

    db_ids = {r["id"] for r in rows}
    for i in sorted(set(onchain) - db_ids):
        results.append({
            "id": i, "username": "?", "event_type": "?", "timestamp": "",
            "log_hash": onchain[i], "status": "DELETED",
            "detail": "On-chain record exists but the database row is gone",
        })

    summary = {}
    for res in results:
        summary[res["status"]] = summary.get(res["status"], 0) + 1
    return results, summary
