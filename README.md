# Long Tail Risk Desk

Demo video: https://x.com/0xGracetyn/status/2131475990224543792

A pre-trade risk checker for long tail Solana tokens, built for the Long
Tail hackathon Trading and Financial Markets track.

Traders lose money on small tokens less from picking wrong and more from
sizing wrong: the pool is thinner than it looks, their own order moves the
price, and the exit costs more than the entry promised. Risk Desk measures
that before any trade. For every trending Solana pool it reports liquidity,
24h volume, the volume to liquidity ratio, estimated price impact for
example sizes of 100, 500, and 1000 dollars, a safe position cap, a risk
score from 0 to 100, and a plain verdict: OK to check, Careful, or Avoid,
with the reason behind every number.

## How this differs from Long Tail Scout

The same team also entered Long Tail Scout in the AI Agents track. Scout
picks candidates: five voices vote on whether a token is worth attention.
Risk Desk does a different job for a different moment. It assumes you
already have a token in mind and asks how risky a position size would be
in that pool. Scout selects, Risk Desk sizes. Different product, different
track, no shared verdict logic.

## Live run

First live run, 12 December 2026, CoinGecko onchain trending pools on
Solana: 19 unique tokens checked. 5 verdicts OK to check, 7 Careful,
7 Avoid. CATE scored 0 of 100 with 1225738 dollars of liquidity and an
estimated 0.16 percent impact on a 1000 dollar buy. Punch, a strong
momentum token, still landed Careful at 30 of 100 because its 24h volume
was 34 times its liquidity, churn rather than depth. The thinnest pools
showed over 10 percent estimated impact on a 1000 dollar buy, with safe
caps under 200 dollars. Full output in live_report.txt, raw pool response
in live_pools.json, machine readable report in last_report.json.

## Setup

Python 3.10 or newer, standard library only, nothing to install.

Offline sample, no key needed:

    python3 risk_desk.py --sample

Live CoinGecko data:

    cp .env.example .env
    # put your key in .env, then export it in your shell
    export COINGECKO_API_KEY=your_key_here
    export COINGECKO_PRO=1
    python3 risk_desk.py --live

Replay a saved CoinGecko response:

    python3 risk_desk.py --from-file live_pools.json

Dashboard: open index.html in a browser. It renders the embedded latest
report and refreshes from last_report.json when served over http.

## How Coingecko API is used

CoinGecko API is the core data source. Risk Desk calls the onchain
trending pools endpoint for the Solana network
(/onchain/networks/solana/trending_pools) and uses pool reserve in USD as
liquidity, 24h volume, transactions, price change, FDV, and pool creation
time. Every number in the report traces back to that response. Data by
CoinGecko API, attributed in the CLI output, the JSON report, and the
dashboard.

## How Solana is used

The tool is Solana specific end to end: it reads Solana network pools,
deduplicates by Solana token mint address, keeps the deepest pool per
mint, and links every token to its Solscan page so a trader can verify
the mint onchain before acting.

## Price impact model

Transparent constant product estimate. A pool holds roughly half its
liquidity on the quote side, so quote reserve R is liquidity divided by
2. Buying with S dollars fills on average about S / (R + S) worse than
spot. That fraction, in percent, is the reported estimate for sizes of
100, 500, and 1000 dollars. It is an approximation, not a quote:
concentrated liquidity and multi venue routing change real fills, which
is exactly why the tool also reports a safe cap of 1 percent of pool
liquidity, the size where your own order stays small versus the pool.

## Risk score

0 is calm, 100 is dangerous. Points come from thin liquidity, volume to
liquidity churn or a dead pool, light liquidity backing versus FDV, young
pool age, and extreme 24h moves. Under 30 is OK to check, 30 to 59 is
Careful, 60 and above is Avoid. OK to check never means buy. It means
the pool can absorb a small size without punishing you.

## Safety

Read only by design. No wallet connection, no signing, no real trades, no
buy or sell advice. API keys live only in your environment, never in this
repo. .env.example carries placeholders only.

## Screenshots

docs/screenshot-dashboard.png, docs/screenshot-verdicts.png,
docs/screenshot-impact.png
