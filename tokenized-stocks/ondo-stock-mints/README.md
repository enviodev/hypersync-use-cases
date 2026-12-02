# Ondo stock mints by New York day

Pulls every mint and burn of [Ondo's](https://ondo.finance) stock and ETF tokens on Ethereum, BNB Chain, HyperEVM and Robinhood with [Envio HyperSync](https://docs.envio.dev/docs/HyperSync/overview), and adds up the value minted on each New York day and hour.

## What we found

Over the seven New York days from Wednesday 25 Nov to Tuesday 1 Dec 2026, valued at CoinGecko prices on 2 Dec 2026, the day of the run:

- $62.9M of new Ondo stock and ETF tokens were minted, $44.8M on Ethereum and $18.1M on BNB Chain
- 93% of it was minted on the four days US markets were open
- Thanksgiving (Thursday) and the weekend added $4.1M between them
- 72% was minted between 9:00 and 16:00 New York time
- $45.6M was burned (redeemed) over the same days

| Day | Minted | Share |
| --- | --- | --- |
| Wed | $15.7M | 25.0% |
| Thu (Thanksgiving) | $2.3M | 3.7% |
| Fri (half day) | $14.2M | 22.6% |
| Sat | $278K | 0.4% |
| Sun | $1.5M | 2.3% |
| Mon | $15.2M | 24.2% |
| Tue | $13.7M | 21.7% |

## Why it's interesting

Every Ondo stock token enters circulation through a mint by the issuer and leaves through a burn, and each one is backed by a real share bought on a US exchange. So the mints follow Wall Street's calendar, even though the tokens themselves trade around the clock. Ondo Prime opens that primary market to individuals. A mint is a `Transfer` from the zero address, so one filtered query gives you the issuance of any token, and swapping the token list gives you the same picture for any tokenized stock issuer.

## What it pulls

- Token addresses from Ondo's token sheet, linked from the Ondo Stocks section of [docs.ondo.finance/addresses](https://docs.ondo.finance/addresses). The script keeps the tokens marked Stock or ETF.
- Every ERC-20 `Transfer` log from those tokens where the sender is the zero address (a mint) or the receiver is the zero address (a burn), from [HyperSync](https://docs.envio.dev/docs/HyperSync/overview). The zero address is matched server-side in the topic filter, so the query skips every ordinary transfer.
- Block timestamps from HyperSync, turned into New York days and hours.
- Today's price for each token from CoinGecko's public price API, using the ids in Ondo's sheet. Counts and token amounts come from HyperSync. Only the dollar figure depends on this outside price, because there is no onchain price feed for most of these tokens on these chains.

Every Ondo stock token has 18 decimals.

## Run it

You need Python 3.9 or newer (standard library only) and a free HyperSync API token from [envio.dev/app/api-tokens](https://envio.dev/app/api-tokens).

```bash
export ENVIO_API_TOKEN=your-token
python3 script.py               # the 7 New York days before today
python3 script.py 2026-11-25    # the week above
```

A week takes about two and a half minutes. It also writes `results.json`.

## Change the window or chain

Pass a different first day to move the week. The chains are in `CHAINS` at the top of the script, keyed by chain id with the column name in Ondo's sheet. To run it for another issuer, replace the sheet with your own list of token addresses.

## Check the numbers

- **Against block explorers.** We checked one token on each chain. HyperSync counted 96,794.2 SGOVon minted on Ethereum over the week, and the [SGOVon token page on Etherscan](https://etherscan.io/token/0x8de5d49725550f7b318b2fa0f1b1f118e98e8d0f) filtered to the zero address showed 96,794.07 across the same blocks. For SOXLon on BNB Chain, HyperSync and [BscScan](https://bscscan.com/token/0xb943c8a0d77b656daf5244da060d647fd9152289) both showed 37 mints for 10,609.7 tokens over blocks 136,784,276 to 136,898,357.
- **Mints:** every mint address is in Ondo's token sheet. Don't trust a ticker symbol alone.

Prices move, so your dollar figures will differ a little from the snapshot above.

## Build your own with an AI agent

Paste this into Claude Code, Cursor or any coding agent:

```
Use Envio HyperSync (https://docs.envio.dev/docs/HyperSync/overview) to pull every ERC-20 Transfer log
from the zero address (mints) and to the zero address (burns) for a list of token contracts on Ethereum
and BNB Chain over the last 7 days, filtering on topic1 or topic2 in the query. My API token is in
ENVIO_API_TOKEN. Add up the amounts per token and per New York day using block timestamps.
After that, adapt it to <another list of tokenized stocks or another chain>.
```

To turn it into a live HyperIndex indexer instead, scaffold one with `pnpx envio init`. `envio init` adds Envio's agent skills to the new project's `.claude/skills/` folder, so your agent has the docs in context ([Quickstart with AI](https://docs.envio.dev/docs/HyperIndex/quickstart-with-ai)).

## Links

- [HyperSync overview](https://docs.envio.dev/docs/HyperSync/overview)
- [Index any EVM chain with HyperIndex](https://docs.envio.dev/docs/HyperIndex/overview), live on [Envio Cloud](https://docs.envio.dev/docs/HyperIndex/hosted-service)
- [Ondo addresses](https://docs.ondo.finance/addresses) and [Introducing Ondo Prime](https://ondo.finance/blog/introducing-ondo-prime)
- Questions: [Envio Discord](https://discord.gg/envio)
