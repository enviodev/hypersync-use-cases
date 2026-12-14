# ether.fi card payments on Optimism in 2026

From the first card payment on OP Mainnet (3 Apr 2026) to block 160,829,540 (14 Dec 2026), **ether.fi cardholders made 11.48M card payments worth $896.8M, from 93,354 cardholders**.

- Every full month since May had more payments and more dollars than the month before it.
- The four busiest days were 1 Dec (77,238 payments), 30 Nov, 27 Nov (Black Friday) and 28 Nov.
- The median payment was $11.28, and 89.9% of payments were under $100.
- 25,517 cardholders paid with the card 100 times or more.

| Month | Card payments | Spent | Busiest day |
|---|---|---|---|
| Apr (from the 3rd) | 640,200 | $50.1M | 10 Apr (35,158) |
| May | 961,044 | $78.4M | 23 May (34,170) |
| Jun | 1,012,740 | $81.5M | 27 Jun (36,680) |
| Jul | 1,171,295 | $97.6M | 31 Jul (48,193) |
| Aug | 1,426,347 | $106.9M | 14 Aug (51,596) |
| Sep | 1,568,429 | $126.5M | 30 Sep (61,241) |
| Oct | 1,834,853 | $139.3M | 31 Oct (66,545) |
| Nov | 1,965,969 | $145.6M | 30 Nov (76,581) |
| Dec (1st to 14th) | 901,451 | $70.8M | 1 Dec (77,238) |

## Why it's interesting

ether.fi Cash records every card payment onchain, one `Spend` event per payment. So a year of real-world card spending, payment by payment, is one HyperSync query away. If you're building a crypto card, a spending dashboard or a rewards program, the same query gives you daily payments, dollars and active cardholders without running a node or an indexer.

## What it pulls

`Spend` logs from ether.fi's `CashEventEmitter` [`0x380B2e96799405be6e3D965f4044099891881acB`](https://optimistic.etherscan.io/address/0x380B2e96799405be6e3D965f4044099891881acB) on OP Mainnet, joined to each block's timestamp.

- The event is `Spend(address indexed safe, bytes32 indexed txId, BinSponsor indexed binSponsor, address[] tokens, uint256[] amounts, uint256[] amountInUsd, uint256 totalUsdAmt, Mode mode)` from ether.fi's [cash-v3](https://github.com/etherfi-protocol/cash-v3) repo.
- Card payments are the `Reap` and `Rain` issuers from the `BinSponsor` enum. `PIX` (Brazil's Pix rail) and `CardOrder` are printed in the issuer breakdown and left out of card payments.
- Each `txId` is counted once. A cardholder is one ether.fi safe, the `safe` topic on the event.
- Dollar amounts are the event's own `totalUsdAmt` (6 decimals), so there's no outside price feed.
- Card spending moved onto Optimism in 2026 and the first `Spend` event is at block 149,789,063 on 3 Apr 2026, so card payments made before that, on other chains, aren't in these numbers.

Every number comes from HyperSync.

## Run it

You need Python 3.9 or newer and a free API token from [envio.dev/app/api-tokens](https://envio.dev/app/api-tokens). There's nothing else to install.

```bash
export ENVIO_API_TOKEN=your-token
python3 script.py              # every card payment up to the latest block
python3 script.py 160829540    # stop at the block used above
```

The whole history is about 11.6M `Spend` events. It streams them page by page and keeps only daily totals in memory, so it runs on a laptop, but expect it to take around an hour.

## Change it

- **A different window.** Set `FIRST_BLOCK` to a later block and pass an end block.
- **One issuer.** Change the `("Reap", "Rain")` check to keep only the issuer you want.
- **What people paid with.** The event also carries the `tokens` and `amounts` arrays, so you can split spending by the token that settled it.

## Check the numbers

- **Over RPC, as the comparison.** `eth_getLogs` on `https://mainnet.optimism.io` for the emitter and the `Spend` topic, Reap and Rain only, returned 617 payments and $33,774.89 for blocks 152,000,000 to 152,000,900, and 1,527 payments and $117,729.21 for blocks 158,500,000 to 158,500,900. HyperSync returned the same counts and sums for both ranges.
- **Against a published figure.** Paymentscan reported $123.7M across 1.5M transactions for ether.fi in September 2026. This script gives $126.5M and 1.57M card payments for September (UTC days, Reap and Rain only).
- **Single payments.** Open any transaction on [Optimistic Etherscan](https://optimistic.etherscan.io) and compare the decoded `Spend` event with the script.

## Build your own with an AI agent

Paste this into Claude Code, Cursor or any coding agent.

```text
Read script.py and README.md in this folder. It uses HyperSync
(https://docs.envio.dev/docs/HyperSync/overview) on Optimism to read every
Spend event from ether.fi's CashEventEmitter
0x380B2e96799405be6e3D965f4044099891881acB and turns it into card payments,
dollars and cardholders per day. Change it to <what you want, for example:
split spending by the token that settled each payment>, keep it standard
library Python, and print a short table.
```

To keep this running as a live API instead of a one-off pull, scaffold a HyperIndex project with `pnpx envio init`. It adds Envio's agent skills to the project's `.claude/skills/` folder, so your agent has the docs in context ([Quickstart with AI](https://docs.envio.dev/docs/HyperIndex/quickstart-with-ai)).

## Links

- [HyperSync overview](https://docs.envio.dev/docs/HyperSync/overview)
- [HyperSync supported networks](https://docs.envio.dev/docs/HyperSync/hypersync-supported-networks)
- [ether.fi cash-v3 contracts](https://github.com/etherfi-protocol/cash-v3)
- [Optimism docs](https://docs.optimism.io)
- [The weekly version of this use case](../../etherfi-cash-card-payments)
- [Envio Discord](https://discord.gg/envio)
