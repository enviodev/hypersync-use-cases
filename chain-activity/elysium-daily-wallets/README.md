# Elysium daily wallets

Counts the unique wallets that sent a transaction on Elysium (chain 99901) each UTC day, using HyperSync. On 1 Dec 2026 that was 78,509 wallets, up from 7,862 on 22 Nov. 48,740 of them had sent more than five transactions on Elysium. `callers.py` counts the wallets that called a list of contracts on one day.

The script finds each day's first and last block by timestamp over HyperRPC, then streams every transaction in that range from HyperSync with only the `from` and `nonce` fields selected. Each sender counts once per day. It also counts senders whose highest nonce that day is 5 or more, to separate wallets with some history from brand new ones.

Swap the chain ID in the two URLs and the same script counts daily wallets on any chain HyperSync supports.

## Run it

```bash
export ENVIO_API_TOKEN=<your token>
python3 daily_wallets.py 2026-11-09 2026-12-01
```

Output is one CSV line per day: date, first block, end block, transactions, unique senders, senders with nonce 5 or more.

## Check the numbers yourself

The Elysium explorer's Active accounts chart (elysium.kinetiq.xyz/stats, Accounts, last 30 days) shows the same daily figures. On 2 Dec 2026 it showed 136,696 for 9 Nov, 7,862 for 22 Nov and 78,509 for 1 Dec. This script returned 136,697, 7,862 and 78,509.
