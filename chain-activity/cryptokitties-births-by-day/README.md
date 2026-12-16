# CryptoKitties births by day

**On 10th December 2017, almost 1 in 5 transactions on Ethereum went to CryptoKitties.** It was the busiest day of births in the game's history, with 31,642 new kitties. That day Ethereum carried 716,575 transactions in 5,781 blocks, and 134,719 of them (18.8%) were sent straight to the three Kitties contracts. Over 2M kitties have been born since the core contract went live in November 2017 (2,025,850 by 16 Dec 2026).

| Year | Kitties born |
| --- | ---: |
| 2017 | 438,355 |
| 2018 | 878,743 |
| 2019 | 476,236 |
| 2020 | 200,651 |
| 2021 | 16,404 |
| 2022 | 11,180 |
| 2023 | 1,938 |
| 2024 | 817 |
| 2025 | 1,414 |
| 2026 (to 16 Dec) | 112 |

The five busiest days all fall between 5th and 11th December 2017.

| Day (UTC) | Kitties born |
| --- | ---: |
| 10 Dec 2017 | 31,642 |
| 9 Dec 2017 | 30,238 |
| 11 Dec 2017 | 27,441 |
| 8 Dec 2017 | 26,625 |
| 5 Dec 2017 | 25,600 |

## Why it's interesting

Every kitty, gen 0 included, starts life with one `Birth` event on the core contract, so a single event gives you the whole population and when each kitty arrived. The total matches the contract's own `totalSupply()` plus kitty #0, which the constructor creates.

Counting a share of a whole chain is a different kind of question. You need every transaction in every block of the day, not just the ones that touched one contract, and HyperSync returns that as one query over the day's block range.

The share counts transactions whose `to` is one of the Kitties contracts. A kitty bought or bred through another contract (a bot or a wrapper) isn't in it, so the real share was at least this high.

## What it pulls

All of it comes from HyperSync.

- Every `Birth(address owner, uint256 kittyId, uint256 matronId, uint256 sireId, uint256 genes)` log from KittyCore on Ethereum, [`0x06012c8cf97bead5deae237070f9587f8e7a266d`](https://etherscan.io/address/0x06012c8cf97bead5deae237070f9587f8e7a266d), from its deployment block to the head, with block timestamps to bucket births by UTC day.
- Every transaction on Ethereum on the busiest day, with its `to` address, compared against KittyCore, the sale auction [`0xb1690c08e213a35ed9bab7b318de14420fb57d8c`](https://etherscan.io/address/0xb1690c08e213a35ed9bab7b318de14420fb57d8c) and the siring auction [`0xc7af99fe5513eb6710e6d5f44f9989da40f27f26`](https://etherscan.io/address/0xc7af99fe5513eb6710e6d5f44f9989da40f27f26).

## Run it

You need Python 3 and a free API token from [envio.dev/app/api-tokens](https://envio.dev/app/api-tokens). There's nothing else to install.

```bash
export ENVIO_API_TOKEN=your-token
python3 script.py
```

It reads over 2M events and then every transaction from one day, and takes a few minutes. Output from a run on 16 Dec 2026.

```
2,025,850 kitties born (gen 0 included)

Births by year
  2017    438,355
  2018    878,743
  2019    476,236
  2020    200,651
  2021     16,404
  2022     11,180
  2023      1,938
  2024        817
  2025      1,414
  2026        112

Busiest days
  2017-12-10   31,642
  2017-12-09   30,238
  2017-12-11   27,441
  2017-12-08   26,625
  2017-12-05   25,600

On 2017-12-10, 31,642 kitties were born
716,575 transactions on Ethereum in 5,781 blocks, 134,719 of them sent to the Kitties contracts (18.8%)
```

## Change the window or chain

- **Another day.** Set `peak` to any other date that had births to get the Kitties share of Ethereum on that day.
- **Breeding, not just births.** Add the `Pregnant` event (`0x241ea03ca20251805084d27d4440371c34a0b85ff108f6bb5611248f73818b80`) to see when kitties were bred rather than born.
- **Any app's share of a chain.** Swap `KITTIES` for another set of contracts, and `URL` for another HyperSync network, to measure how much of a chain one app used on its biggest day.

## Check the numbers

- `totalSupply()` on KittyCore over a public Ethereum RPC returns 2,025,849. It leaves out kitty #0, so births are 2,025,849 + 1 = 2,025,850, the same as the script.
- `eth_getLogs` for `Birth` over blocks 4,705,281 to 4,711,061 (all of 10 Dec 2017 UTC) on a public RPC returned 31,642 logs.
- `eth_getBlockByNumber` with full transactions for the same 5,781 blocks returned 716,575 transactions, 134,719 of them to the three Kitties contracts.

## Build your own with an AI agent

Paste this into Claude Code, Cursor or any coding agent.

```text
Read script.py and README.md in this folder. It uses HyperSync
(https://docs.envio.dev/docs/HyperSync/overview) to read every Birth event
from the CryptoKitties core contract on Ethereum, and every transaction on
the busiest day. My HyperSync token is in the ENVIO_API_TOKEN environment
variable.

Change it to give the Kitties share of Ethereum transactions for every day
of December 2017, and print the day with the highest share.
Keep the standard library only.
```

The repo's `.claude/skills/` folder ships Envio's agent skills, so an agent working in a clone already knows the HyperSync query format.

## Links

- [HyperSync overview](https://docs.envio.dev/docs/HyperSync/overview)
- [HyperSync query reference](https://docs.envio.dev/docs/HyperSync/hypersync-query)
- [CryptoKitties](https://www.cryptokitties.co)
- [KittyCore on Etherscan](https://etherscan.io/address/0x06012c8cf97bead5deae237070f9587f8e7a266d)
- [Envio Discord](https://discord.gg/envio)
