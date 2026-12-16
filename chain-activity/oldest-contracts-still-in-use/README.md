# The oldest contracts still in use on a chain

**The oldest contract still in use on Gnosis Chain is the xDai bridge.** It was deployed in block 761 on 8 Oct 2018, about an hour after the chain's first block, and in the month from 14 Nov to 14 Dec 2026 it moved 12.6M DAI between Ethereum and Gnosis Chain in 493 transfers. Of the 634 contracts created in the chain's first six months, 7 were still in use in that month, and the bridge is the oldest by far.

| | Transfers | DAI |
| --- | ---: | ---: |
| In from Ethereum | 205 | 1,518,737.90 |
| Out to Ethereum | 288 | 11,113,362.06 |
| Both ways | 493 | 12,632,099.97 |

## Why it's interesting

xDAI, the coin that pays gas on Gnosis Chain, is DAI locked in a bridge on Ethereum. The home side of that bridge was one of the first contracts on the chain, and it is still the way DAI gets in and out. Most of the other early contracts went quiet within a year.

The method works on any EVM chain. A contract's birth is the transaction that created it, so one HyperSync query over the first blocks lists every early contract, and a second query counts the transactions and events that touched them in any window you pick.

## What it pulls

All of it comes from HyperSync.

- Every transaction in the chain's first 3,000,000 blocks with a `contract_address`, which is every contract created directly by a transaction. Contracts created inside another contract (factories) and contracts in the genesis block aren't included.
- Every transaction sent to those contracts, and every event they emitted, from 14 Nov 2026 00:00 UTC up to 14 Dec 2026 00:00 UTC (blocks 49,266,358 to 49,775,712).
- On Gnosis, every `AffirmationCompleted` (DAI in from Ethereum) and `UserRequestForSignature` (DAI out to Ethereum) event from the xDai bridge, [`0x7301cfa0e1756b71869e93d4e4dca5c7d0eb0aa6`](https://gnosisscan.io/address/0x7301cfa0e1756b71869e93d4e4dca5c7d0eb0aa6), with the amount read from the second data word.

The bridge address is a proxy, so its logic has been upgraded since 2018. The address, and the job it does, have stayed the same.

## Run it

You need Python 3 and a free API token from [envio.dev/app/api-tokens](https://envio.dev/app/api-tokens). There's nothing else to install.

```bash
export ENVIO_API_TOKEN=your-token
python3 script.py
```

It takes under a minute on Gnosis. Output from a run on 16 Dec 2026.

```
gnosis: 634 contracts created in the first 3,000,000 blocks
Window 14 Nov 2026 00:00 UTC to 14 Dec 2026 00:00 UTC, blocks 49,266,358 to 49,775,712
7 of them were still in use

contract                                     created in block      txs  senders     events
0x7301cfa0e1756b71869e93d4e4dca5c7d0eb0aa6                761    3,220       75      2,753
0xd152f549545093347a162dce210e7293f1452150            239,265       28        4          0
0x7ebcc904ba66c5d55a5cb053dd03bb00d6282eec          2,566,996        0        0          1
0x4be968556281f908f731482d95d1c364294957d8          2,567,141        0        0          1
0x5dbf8ec47491cd0011a937a2f69bda681cb52b68          2,567,364        0        0          1
0x873793b7a26acc86debb1b887f33141c60899e8c          2,567,479        0        0          1
0x37924cac3413f50496951b7e9ea4446e7b3ea069          2,567,886        0        0          1

Oldest still in use: 0x7301cfa0e1756b71869e93d4e4dca5c7d0eb0aa6, created in block 761 (08 Oct 2018 19:46 UTC)

xDai bridge in the window
  DAI in from Ethereum     205 transfers      1,518,737.90 DAI
  DAI out to Ethereum      288 transfers     11,113,362.06 DAI
  Both ways                493 transfers     12,632,099.97 DAI
```

Most transactions to the bridge come from its validators, who sign each transfer. The transfers themselves went to 105 recipients on the way in and 101 on the way out.

## Change the window or chain

- **Another chain.** Set `CHAIN` to any HyperSync network name and `EARLY_BLOCKS` to cover its first months, for example `CHAIN=avalanche EARLY_BLOCKS=1500000`. On busy chains the early list includes wrapped coins and stablecoins with millions of events a month, so expect a longer run.
- **Another window.** Set `FROM_TS` and `TO_TS` as Unix timestamps in UTC.
- **Last use of every early contract.** Run the second query from block 0 and keep the highest block per contract to draw each contract's lifespan.

## Check the numbers

We read the same two bridge events over a public Gnosis RPC (`rpc.gnosischain.com`) with `eth_getLogs` in 10,000-block chunks across the same blocks. It returned the same 205 and 288 events and the same totals to the wei. The receipt of the deployment transaction (`0x3d09e035...1f1e77`) over the same RPC gives `contractAddress` 0x7301...0aa6 in block 761, `eth_getCode` is empty at block 760 and set at block 761, and the window's first and last blocks have the timestamps above.

## Build your own with an AI agent

Paste this into Claude Code, Cursor or any coding agent.

```text
Read script.py and README.md in this folder. It uses HyperSync
(https://docs.envio.dev/docs/HyperSync/overview) to list every contract
created in a chain's first blocks and count which of them were still used
in a recent window. My HyperSync token is in the ENVIO_API_TOKEN
environment variable.

Change it to find, for each early contract, the last block it was used in,
and print how many early contracts went quiet in each year.
Keep the standard library only.
```

The repo's `.claude/skills/` folder ships Envio's agent skills, so an agent working in a clone already knows the HyperSync query format.

## Links

- [HyperSync overview](https://docs.envio.dev/docs/HyperSync/overview)
- [HyperSync query reference](https://docs.envio.dev/docs/HyperSync/hypersync-query)
- [xDai bridge docs](https://docs.gnosischain.com/bridges/About%20Token%20Bridges/xdai-bridge)
- [Gnosis Chain docs](https://docs.gnosischain.com)
- [Envio Discord](https://discord.gg/envio)
