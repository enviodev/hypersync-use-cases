# One transaction on every chain

**The same transaction, with the same hash, has landed on 38 of the 64 mainnets HyperSync serves.** It is `0xeddf9e61fb9d8f5111840daef55e5fde0041f5702856532cdbb5a02998033d26`, and its signature's `r` and `s` are both `0x2222...2222`. It first landed on Ethereum in August 2020 and most recently on Elysium in October 2026 (checked 14 Dec 2026).

| Year | Chains where it landed |
| --- | --- |
| 2020 | Ethereum, Gnosis |
| 2021 | BNB Chain, Polygon, Fantom, Aurora, Rootstock, Optimism |
| 2022 | Moonbeam, Avalanche, Celo, Arbitrum Nova |
| 2023 | Polygon zkEVM, LUKSO, Zora, Base, Linea, Mantle, opBNB, Manta, Flare, Scroll, Mode |
| 2024 | ZetaChain, Merlin, Blast, Arbitrum One, Sei, Etherlink, Morph, Sonic |
| 2025 | Hyperliquid, Plume, Monad, Somnia, AB, Citrea |
| 2026 | Elysium |

On some chains it was one of the very first transactions ever, in block 4 on Plume, block 8 on Linea, block 9 on Merlin and block 16 on Scroll.

## Why it's interesting

The transaction deploys the CREATE2 deployment proxy at `0x4e59b44847b379578588920ca78fbf26c0b4956c` from the [deterministic-deployment-proxy](https://github.com/Arachnid/deterministic-deployment-proxy) repo. Its signature was picked first and the sender address `0x3fab184622dc19b6109349b94811493bf2a45362` was worked out from it, so nobody has a private key for that sender. The transaction has no chain ID (`v` is `0x1b`), so the same signed bytes are valid on any EVM chain that accepts transactions without one.

That gives the proxy the same address on every chain it lands on, and a contract deployed through it with the same salt and bytecode gets the same address on all of them too. To land it on a new chain, someone sends the sender enough gas money first (0.01 of the native token at its fixed 100 gwei gas price) and then broadcasts the signed transaction. On each of the eight chains we looked at, a different wallet did that, shortly before it landed.

## What it pulls

All of it comes from HyperSync.

- Every transaction sent by `0x3fab184622dc19b6109349b94811493bf2a45362`, on each HyperSync mainnet, with its hash, block, nonce and the block's timestamp.

On the 26 mainnets where it never landed, the sender has sent nothing. Some of those chains add the proxy to their genesis state instead, and some don't have it. This script only reads transactions, so it can't tell those apart.

## Run it

You need Python 3 and a free API token from [envio.dev/app/api-tokens](https://envio.dev/app/api-tokens). There's nothing else to install.

```bash
export ENVIO_API_TOKEN=your-token
python3 script.py
```

It asks 64 networks one question each and takes a few minutes. Sample output from a run on 14 Dec 2026, first and last lines.

```
2020-08-16  Ethereum       block  10,670,819  nonce 0  same hash
2020-12-03  Gnosis         block  13,327,578  nonce 0  same hash
2021-01-19  BNB Chain      block   4,135,105  nonce 0  same hash
...
2025-12-11  Citrea         block     677,209  nonce 0  same hash
2026-10-21  Elysium        block       1,624  nonce 0  same hash

Landed on 38 of 64 chains, 38 with hash 0xeddf9e61...
```

## Change the window or chain

- **Another keyless deployment.** Swap `SENDER` and `TX_HASH` for any other transaction signed the same way, such as the ERC-1820 registry's deployer, to see where it landed.
- **More chains.** Add any network from the [supported networks list](https://docs.envio.dev/docs/HyperSync/hypersync-supported-networks) to `NETWORKS`.
- **Who paid the gas.** Add a second query for transactions sent *to* the sender to see who funded it on each chain.

## Check the numbers

We looked the hash up with `eth_getTransactionByHash` on 17 chains' public RPCs (Ethereum, Base, Linea, Plume, Scroll, Monad, Sonic, Polygon, Celo, Gnosis, Optimism, Arbitrum One, Hyperliquid, Avalanche, BNB Chain, Mantle, Zora). Every one returned the same sender, nonce 0, `v` of `0x1b` and the block number HyperSync gave.

## Build your own with an AI agent

Paste this into Claude Code, Cursor or any coding agent.

```text
Read script.py and README.md in this folder. It uses HyperSync
(https://docs.envio.dev/docs/HyperSync/overview) to find one keyless
deployment transaction on every HyperSync mainnet. My HyperSync token is
in the ENVIO_API_TOKEN environment variable.

Change it to also find who funded the sender on each chain: query
transactions sent to the sender, keep the last one before the deployment,
and print the funder and the amount next to each chain. Keep the standard
library only.
```

The repo's `.claude/skills/` folder ships Envio's agent skills, so an agent working in a clone already knows the HyperSync query format.

## Links

- [HyperSync overview](https://docs.envio.dev/docs/HyperSync/overview)
- [HyperSync query reference](https://docs.envio.dev/docs/HyperSync/hypersync-query)
- [HyperSync supported networks](https://docs.envio.dev/docs/HyperSync/hypersync-supported-networks)
- [deterministic-deployment-proxy](https://github.com/Arachnid/deterministic-deployment-proxy)
- [Envio Discord](https://discord.gg/envio)
