# Paper rehearsal

Use for an unleveraged long spot scenario measured in SOL. Ask for missing assumptions, or offer a clearly labeled illustration if the user just wants an example. Keep the inputs and output separate from observed market data. Never infer wallet size or risk tolerance. Never treat the entered stop as a guaranteed sale.

Run from the skill directory with Python 3.9+ (on Windows, use `python` if needed). No network requests.

```sh
python3 -B scripts/paper.py --size 0.5 --move -30 --entry-fee 1 --exit-fee 1 --slip 5 --fixed 0.002
```

Here, 0.5 SOL is the amount exchanged before fees. The user assumes a 30% drop in SOL terms from their entry fill, then another 5% deterioration relative to that hypothetical exit, a 1% fee on each trade value, and 0.002 SOL total fixed costs. None of these are default Axiom rates.

- Entry outlay including buy fee is 0.505 SOL. Gross exit is 0.35 SOL. After extra slippage and the sell fee it returns 0.329175 SOL.
- Subtract outlay and fixed costs to get **−0.177825 SOL**. With zero recovery and those same costs the result is **−0.507 SOL**.
- The break-even move solves for the price change that covers those modeled costs. The script reports it rounded to six decimal places.

Ask how much the pool would return for the entire position. Compare different sizes on the same route and timestamp, using visible read-only quotes if available. If a quote already includes impact or fees, avoid counting them twice. Slippage tolerance is a setting, not a forecast. A stale quote, exhausted pool, priority fees, failed transactions, rent and transfer restrictions can change the outcome. With no reliable quote, leave sellability unresolved.

For a post-trade review use actual receipts instead. See [settlement and perpetuals](axiom.md), [Solana fees](https://solana.com/docs/core/fees) and [Axiom documentation](https://axiom.trade/docs).
