"""Every ether.fi Cash card payment on Optimism in 2026, from the Spend event, with Envio HyperSync.

ether.fi Cash settles each card payment onchain on OP Mainnet. Its CashModule calls
the CashEventEmitter, which emits one Spend event per payment with the cardholder's
safe, the payment id, the card issuer (bin sponsor) and the total USD amount.
This script streams every Spend event from the first one (3 Apr 2026) to the latest
block, or to an end block you give it, and prints the totals, the month by month
picture and the busiest days. It keeps memory small, so it runs on a laptop.

Usage:  ENVIO_API_TOKEN=... python3 script.py [END_BLOCK]
"""
import collections, datetime, json, os, sys, time, urllib.request

TOKEN = os.environ.get("ENVIO_API_TOKEN") or sys.exit("Set ENVIO_API_TOKEN (get one at https://envio.dev/app/api-tokens)")
HS = "https://optimism.hypersync.xyz"
# ether.fi Cash v3 on Optimism (ether.fi Deployed Contracts page, repo etherfi-protocol/cash-v3)
EMITTER = "0x380b2e96799405be6e3d965f4044099891881acb"  # CashEventEmitter
# Spend(address indexed safe, bytes32 indexed txId, BinSponsor indexed binSponsor,
#       address[] tokens, uint256[] amounts, uint256[] amountInUsd, uint256 totalUsdAmt, Mode mode)
SPEND = "0x244f4cc0665ad7ee4709aa59b30d3ea581cecde1b0430a3f23a5dc609d4890fc"
SPONSORS = ["Reap", "Rain", "PIX", "CardOrder"]  # enum BinSponsor in ICashModule.sol; Reap and Rain are the card issuers
FIRST_BLOCK = 149_789_000  # just before the first Spend event, block 149,789,063 on 3 Apr 2026


def call(path, body=None):
    for attempt in range(30):
        try:
            req = urllib.request.Request(HS + path, json.dumps(body).encode() if body else None,
                                         {"Authorization": "Bearer " + TOKEN, "Content-Type": "application/json"})
            return json.load(urllib.request.urlopen(req, timeout=180))
        except Exception:  # rate limits and timeouts: wait and try again
            time.sleep(min(30, 3 * (attempt + 1)))
    sys.exit("HyperSync request failed")


def word(data, i):
    return int(data[2 + 64 * i: 2 + 64 * (i + 1)], 16)


end = int(sys.argv[1]) if len(sys.argv) > 1 else call("/height")["height"]
body = {"from_block": FIRST_BLOCK, "to_block": end,
        "logs": [{"address": [EMITTER], "topics": [[SPEND]]}],
        "field_selection": {"log": ["address", "topic0", "topic1", "topic2", "topic3", "data", "block_number"],
                            "block": ["number", "timestamp"]}}
day_n, day_usd, day_safes = collections.Counter(), collections.Counter(), collections.defaultdict(set)
safes, cents, issuers = set(), collections.Counter(), collections.Counter()
seen_today, seen_yesterday, today = set(), set(), None
ts = {}
while True:
    res = call("/query", body)
    for batch in res["data"]:
        for blk in batch.get("blocks") or []:
            t = blk["timestamp"]
            ts[blk["number"]] = int(t, 16) if isinstance(t, str) else t
        for log in batch.get("logs") or []:
            # default join only; keep exactly the contract and event we asked for
            if log["address"].lower() != EMITTER or log["topic0"] != SPEND:
                continue
            day = datetime.datetime.fromtimestamp(ts[log["block_number"]], datetime.timezone.utc).date()
            if day != today:
                seen_yesterday, seen_today, today = seen_today, set(), day
            pid = log["topic2"]
            if pid in seen_today or pid in seen_yesterday:  # count each payment id once
                continue
            seen_today.add(pid)
            issuer = SPONSORS[int(log["topic3"], 16)]
            issuers[issuer] += 1
            if issuer not in ("Reap", "Rain"):  # PIX is Brazil's Pix rail, CardOrder is ordering a card
                continue
            usd = word(log["data"], 3)  # totalUsdAmt, 6 decimals
            safe = log["topic1"][-40:]
            day_n[day] += 1; day_usd[day] += usd; day_safes[day].add(safe)
            safes.add(safe); cents[min(usd // 10_000, 100_000)] += 1
    ts = {}
    if res["next_block"] >= end:
        break
    body["from_block"] = res["next_block"]

total = sum(day_n.values())
running, median = 0, None
for c in sorted(cents):
    running += cents[c]
    if running >= total / 2:
        median = c / 100
        break
print(f"ether.fi Cash card payments on Optimism, {min(day_n)} to {max(day_n)} (up to block {end:,})")
print(f"Card payments  {total:,}")
print(f"Spent          ${sum(day_usd.values()) / 1e6:,.0f}")
print(f"Cardholders    {len(safes):,} safes that paid at least once")
print(f"Median payment ${median:,.2f}   under $100: {100 * sum(v for c, v in cents.items() if c < 10_000) / total:.1f}%")
print("Spend events by issuer:", dict(issuers))
print("\nmonth      payments          spent   busiest day")
months = collections.defaultdict(list)
for d in day_n:
    months[d.strftime("%Y-%m")].append(d)
for m in sorted(months):
    n = sum(day_n[d] for d in months[m]); usd = sum(day_usd[d] for d in months[m]) / 1e6
    top = max(months[m], key=lambda d: day_n[d])
    print(f"{m}  {n:>10,}  ${usd:>12,.0f}   {top} ({day_n[top]:,})")
print("\nbusiest days by payments")
for d in sorted(day_n, key=lambda d: -day_n[d])[:5]:
    print(f"  {d}  {day_n[d]:>7,} payments  {len(day_safes[d]):>7,} cardholders  ${day_usd[d] / 1e6:>12,.0f}")
