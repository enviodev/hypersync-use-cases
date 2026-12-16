# SushiSwap's router from Arbitrum's first blocks

**SushiSwap's router went live in block 73 of Arbitrum One, on 30 May 2021, three months before Arbitrum opened to everyone. In the month from 14 Nov to 14 Dec 2026, 7,981 wallets swapped through it in 40,892 transactions across 237 pairs.** It sits with Wrapped Ether (block 55), Uniswap v3's position manager (block 173) and bridged USDC (block 2,609) among Arbitrum's earliest contracts that thousands of wallets still use.

| Contract | Created in block | Wallets that sent it a transaction, 14 Nov to 14 Dec 2026 |
| --- | ---: | ---: |
| Wrapped Ether | 55 | 15,849 |
| SushiSwap router | 73 | 8,030 |
| Uniswap v3 positions | 173 | 7,073 |
| Bridged USDC (USDC.e) | 2,609 | 7,012 |

## Why it's interesting

A Uniswap-v2-style router emits no events of its own, so a log query on the router's address finds nothing. Every pair it trades through emits `Swap(sender, amount0In, amount1In, amount0Out, amount1Out, to)`, and `sender` is whoever called the pair, which for a routed swap is the router. So one HyperSync query on the `Swap` topic with the router as the first indexed argument returns every swap it made, on every pair, including swaps where another contract called the router.

That gives 40,892 swap transactions, a few hundred more than the transactions sent straight to the router.

## What it pulls

All of it comes from HyperSync.

- The transaction that created the router, [`0x1b02da8cb0d097eb8d57a175b88c7d8b47997506`](https://arbiscan.io/address/0x1b02da8cb0d097eb8d57a175b88c7d8b47997506), to get its block.
- Every `Swap` log on Arbitrum One whose first topic after the signature is the router, from 14 Nov 2026 00:00 UTC up to 14 Dec 2026 00:00 UTC (blocks 524,005,791 to 533,081,165), joined to each transaction's `from` for the wallet count.

The table above also counts direct transactions to each contract (`to` filter, distinct `from`), from the same blocks.

One pair (SUPERIOR and USD₮0) made 12,577 of the 41,396 swaps, from 340 wallets that each made about 460 swaps. Leave those wallets out and over 7,600 wallets remain.

## Run it

You need Python 3 and a free API token from [envio.dev/app/api-tokens](https://envio.dev/app/api-tokens). There's nothing else to install.

```bash
export ENVIO_API_TOKEN=your-token
python3 script.py
```

It takes under a minute. Output from a run on 16 Dec 2026.

```
Router 0x1b02da8cb0d097eb8d57a175b88c7d8b47997506 created in block 73 (30 May 2021 18:49 UTC)
Window 14 Nov 2026 00:00 UTC to 14 Dec 2026 00:00 UTC, blocks 524,005,791 to 533,081,165
41,396 pair swaps in 40,892 transactions from 7,981 wallets, across 237 pairs
The 10 busiest wallets sent 11% of the transactions
```

## Change the window or chain

- **Another window.** Set `FROM_TS` and `TO_TS` as Unix timestamps in UTC.
- **Another router or chain.** Set `CHAIN` and `ROUTER`. Any router for a Uniswap-v2-style DEX works, because the pairs share the same `Swap` event. Check the router address in the DEX's own docs.
- **Volume.** Add `data` to the log fields and decode the four amounts to sum what went through each pair.

## Check the numbers

We read the same `Swap` logs with the router as the first topic over Arbitrum's public RPC (`arb1.arbitrum.io/rpc`) with `eth_getLogs` in 30,000-block chunks across the same blocks. It returned the same 41,396 logs in the same 40,892 transactions. For 150 of those transactions picked at random, `eth_getTransactionByHash` over the same RPC returned the same sender as HyperSync. The deployment receipt gives `contractAddress` 0x1b02...7506 in block 73, and the router's `factory()` returns SushiSwap's factory, 0xc35dadb65012ec5796536bd9864ed8773abc74c4. The per-contract wallet counts in the table come from HyperSync only.

## Build your own with an AI agent

Paste this into Claude Code, Cursor or any coding agent.

```text
Read script.py and README.md in this folder. It uses HyperSync
(https://docs.envio.dev/docs/HyperSync/overview) to find every swap a
Uniswap-v2-style router made, from the pairs' Swap events where the router
is the sender. My HyperSync token is in the ENVIO_API_TOKEN environment variable.

Change it to print swaps and wallets week by week since the router was
created, and the share of swaps that came from other contracts calling it.
Keep the standard library only.
```

The repo's `.claude/skills/` folder ships Envio's agent skills, so an agent working in a clone already knows the HyperSync query format.

## Links

- [HyperSync overview](https://docs.envio.dev/docs/HyperSync/overview)
- [HyperSync query reference](https://docs.envio.dev/docs/HyperSync/hypersync-query)
- [SushiSwap docs](https://docs.sushi.com)
- [Arbitrum docs](https://docs.arbitrum.io)
- [Envio Discord](https://discord.gg/envio)
