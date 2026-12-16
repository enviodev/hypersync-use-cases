"""Uniswap v1 swaps in 2026 and the ETH still in v1 pools, read with Envio HyperSync.

Uniswap v1 has one factory. Every pool it ever created is in its NewExchange events, one pool
per token. Each pool emits TokenPurchase (ETH in, tokens out) and EthPurchase (tokens in, ETH
out), plus AddLiquidity and RemoveLiquidity. Every amount is an indexed topic, so a pool's ETH
balance is the running sum of those four events.

Run:
    export ENVIO_API_TOKEN=...   # free token: https://envio.dev/app/api-tokens
    python3 script.py
    BY_YEAR=1 python3 script.py   # also count v1 swaps for every year since 2018
"""
import datetime as dt
import json
import os
import sys
import time
import urllib.request
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor

URL = "https://eth.hypersync.xyz"
TOKEN = os.environ.get("ENVIO_API_TOKEN") or sys.exit("Set ENVIO_API_TOKEN first")

FACTORY = "0xc0a47dfe034b400b47bdad5fecda2621de6c4d95"  # Uniswap v1 factory
NEW_EXCHANGE = "0x9d42cb017eb05bd8944ab536a8b35bc68085931dd5f4356489801453923953f9"     # NewExchange(address indexed token, address indexed exchange)
TOKEN_PURCHASE = "0xcd60aa75dea3072fbc07ae6d7d856b5dc5f4eee88854f5b4abf7b680ef8bc50f"   # TokenPurchase(address indexed buyer, uint256 indexed eth_sold, uint256 indexed tokens_bought)
ETH_PURCHASE = "0x7f4091b46c33e918a0f3aa42307641d17bb67029427a5369e54b353984238705"     # EthPurchase(address indexed buyer, uint256 indexed tokens_sold, uint256 indexed eth_bought)
ADD_LIQUIDITY = "0x06239653922ac7bea6aa2b19dc486b9361821d37712eb796adfd38d81de278ca"    # AddLiquidity(address indexed provider, uint256 indexed eth_amount, uint256 indexed token_amount)
REMOVE_LIQUIDITY = "0x0fbf06c058b90cb038a618f8c2acbf6145f8b3570fd1fa56abb8f0f3f05b36e8" # RemoveLiquidity(address indexed provider, uint256 indexed eth_amount, uint256 indexed token_amount)
FACTORY_BLOCK = 6627917  # the factory's deployment, 2 Nov 2018

# The window to count swaps in. 1 Jan 2026 00:00 UTC to 14 Dec 2026 00:00 UTC.
SWAPS_FROM = 24136053
SWAPS_TO = 26624787  # exclusive, also the block the ETH balances are measured at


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


def logs(from_block, to_block, selection, fields):
    """Yield every log matching the selection between two blocks, page by page."""
    start = from_block
    while start < to_block:
        res = call("/query", {"from_block": start, "to_block": to_block, "logs": [selection],
                              "field_selection": fields})
        for batch in res["data"]:
            yield batch
        start = res["next_block"]


# 1. Every pool the v1 factory created, pool address -> token address.
pools = {}
for batch in logs(FACTORY_BLOCK, SWAPS_TO, {"address": [FACTORY], "topics": [[NEW_EXCHANGE]]},
                  {"log": ["address", "topic0", "topic1", "topic2"]}):
    for log in batch.get("logs") or []:
        if log["address"].lower() == FACTORY and log["topic0"] == NEW_EXCHANGE:
            pools["0x" + log["topic2"][-40:]] = "0x" + log["topic1"][-40:]
print(f"{len(pools):,} pools created by the Uniswap v1 factory")

# 2. Every swap in the window. No address filter, so the query is by event signature only,
#    then we keep the logs that came from a v1 pool.
swaps, senders, per_token, per_month = 0, set(), Counter(), Counter()
for batch in logs(SWAPS_FROM, SWAPS_TO, {"topics": [[TOKEN_PURCHASE, ETH_PURCHASE]]},
                  {"log":["address", "topic0", "transaction_hash", "block_number"],
                   "transaction": ["hash", "from"], "block": ["number", "timestamp"]}):
    tx_from = {t["hash"]: t["from"] for t in batch.get("transactions") or []}
    stamps = {b["number"]: b["timestamp"] for b in batch.get("blocks") or []}
    for log in batch.get("logs") or []:
        pool = log["address"].lower()
        if pool not in pools or log["topic0"] not in (TOKEN_PURCHASE, ETH_PURCHASE):
            continue
        swaps += 1
        per_token[pools[pool]] += 1
        senders.add(tx_from.get(log["transaction_hash"]))
        ts = stamps[log["block_number"]]
        ts = int(ts, 16) if isinstance(ts, str) else ts
        per_month[dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime("%Y-%m")] += 1

