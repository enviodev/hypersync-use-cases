"""Ethereum blobs per block, month by month, since blobs went live (Dencun), with Envio HyperSync.

Reads every block header's blob_gas_used from HyperSync. Each blob uses 131,072 blob gas, so
blob_gas_used / 131,072 is the number of blobs in that block. Prints the average and the most
blobs seen in a single block for each month (UTC).

Run:  ENVIO_API_TOKEN=... python3 script.py [to_block]
Python 3.9+ standard library only. Uses 4 worker processes.
"""
import collections, datetime, json, os, sys, time, urllib.request
from multiprocessing import Pool

TOKEN = os.environ.get("ENVIO_API_TOKEN") or sys.exit("Set ENVIO_API_TOKEN (get one at https://envio.dev/app/api-tokens)")
URL = "https://eth.hypersync.xyz"
DENCUN = 19_426_587  # first block with blobs, 13 Mar 2024
BLOB_GAS = 131_072   # blob gas per blob


def call(path, body=None):
    for attempt in range(8):
        try:
            req = urllib.request.Request(URL + path, json.dumps(body).encode() if body else None,
                                         {"Authorization": "Bearer " + TOKEN, "Content-Type": "application/json"})
            return json.load(urllib.request.urlopen(req, timeout=300))
        except Exception:
            time.sleep(3 * (attempt + 1))
    sys.exit("HyperSync request kept failing")


def pull(rng):
    """Blobs per month (sum, blocks, max) for one block range."""
    start, end = rng
    out = collections.defaultdict(lambda: [0, 0, 0])
    b = start
    while b < end:
        r = call("/query", {"from_block": b, "to_block": end, "include_all_blocks": True,
                            "field_selection": {"block": ["number", "timestamp", "blob_gas_used"]}})
        for d in r["data"]:
            for x in d.get("blocks") or []:
                ts = x["timestamp"] if isinstance(x["timestamp"], int) else int(x["timestamp"], 16)
                bg = x.get("blob_gas_used") or 0
                blobs = (bg if isinstance(bg, int) else int(bg, 16)) // BLOB_GAS
                m = datetime.datetime.fromtimestamp(ts, datetime.timezone.utc).strftime("%Y-%m")
                out[m][0] += blobs; out[m][1] += 1; out[m][2] = max(out[m][2], blobs)
        if r["next_block"] <= b:
            break
        b = r["next_block"]
    return dict(out)


if __name__ == "__main__":
    to_block = int(sys.argv[1]) if len(sys.argv) > 1 else call("/height")["height"]
    step = (to_block - DENCUN) // 64 + 1
    ranges = [(s, min(s + step, to_block)) for s in range(DENCUN, to_block, step)]
    months = collections.defaultdict(lambda: [0, 0, 0])
    with Pool(4) as pool:
        for part in pool.imap_unordered(pull, ranges):
            for m, (s, n, mx) in part.items():
                months[m][0] += s; months[m][1] += n; months[m][2] = max(months[m][2], mx)
    print(f"Ethereum blocks {DENCUN:,} to {to_block:,}\n")
    print("month     blobs/block  max in a block  blocks")
    best = max(months, key=lambda m: months[m][0] / months[m][1])
    for m in sorted(months):
        s, n, mx = months[m]
        print(f"{m}   {s / n:10.2f}  {mx:14d}  {n:7,}" + ("  <- best month" if m == best else ""))
