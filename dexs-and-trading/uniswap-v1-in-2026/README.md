# Uniswap v1 swaps in 2026

**Uniswap v1 went live on Ethereum in November 2018, and 2026 has been its busiest year since 2020.** From 1 January to 13 December 2026 there were 169,049 swaps through 455 v1 pools, already more than in any full year from 2021 to 2025, sent from 17,316 wallets. At the end of that window the 4,036 pools the v1 factory created held 810.80 ETH between them, the most in the DAI pool (149.26 ETH) and the Unisocks pool (141.44 ETH).

| Year | v1 swaps |
| --- | ---: |
| 2018 (from 2 Nov) | 5,842 |
| 2019 | 583,781 |
| 2020 | 1,799,803 |
| 2021 | 136,703 |
| 2022 | 39,315 |
| 2023 | 31,919 |
| 2024 | 54,415 |
| 2025 | 161,481 |
| 2026 (to 13 Dec) | 169,049 |

| Busiest v1 pools in 2026 | Swaps |
| --- | ---: |
| USDC | 33,441 |
| DAI | 29,203 |
| FUN | 22,040 |
| NMR | 10,063 |
| MKR | 10,010 |
| HEX | 6,518 |
| BAT | 4,726 |
| LRC | 4,101 |
| 447 more pools | 48,947 |

## Why it's interesting

Uniswap v1 has no admin and nothing that can switch it off, so any pool with liquidity still quotes a price, and routers still send trades to it. An indexer that starts at Uniswap v2 never sees these swaps.

Every v1 pool comes from one factory. `NewExchange(token, exchange)` on the factory lists all of them, one pool per token. Each pool emits `TokenPurchase` when ETH goes in and tokens come out, and `EthPurchase` the other way round. Every amount in those events is an indexed topic, so a pool's ETH balance is the running sum of its swaps plus `AddLiquidity` and `RemoveLiquidity`.

## What it pulls

All of it comes from HyperSync.

