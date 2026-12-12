import json
from pathlib import Path
from solcx import compile_source, install_solc
from web3 import Web3

ROOT = Path(__file__).resolve().parent.parent
SOL_PATH = ROOT / "contracts" / "AuditLog.sol"
OUT_PATH = ROOT / "contract_data.json"
SOLC_VERSION = "0.8.19"
RPC_URL = "http://127.0.0.1:8545"

install_solc(SOLC_VERSION)

compiled = compile_source(
    SOL_PATH.read_text(),
    output_values=["abi", "bin"],
    solc_version=SOLC_VERSION,
)
_, interface = compiled.popitem()

w3 = Web3(Web3.HTTPProvider(RPC_URL))
if not w3.is_connected():
    raise SystemExit("Cannot reach the blockchain. Is Ganache running?")

deployer = w3.eth.accounts[0]
Contract = w3.eth.contract(abi=interface["abi"], bytecode=interface["bin"])
tx_hash = Contract.constructor().transact({"from": deployer})
receipt = w3.eth.wait_for_transaction_receipt(tx_hash)

OUT_PATH.write_text(json.dumps({
    "address": receipt.contractAddress,
    "abi": interface["abi"],
    "deployer": deployer,
}, indent=2))

print("Deployed at:", receipt.contractAddress)
print("Saved to:", OUT_PATH)
