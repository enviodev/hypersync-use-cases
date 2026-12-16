"""Find one transaction on every chain HyperSync serves, read with Envio HyperSync.

The CREATE2 deployment proxy at 0x4e59b44847b379578588920ca78fbf26c0b4956c is deployed by a
transaction signed with no chain ID from a one-time sender. The same signed bytes can be sent on
any chain, so the transaction has the same hash everywhere it landed. This script asks each
HyperSync network for transactions from that sender and prints where and when it landed.

Run:
    export ENVIO_API_TOKEN=...   # free token: https://envio.dev/app/api-tokens
    python3 script.py
"""
import datetime as dt
import json
import os
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

TOKEN = os.environ.get("ENVIO_API_TOKEN") or sys.exit("Set ENVIO_API_TOKEN first")
SENDER = "0x3fab184622dc19b6109349b94811493bf2a45362"  # one-time deployer account
TX_HASH = "0xeddf9e61fb9d8f5111840daef55e5fde0041f5702856532cdbb5a02998033d26"

# Mainnets on HyperSync (docs.envio.dev/docs/HyperSync/hypersync-supported-networks)
NETWORKS = {
    "AB": "ab", "Abstract": "abstract", "Arbitrum One": "arbitrum", "Arbitrum Nova": "arbitrum-nova",
    "Arc": "arc", "Aurora": "aurora", "Avalanche": "avalanche", "Base": "base", "Berachain": "berachain",
    "Blast": "blast", "Boba": "boba", "BNB Chain": "bsc", "Celo": "celo", "Chiliz": "chiliz",
    "Citrea": "citrea", "Cyber": "cyber", "Elysium": "elysium", "Ethereum": "eth", "Etherlink": "etherlink",
    "Fantom": "fantom", "Flare": "flare", "Fraxtal": "fraxtal", "Gnosis": "gnosis",
    "Harmony": "harmony-shard-0", "Hyperliquid": "hyperliquid", "Injective": "injective", "Ink": "ink",
    "Katana": "katana", "Linea": "linea", "Lisk": "lisk", "LUKSO": "lukso", "Manta": "manta",
    "Mantle": "mantle", "MegaETH": "megaeth", "Merlin": "merlin", "Metal L2": "metall2", "Mode": "mode",
    "Monad": "monad", "Moonbeam": "moonbeam", "Morph": "morph", "opBNB": "opbnb", "Optimism": "optimism",
    "Plasma": "plasma", "Plume": "plume", "Polygon": "polygon", "Polygon zkEVM": "polygon-zkevm",
    "Robinhood": "robinhood", "Rootstock": "rootstock", "Scroll": "scroll", "Sei": "sei",
    "Shimmer EVM": "shimmer-evm", "Somnia": "somnia", "Soneium": "soneium", "Sonic": "sonic",
    "Sophon": "sophon", "Superseed": "superseed", "Swell": "swell", "Tempo": "tempo", "Tron": "tron",
    "Unichain": "unichain", "World Chain": "worldchain", "ZetaChain": "zeta", "ZKsync": "zksync",
    "Zora": "zora",
}


def call(url, body=None):
    for attempt in range(6):
        try:
            data = json.dumps(body).encode() if body is not None else None
            req = urllib.request.Request(url, data, {"Content-Type": "application/json",
                                                     "Authorization": f"Bearer {TOKEN}"})
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.loads(r.read())
        except Exception:
            time.sleep(1 + 2 * attempt)
    raise RuntimeError(f"request to {url} kept failing")


def find(item):
    name, net = item
    base = f"https://{net}.hypersync.xyz"
    top = call(base + "/height")["height"]
    start = 0
    while start < top:
        res = call(base + "/query", {
            "from_block": start, "to_block": top + 1,
            "transactions": [{"from": [SENDER]}],
            "field_selection": {"transaction": ["hash", "block_number", "nonce", "from", "contract_address"],
                                "block": ["number", "timestamp"]}})
        stamps = {}
        for batch in res["data"]:
            for b in batch.get("blocks") or []:
                stamps[b["number"]] = b["timestamp"]
            for tx in batch.get("transactions") or []:
                if tx["from"].lower() == SENDER:
                    ts = stamps.get(tx["block_number"])
                    ts = int(ts, 16) if isinstance(ts, str) else ts
                    return name, tx, ts
        if res["next_block"] <= start:
            break
        start = res["next_block"]
    return name, None, None


with ThreadPoolExecutor(6) as pool:
    results = list(pool.map(find, NETWORKS.items()))

landed = sorted((r for r in results if r[1]), key=lambda r: r[2])
for name, tx, ts in landed:
    day = dt.datetime.fromtimestamp(ts, dt.timezone.utc).date()
    same = "same hash" if tx["hash"] == TX_HASH else "DIFFERENT HASH"
    print(f"{day}  {name:<14} block {tx['block_number']:>11,}  nonce {int(tx['nonce'], 16)}  {same}")
print(f"\nLanded on {len(landed)} of {len(results)} chains, "
      f"{sum(r[1]['hash'] == TX_HASH for r in landed)} with hash {TX_HASH[:10]}...")
print("No transaction from the sender:", ", ".join(r[0] for r in results if not r[1]))