- Every `NewExchange` log from the Uniswap v1 factory on Ethereum, [`0xc0a47dFe034B400B47bDaD5FecDa2621de6c4d95`](https://etherscan.io/address/0xc0a47dFe034B400B47bDaD5FecDa2621de6c4d95), from its deployment block to the end of the window.
- Every `TokenPurchase` and `EthPurchase` log on Ethereum in the window, queried by event signature with no address filter, then kept only if it came from a v1 pool. Each swap's transaction sender and block timestamp come in the same query.
- Every `TokenPurchase`, `EthPurchase`, `AddLiquidity` and `RemoveLiquidity` log from all v1 pools since November 2018, summed per pool to get its ETH balance. The history is split into block ranges that run in parallel.

Wallets are counted by the transaction sender, so a trade that goes through a router counts the person or bot who sent it. Bots that rebalance prices between pools send a large share of the swaps.

## Run it

You need Python 3 and a free API token from [envio.dev/app/api-tokens](https://envio.dev/app/api-tokens). There's nothing else to install.

```bash
export ENVIO_API_TOKEN=your-token
python3 script.py
```

It reads about 3.2M events and takes a few minutes (longer with `BY_YEAR=1`). It also writes `pool_eth.json`, every pool with ETH in it and its token. Output from a run on 16 Dec 2026.

```
4,036 pools created by the Uniswap v1 factory
169,049 swaps in 455 v1 pools, sent by 17,316 wallets

Swaps by month
  2026-01  15,321
  2026-02  21,409
  2026-03  17,074
  2026-04  14,686
  2026-05   8,947
  2026-06  12,342
  2026-07  11,611
  2026-08  13,079
  2026-09  13,763
  2026-10  15,008
  2026-11  15,469
  2026-12  10,340

Busiest pools by token
  0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48  33,441
  0x6b175474e89094c44da98b954eedeac495271d0f  29,203
  0x419d0d8bdd9af5e606ae2232ed285aff190e711b  22,040
  0x1776e1f26f98b1a5df9cd347953a26dd3cb46671  10,063
  0x9f8f72aa9304c8b593d555f12ef6589cc3a579a2  10,010
  0x2b591e99afe9f32eaa6214f7b7629768c40eeb39   6,518
  0x0d8775f648430679a709e98d2b0cb6250d2887ef   4,726
  0xbbbbca6a901c926f240b89eacb641d8aec7aeafd   4,101
  0x744d70fdbe2ba4cf95131626614a1763df805b9e   3,563
  0x27054b13b1b798b345b591a4d22e6562d47ea75a   2,823

810.79 ETH in v1 pools at block 26,624,787, 46 pools hold 1 ETH or more

Pools holding the most ETH
  0x2a1530c4c41db0b0b2bb646cb5eb1a67b7158667  token 0x6b175474e89094c44da98b954eedeac495271d0f     149.26 ETH
  0x22d8432cc7aa4f8712a655fc4cdfb1baec29fca9  token 0x23b608675a2b2fb1890d3abbd85c5775c51691d5     141.44 ETH
  0xa2881a90bf33f03e7a3f803765cd2ed5c8928dfb  token 0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2      59.24 ETH
  0x2c4bd064b998838076fa341a83d007fc2fa50957  token 0x9f8f72aa9304c8b593d555f12ef6589cc3a579a2      54.74 ETH
  0x3b4167b4d86b696ef7710ee9306cd303786f0a0b  token 0x793e2602a8396468f3ce6e34c1b6c6fd6d985bad      52.38 ETH
  0x09cabec1ead1c0ba254b09efb3ee13841712be14  token 0x89d24a6b4ccb1b6faa2625fe562bdd9a23260359      49.72 ETH
  0x4740c758859d4651061cc9cdefdba92bdc3a845d  token 0x42456d7084eacf4083f1140d3229471bba2949a8      44.30 ETH
  0x97dec872013f6b5fb443861090ad931542878126  token 0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48      43.62 ETH
  0x2bf5a5ba29e60682fc56b2fcf9ce07bef4f6196f  token 0x1776e1f26f98b1a5df9cd347953a26dd3cb46671      18.56 ETH
  0x0fc809dd1475cd6056b6d36a832cb53bcb2e8786  token 0xbe15c4ebb73a67ddd94b83b237d2bdde5a5079ba      18.46 ETH
```

Run it with `BY_YEAR=1` to also count v1 swaps for every year since 2018 (the year table above).

```
v1 swaps by year
  2018      5,842
  2019    583,781
  2020  1,799,803
  2021    136,703
  2022     39,315
  2023     31,919
  2024     54,415
  2025    161,481
  2026    169,049
```

## Change the window or chain

- **Another window.** Change `SWAPS_FROM` and `SWAPS_TO` to the first block and the block after the last one you want. Set `SWAPS_TO` to the current head for live ETH balances.
- **One pool.** Swap the empty address filter in the swaps query for one pool address to get its full trade history.
- **Liquidity providers.** Keep `AddLiquidity` and `RemoveLiquidity` and group by the provider topic to see who still has liquidity in v1.

## Check the numbers

- **Swaps.** We ran the same `TokenPurchase` and `EthPurchase` filter through `eth_getLogs` on a public Ethereum RPC in 10,000-block chunks over the same window. It returned the same 169,049 swaps, the same 455 pools and the same count per pool.
- **Years.** The same `eth_getLogs` check over each year's blocks returned 161,481 swaps for 2025, 136,703 for 2021 and 31,919 for 2023, matching HyperSync.
- **ETH.** We called `eth_getBalance` for all 4,036 pools at block 26,624,786 on a public Ethereum RPC. The total was 810.80 ETH. 4,035 pools matched the event sum to the wei, and one held 0.01 ETH more, sent to it without a swap.
- **Factory.** The factory address is in the Uniswap v1 guide in [Uniswap's docs repo](https://github.com/Uniswap/docs/blob/main/archive/docs/contracts/v1/guides/01-connect-to-uniswap.md), and its `tokenCount()` returns 4,036.

## Build your own with an AI agent

Paste this into Claude Code, Cursor or any coding agent.

```text
Read script.py and README.md in this folder. It uses HyperSync
(https://docs.envio.dev/docs/HyperSync/overview) to find every Uniswap v1
pool from the factory's NewExchange events, count their swaps in a window
and sum each pool's ETH from its swap and liquidity events. My HyperSync
token is in the ENVIO_API_TOKEN environment variable.

Change it to count v1 swaps for every year since 2018 and print, for each
year, the number of pools that traded and the busiest pool. Keep the
standard library only.
```

The repo's `.claude/skills/` folder includes Envio's agent skills, so an agent working in a clone already knows the HyperSync query format.

## Links

- [HyperSync overview](https://docs.envio.dev/docs/HyperSync/overview)
- [HyperSync query reference](https://docs.envio.dev/docs/HyperSync/hypersync-query)
- [Uniswap v1 contracts](https://github.com/Uniswap/v1-contracts)
- [Uniswap docs](https://docs.uniswap.org)
- [Envio Discord](https://discord.gg/envio)
