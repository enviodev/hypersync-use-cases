# USDC transfers sent by signature, chain by chain: every EIP-3009 transferWithAuthorization /
# receiveWithAuthorization on Circle's native USDC across 20 chains in a time window, with
# Envio HyperSync. Prints the count and the dollars for each chain, then who submitted the
# most transfers and which addresses received the most dollars.
# Python 3 standard library only. Set ENVIO_API_TOKEN first.
#
#   python script.py                        # last 24 hours
#   python script.py 24 2026-12-10T17:00    # 24 hours ending at a UTC time
import collections
import concurrent.futures
import datetime
import json
import os
import sys
import time
import urllib.error
import urllib.request

# Chain id and native USDC address, from developers.circle.com/stablecoins/usdc-contract-addresses
CHAINS = {
    "Ethereum": (1, "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48"),
    "Base": (8453, "0x833589fcd6edb6e08f4c7c32d4f71b54bda02913"),
    "Arbitrum": (42161, "0xaf88d065e77c8cc2239327c5edb3a432268e5831"),
    "Optimism": (10, "0x0b2c639c533813f4aa9d7837caf62653d097ff85"),
    "Polygon": (137, "0x3c499c542cef5e3811e1192ce70d8cc03d5c3359"),
    "Avalanche": (43114, "0xb97ef9ef8734c71904d8002f8b6bc66dd9c48a6e"),
    "Unichain": (130, "0x078d782b760474a361dda0af3839290b0ef57ad6"),
    "Linea": (59144, "0x176211869ca2b568f2a7d4ee941e073a821ee1ff"),
    "Sonic": (146, "0x29219dd400f2bf60e5a23d13be72b486d4038894"),
    "World Chain": (480, "0x79a02482a880bce3f13e09da970dc34db4cd24d1"),
    "ZKsync": (324, "0x1d17cbcf0d6d143135ae902365d2e5e2a16538d4"),
    "Celo": (42220, "0xceba9300f2b948710d2653dd7b07f33a8b32118c"),
    "Sei": (1329, "0xe15fc38f6d8c56af07bbcbe3baf5708a2bf42392"),
    "HyperEVM": (999, "0xb88339cb7199b77e23db6e890353e22632ba630f"),
    "Monad": (143, "0x754704bc059f8c67012fed69bc8a327a5aafb603"),
    "Ink": (57073, "0x2d270e6886d130d724215a266106e6832161eaed"),
    "Plasma": (9745, "0x2d661c89d812261039af9764eceaaee884f5f67f"),
    "Plume": (98866, "0x222365ef19f7947e5484218551b56bb3965aa7af"),
    "X Layer": (196, "0xb6ceceab302e2e4948951ee7843fc24e92933061"),
    "Morph": (2818, "0xcfb1186f4e93d60e60a8bdd997427d1f33bc372b"),
}
AUTH_USED = "0x98de503528ee59b575ef0c0a2576a82497bfc029a5685b209e9ec333479b10a5"  # AuthorizationUsed(address,bytes32)
TRANSFER = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
TOKEN = os.environ.get("ENVIO_API_TOKEN")
if not TOKEN:
    sys.exit("Set ENVIO_API_TOKEN (get one at https://envio.dev/app/api-tokens)")
HOURS = int(sys.argv[1]) if len(sys.argv) > 1 else 24
END = (int(datetime.datetime.fromisoformat(sys.argv[2]).replace(tzinfo=datetime.timezone.utc).timestamp())
       if len(sys.argv) > 2 else int(time.time()) - 300)
START = END - HOURS * 3600


def num(v):
    return int(v, 16) if isinstance(v, str) else v


