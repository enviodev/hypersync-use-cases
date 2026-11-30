# How to track Ethereum blobs per block, month by month, with HyperSync

This example reads every Ethereum block header since blobs went live (Dencun, March 2024) and prints the average number of blobs per block and the most blobs in a single block for each month. **At block 26,527,443 (30 Nov 2026), November 2026 averages 6.25 blobs per block, the highest month since Dencun, ahead of September 2026's 5.76. Blocks can now carry up to 21 blobs.**

| Month | Blobs per block | Most in one block |
| --- | --- | --- |
| Mar 2024 | 1.48 | 6 |
| Nov 2024 | 2.99 | 6 |
| Nov 2025 | 5.41 | 9 |
| Sep 2026 | 5.76 | 21 |
| Nov 2026 (to 30 Nov) | 6.25 | 21 |

## Why it's interesting

Blobs are where rollups post their data to Ethereum. The cap per block went from 6 to 9 in May 2025, to 15 in December 2025 and to 21 in January 2026. Counting blobs per block shows how much of that room rollups actually use, month by month, straight from block headers.

## What it pulls

- `blob_gas_used` from every Ethereum block header since block 19,426,587, from [HyperSync](https://docs.envio.dev/docs/HyperSync/overview).
- Blobs per block as `blob_gas_used / 131,072` (each blob uses 131,072 blob gas).
- The monthly average and maximum, in UTC months.

## Run it

You need Python 3.9 or newer (standard library only) and a free HyperSync API token from [envio.dev/app/api-tokens](https://envio.dev/app/api-tokens).

```
export ENVIO_API_TOKEN=your_token_here
python3 script.py
```

It reads about 7M block headers with 4 worker processes. Pass a block number to stop at that block.

## Check the numbers

Blob counts match `blobGasUsed` from `eth_getBlockByNumber` over a public RPC on sampled blocks (for example block 26,450,000 holds 17 blobs in both).

## Build your own with an AI agent

Paste this into Claude Code or Cursor:

```
Adapt script.py in this folder to print blobs per block by day for the last 30 days, and the share of blocks that hit the cap. Keep it standard library only and read ENVIO_API_TOKEN from the environment.
```

## Links

- [HyperSync docs](https://docs.envio.dev/docs/HyperSync/overview)
- [EIP-4844](https://eips.ethereum.org/EIPS/eip-4844)
- [Envio Discord](https://discord.gg/envio)
