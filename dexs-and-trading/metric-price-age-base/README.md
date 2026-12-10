# How old is the price when a Metric swap trades on Base

Metric is a DEX where market makers write their own prices onchain, into a shared oracle contract, and each pool reads its feed when someone swaps. This script joins every swap on Metric's Base pools to the last price write for that pool's feed, so you can see how fresh the price was at the moment of the trade.

In the 24 hours to 10 Dec 2026 17:00 UTC (Base blocks 68,226,122 to 68,658,122):

- **62,849 Metric swaps.** 37.8% traded in the same block as a fresh write of their own feed, and 68.4% on a price from the same block or the one before. The median age was 1 block (0.2s) and the 90th percentile 5 blocks (1.0s).
- **The ETH/USDC feed was written 411,948 times**, once every 210ms on average, a little slower than Base's 200ms blocks.

| Pool | Swaps | Same block | Same or previous block | Median age |
| --- | --- | --- | --- | --- |
| WETH/cbBTC | 22,177 | 45.3% | 74.3% | 1 block |
| WETH/USDC | 18,390 | 34.4% | 64.4% | 1 block |
| cbBTC/USDC | 13,829 | 35.1% | 66.8% | 1 block |
| VVV/USDC | 2,800 | 37.6% | 78.4% | 1 block |
| EURC/USDC | 1,061 | 66.7% | 86.2% | 0 blocks |
| 7 tokenised stock pools | 4,579 | 6% to 24% | 31% to 74% | 1 to 3 blocks |
| A second WETH/USDC pool | 13 | 7.7% | 61.5% | 1 block |
| All pools | 62,849 | 37.8% | 68.4% | 1 block |

## How it works

- `CompressedOracleV1` at `0xe844701934d9c6085b292e428f41b911cc0b3872` emits `FeedUpdated(bytes32 indexed feedId)` on every write.
- Each pool's feed was found by tracing swaps on that pool: its price provider calls `getOracleData(feedId)` on the oracle. That read is a view call with no event, so the mapping is listed in the script. Tokenised stock pools read two feeds, and the age is the older of the two.
- For each `Swap` log, the script finds the latest `FeedUpdated` for that feed at or before the swap (an earlier log index in the same block counts) and takes the difference in blocks.

It's two HyperSync queries, paged on `next_block`: one for the price writes, one for the swaps. Every number here comes from HyperSync, and 10 random swaps checked against a public Base RPC gave the same ages.

## Run it

You need Python 3 and a free API token from [envio.dev/app/api-tokens](https://envio.dev/app/api-tokens). There's nothing else to install.

```bash
export ENVIO_API_TOKEN=your-token
python3 script.py                       # the last 432,000 blocks, about 24 hours
python3 script.py 68226122 68658122     # the window above
```

Ages are counted in blocks and converted at Base's 200ms block time. A write counts as a fresh price even if the value didn't change.
