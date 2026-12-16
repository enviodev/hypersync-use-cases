# Every CryptoPunk that has never moved

**395 of the 10,000 CryptoPunks have never moved.** Each one still sits in the wallet it was assigned to when the CryptoPunks market contract went live on Ethereum in June 2017, spread across 68 wallets (checked 14 Dec 2026). Six punks moved for the first time ever in 2026.

| Year a punk first moved | Punks |
| --- | ---: |
| 2017 | 1,405 |
| 2018 | 1,206 |
| 2019 | 1,125 |
| 2020 | 1,113 |
| 2021 | 3,885 |
| 2022 | 578 |
| 2023 | 201 |
| 2024 | 32 |
| 2025 | 54 |
| 2026 | 6 |
| Never | 395 |

## Why it's interesting

CryptoPunks came before ERC-721, so a generic NFT indexer that listens for `Transfer(from, to, tokenId)` gets them wrong. The market contract's `Transfer` event carries a count of 1 and no punk index. The punk index lives in three other events.

- `Assign(to, punkIndex)` when a punk gets its first owner.
- `PunkTransfer(from, to, punkIndex)` when an owner gives it away.
- `PunkBought(punkIndex, value, from, to)` when it sells, with the index as the first topic.

So "has this punk ever moved" is one HyperSync query for those three events, and a punk with an `Assign` and nothing else has never left its first wallet.

## What it pulls

All of it comes from HyperSync.

- Every `Assign`, `PunkTransfer` and `PunkBought` log from the CryptoPunks market contract on Ethereum, [`0xb47e3cd837ddf8e4c57f05d70ab865de6e193bbb`](https://etherscan.io/address/0xb47e3cd837ddf8e4c57f05d70ab865de6e193bbb), from its deployment block to the head.
- Block timestamps, to find the year each punk first moved.

Wrapping a punk as an ERC-721 goes through the market contract too, so a wrapped punk counts as moved.

## Run it

You need Python 3 and a free API token from [envio.dev/app/api-tokens](https://envio.dev/app/api-tokens). There's nothing else to install.

```bash
export ENVIO_API_TOKEN=your-token
python3 script.py
```

It reads about 83K events and takes under a minute. It also writes `never_moved.json`, each unmoved punk with its wallet. Output from a run on 14 Dec 2026.

```
10,000 punks assigned, 9,605 have moved, 395 never have
The 395 unmoved punks sit in 68 wallets

Year each punk first moved
  2017  1,405
  2018  1,206
  2019  1,125
  2020  1,113
  2021  3,885
  2022    578
  2023    201
  2024     32
  2025     54
  2026      6
```

## Change the window or chain

- **Sales only.** Keep only `PUNK_BOUGHT` in the topic list to find punks that have never sold, including ones that were given away.
- **One wallet.** Filter `Assign` on its `to` topic to see which punks a wallet started with and which it still holds.
- **Another pre-ERC-721 collection.** Swap the contract and the three event topics for any collection with its own transfer events.

## Check the numbers

We called `punkIndexToAddress(punkIndex)` for all 395 unmoved punks over a public Ethereum RPC. Every one returned the same wallet as its `Assign` event, so none of them has moved.

## Build your own with an AI agent

Paste this into Claude Code, Cursor or any coding agent.

```text
Read script.py and README.md in this folder. It uses HyperSync
(https://docs.envio.dev/docs/HyperSync/overview) to read every Assign,
PunkTransfer and PunkBought event from the CryptoPunks market contract on
Ethereum. My HyperSync token is in the ENVIO_API_TOKEN environment variable.

Change it to find, for each year, how many punks changed hands at least
once that year, and the longest gap any punk went between two moves.
Keep the standard library only.
```

The repo's `.claude/skills/` folder ships Envio's agent skills, so an agent working in a clone already knows the HyperSync query format.

## Links

- [HyperSync overview](https://docs.envio.dev/docs/HyperSync/overview)
- [HyperSync query reference](https://docs.envio.dev/docs/HyperSync/hypersync-query)
- [CryptoPunks market contract source](https://github.com/larvalabs/cryptopunks)
- [CryptoPunks](https://cryptopunks.app)
- [Envio Discord](https://discord.gg/envio)
