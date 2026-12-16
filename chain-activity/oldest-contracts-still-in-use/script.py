# Find the oldest contracts on a chain that are still in use, with Envio HyperSync.
# Step 1 lists every contract deployed in the chain's first blocks (transactions that created a contract).
# Step 2 counts the transactions sent to each of them, and the events they emitted, in a recent window.
# Step 3 (Gnosis only) sums the DAI the xDai bridge moved in that window.
# Python 3.9+ standard library only. Set ENVIO_API_TOKEN first.
# Usage: python3 script.py                     Gnosis, first 3M blocks, 14 Nov to 14 Dec 2026 (UTC)
#        CHAIN=avalanche EARLY_BLOCKS=1500000 python3 script.py
#        FROM_TS=1794614400 TO_TS=1797206400 python3 script.py
import datetime
import json
import os
import sys
import time
import urllib.request
from collections import defaultdict

TOKEN = os.environ.get("ENVIO_API_TOKEN")
if not TOKEN:
    sys.exit("Set ENVIO_API_TOKEN (get one at https://envio.dev/app/api-tokens)")

CHAIN = os.environ.get("CHAIN", "gnosis")  # any HyperSync network name, e.g. avalanche, polygon, arbitrum
EARLY_BLOCKS = int(os.environ.get("EARLY_BLOCKS", "3000000"))
FROM_TS = int(os.environ.get("FROM_TS", "1794614400"))  # 14 Nov 2026 00:00 UTC
TO_TS = int(os.environ.get("TO_TS", "1797206400"))  # 14 Dec 2026 00:00 UTC, not included

URL = f"https://{CHAIN}.hypersync.xyz"
HEADERS = {"Authorization": "Bearer " + TOKEN, "Content-Type": "application/json"}

# xDai bridge on Gnosis (home side of the DAI bridge) and the two events that move DAI
XDAI_BRIDGE = "0x7301cfa0e1756b71869e93d4e4dca5c7d0eb0aa6"
AFFIRMATION_COMPLETED = "0x6fc115a803b8703117d9a3956c5a15401cb42401f91630f015eb6b043fa76253"  # DAI in from Ethereum
USER_REQUEST_FOR_SIGNATURE = "0xe1e0bc4a1db39a361e3589cae613d7b4862e1f9114dd3ff12ff45be395046968"  # DAI out to Ethereum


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


def stream(body, start, end):
    """Yield every page of a query from start to end (end not included)."""
    block = start
    while block < end:
        r = post({**body, "from_block": block, "to_block": end})
        yield r
        if r["next_block"] <= block:
            break
        block = r["next_block"]


def block_time(b):
    r = post({"from_block": b, "to_block": b + 1, "include_all_blocks": True,
              "field_selection": {"block": ["number", "timestamp"]}})
    return num(r["data"][0]["blocks"][0]["timestamp"])


def first_block_at(ts):
    """First block with a timestamp at or after ts, by binary search over block headers."""
    height = json.load(urllib.request.urlopen(urllib.request.Request(URL + "/height", headers=HEADERS), timeout=30))["height"]
    lo, hi = 0, height
    while lo < hi:
        mid = (lo + hi) // 2
        if block_time(mid) < ts:
            lo = mid + 1
        else:
            hi = mid
    return lo


def day(ts):
    return datetime.datetime.fromtimestamp(ts, datetime.timezone.utc).strftime("%d %b %Y %H:%M UTC")


# 1. Every contract created by a transaction in the chain's first blocks
born = {}
for r in stream({"transactions": [{}], "field_selection": {
        "transaction": ["block_number", "contract_address"]}}, 0, EARLY_BLOCKS):
    for page in r["data"]:
        for tx in page["transactions"]:
            if tx.get("contract_address"):
                born.setdefault(tx["contract_address"].lower(), num(tx["block_number"]))
print(f"{CHAIN}: {len(born):,} contracts created in the first {EARLY_BLOCKS:,} blocks")

# 2. Transactions sent to them and events they emitted in the window
start, end = first_block_at(FROM_TS), first_block_at(TO_TS)
txs, senders, events = defaultdict(int), defaultdict(set), defaultdict(int)
addrs = sorted(born)
for i in range(0, len(addrs), 200):
    chunk = addrs[i:i + 200]
    body = {"transactions": [{"to": chunk}], "logs": [{"address": chunk}],
            "field_selection": {"transaction": ["from", "to"], "log": ["address"]}}
    for r in stream(body, start, end):
        for page in r["data"]:
            for tx in page.get("transactions", []):
                to = (tx.get("to") or "").lower()
                if to in born:  # keep only rows that match our filter
                    txs[to] += 1
                    senders[to].add(tx["from"].lower())
            for log in page.get("logs", []):
                if log["address"].lower() in born:
                    events[log["address"].lower()] += 1

alive = sorted(set(txs) | set(events), key=lambda a: born[a])
print(f"Window {day(FROM_TS)} to {day(TO_TS)}, blocks {start:,} to {end - 1:,}")
print(f"{len(alive)} of them were still in use\n")
print(f"{'contract':<44} {'created in block':>16} {'txs':>8} {'senders':>8} {'events':>10}")
for a in alive:
    print(f"{a:<44} {born[a]:>16,} {txs[a]:>8,} {len(senders[a]):>8,} {events[a]:>10,}")
if alive:
    first = alive[0]
    print(f"\nOldest still in use: {first}, created in block {born[first]:,} ({day(block_time(born[first]))})")

# 3. On Gnosis, how much DAI the xDai bridge moved in the window
if CHAIN == "gnosis":
    moved = {AFFIRMATION_COMPLETED: [0, 0], USER_REQUEST_FOR_SIGNATURE: [0, 0]}
    body = {"logs": [{"address": [XDAI_BRIDGE], "topics": [list(moved)]}],
            "field_selection": {"log": ["address", "topic0", "data"]}}
    for r in stream(body, start, end):
        for page in r["data"]:
            for log in page["logs"]:
                if log["address"].lower() == XDAI_BRIDGE and log["topic0"] in moved:
                    moved[log["topic0"]][0] += 1
                    moved[log["topic0"]][1] += int(log["data"][66:130], 16)  # second word is the amount
    (n_in, v_in), (n_out, v_out) = moved[AFFIRMATION_COMPLETED], moved[USER_REQUEST_FOR_SIGNATURE]
    print(f"\nxDai bridge in the window")
    print(f"  DAI in from Ethereum   {n_in:>5,} transfers  {v_in / 1e18:>16,.2f} DAI")
    print(f"  DAI out to Ethereum    {n_out:>5,} transfers  {v_out / 1e18:>16,.2f} DAI")
    print(f"  Both ways              {n_in + n_out:>5,} transfers  {(v_in + v_out) / 1e18:>16,.2f} DAI")
