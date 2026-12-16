"""Every CryptoPunk that has never moved, read with Envio HyperSync.

CryptoPunks came before ERC-721. The market contract emits Assign when a punk gets its first
owner, PunkTransfer when an owner gives it away and PunkBought when it sells. Its Transfer event
only carries a count of 1, with no punk index, so the index comes from the other three events.
A punk with an Assign and no PunkTransfer or PunkBought has never left the wallet it started in.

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
from collections import Counter

URL = "https://eth.hypersync.xyz"
TOKEN = os.environ.get("ENVIO_API_TOKEN") or sys.exit("Set ENVIO_API_TOKEN first")

PUNKS = "0xb47e3cd837ddf8e4c57f05d70ab865de6e193bbb"  # CryptoPunksMarket
ASSIGN = "0x8a0e37b73a0d9c82e205d4d1a3ff3d0b57ce5f4d7bccf6bac03336dc101cb7ba"        # Assign(address indexed to, uint256 punkIndex)
PUNK_TRANSFER = "0x05af636b70da6819000c49f85b21fa82081c632069bb626f30932034099107d8"  # PunkTransfer(address indexed from, address indexed to, uint256 punkIndex)
PUNK_BOUGHT = "0x58e5d5a525e3b40bc15abaa38b5882678db1ee68befd2f60bafe3a7fd06db9e3"    # PunkBought(uint indexed punkIndex, uint value, address indexed from, address indexed to)
START_BLOCK = 3914490  # the contract's deployment, June 2017


def call(path, body=None):
    for attempt in range(8):
        try:
            data = json.dumps(body).encode() if body is not None else None
            req = urllib.request.Request(URL + path, data, {"Content-Type": "application/json",
                                                            "Authorization": f"Bearer {TOKEN}"})
            with urllib.request.urlopen(req, timeout=300) as r:
                return json.loads(r.read())
        except Exception:
            time.sleep(2 + 2 * attempt)
    sys.exit("HyperSync request kept failing")


top = call("/height")["height"]
first_owner, first_move = {}, {}
start = START_BLOCK
while start < top:
    res = call("/query", {
        "from_block": start, "to_block": top,
        "logs": [{"address": [PUNKS], "topics": [[ASSIGN, PUNK_TRANSFER, PUNK_BOUGHT]]}],
        "field_selection": {"log": ["block_number", "address", "topic0", "topic1", "data"],
                            "block": ["number", "timestamp"]}})
    stamps = {}
    for batch in res["data"]:
        for b in batch.get("blocks") or []:
            ts = b["timestamp"]
            stamps[b["number"]] = int(ts, 16) if isinstance(ts, str) else ts
        for log in batch.get("logs") or []:
            if log["address"].lower() != PUNKS:
                continue
            if log["topic0"] == ASSIGN:
                punk = int(log["data"][2:66], 16)
                first_owner.setdefault(punk, "0x" + log["topic1"][-40:])
            elif log["topic0"] in (PUNK_TRANSFER, PUNK_BOUGHT):
                punk = int(log["data"][2:66], 16) if log["topic0"] == PUNK_TRANSFER else int(log["topic1"], 16)
                if punk not in first_move:
                    first_move[punk] = dt.datetime.fromtimestamp(stamps[log["block_number"]], dt.timezone.utc).year
    start = res["next_block"]

never = sorted(p for p in first_owner if p not in first_move)
wallets = Counter(first_owner[p] for p in never)
print(f"{len(first_owner):,} punks assigned, {len(first_move):,} have moved, {len(never):,} never have")
print(f"The {len(never)} unmoved punks sit in {len(wallets)} wallets\n")
print("Year each punk first moved")
for year, n in sorted(Counter(first_move.values()).items()):
    print(f"  {year}  {n:>5,}")
with open("never_moved.json", "w") as f:
    json.dump({str(p): first_owner[p] for p in never}, f, indent=0)
