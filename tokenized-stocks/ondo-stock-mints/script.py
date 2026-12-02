# Ondo stock mints by New York day: every mint and burn of every Ondo stock and ETF token on Ethereum, BNB Chain,
# HyperEVM and Robinhood over seven New York days, with Envio HyperSync. Prints the value minted each day and hour.
# Python 3.9+ standard library only. Set ENVIO_API_TOKEN first.
import calendar
import collections
import concurrent.futures
import csv
import datetime
import io
import json
import os
import sys
import time
import urllib.request
from zoneinfo import ZoneInfo

TOKEN = os.environ.get("ENVIO_API_TOKEN")
if not TOKEN:
    sys.exit("Set ENVIO_API_TOKEN (get one at https://envio.dev/app/api-tokens)")

# Ondo's token sheet, linked from https://docs.ondo.finance/addresses (Ondo Stocks section)
SHEET = ("https://www.dropbox.com/scl/fi/qjfxyg748mx0dwi6up86d/EXTERNAL-Ondo-GM-Tokens-Ondo-GM-Tokens.csv"
         "?rlkey=n3no1w78wrah3umsl0nr9s77i&dl=1")
CHAINS = {  # chain id: (name, column in Ondo's sheet, LayerZero endpoint id)
    1: ("Ethereum", "Ethereum Deployed Address", 30101),
    56: ("BNB Chain", "BSC Deployed Address", 30102),
    999: ("HyperEVM", "HyperEVM Deployed Address", 30367),
    4663: ("Robinhood", "Robinhood Chain Deployed Address", 30416),
}
EID = {v[2]: v[0] for v in CHAINS.values()}
TRANSFER = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
ZERO = "0x" + "0" * 40
NY = ZoneInfo("America/New_York")
ZERO32 = "0x" + "0" * 64

# Seven New York days. Pass the first day (YYYY-MM-DD) or leave it out for the 7 days before today in New York.
first = datetime.date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else datetime.datetime.now(NY).date() - datetime.timedelta(days=7)
START = int(datetime.datetime.combine(first, datetime.time(), NY).timestamp())
END = int(datetime.datetime.combine(first + datetime.timedelta(days=7), datetime.time(), NY).timestamp())


def read_side(chain, tokens, a, b, side):
    """Every Transfer from the zero address (mint) or to it (burn) for the token contracts in blocks [a, b)."""
    topics = [[TRANSFER], [ZERO32]] if side == "mint" else [[TRANSFER], [], [ZERO32]]
    rows, blk = [], a
    while blk < b:
        r = hypersync(chain, "/query", {"from_block": blk, "to_block": b, "logs": [{"address": list(tokens), "topics": topics}],
                                        "field_selection": {"log": ["address", "topic0", "topic1", "topic2", "data", "block_number"],
                                                            "block": ["number", "timestamp"]}})
        ts = {bl["number"]: as_int(bl["timestamp"]) for d in r["data"] for bl in d.get("blocks") or []}
        for d in r["data"]:
            for l in d.get("logs") or []:
                if (l.get("address") or "").lower() not in tokens or l.get("topic0") != TRANSFER:
                    continue
                if (side == "mint" and l.get("topic1") != ZERO32) or (side == "burn" and l.get("topic2") != ZERO32):
                    continue
                rows.append((l["address"].lower(), int(l["data"] or "0x0", 16), ts[l["block_number"]]))
        if r["next_block"] <= blk:
            break
        blk = r["next_block"]
    return rows


def post(url, body=None, headers=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json", "User-Agent": "hypersync-recipe", **(headers or {})})
    for attempt in range(10):
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                return r.read()
        except Exception:
            time.sleep(3 * (attempt + 1))
    sys.exit("Request kept failing: " + url)


def hypersync(chain, path, body=None):
    return json.loads(post(f"https://{chain}.hypersync.xyz{path}", body, {"Authorization": "Bearer " + TOKEN}))


def as_int(v):
    return int(v, 16) if isinstance(v, str) else v


def block_at(chain, t, top):
    """First block with a timestamp at or after t."""
    lo, hi = 0, top
    while hi - lo > 1:
        mid = (lo + hi) // 2
        r = hypersync(chain, "/query", {"from_block": mid, "to_block": mid + 1, "include_all_blocks": True,
                                        "field_selection": {"block": ["number", "timestamp"]}})
        lo, hi = (mid, hi) if as_int(r["data"][0]["blocks"][0]["timestamp"]) < t else (lo, mid)
    return hi


def usd(n):
    return f"${n / 1e9:.2f}B" if n >= 1e9 else f"${n / 1e6:.1f}M" if n >= 1e6 else f"${n / 1e3:.1f}K" if n >= 1e3 else f"${n:.0f}"


# Ondo's stock and ETF tokens per chain, and today's price for each from CoinGecko (ids are in Ondo's sheet)
sheet = [r for r in csv.DictReader(io.StringIO(post(SHEET).decode("utf-8-sig"))) if r["Type"] in ("Stock", "ETF")]
ids = sorted({r["CoinGecko API ID"].strip() for r in sheet if r["CoinGecko API ID"].strip()})
price = {}
for i in range(0, len(ids), 100):
    got = json.loads(post("https://api.coingecko.com/api/v3/simple/price?vs_currencies=usd&ids=" + ",".join(ids[i:i + 100])))
    price.update({k: v.get("usd") or 0 for k, v in got.items()})
    time.sleep(3)
symbol, cg = {}, {}
for r in sheet:
    for chain, (_, col, _) in CHAINS.items():
        if r[col].strip():
            symbol[(chain, r[col].strip().lower())] = r["Symbol"]
            cg[(chain, r[col].strip().lower())] = r["CoinGecko API ID"].strip()

print(f"Ondo stock mints and burns, New York days {first} to {first + datetime.timedelta(days=6)}\n")
day_v, hour_v, out = collections.Counter(), collections.Counter(), {}
total = {"mint": 0.0, "burn": 0.0}
for chain, (name, col, eid) in CHAINS.items():
    tokens = {a for (c, a) in symbol if c == chain}
    top = hypersync(chain, "/height")["height"]
    a, b = block_at(chain, START, top), block_at(chain, END, top)
    for side in ("mint", "burn"):
        rows = read_side(chain, tokens, a, b, side)
        value = lambda r: r[1] / 1e18 * price.get(cg[(chain, r[0])], 0)  # every Ondo stock token has 18 decimals
        v = sum(value(r) for r in rows)
        total[side] += v
        out[f"{name} {side}"] = {"count": len(rows), "value": v, "tickers": len({r[0] for r in rows})}
        if side == "mint":
            for r in rows:
                t = datetime.datetime.fromtimestamp(r[2], NY)
                day_v[t.date().isoformat()] += value(r)
                hour_v[t.hour] += value(r)
        print(f"{name:10} {side}s {len(rows):>6,}  {usd(v):>8}")

print(f"\nMinted {usd(total['mint'])}, burned {usd(total['burn'])} at today's prices\n\nMinted per New York day")
for d in sorted(day_v):
    dd = datetime.date.fromisoformat(d)
    print(f"  {dd:%a} {d}  {usd(day_v[d]):>8}  {100 * day_v[d] / total['mint']:4.1f}%")
core = sum(hour_v[h] for h in range(9, 16))
print(f"\nMinted between 9:00 and 16:00 New York time: {usd(core)} ({100 * core / total['mint']:.0f}%)")
json.dump({"first": str(first), "chains": out, "by_day": sorted(day_v.items()), "by_hour": sorted(hour_v.items())},
          open("results.json", "w"), indent=1)
