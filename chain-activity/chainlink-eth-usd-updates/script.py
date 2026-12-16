"""Every Chainlink ETH/USD price written on Ethereum, read with Envio HyperSync.

Apps read Chainlink's ETH/USD price from one proxy address. Behind it sits an aggregator contract,
and when Chainlink moves the feed to a new aggregator the proxy starts a new "phase" and points at
it. Each aggregator emits AnswerUpdated(current, roundId, updatedAt) when it writes a new price, so
one HyperSync query over every aggregator the proxy has used returns the feed's whole history.

The aggregator list below is phaseAggregators(1..7) read from the proxy. Phase 2 never wrote a price.

Run:
    export ENVIO_API_TOKEN=...   # free token: https://envio.dev/app/api-tokens
    python3 script.py                    # everything up to the chain head
    python3 script.py --until 2026-12-16 # stop at 00:00 UTC on that day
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

PROXY = "0x5f4ec3df9cbd43714fe2740f5e3616155c5b8419"  # ETH/USD proxy apps read from
AGGREGATORS = {  # phase -> aggregator, from the proxy's phaseAggregators(phase)
    1: "0xf79d6afbb6da890132f9d7c355e3015f15f3406f",
    2: "0xb103ede8acd6f0c106b7a5772e9d24e34f5ebc2c",
    3: "0x00c7a37b03690fb9f41b5c5af8131735c7275446",
    4: "0xd3fcd40153e56110e6eeae13e12530e26c9cb4fd",
    5: "0x37bc7498f4ff12c19678ee8fe19d713b87f6a9e6",
    6: "0xe62b71cf983019bff55bc83b48601ce8419650cc",
    7: "0x7d4e742018fb52e48b08be73d041c18b21de6fb5",
}
PHASE_OF = {a: p for p, a in AGGREGATORS.items()}
ANSWER_UPDATED = "0x0559884fd3a460db3073b7fc896cc77986f16e378210ded43186175bf646fc5f"  # AnswerUpdated(int256 indexed current, uint256 indexed roundId, uint256 updatedAt)
START_BLOCK = 9_000_000  # before the first aggregator's first price

until = None
if "--until" in sys.argv:
    day = sys.argv[sys.argv.index("--until") + 1]
    until = int(dt.datetime.fromisoformat(day).replace(tzinfo=dt.timezone.utc).timestamp())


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
# Older aggregators emitted AnswerUpdated more than once per round as oracle answers came in,
# so keep one price per (phase, round): the round's first update.
rounds = {}
start = START_BLOCK
while start < top:
    res = call("/query", {
        "from_block": start, "to_block": top,
        "logs": [{"address": list(AGGREGATORS.values()), "topics": [[ANSWER_UPDATED]]}],
        "field_selection": {"log": ["address", "topic0", "topic2", "data"]}})
    for batch in res["data"]:
        for log in batch.get("logs") or []:
            phase = PHASE_OF.get(log["address"].lower())
            if phase is None or log["topic0"] != ANSWER_UPDATED:
                continue
            updated_at = int(log["data"][2:66], 16)
            if until and updated_at >= until:
                continue
            rounds.setdefault((phase, int(log["topic2"], 16)), updated_at)
    start = res["next_block"]


def day(ts):
    return dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime("%Y-%m-%d")


per_phase = Counter(p for p, _ in rounds)
print(f"{len(rounds):,} ETH/USD prices written by the aggregators behind {PROXY}\n")
print("Phase  Aggregator                                   Prices   First        Last")
for phase, agg in AGGREGATORS.items():
    stamps = [t for (p, _), t in rounds.items() if p == phase]
    span = f"{day(min(stamps))}   {day(max(stamps))}" if stamps else "never wrote a price"
    print(f"  {phase}    {agg}  {per_phase[phase]:>7,}   {span}")

latest_phase = max(p for p, _ in rounds)
latest_round = max(r for p, r in rounds if p == latest_phase)
print(f"\nLatest proxy round ID {(latest_phase << 64) | latest_round} = phase {latest_phase} << 64 | round {latest_round}")

print("\nPrices written per year")
for year, n in sorted(Counter(day(t)[:4] for t in rounds.values()).items()):
    print(f"  {year}  {n:>6,}")