def pull(name):
    chain_id, usdc = CHAINS[name]
    url = f"https://{chain_id}.hypersync.xyz"

    def post(path, body=None):
        for attempt in range(8):
            try:
                req = urllib.request.Request(url + path, json.dumps(body).encode() if body else None,
                                             {"Content-Type": "application/json", "Authorization": f"Bearer {TOKEN}"})
                with urllib.request.urlopen(req, timeout=300) as r:
                    return json.loads(r.read())
            except urllib.error.HTTPError as e:
                if e.code not in (429, 500, 502, 503, 504):
                    raise
                time.sleep(5 * (attempt + 1))

    def block_time(b):
        d = post("/query", {"from_block": b, "to_block": b + 1, "include_all_blocks": True,
                            "field_selection": {"block": ["number", "timestamp"]}})
        for x in d["data"]:
            for blk in x.get("blocks", []):
                return num(blk["timestamp"])

    def block_at(ts, hi):  # first block at or after a timestamp
        lo = 0
        while lo < hi:
            mid = (lo + hi) // 2
            if block_time(mid) < ts:
                lo = mid + 1
            else:
                hi = mid
        return lo

    height = post("/height")["height"] - 1
    start_block, end_block = block_at(START, height), block_at(END, height)

    # One query per chain. The filter matches AuthorizationUsed on USDC, and JoinAll brings back
    # every other log in those transactions, so the USDC Transfer that follows each one is here too.
    signed, moved, sender = {}, {}, {}
    block = start_block
    while block < end_block:
        d = post("/query", {
            "from_block": block, "to_block": end_block,
            "logs": [{"address": [usdc], "topics": [[AUTH_USED]]}],
            "join_mode": "JoinAll",
            "field_selection": {"log": ["transaction_hash", "log_index", "address", "topic0", "topic1", "topic2", "data"],
                                "transaction": ["hash", "from"]},
        })
        for x in d["data"]:
            for t in x.get("transactions", []):
                sender[t["hash"]] = (t.get("from") or "").lower()
            for log in x.get("logs", []):
                if log["address"].lower() != usdc:
                    continue
                key = (log["transaction_hash"], num(log["log_index"]))
                if log["topic0"] == AUTH_USED:
                    signed[key] = log["topic1"]
                elif log["topic0"] == TRANSFER:
                    moved[key] = (log["topic1"], "0x" + log["topic2"][-40:], num(log["data"]) / 1e6)
        if d["next_block"] <= block:
            break
        block = d["next_block"]

    # The amount is in the Transfer log right after AuthorizationUsed, sent from the signer.
    rows = []
    for (tx, i), signer in signed.items():
        nxt = moved.get((tx, i + 1))
        ok = nxt and nxt[0] == signer
        rows.append((name, sender.get(tx, ""), nxt[1] if ok else "", nxt[2] if ok else 0.0))
    return name, rows


with concurrent.futures.ThreadPoolExecutor(6) as pool:
    results = dict(pool.map(pull, CHAINS))

fmt = lambda t: datetime.datetime.fromtimestamp(t, datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
print(f"USDC transfers sent by signature, {fmt(START)} to {fmt(END)}")
print(f"{'Chain':<12}{'Transfers':>11}{'USDC moved':>18}")
for name, rows in sorted(results.items(), key=lambda kv: -len(kv[1])):
    print(f"{name:<12}{len(rows):>11,}{sum(r[3] for r in rows):>18,.2f}")
everything = [r for rows in results.values() for r in rows]
total_n, total_usd = len(everything), sum(r[3] for r in everything)
print(f"{'All chains':<12}{total_n:>11,}{total_usd:>18,.2f}")


def top(col, by_count, title):
    count, usd = collections.Counter(), collections.Counter()
    for r in everything:
        count[(r[0], r[col])] += 1
        usd[(r[0], r[col])] += r[3]
    print(title)
    for (chain, addr), _ in (count if by_count else usd).most_common(5):
        k = (chain, addr)
        print(f"  {chain:<10}{addr}  {count[k]:>9,} transfers ({count[k] / total_n:6.2%})  ${usd[k]:>15,.2f} ({usd[k] / total_usd:6.2%})")


top(1, True, "Accounts that submitted the most transfers")
top(2, False, "Addresses that received the most dollars")
