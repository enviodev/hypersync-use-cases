# Every Chainlink ETH/USD price written on Ethereum

**Six aggregator contracts have written Chainlink's ETH/USD price on Ethereum, and all of them sit behind one proxy address, [`0x5f4eC3Df9cbd43714FE2740f5E3616155c5b8419`](https://etherscan.io/address/0x5f4eC3Df9cbd43714FE2740f5E3616155c5b8419).** Together they wrote 143,696 prices up to 00:00 UTC on 16 Dec 2026, and phase 7 adds to it with every new round.

| Phase | Aggregator | Prices written | Active |
| --- | --- | ---: | --- |
| 1 | `0xf79d6afbb6da890132f9d7c355e3015f15f3406f` | 5,628 | Jan 2020 to Apr 2021 |
| 2 | `0xb103ede8acd6f0c106b7a5772e9d24e34f5ebc2c` | 0 | never wrote a price |
| 3 | `0x00c7a37b03690fb9f41b5c5af8131735c7275446` | 26,613 | Aug 2020 to Dec 2021 |
| 4 | `0xd3fcd40153e56110e6eeae13e12530e26c9cb4fd` | 5,056 | Mar 2021 to May 2021 |
| 5 | `0x37bc7498f4ff12c19678ee8fe19d713b87f6a9e6` | 45,034 | May 2021 to May 2023 |
| 6 | `0xe62b71cf983019bff55bc83b48601ce8419650cc` | 23,751 | Apr 2023 to Sep 2024 |
| 7 | `0x7d4e742018fb52e48b08be73d041c18b21de6fb5` | 37,614 | Sep 2024 onwards |

Some aggregators kept writing for a while after the next one took over, so the active ranges overlap.

## Why it's interesting

Apps never read an aggregator directly. They call the proxy, and when Chainlink moves the feed to a new aggregator the proxy starts a new phase and points at it. The address in your contract stays the same.

The phase shows up in the round ID. The proxy returns `roundId = (phaseId << 64) | aggregatorRoundId`, so round IDs jump every time the aggregator changes. The latest round in phase 7 is round 37,614 of that aggregator, but its proxy round ID is 129,127,208,515,966,898,926. If you walk the history backwards, step through each phase with `phaseAggregators(phaseId)` rather than counting down from the latest ID.

For full history, read the aggregators' `AnswerUpdated` events. One HyperSync query over all seven addresses returns every price the feed has written, with its round and timestamp.

## What it pulls

All of it comes from HyperSync.

- Every `AnswerUpdated(int256 current, uint256 roundId, uint256 updatedAt)` log from the seven aggregators behind the ETH/USD proxy on Ethereum, from block 9,000,000 to the head.
- The aggregator list is the proxy's `phaseAggregators(1)` to `phaseAggregators(7)`. `phaseId()` returns 7 today.

The two oldest aggregators that wrote prices (phases 1 and 3) emitted `AnswerUpdated` more than once per round as each oracle's answer came in, so the script keeps one price per round. Newer aggregators emit one per round.

## Run it

You need Python 3 and a free API token from [envio.dev/app/api-tokens](https://envio.dev/app/api-tokens). There's nothing else to install.

```bash
export ENVIO_API_TOKEN=your-token
python3 script.py --until 2026-12-16
```

Leave out `--until` to count up to the chain head. It reads about 370K events and takes a few minutes. Output from a run on 16 Dec 2026.

```
143,696 ETH/USD prices written by the aggregators behind 0x5f4ec3df9cbd43714fe2740f5e3616155c5b8419

Phase  Aggregator                                   Prices   First        Last
  1    0xf79d6afbb6da890132f9d7c355e3015f15f3406f    5,628   2020-01-15   2021-04-12
  2    0xb103ede8acd6f0c106b7a5772e9d24e34f5ebc2c        0   never wrote a price
  3    0x00c7a37b03690fb9f41b5c5af8131735c7275446   26,613   2020-08-06   2021-12-05
  4    0xd3fcd40153e56110e6eeae13e12530e26c9cb4fd    5,056   2021-03-11   2021-05-20
  5    0x37bc7498f4ff12c19678ee8fe19d713b87f6a9e6   45,034   2021-05-11   2023-05-11
  6    0xe62b71cf983019bff55bc83b48601ce8419650cc   23,751   2023-04-05   2024-09-30
  7    0x7d4e742018fb52e48b08be73d041c18b21de6fb5   37,614   2024-09-18   2026-12-15

Latest proxy round ID 129127208515966898926 = phase 7 << 64 | round 37614

Prices written per year
  2020  13,992
  2021  39,933
  2022  22,809
  2023  15,343
  2024  18,690
  2025  18,289
  2026  14,640
```

## Change the window or chain

- **Another feed.** Swap `PROXY` and the aggregator list for any Chainlink feed. Read `phaseId()` and `phaseAggregators(n)` from its proxy first.
- **Another chain.** Point `URL` at that chain's HyperSync endpoint, such as `https://arbitrum.hypersync.xyz`, and use the feed's proxy on that chain.
- **Prices, not counts.** The indexed `current` topic is the price with 8 decimals, so `int(topic1, 16) / 1e8` gives the ETH/USD price of each round.

## Check the numbers

We called `getRoundData` on the proxy over a public Ethereum RPC for each phase. For phases 4 to 7 the last round HyperSync found returns data and the next round returns none, so the counts match exactly (5,056, 45,034, 23,751, and 37,614 up to the cut-off, where round 37,615 was written at 00:26 UTC on 16 Dec). Phase 3's proxy shows 26,614 rounds, one more than the 26,613 with a new price, because its last round timed out and carried the previous price forward. Phase 1's aggregator has no code today, so we counted its `AnswerUpdated` logs with `eth_getLogs` on a public RPC instead.

## Build your own with an AI agent

Paste this into Claude Code, Cursor or any coding agent.

```text
Read script.py and README.md in this folder. It uses HyperSync
(https://docs.envio.dev/docs/HyperSync/overview) to read every AnswerUpdated
event from the aggregators behind Chainlink's ETH/USD proxy on Ethereum.
My HyperSync token is in the ENVIO_API_TOKEN environment variable.

Change it to save every round's price and timestamp to a CSV, then find the
longest gap between two updates in each phase. Keep the standard library only.
```

The repo's `.claude/skills/` folder ships Envio's agent skills, so an agent working in a clone already knows the HyperSync query format.

## Links

- [HyperSync overview](https://docs.envio.dev/docs/HyperSync/overview)
- [HyperSync query reference](https://docs.envio.dev/docs/HyperSync/hypersync-query)
- [Chainlink historical price data and round IDs](https://docs.chain.link/data-feeds/historical-data)
- [Chainlink ETH/USD feed on Ethereum](https://data.chain.link/feeds/ethereum/mainnet/eth-usd)
- [Envio Discord](https://discord.gg/envio)
