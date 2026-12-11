# Demo video script, under 3 minutes

0:00 Problem. Show a thin Solana pool. Say: traders lose on small tokens
from sizing wrong, not only picking wrong. The pool looks fine until your
own order moves it.

0:25 The tool. Run python3 risk_desk.py --live. 19 tokens checked from
CoinGecko onchain trending pools on Solana, sorted by risk score.

0:55 Read a calm one. CATE, risk 0 of 100, liquidity about 1.2 million
dollars, a 1000 dollar buy costs an estimated 0.16 percent, safe cap
about 12257 dollars. Verdict OK to check, and what that means and does
not mean.

1:30 Read a trap. Punch looks hot, but volume is 34 times liquidity.
Churn, not depth, so Careful at 30 of 100. Then an Avoid token where
1000 dollars costs over 10 percent and the safe cap is under 200 dollars.

2:10 The model. One slide: reserve is half the liquidity, impact is size
over reserve plus size. Transparent estimate, not a quote. Safe cap is
1 percent of liquidity.

2:35 Dashboard and close. Open index.html, table with verdict colors,
impact, safe caps, Solscan links, CoinGecko attribution. Read only, no
wallet, no trades. Scout selects candidates, Risk Desk sizes positions.