print(f"{swaps:,} swaps in {len(per_token):,} v1 pools, sent by {len(senders):,} wallets")
print("\nSwaps by month")
for month, n in sorted(per_month.items()):
    print(f"  {month}  {n:>6,}")
print("\nBusiest pools by token")
for token, n in per_token.most_common(10):
    print(f"  {token}  {n:>6,}")


# 3. ETH in every pool, as the sum of every swap and liquidity event since the factory went live.
#    The history is split into block ranges that run in parallel.
def pool_eth(block_range):
    eth = defaultdict(int)
    for batch in logs(block_range[0], block_range[1],
                      {"address": list(pools), "topics": [[TOKEN_PURCHASE, ETH_PURCHASE, ADD_LIQUIDITY, REMOVE_LIQUIDITY]]},
                      {"log": ["address", "topic0", "topic2", "topic3"]}):
        for log in batch.get("logs") or []:
            pool = log["address"].lower()
            if pool not in pools:
                continue
            a, b = int(log["topic2"], 16), int(log["topic3"], 16)
            if log["topic0"] == TOKEN_PURCHASE:
                eth[pool] += a      # eth_sold comes in
            elif log["topic0"] == ETH_PURCHASE:
                eth[pool] -= b      # eth_bought goes out
            elif log["topic0"] == ADD_LIQUIDITY:
                eth[pool] += a
            elif log["topic0"] == REMOVE_LIQUIDITY:
                eth[pool] -= a
    return eth


edges = list(range(FACTORY_BLOCK, SWAPS_TO, 250_000)) + [SWAPS_TO]
eth = defaultdict(int)
with ThreadPoolExecutor(16) as pool_runner:
    for part in pool_runner.map(pool_eth, zip(edges[:-1], edges[1:])):
        for pool, wei in part.items():
            eth[pool] += wei

total = sum(eth.values())
print(f"\n{total / 1e18:,.2f} ETH in v1 pools at block {SWAPS_TO:,}, "
      f"{sum(1 for w in eth.values() if w >= 10**18):,} pools hold 1 ETH or more")
print("\nPools holding the most ETH")
for pool, wei in sorted(eth.items(), key=lambda x: -x[1])[:10]:
    print(f"  {pool}  token {pools[pool]}  {wei / 1e18:>9,.2f} ETH")

with open("pool_eth.json", "w") as f:
    json.dump({p: {"token": pools[p], "eth_wei": str(w)} for p, w in eth.items() if w > 0}, f, indent=0)


# 4. Optional, swaps per year since the factory went live. Run with BY_YEAR=1.
def swaps_by_year(block_range):
    years = Counter()
    for batch in logs(block_range[0], block_range[1],
                      {"address": list(pools), "topics": [[TOKEN_PURCHASE, ETH_PURCHASE]]},
                      {"log": ["address", "topic0", "block_number"], "block": ["number", "timestamp"]}):
        stamps = {b["number"]: b["timestamp"] for b in batch.get("blocks") or []}
        for log in batch.get("logs") or []:
            if log["address"].lower() in pools and log["topic0"] in (TOKEN_PURCHASE, ETH_PURCHASE):
                ts = stamps[log["block_number"]]
                ts = int(ts, 16) if isinstance(ts, str) else ts
                years[dt.datetime.fromtimestamp(ts, dt.timezone.utc).year] += 1
    return years


if os.environ.get("BY_YEAR"):
    years = Counter()
    with ThreadPoolExecutor(16) as pool_runner:
        for part in pool_runner.map(swaps_by_year, zip(edges[:-1], edges[1:])):
            years.update(part)
    print("\nv1 swaps by year")
    for year, n in sorted(years.items()):
        print(f"  {year}  {n:>9,}")
