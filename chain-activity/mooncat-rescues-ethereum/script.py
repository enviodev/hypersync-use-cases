"""Every MoonCat rescue on Ethereum, day by day, read with Envio HyperSync.

MoonCatRescue went live in August 2017. A cat is rescued when someone calls rescueCat(seed)
with a seed whose keccak256 hash, combined with the contract's searchSeed, starts with three
zero bytes. Each rescue emits one CatRescued event. The script counts them per day and shows
the busiest days and the wallets behind them.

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

MOONCAT_RESCUE = "0x60cd862c9c687a9de49aecdc3a99b74a4fc54ab6"
# CatRescued(address indexed to, bytes5 indexed catId)
CAT_RESCUED = "0x80d2c1a6c75f471130a64fd71b80dc7208f721037766fb7decf53e10f82211cd"
START_BLOCK = 4134866  # the contract's deployment, August 2017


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
per_day, per_wallet_day = Counter(), {}
start = START_BLOCK
while start < top:
    res = call("/query", {
        "from_block": start, "to_block": top,
        "logs": [{"address": [MOONCAT_RESCUE], "topics": [[CAT_RESCUED]]}],
        "field_selection": {"log": ["block_number", "address", "topic0", "topic1"],
                            "block": ["number", "timestamp"]}})
    stamps = {}
    for batch in res["data"]:
        for b in batch.get("blocks") or []:
            ts = b["timestamp"]
            stamps[b["number"]] = int(ts, 16) if isinstance(ts, str) else ts
        for log in batch.get("logs") or []:
            if log["address"].lower() != MOONCAT_RESCUE or log["topic0"] != CAT_RESCUED:
                continue
            day = dt.datetime.fromtimestamp(stamps[log["block_number"]], dt.timezone.utc).date().isoformat()
            per_day[day] += 1
            per_wallet_day.setdefault(day, Counter())["0x" + log["topic1"][-40:]] += 1
    start = res["next_block"]

total = sum(per_day.values())
print(f"{total:,} cats rescued on {len(per_day)} days (UTC)\n")
print("Busiest days")
for day, n in per_day.most_common(5):
    wallets = per_wallet_day[day]
    top10 = sum(v for _, v in wallets.most_common(10))
    print(f"  {day}  {n:>6,} cats  {len(wallets):>5,} wallets  top 10 wallets {top10 / n:.1%}")
big_day, big = per_day.most_common(1)[0]
before = sum(n for d, n in per_day.items() if d < big_day)
print(f"\nBefore {big_day}: {before:,} cats. On it: {big:,}.")
with open("daily.json", "w") as f:
    json.dump(dict(sorted(per_day.items())), f, indent=0)
