import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.db import get_conn
from app.blockchain import anchor_hash, get_onchain_hash

with get_conn() as conn:
    rows = conn.execute("SELECT id, log_hash FROM login_logs WHERE anchored=0 ORDER BY id").fetchall()

print(f"{len(rows)} unanchored record(s)")
for r in rows:
    if get_onchain_hash(r["id"]) is None:
        anchor_hash(r["id"], r["log_hash"])
    with get_conn() as conn:
        conn.execute("UPDATE login_logs SET anchored=1 WHERE id=?", (r["id"],))
    print("anchored", r["id"])
