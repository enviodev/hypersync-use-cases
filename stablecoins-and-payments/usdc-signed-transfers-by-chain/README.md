# USDC transfers sent by signature, chain by chain

In the 24 hours to 10 Dec 2026 17:00 UTC, **1.29M USDC transfers were sent by signature across 20 chains, moving $79.9M**. The count and the dollars sat in very different places.

- **2,455 transfers moved $39.4M**, 0.19% of the count and 49% of the dollars. Every one was a deposit into Circle's `CctpExtension` contract on Arbitrum, the CCTP route for depositing USDC into Hyperliquid.
- **995,484 transfers moved $48.16 in total**, 77% of the count. Two relayers submitted all of them, each transfer a fraction of a cent.

| Chain | Transfers | USDC moved |
| --- | --- | --- |
| Optimism | 540,584 | $254,869 |
| Monad | 455,241 | $19,464 |
| Base | 226,521 | $1,904,703 |
| Polygon | 47,365 | $2,068,147 |
| Arbitrum | 12,648 | $42,512,254 |
| Ethereum | 2,183 | $29,863,195 |
| HyperEVM | 643 | $3,259,490 |
| The other 13 chains | 407 | $45,660 |
| All 20 chains | 1,285,592 | $79,927,782 |

## Why it's interesting

`AuthorizationUsed` is the event people count when they size gasless USDC payments, x402 traffic or agent payments. It tells you a transfer was signed. It carries no amount. Rank chains or apps by that count alone and you put dust at the top and a $39M deposit route near the bottom. The amount is one log away, in the USDC `Transfer` that follows in the same transaction, and HyperSync returns both in one query.

## What it pulls

- Every `AuthorizationUsed` log on Circle's native USDC on 20 chains, with addresses from Circle's [USDC contract addresses](https://developers.circle.com/stablecoins/usdc-contract-addresses). USDC emits it for every signed [EIP-3009](https://eips.ethereum.org/EIPS/eip-3009) `transferWithAuthorization` or `receiveWithAuthorization`.
- The query uses `join_mode: JoinAll`, which returns every other log in the same transactions. The USDC `Transfer` at the next log index, sent from the signer, gives the amount.
- The transaction's `from` and the Transfer's recipient, so you can see who submitted each transfer and where the dollars went.

Each chain is one HyperSync query, paged on `next_block`, and the 20 chains run side by side. Every number here comes from HyperSync. x402's Permit2 path emits no `AuthorizationUsed`, so it sits outside these counts.

## Run it

You need Python 3 and a free API token from [envio.dev/app/api-tokens](https://envio.dev/app/api-tokens). There's nothing else to install.

```bash
export ENVIO_API_TOKEN=your-token
python3 script.py                        # the last 24 hours
python3 script.py 24 2026-12-10T17:00    # the window above
```

Sample output from the window above.

```
USDC transfers sent by signature, 2026-12-09 17:00 UTC to 2026-12-10 17:00 UTC
Chain         Transfers        USDC moved
Optimism        540,584        254,868.64
Monad           455,241         19,464.10
Base            226,521      1,904,702.89
Polygon          47,365      2,068,147.49
Arbitrum         12,648     42,512,253.81
Ethereum          2,183     29,863,195.09
HyperEVM            643      3,259,489.65
...
All chains    1,285,592     79,927,781.74
Accounts that submitted the most transfers
  Optimism  0x91ea6a036e75cb5d90605a00580e5b30af4d0aea    540,281 transfers (42.03%)  $           2.52 ( 0.00%)
  Monad     0x95d181c4f8778ad81a5b9764446cb1985ee4304c    455,203 transfers (35.41%)  $          45.64 ( 0.00%)
  Base      0x68a96f41ff1e9f2e7b591a931a4ad224e7c07863     10,012 transfers ( 0.78%)  $       1,199.46 ( 0.00%)
  Base      0x8f5cb67b49555e614892b7233cfddebfb746e531     10,009 transfers ( 0.78%)  $         800.30 ( 0.00%)
  Base      0xa32ccda98ba7529705a059bd2d213da8de10d101     10,005 transfers ( 0.78%)  $         194.38 ( 0.00%)
Addresses that received the most dollars
  Arbitrum  0xa95d9c1f655341597c94393fddc30cf3c08e4fce      2,455 transfers ( 0.19%)  $  39,417,830.65 (49.32%)
  Ethereum  0xdc5634cb1a95d0d2bbd4600b79dab709ac6d78e2         38 transfers ( 0.00%)  $  25,879,303.36 (32.38%)
  HyperEVM  0x998d7c178a1f9607b47ea3a8e22426451b3ce707        591 transfers ( 0.05%)  $   3,251,138.65 ( 4.07%)
  Ethereum  0x998d7c178a1f9607b47ea3a8e22426451b3ce707        116 transfers ( 0.01%)  $   1,124,498.44 ( 1.41%)
  Polygon   0x7c57a44474ddd74c055ae5ad08b3c9d22d64e50e     37,083 transfers ( 2.88%)  $   1,124,450.08 ( 1.41%)
```

Without an end time you get the latest 24 hours, so your numbers will differ.

## Change the window or chain

- **Window.** The first argument is the number of hours and the second is an end time in UTC. The script finds the matching blocks on each chain by timestamp.
- **Chains.** `CHAINS` maps a name to a chain id and Circle's USDC address there. Add or remove rows using the [supported networks list](https://docs.envio.dev/docs/HyperSync/hypersync-supported-networks).
- **Token.** Any token that implements EIP-3009 emits the same event, so swap the addresses to size EURC or another token the same way.

## Check the numbers

Pick any transaction from a chain's results and read its receipt on a public RPC. Each `AuthorizationUsed` log on USDC should be followed by a USDC `Transfer` from the same signer. We checked samples on Optimism, Monad, Base, Polygon and Arbitrum against public RPC receipts and every count and amount matched. `CctpExtension` is verified on [Sourcify](https://sourcify.dev/server/v2/contract/42161/0xa95d9c1f655341597c94393fddc30cf3c08e4fce), and Circle's docs list it under [CCTP on Hyperliquid](https://developers.circle.com/cctp).

## Build your own with an AI agent

Paste this into Claude Code, Cursor or any coding agent.

```text
Read script.py and README.md in this folder. It uses HyperSync
(https://docs.envio.dev/docs/HyperSync/overview) to read every AuthorizationUsed
log on native USDC across 20 chains, with join_mode JoinAll so each transfer's
amount comes back in the same query. My HyperSync token is in the
ENVIO_API_TOKEN environment variable.

Run it for the last 7 days, one row per chain per day, and write the result to
a CSV. Then chart transfers and dollars side by side so the difference between
count and value is easy to see. Keep the standard library only for the pull.
```

## Links

- [HyperSync overview](https://docs.envio.dev/docs/HyperSync/overview)
- [HyperSync query reference](https://docs.envio.dev/docs/HyperSync/hypersync-query)
- [HyperSync supported networks](https://docs.envio.dev/docs/HyperSync/hypersync-supported-networks)
- [EIP-3009](https://eips.ethereum.org/EIPS/eip-3009)
- [Circle USDC contract addresses](https://developers.circle.com/stablecoins/usdc-contract-addresses)
- [Circle CCTP docs](https://developers.circle.com/cctp)
- [Envio Discord](https://discord.gg/envio)
