"""How old is the market maker's price when a Metric swap trades on Base?

Metric pools read prices that market makers write into a shared oracle
(CompressedOracleV1). Each write emits FeedUpdated(feedId). This joins every
Swap on Metric's Base pools to the last FeedUpdated of that pool's own feed(s)
at or before the swap, and reports the age in blocks.

Usage:
  export ENVIO_API_TOKEN=your-token
  python3 script.py                          # the last 432,000 blocks (about 24 hours)
  python3 script.py 68226122 68658122        # the window in the README
"""
import bisect, collections, json, os, sys, time, urllib.request

URL = "https://8453.hypersync.xyz"
TOKEN = os.environ["ENVIO_API_TOKEN"]
ORACLE = "0xe844701934d9c6085b292e428f41b911cc0b3872"
FEED_UPDATED = "0x29e088dffd7bf6815d088137a59f364d6747163baa7ff4bc47f316a1ad1b9586"
SWAP = "0x9734819749a91fc3be03ea83205f924ee08479bd3f0da48efc91d94d050cac1e"
BLOCK_TIME = 0.2

# Each pool's feed(s), found by tracing swaps on each pool (the pool's price
# provider calls getOracleData(feedId) on the oracle). Tokenised stock pools
# read two feeds; a swap's age is the older of the two.
F = "0x8dfdc825dd0453e7c80b1c1d32ae910e35d6efe9" + "0" * 16
POOLS = {
    "0xe0ed70e10b408a641059eb4808060023aea43766": ("WETH/cbBTC", [F + "21050a00"]),
    "0xff72ee7c432c2b2f3d2762752362a29e7f5a338e": ("WETH/USDC", [F + "21050000"]),
    "0xe7a490d18f32a6558cef81a9e663a69a29ce51b4": ("cbBTC/USDC", [F + "21050001"]),
    "0x702b3bbd5db2b02e6c457d420b61fad9edf3c321": ("VVV/USDC", [F + "21054201"]),
    "0x5346045ce7e8e00f783552386c9d74d8dbaf7371": ("EURC/USDC", [F + "21050003"]),
    "0xf0bd04c4a57fe9d70a3e2edd5b7fc73529fbd729": ("ANTc/USDC", [F + "21055800", F + "21055801"]),
    "0x58e196aefb02dece236530bae86ad79e2408d60c": ("NVDAc/USDC", [F + "21055400", F + "21055401"]),
    "0xd48258ac62cb068b2029fa043b5dfdc816d87049": ("AMZNc/USDC", [F + "21055600", F + "21055601"]),
    "0x184c479a2278b8387d5b915c0e2d3344ffcbd8c8": ("SPCXc/USDC", [F + "21055300", F + "21055301"]),
    "0xdf3a899221518d9a3c8da595c5a2b0c594608ffa": ("AAPLc/USDC", [F + "21055000", F + "21055001"]),
    "0xa622ab728915c52954a9ab8e1459acfbb2e4180a": ("METAc/USDC", [F + "21055100", F + "21055101"]),
    "0x9096f98301918d3b8c6d0f2dcf322c110eb88450": ("GOOGLc/USDC", [F + "21055200", F + "21055201"]),
    "0xdfe84e24765060a2437bf0d8ba223c9fa3921d00": ("WETH/USDC", ["0x0cbea9f31c4c8e16488dbcafe7f6a02e2774aecb" + "0" * 16 + "21050000"]),
}


def post(path, body=None):
    req = urllib.request.Request(URL + path, data=json.dumps(body).encode() if body else None,
                                 headers={"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"})
    for attempt in range(6):
        try:
            return json.load(urllib.request.urlopen(req, timeout=300))
        except Exception:
            if attempt == 5:
                raise
            time.sleep(3)


def logs(selection, fields, start, end):
    out, fb = [], start
    while fb < end:
        r = post("/query", {"from_block": fb, "to_block": end, "logs": selection, "field_selection": {"log": fields}})
        for b in r["data"]:
            out += b.get("logs", [])
        if r["next_block"] <= fb:
            break
        fb = r["next_block"]
    return out


def num(x):
    return int(x, 16) if isinstance(x, str) else x


def q(a, p):
    return a[min(len(a) - 1, int(len(a) * p))]


def main():
    if len(sys.argv) == 3:
        start, end = int(sys.argv[1]), int(sys.argv[2])
    else:
        end = post("/height")["height"]
        start = end - 432_000
    feeds = sorted({f for _, fs in POOLS.values() for f in fs})

    # Every price write for these feeds, with a buffer before the window so the first swaps have a prior write.
    writes = collections.defaultdict(list)
    for l in logs([{"address": [ORACLE], "topics": [[FEED_UPDATED], feeds]}],
                  ["block_number", "log_index", "topic1"], start - 50_000, end):
        writes[l["topic1"]].append((num(l["block_number"]), num(l["log_index"])))
    for k in writes:
        writes[k].sort()

    swaps = logs([{"address": list(POOLS), "topics": [[SWAP]]}], ["block_number", "log_index", "address"], start, end)
    ages, per_pool = [], collections.defaultdict(list)
    for l in swaps:
        pool, b, i = l["address"].lower(), num(l["block_number"]), num(l["log_index"])
        a = []
        for f in POOLS[pool][1]:
            w = writes.get(f, [])
            j = bisect.bisect_left(w, (b, i)) - 1
            a.append(None if j < 0 else b - w[j][0])
        if None in a:
            continue
        ages.append(max(a))
        per_pool[pool].append(max(a))

    def line(name, a):
        a = sorted(a)
        n = len(a)
        same = sum(x == 0 for x in a) / n
        w1 = sum(x <= 1 for x in a) / n
        print(f"{name:<14} {n:>7,} swaps  same block {same:6.1%}  same or previous {w1:6.1%}  "
              f"median {q(a, .5)} blocks ({q(a, .5) * BLOCK_TIME:.1f}s)  p90 {q(a, .9)} ({q(a, .9) * BLOCK_TIME:.1f}s)")

    print(f"Base blocks {start:,} to {end:,}\n")
    line("All pools", ages)
    for pool in sorted(per_pool, key=lambda p: -len(per_pool[p])):
        line(POOLS[pool][0], per_pool[pool])
    for f in [F + "21050000"]:
        n = sum(1 for b, _ in writes[f] if start <= b < end)
        print(f"\nWETH/USDC feed: {n:,} price writes in the window, one every {(end - start) * BLOCK_TIME / n * 1000:.0f}ms on average")


if __name__ == "__main__":
    main()
