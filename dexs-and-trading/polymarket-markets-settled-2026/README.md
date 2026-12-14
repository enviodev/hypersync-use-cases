# Every Polymarket market settled in 2026

**Polymarket settled 6,263,293 markets on Polygon in 2026, against 248,859 in all of 2025**, about 25 times as many. That count runs from 1 Jan to 14 Dec 2026 and only covers Polymarket's original Conditional Tokens contract, so the full-year number is higher.

| Month | 2025 | 2026 |
| --- | ---: | ---: |
| Jan | 2,936 | 128,269 |
| Feb | 3,926 | 118,989 |
| Mar | 6,044 | 209,726 |
| Apr | 7,275 | 323,865 |
| May | 5,702 | 319,241 |
| Jun | 7,681 | 364,155 |
| Jul | 9,629 | 459,717 |
| Aug | 15,690 | 829,180 |
| Sep | 33,504 | 1,001,834 |
| Oct | 31,076 | 1,320,124 |
| Nov | 48,727 | 985,588 |
| Dec | 76,669 | 202,605 (to 14 Dec) |

Most of 2026 went through three oracles.

| Oracle | Markets settled in 2026 | Share |
| --- | ---: | ---: |
| UMA CTF Adapter V4 `0x6507...a2f7`, sports, politics, hourly crypto and most other markets | 3,892,416 | 62.1% |
| Neg Risk Adapter `0xd91e...5296`, one outcome of a multi-outcome market each | 1,168,879 | 18.7% |
| Crypto up-or-down resolver `0x58e1...efde`, five to fifteen minute markets | 959,942 | 15.3% |

## Why it's interesting

Every Polymarket market settles with one `ConditionResolution` event on one contract, and the event's `oracle` topic says who settled it. So a single HyperSync query gives you every settled market, and filtering on that one field separates the short crypto up-or-down markets from the ones settled through UMA's optimistic oracle.

From November Polymarket opens new markets on its Protocol V2 contracts, which settle on separate modules and are not in this count. That's why November and December look lighter here.

## What it pulls

All of it comes from HyperSync.

- Every `ConditionResolution` log from Polymarket's Conditional Tokens contract on Polygon, [`0x4D97DCd97eC945f40cF65F87097ACe5EA0476045`](https://polygonscan.com/address/0x4D97DCd97eC945f40cF65F87097ACe5EA0476045), from [Polymarket's contract list](https://docs.polymarket.com/resources/contracts). One log is one settled market (Polymarket calls each yes or no question a market, so a multi-outcome event with five outcomes settles five).
- Block timestamps, to find the first block of each month by binary search.

The oracle names come from Polymarket's docs (Neg Risk Adapter) and Polygonscan's tag (UMA CTF Adapter V4). The crypto resolver is unverified on Polygonscan, and we named it from the market titles Polymarket's Gamma API returns for a sample of its conditions (for example "Bitcoin Up or Down" over windows of five to fifteen minutes).

## Run it

You need Python 3 and a free API token from [envio.dev/app/api-tokens](https://envio.dev/app/api-tokens). There's nothing else to install.

```bash
export ENVIO_API_TOKEN=your-token
python3 script.py
```

It reads about 6.5M events and takes a few minutes. Sample output from a run on 14 Dec 2026.

```
Finding month boundaries...
Counting every ConditionResolution, this takes a few minutes...
Jan        2,936      128,269
Feb        3,926      118,989
Mar        6,044      209,726
Apr        7,275      323,865
May        5,702      319,241
Jun        7,681      364,155
Jul        9,629      459,717
Aug       15,690      829,180
Sep       33,504    1,001,834
Oct       31,076    1,320,124
Nov       48,727      985,588
Dec       76,669      202,605

Markets settled in 2025: 248,859
Markets settled in 2026: 6,263,293 (25.2x)

2026 by oracle
   3,892,416   62.1%  UMA CTF Adapter V4 (Polygonscan tag)
   1,168,879   18.7%  Neg Risk Adapter, multi-outcome markets (Polymarket docs)
     959,942   15.3%  Crypto up-or-down resolver, 5 to 15 minute markets
     194,024    3.1%  0x29ae8827af7fec3660aa76c1ee4f6bc84e46c590
      18,669    0.3%  0x38c0e682c04f9f94cceebd244c37456a1bb01036
```

## Change the window or chain

- **Years.** The `months` list covers 2025 and 2026. Add a year to the `for y in (2025, 2026)` part to go further back.
- **One oracle.** Add a third entry to the topics, `[[CONDITION_RESOLUTION], [], ["0x000000000000000000000000" + oracle[2:]]]`, to pull only the markets one oracle settled.
- **Chain.** Polymarket runs on Polygon. Any app built on the Conditional Tokens framework emits the same event, so swap `URL` for that chain's HyperSync endpoint from the [supported networks list](https://docs.envio.dev/docs/HyperSync/hypersync-supported-networks) and `CTF` for its contract.

## Check the numbers

We counted the same event over a public Polygon RPC (`eth_getLogs`) in five windows of 2,000 blocks spread across both years, and every window matched HyperSync exactly (38, 56, 708, 1,075 and 1,752 logs).

## Build your own with an AI agent

Paste this into Claude Code, Cursor or any coding agent.

```text
Read script.py and README.md in this folder. It uses HyperSync
(https://docs.envio.dev/docs/HyperSync/overview) to count every
ConditionResolution event on Polymarket's Conditional Tokens contract on
Polygon, month by month, and splits them by the oracle topic. My HyperSync
token is in the ENVIO_API_TOKEN environment variable.

Change it to count settled markets per day for the last 30 days, split by
oracle, and print the busiest day for each oracle. Keep the standard library
only. Then check that the daily counts add up to the monthly total.
```

To keep this running as a live API instead of a one-off count, scaffold a HyperIndex project with `pnpx envio init`. It adds Envio's agent skills to the project's `.claude/skills/` folder, so your agent has the docs in context ([Quickstart with AI](https://docs.envio.dev/docs/HyperIndex/quickstart-with-ai)).

## Links

- [HyperSync overview](https://docs.envio.dev/docs/HyperSync/overview)
- [HyperSync query reference](https://docs.envio.dev/docs/HyperSync/hypersync-query)
- [HyperSync supported networks](https://docs.envio.dev/docs/HyperSync/hypersync-supported-networks)
- [Polymarket contract addresses](https://docs.polymarket.com/resources/contracts)
- [Polymarket Protocol V2 contracts](https://github.com/Polymarket/polymarket-v2-external)
- [Polygon docs](https://docs.polygon.technology)
- [Envio Discord](https://discord.gg/envio)
