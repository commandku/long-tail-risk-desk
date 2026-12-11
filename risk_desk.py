#!/usr/bin/env python3
"""Long Tail Risk Desk.

A pre-trade risk checker for long tail Solana tokens. Before you trade a
small token, this tool answers three plain questions from live CoinGecko
onchain pool data:

1. How deep is the pool, really? (liquidity, volume, volume to liquidity)
2. How much would my size move the price? (estimated price impact for
   example position sizes, constant product model)
3. What is the largest position that stays small versus the pool?
   (safe size cap: 1 percent of pool liquidity)

Every token gets a risk score from 0 (calm) to 100 (dangerous) and a
plain verdict: OK to check, Careful, or Avoid, with the reason for every
number. Read only: no wallet, no signing, no real trades. It never tells
you to buy or sell, it only measures how risky a size would be.

Data: CoinGecko API, onchain trending pools on the Solana network.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.request
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
SAMPLE_PATH = HERE / "sample_data.json"
REPORT_PATH = HERE / "last_report.json"
CG_PRO_BASE = "https://pro-api.coingecko.com/api/v3"
CG_DEMO_BASE = "https://api.coingecko.com/api/v3"
EXAMPLE_SIZES = (100, 500, 1000)
SAFE_FRACTION = 0.01  # safe position cap: 1 percent of pool liquidity


@dataclass
class Token:
    name: str
    symbol: str
    mint: str
    price_usd: float
    liquidity_usd: float
    volume_24h_usd: float
    buys_24h: int
    sells_24h: int
    price_change_24h: float
    fdv_usd: float
    pool_age_hours: float


@dataclass
class RiskReport:
    symbol: str
    name: str
    mint: str
    solscan: str
    price_usd: float
    liquidity_usd: float
    volume_24h_usd: float
    volume_to_liquidity: float
    price_impact_pct: dict
    safe_max_usd: float
    risk_score: int
    verdict: str
    reasons: list = field(default_factory=list)


def price_impact_pct(liquidity_usd: float, size_usd: float) -> float:
    """Estimated price impact of one buy, constant product model.

    A pool holds roughly half its liquidity on the quote side, so the
    quote reserve R is liquidity / 2. Buying with S dollars against a
    constant product pool gives an average fill worse than spot by about
    S / (R + S). That fraction, in percent, is the estimate. It is a
    transparent approximation, not a quote: real pools can be
    concentrated or routed across venues.
    """
    reserve = liquidity_usd / 2.0
    if reserve <= 0:
        return 100.0
    return 100.0 * size_usd / (reserve + size_usd)


def assess(token: Token) -> RiskReport:
    liq = token.liquidity_usd
    vol = token.volume_24h_usd
    ratio = vol / liq if liq > 0 else 0.0
    impacts = {str(s): round(price_impact_pct(liq, s), 2) for s in EXAMPLE_SIZES}
    safe_max = liq * SAFE_FRACTION
    reasons: list[str] = []
    score = 0

    # Liquidity depth: the single biggest risk in long tail tokens.
    if liq >= 250_000:
        reasons.append(f"Liquidity ${liq:,.0f} is deep for a long tail pool.")
    elif liq >= 100_000:
        score += 10
        reasons.append(f"Liquidity ${liq:,.0f} is workable, but exits still move price.")
    elif liq >= 50_000:
        score += 20
        reasons.append(f"Liquidity ${liq:,.0f} is thin. Keep size small.")
    elif liq >= 20_000:
        score += 35
        reasons.append(f"Liquidity ${liq:,.0f} is very thin. Even $500 is a big share.")
    else:
        score += 50
        reasons.append(f"Liquidity ${liq:,.0f} is dangerously thin. One seller can drain it.")

    # Volume versus liquidity: churn or a dead pool both add risk.
    if ratio > 5:
        score += 20
        reasons.append(
            f"Volume is {ratio:.1f}x liquidity in 24h. That is churn, not depth."
        )
    elif ratio > 2:
        score += 12
        reasons.append(f"Volume is {ratio:.1f}x liquidity in 24h. Busy and jumpy.")
    elif ratio >= 0.3:
        reasons.append(f"Volume is {ratio:.2f}x liquidity in 24h. A normal pace.")
    elif ratio > 0:
        score += 15
        reasons.append(
            f"Volume is only {ratio:.2f}x liquidity in 24h. Quiet pool, hard exit."
        )
    else:
        score += 15
        reasons.append("No 24h volume reported. Treat the pool as illiquid.")

    # Liquidity versus fully diluted value: a tiny float backing a big number.
    if token.fdv_usd > 0:
        backing = liq / token.fdv_usd
        if backing < 0.02:
            score += 15
            reasons.append(
                f"Liquidity backs only {backing * 100:.1f}% of FDV. The headline "
                "value rests on a very small pool."
            )
        elif backing < 0.05:
            score += 8
            reasons.append(f"Liquidity backs {backing * 100:.1f}% of FDV. Light backing.")
        else:
            reasons.append(f"Liquidity backs {backing * 100:.1f}% of FDV. Reasonable.")

    # Pool age: brand new pools fail most often.
    if token.pool_age_hours < 24:
        score += 15
        reasons.append(f"Pool is {token.pool_age_hours:.0f}h old. New pools are fragile.")
    elif token.pool_age_hours < 72:
        score += 8
        reasons.append(f"Pool is {token.pool_age_hours:.0f}h old. Still young.")
    else:
        reasons.append(f"Pool is {token.pool_age_hours / 24:.0f} days old. It has survived.")

    # 24h move: extreme moves mean the price you see may not hold.
    move = abs(token.price_change_24h)
    if move > 100:
        score += 10
        reasons.append(
            f"Price moved {token.price_change_24h:+.0f}% in 24h. Entries here chase."
        )
    elif move > 50:
        score += 5
        reasons.append(f"Price moved {token.price_change_24h:+.0f}% in 24h. Volatile day.")

    reasons.append(
        "Estimated price impact: "
        + ", ".join(f"${s} costs about {impacts[str(s)]:.2f}%" for s in EXAMPLE_SIZES)
        + "."
    )
    reasons.append(
        f"Safe size cap at 1% of liquidity: about ${safe_max:,.0f}. "
        "Above that, your own order becomes the market."
    )

    score = min(score, 100)
    if score < 30:
        verdict = "OK to check"
    elif score < 60:
        verdict = "Careful"
    else:
        verdict = "Avoid"

    return RiskReport(
        symbol=token.symbol,
        name=token.name,
        mint=token.mint,
        solscan=f"https://solscan.io/token/{token.mint}" if token.mint else "",
        price_usd=token.price_usd,
        liquidity_usd=round(liq, 2),
        volume_24h_usd=round(vol, 2),
        volume_to_liquidity=round(ratio, 3),
        price_impact_pct=impacts,
        safe_max_usd=round(safe_max, 2),
        risk_score=score,
        verdict=verdict,
        reasons=reasons,
    )


def parse_pools(payload: dict) -> list[Token]:
    """Parse CoinGecko onchain trending pools, one row per token mint."""
    tokens: list[Token] = []
    for pool in payload.get("data", []):
        attrs = pool.get("attributes", {})
        rel = pool.get("relationships", {})
        base_token = (rel.get("base_token") or {}).get("data") or {}
        mint = str(base_token.get("id", "")).removeprefix("solana_")
        txns = (attrs.get("transactions") or {}).get("h24", {})
        created = attrs.get("pool_created_at")
        age_hours = 9999.0
        if created:
            try:
                born = datetime.fromisoformat(created.replace("Z", "+00:00"))
                age_hours = (datetime.now(timezone.utc) - born).total_seconds() / 3600
            except ValueError:
                pass
        tokens.append(
            Token(
                name=attrs.get("name", "unknown"),
                symbol=str(attrs.get("name", "?")).split("/")[0].strip(),
                mint=mint,
                price_usd=float(attrs.get("base_token_price_usd") or 0),
                liquidity_usd=float(attrs.get("reserve_in_usd") or 0),
                volume_24h_usd=float((attrs.get("volume_usd") or {}).get("h24") or 0),
                buys_24h=int(txns.get("buys") or 0),
                sells_24h=int(txns.get("sells") or 0),
                price_change_24h=float(
                    (attrs.get("price_change_percentage") or {}).get("h24") or 0
                ),
                fdv_usd=float(attrs.get("fdv_usd") or 0),
                pool_age_hours=age_hours,
            )
        )
    best: dict[str, Token] = {}
    for token in tokens:
        key = token.mint or token.symbol
        if key not in best or token.liquidity_usd > best[key].liquidity_usd:
            best[key] = token
    return list(best.values())


def load_sample() -> list[Token]:
    rows = json.loads(SAMPLE_PATH.read_text(encoding="utf-8"))
    return [Token(**row) for row in rows]


def load_live(api_key: str, pro: bool) -> list[Token]:
    base = CG_PRO_BASE if pro else CG_DEMO_BASE
    header = "x-cg-pro-api-key" if pro else "x-cg-demo-api-key"
    req = urllib.request.Request(
        f"{base}/onchain/networks/solana/trending_pools?page=1",
        headers={"Accept": "application/json", header: api_key},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    return parse_pools(payload)


def main() -> int:
    parser = argparse.ArgumentParser(description="Long Tail Risk Desk")
    parser.add_argument("--sample", action="store_true", help="offline sample data")
    parser.add_argument("--live", action="store_true",
                        help="live CoinGecko data, needs COINGECKO_API_KEY in env")
    parser.add_argument("--from-file", metavar="PATH",
                        help="read a saved CoinGecko trending pools JSON file")
    parser.add_argument("--json", action="store_true", help="print JSON only")
    args = parser.parse_args()

    if args.from_file:
        payload = json.loads(Path(args.from_file).read_text(encoding="utf-8"))
        tokens = parse_pools(payload)
        source = "CoinGecko API onchain trending pools, Solana network, saved response"
    elif args.live:
        api_key = os.environ.get("COINGECKO_API_KEY", "")
        if not api_key:
            print("Set COINGECKO_API_KEY in your environment, or run --sample.",
                  file=sys.stderr)
            return 2
        tokens = load_live(api_key, pro=os.environ.get("COINGECKO_PRO") == "1")
        source = "CoinGecko API onchain trending pools, Solana network, live"
    else:
        tokens = load_sample()
        source = "Offline sample data shaped like CoinGecko onchain pools"

    reports = sorted((assess(t) for t in tokens), key=lambda r: r.risk_score)
    output = {
        "tool": "Long Tail Risk Desk",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source": source,
        "attribution": "Data by CoinGecko API",
        "tokens_checked": len(reports),
        "reports": [asdict(r) for r in reports],
    }
    REPORT_PATH.write_text(json.dumps(output, indent=2), encoding="utf-8")

    if args.json:
        print(json.dumps(output, indent=2))
        return 0

    print("Long Tail Risk Desk, pre-trade risk check for Solana long tail tokens")
    print(f"Source: {source}")
    print(f"Tokens checked: {len(reports)}   Data by CoinGecko API\n")
    for r in reports:
        imp = r.price_impact_pct
        print(f"[{r.verdict}] {r.symbol}  risk {r.risk_score}/100")
        print(f"  liquidity ${r.liquidity_usd:,.0f}  volume 24h ${r.volume_24h_usd:,.0f}"
              f"  vol/liq {r.volume_to_liquidity:.2f}x")
        print(f"  price impact est: $100 {imp['100']:.2f}%  $500 {imp['500']:.2f}%"
              f"  $1000 {imp['1000']:.2f}%   safe cap ${r.safe_max_usd:,.0f}")
        for reason in r.reasons:
            print(f"  - {reason}")
        if r.solscan:
            print(f"  {r.solscan}")
        print()
    print(f"Report written to {REPORT_PATH.name}. Read only, no trades placed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
