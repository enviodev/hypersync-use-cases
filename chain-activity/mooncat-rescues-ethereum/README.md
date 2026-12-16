# Every MoonCat rescue, day by day

**19,681 MoonCats were rescued on 12 March 2021, more than three times as many as in the three and a half years before.** MoonCatRescue went live on Ethereum in August 2017, and 5,663 cats were rescued between then and February 2021. Then 2,865 wallets rescued the remaining 19,681 in a single day (UTC), and the top 10 of those wallets took 8.9% of them. That made 25,344 rescues in all, the full supply the contract allows (checked 14 Dec 2026).

| Period | Cats rescued | Wallets |
| --- | ---: | ---: |
| Aug 2017 to Feb 2021 | 5,663 | 411 |
| 12 Mar 2021 | 19,681 | 2,865 |

## Why it's interesting

Each cat had to be found by brute force. `rescueCat(bytes32 seed)` hashes the seed with the contract's `searchSeed` and only accepts it if the first three bytes of the hash are zero, about 1 in 16.8M tries. The last four bytes of that hash become the cat's ID. So every rescue in this table is a seed someone's machine searched for and then sent onchain.

The contract stayed open for rescues the whole time. Only 75 cats were rescued from January 2019 to the day before the rush.

## What it pulls

All of it comes from HyperSync.

- Every `CatRescued(address indexed to, bytes5 indexed catId)` log from MoonCatRescue on Ethereum, [`0x60cd862c9c687a9de49aecdc3a99b74a4fc54ab6`](https://etherscan.io/address/0x60cd862c9c687a9de49aecdc3a99b74a4fc54ab6), from its deployment block to the head.
- Block timestamps, to put each rescue on its UTC day.

The `to` topic is the wallet that rescued the cat, which gives the wallet counts.

## Run it

You need Python 3 and a free API token from [envio.dev/app/api-tokens](https://envio.dev/app/api-tokens). There's nothing else to install.

```bash
export ENVIO_API_TOKEN=your-token
python3 script.py
```

It reads about 25K events and takes under a minute. It also writes `daily.json` with the count for every day. Output from a run on 14 Dec 2026.

```
25,344 cats rescued on 232 days (UTC)

Busiest days
  2021-03-12  19,681 cats  2,865 wallets  top 10 wallets 8.9%
  2017-08-10     476 cats     53 wallets  top 10 wallets 53.4%
  2017-08-11     396 cats     42 wallets  top 10 wallets 76.0%
  2017-08-27     242 cats      3 wallets  top 10 wallets 100.0%
  2017-08-12     213 cats     29 wallets  top 10 wallets 78.9%

Before 2021-03-12: 5,663 cats. On it: 19,681.
```

## Change the window or chain

- **Hours instead of days.** Replace `.date().isoformat()` in the loop with `.strftime("%Y-%m-%d %H")` to see how the rescue day built up.
- **Other events.** MoonCatRescue also emits adoption and naming events. Drop the topic filter to pull every log from the contract and count them by `topic0`.
- **Another contract.** Swap `MOONCAT_RESCUE`, `CAT_RESCUED` and `START_BLOCK` to run the same daily count on any event.

## Check the numbers

- `remainingCats()` on the contract returns 0 over a public Ethereum RPC, so every one of the 25,344 rescuable cats is taken, which matches the total here.
- `rescueIndex()` returns 25,440, which is the 25,344 rescues plus the 96 genesis cats the contract added separately.
- Counting `CatRescued` logs over a public RPC with `eth_getLogs` across the 12 March 2021 blocks (12,021,070 to 12,025,361) gives the same 19,681.

## Build your own with an AI agent

Paste this into Claude Code, Cursor or any coding agent.

```text
Read script.py and README.md in this folder. It uses HyperSync
(https://docs.envio.dev/docs/HyperSync/overview) to count every
CatRescued event from MoonCatRescue on Ethereum per day. My HyperSync
token is in the ENVIO_API_TOKEN environment variable.

Change it to count rescues per hour on 12 March 2021 only, and print the
hour when half of that day's cats had been rescued. Keep the standard
library only.
```

The repo's `.claude/skills/` folder ships Envio's agent skills, so an agent working in a clone already knows the HyperSync query format.

## Links

- [HyperSync overview](https://docs.envio.dev/docs/HyperSync/overview)
- [HyperSync query reference](https://docs.envio.dev/docs/HyperSync/hypersync-query)
- [MoonCatRescue contract source](https://github.com/ponderware/MoonCatRescue-Contract)
- [MoonCatRescue](https://mooncatrescue.com)
- [Envio Discord](https://discord.gg/envio)
