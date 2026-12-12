import json
from pathlib import Path
from web3 import Web3

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "contract_data.json"
RPC_URL = "http://127.0.0.1:8545"


def _contract():
    if not DATA_PATH.exists():
        raise RuntimeError("contract_data.json missing. Run scripts/deploy.py")
    data = json.loads(DATA_PATH.read_text())
    w3 = Web3(Web3.HTTPProvider(RPC_URL, request_kwargs={"timeout": 5}))
    if not w3.is_connected():
        raise RuntimeError("Blockchain not reachable. Is Ganache running?")
    c = w3.eth.contract(address=data["address"], abi=data["abi"])
    return w3, c, data["deployer"]


def anchor_hash(event_id: int, log_hash: str):
    """Write a log hash to the smart contract. Returns the tx hash."""
    w3, c, deployer = _contract()
    tx = c.functions.recordLog(event_id, bytes.fromhex(log_hash)).transact({"from": deployer})
    w3.eth.wait_for_transaction_receipt(tx)
    return tx.hex()


def get_onchain_hash(event_id: int):
    """Return the on-chain hash (hex) for an event, or None if absent."""
    _, c, _ = _contract()
    try:
        h, _ts, _rec = c.functions.getLog(event_id).call()
        return h.hex()
    except Exception:
        return None
