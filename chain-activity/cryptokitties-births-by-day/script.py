"""Every CryptoKitty birth by day, and how much of Ethereum went to Kitties on the busiest one.

Every kitty, gen 0 included, is created with a Birth event on the CryptoKitties core contract.
This reads all of them with Envio HyperSync, counts births per UTC day, then reads every
transaction on Ethereum on the busiest day and counts the ones sent straight to the three
Kitties contracts (core, sale auction, siring auction).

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

CORE = "0x06012c8cf97bead5deae237070f9587f8e7a266d"          # KittyCore
SALE = "0xb1690c08e213a35ed9bab7b318de14420fb57d8c"          # SaleClockAuction
SIRING = "0xc7af99fe5513eb6710e6d5f44f9989da40f27f26"        # SiringClockAuction
KITTIES = {CORE, SALE, SIRING}
BIRTH = "0x0a5311bd2a6608f08a180df2ee7c5946819a649b204b554bb8e39825b2c50ad5"  # Birth(address,uint256,uint256,uint256,uint256)
START_BLOCK = 4605167  # KittyCore deployment, November 2017


def query(body):
    for attempt in range(8):
        try:
            req = urllib.request.Request(URL + "/query", json.dumps(body).encode(),
                                         {"Content-Type": "application/json",
                                          "Authorization": f"Bearer {TOKEN}"})
            with urllib.request.urlopen(req, timeout=300) as r:
                return json.loads(r.read())
        except Exception:
            time.sleep(2 + 2 * attempt)
    sys.exit("HyperSync request kept failing")


def day_of(ts):
    return dt.datetime.fromtimestamp(ts, dt.timezone.utc).date()


def as_int(v):
    return int(v, 16) if isinstance(v, str) else v


# 1. Every Birth event, counted per UTC day. Each page also returns the blocks it covers.
births, block_day = Counter(), {}
start = START_BLOCK
while True:
    res = query({"from_block": start,
                 "logs": [{"address": [CORE], "topics": [[BIRTH]]}],
                 "field_selection": {"log": ["block_number", "address", "topic0"],
                                     "block": ["number", "timestamp"]}})
    for batch in res["data"]:
        for b in batch.get("blocks") or []:
            block_day[b["number"]] = day_of(as_int(b["timestamp"]))
        for log in batch.get("logs") or []:
            if log["address"].lower() == CORE and log["topic0"] == BIRTH:
                births[block_day[log["block_number"]]] += 1
    start = res["next_block"]
    if start >= res.get("archive_height", start):
        break

total = sum(births.values())
by_year = Counter()
for d, n in births.items():
    by_year[d.year] += n
print(f"{total:,} kitties born (gen 0 included)\n")
print("Births by year")
for y, n in sorted(by_year.items()):
    print(f"  {y}  {n:>9,}")
print("\nBusiest days")
for d, n in births.most_common(5):
    print(f"  {d}  {n:>7,}")

# 2. Every transaction on the busiest day, and how many went straight to the Kitties contracts.
peak = births.most_common(1)[0][0]
blocks = sorted(b for b, d in block_day.items() if d == peak)
lo, hi = blocks[0] - 2000, blocks[-1] + 2000   # widen, then keep only blocks on that day
txs = kitties = 0
day_blocks = set()
start = lo
while start < hi:
    res = query({"from_block": start, "to_block": hi,
                 "transactions": [{}], "include_all_blocks": True,
                 "field_selection": {"transaction": ["block_number", "to"],
                                     "block": ["number", "timestamp"]}})
    stamps = {}
    for batch in res["data"]:
        for b in batch.get("blocks") or []:
            stamps[b["number"]] = day_of(as_int(b["timestamp"]))
        for t in batch.get("transactions") or []:
            if stamps.get(t["block_number"]) != peak:
                continue
            day_blocks.add(t["block_number"])
            txs += 1
            if (t.get("to") or "").lower() in KITTIES:
                kitties += 1
    start = res["next_block"]

print(f"\nOn {peak}, {births[peak]:,} kitties were born")
print(f"{txs:,} transactions on Ethereum in {len(day_blocks):,} blocks, "
      f"{kitties:,} of them sent to the Kitties contracts ({kitties / txs:.1%})")
