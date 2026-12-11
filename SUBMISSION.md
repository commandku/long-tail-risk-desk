# Submission draft, Trading and Financial Markets track

Project name: Long Tail Risk Desk

Description:
Traders lose on long tail Solana tokens less from picking wrong and more
from sizing wrong. Long Tail Risk Desk is a pre-trade risk checker built
on live CoinGecko onchain pool data. For every trending Solana pool it
reports liquidity, 24h volume, volume to liquidity ratio, estimated price
impact for 100, 500, and 1000 dollar sizes using a transparent constant
product model, a safe position cap at 1 percent of pool liquidity, a risk
score from 0 to 100, and a plain verdict, OK to check, Careful, or Avoid,
with every number explained in simple words. First live run checked 19
tokens: 5 OK to check, 7 Careful, 7 Avoid. CATE scored 0 of 100 with an
estimated 0.16 percent impact on a 1000 dollar buy, while the thinnest
pools cost over 10 percent on the same size. Read only, no wallet, no
signing, no real trades. Every token links to Solscan for mint
verification. This is a separate project from our AI Agents entry Long
Tail Scout: Scout selects candidates, Risk Desk sizes positions.

Demo link: https://github.com/commandku/long-tail-risk-desk
Video link: https://x.com/0xGracetyn/status/2131475990224543792
X team: @0xGracetyn

Role of CoinGecko API: core data source, onchain trending pools on Solana
for liquidity, volume, transactions, price change, FDV, and pool age.
Every reported number traces to that response.

How Solana is used: Solana network pools only, deduplicated by token
mint, deepest pool kept per mint, Solscan link per token for onchain
verification.
