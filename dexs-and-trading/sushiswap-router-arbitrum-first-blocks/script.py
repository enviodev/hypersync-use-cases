# SushiSwap's router on Arbitrum went live in block 73. Count the swaps and wallets that still go through it, with Envio HyperSync.
# A Uniswap-v2-style router emits no events of its own. Every pair it trades through emits
# Swap(sender, amount0In, amount1In, amount0Out, amount1Out, to) with the router as `sender`,
# so one HyperSync log query on that topic finds every swap the router made, on every pair, including calls from other contracts.
# Python 3.9+ standard library only. Set ENVIO_API_TOKEN first.
# Usage: python3 script.py                          14 Nov to 14 Dec 2026 (UTC)
#        FROM_TS=1794614400 TO_TS=1797206400 python3 script.py
#        CHAIN=base ROUTER=0x6bded42c6da8fbf0d2ba55b2fa120c5e0c8d7891 python3 script.py
import collections
import datetime
import json
import os
import sys
import time
import urllib.request

TOKEN = os.environ.get("ENVIO_API_TOKEN")
if not TOKEN:
    sys.exit("Set ENVIO_API_TOKEN (get one at https://envio.dev/app/api-tokens)")

CHAIN = os.environ.get("CHAIN", "arbitrum")
ROUTER = os.environ.get("ROUTER", "0x1b02da8cb0d097eb8d57a175b88c7d8b47997506").lower()  # SushiSwap V2 router
FROM_TS = int(os.environ.get("FROM_TS", "1794614400"))  # 14 Nov 2026 00:00 UTC
TO_TS = int(os.environ.get("TO_TS", "1797206400"))  # 14 Dec 2026 00:00 UTC, not included

URL = f"https://{CHAIN}.hypersync.xyz"
HEADERS = {"Authorization": "Bearer " + TOKEN, "Content-Type": "application/json"}
SWAP = "0xd78ad95fa46c994b6551d0da85fc275fe613ce37657fb8d5e3d130840159d822"  # Swap(address,uint256,uint256,uint256,uint256,address)
ROUTER_TOPIC = "0x" + "0" * 24 + ROUTER[2:]


def num(v):
    return v if isinstance(v, int) else int(v, 16)


def post(body):
    req = urllib.request.Request(URL + "/query", json.dumps(body).encode(), HEADERS)
    for attempt in range(6):
        try:
            return json.load(urllib.request.urlopen(req, timeout=300))
        except Exception:  # rate limits and timeouts: wait and try again
            time.sleep(2 * (attempt + 1))
    sys.exit("HyperSync kept failing")


def block_info(b):
    r = post({"from_block": b, "to_block": b + 1, "include_all_blocks": True,
              "field_selection": {"block": ["number", "timestamp"]}})
    return num(r["data"][0]["blocks"][0]["timestamp"])


def first_block_at(ts):
    height = json.load(urllib.request.urlopen(urllib.request.Request(URL + "/height", headers=HEADERS), timeout=30))["height"]
    lo, hi = 1, height
    while lo < hi:
        mid = (lo + hi) // 2
        if block_info(mid) < ts:
            lo = mid + 1
        else:
            hi = mid
    return lo


def utc(ts):
    return datetime.datetime.fromtimestamp(ts, datetime.timezone.utc).strftime("%d %b %Y %H:%M UTC")


# When the router was deployed: the transaction that created it
created = None
r = post({"from_block": 0, "to_block": 1_000_000, "transactions": [{"contract_address": [ROUTER]}],
          "field_selection": {"transaction": ["block_number", "contract_address"]}})
for page in r["data"]:
    for tx in page["transactions"]:
        if (tx.get("contract_address") or "").lower() == ROUTER:
            created = num(tx["block_number"])
if created is not None:
    print(f"Router {ROUTER} created in block {created:,} ({utc(block_info(created))})")

start, end = first_block_at(FROM_TS), first_block_at(TO_TS)
swaps, txs, pairs, wallets = 0, set(), collections.Counter(), collections.Counter()
block = start
while block < end:
    r = post({"from_block": block, "to_block": end,
              "logs": [{"topics": [[SWAP], [ROUTER_TOPIC]]}],
              "field_selection": {"log": ["transaction_hash", "address", "topic0", "topic1"],
                                  "transaction": ["hash", "from"]}})
    senders = {tx["hash"]: tx["from"] for page in r["data"] for tx in page.get("transactions", [])}
    for page in r["data"]:
        for log in page.get("logs", []):
            if log["topic0"] != SWAP or log["topic1"] != ROUTER_TOPIC:  # keep only rows that match our filter
                continue
            swaps += 1
            pairs[log["address"]] += 1
            if log["transaction_hash"] not in txs:
                txs.add(log["transaction_hash"])
                wallets[senders.get(log["transaction_hash"])] += 1
    if r["next_block"] <= block:
        break
    block = r["next_block"]

print(f"Window {utc(FROM_TS)} to {utc(TO_TS)}, blocks {start:,} to {end - 1:,}")
print(f"{swaps:,} pair swaps in {len(txs):,} transactions from {len(wallets):,} wallets, across {len(pairs):,} pairs")
top = sum(n for _, n in wallets.most_common(10))
print(f"The 10 busiest wallets sent {top / max(1, len(txs)):.0%} of the transactions")
print("\nBusiest pairs")
for pair, n in pairs.most_common(10):
    print(f"  {pair}  {n:>7,} swaps")
