import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.verifier import verify_all

results, summary = verify_all()
print(f"{'ID':>3}  {'EVENT':<24} {'USER':<10} STATUS")
for r in results:
    print(f"{r['id']:>3}  {r['event_type']:<24} {r['username']:<10} {r['status']}  {'' if r['status']=='VERIFIED' else '<- ' + r['detail']}")
print("\nSummary:", summary)
sys.exit(0 if set(summary) <= {"VERIFIED"} else 1)
