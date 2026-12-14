"""Every Polymarket market settled on Polygon in 2025 and 2026, read with Envio HyperSync.

A market settles when its oracle reports the result to Polymarket's Conditional Tokens
contract, which emits one ConditionResolution event. The script counts those events
month by month for both years and splits 2026 by the oracle that settled each market.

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
from concurrent.futures import ThreadPoolExecutor

URL = "https://polygon.hypersync.xyz/query"
TOKEN = os.environ.get("ENVIO_API_TOKEN") or sys.exit("Set ENVIO_API_TOKEN first")

# Conditional Tokens (CTF), from docs.polymarket.com/resources/contracts
CTF = "0x4d97dcd97ec945f40cf65f87097ace5ea0476045"
# ConditionResolution(bytes32 indexed conditionId, address indexed oracle,
#                     bytes32 indexed questionId, uint256 outcomeSlotCount, uint256[] payoutNumerators)
CONDITION_RESOLUTION = "0xb44d84d3289691f71497564b85d4233648d9dbae8cbdbb4329f301c3a0185894"

ORACLES = {
    "0x65070be91477460d8a7aeeb94ef92fe056c2f2a7": "UMA CTF Adapter V4 (Polygonscan tag)",
    "0xd91e80cf2e7be2e162c6513ced06f1dd0da35296": "Neg Risk Adapter, multi-outcome markets (Polymarket docs)",
    "0x58e1745bedda7312c4cddb72618923da1b90efde": "Crypto up-or-down resolver, 5 to 15 minute markets",
}


def query(body):
    for attempt in range(10):
        try:
            req = urllib.request.Request(URL, json.dumps(body).encode(), {
                "Content-Type": "application/json", "Authorization": f"Bearer {TOKEN}"})
            with urllib.request.urlopen(req, timeout=300) as r:
                return json.loads(r.read())
        except Exception:
            time.sleep(2 + 2 * attempt)
    sys.exit("HyperSync request kept failing")


def height():
    with urllib.request.urlopen(URL.replace("/query", "/height"), timeout=60) as r:
        return json.loads(r.read())["height"]


def block_at(ts, top):
    """First block at or after a unix timestamp, by binary search."""
    lo, hi = 0, top
    while lo < hi:
        mid = (lo + hi) // 2
        b = query({"from_block": mid, "to_block": mid + 1, "blocks": [{}],
                   "field_selection": {"block": ["timestamp"]}})["data"][0]["blocks"][0]["timestamp"]
        b = int(b, 16) if isinstance(b, str) else b
        lo, hi = (mid + 1, hi) if b < ts else (lo, mid)
    return lo


def settled(a, b):
    """ConditionResolution logs between two blocks, counted by oracle."""
    by_oracle = Counter()
    while a < b:
        res = query({"from_block": a, "to_block": b,
                     "logs": [{"address": [CTF], "topics": [[CONDITION_RESOLUTION]]}],
                     "field_selection": {"log": ["address", "topic0", "topic2"]}})
        for batch in res["data"]:
            for log in batch.get("logs") or []:
                if log["address"].lower() == CTF and log["topic0"] == CONDITION_RESOLUTION:
                    by_oracle["0x" + log["topic2"][-40:]] += 1
        a = res["next_block"]
    return by_oracle


top = height()
now = dt.datetime.now(dt.timezone.utc)
months = [dt.datetime(y, m, 1, tzinfo=dt.timezone.utc) for y in (2025, 2026) for m in range(1, 13)]
months = [m for m in months if m < now]
edges = months + [min(now, dt.datetime(2027, 1, 1, tzinfo=dt.timezone.utc))]
print("Finding month boundaries...", flush=True)
with ThreadPoolExecutor(8) as ex:
    blocks = list(ex.map(lambda t: block_at(int(t.timestamp()), top), edges[:-1]))
blocks.append(top if edges[-1] >= now else block_at(int(edges[-1].timestamp()), top))
print("Counting every ConditionResolution, this takes a few minutes...", flush=True)
with ThreadPoolExecutor(8) as ex:
    counts = list(ex.map(lambda i: settled(blocks[i], blocks[i + 1]), range(len(months))))

year = Counter()
oracles_2026 = Counter()
for m, c in zip(months, counts):
    n = sum(c.values())
    year[m.year] += n
    if m.year == 2026:
        oracles_2026.update(c)
for i in range(12):
    row = [f"{months[i]:%b}"]
    for y in (2025, 2026):
        j = next((k for k, m in enumerate(months) if m.year == y and m.month == i + 1), None)
        row.append(f"{sum(counts[j].values()):>11,}" if j is not None else f"{'':>11}")
    print("  ".join(row))
print(f"\nMarkets settled in 2025: {year[2025]:,}")
print(f"Markets settled in 2026: {year[2026]:,} ({year[2026] / year[2025]:.1f}x)")
print("\n2026 by oracle")
for o, n in oracles_2026.most_common(5):
    print(f"  {n:>10,}  {100 * n / year[2026]:5.1f}%  {ORACLES.get(o, o)}")
