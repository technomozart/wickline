"""Offline SOL spot scenarios. Decimal arithmetic, explicit assumptions, no network."""
import argparse
import json
import re
from decimal import Decimal, localcontext


def number(raw):
    if not isinstance(raw, str) or not re.fullmatch(r"[+-]?[0-9]{1,12}(?:\.[0-9]{1,12})?", raw):
        raise ValueError("Use ordinary decimal numbers with up to 12 digits on each side.")
    return Decimal(raw)


def plain(n):
    return format(n.normalize(), 'f') if n else "0"


def scenario(size, move, entry_fee, exit_fee, slip, fixed):
    n, m, buy, sell, impact, costs = map(number, (size, move, entry_fee, exit_fee, slip, fixed))
    if n <= 0 or costs < 0 or m < -100 or any(x < 0 or x >= 100 for x in (buy, sell, impact)):
        raise ValueError("Use positive size, nonnegative costs, move >= -100 and fees/slip in [0, 100).")
    with localcontext() as ctx:
        ctx.prec = 90
        initial = n * (1 + buy / 100)
        gross = n * (1 + m / 100)
        factor = (1 - impact / 100) * (1 - sell / 100)
        proceeds = gross * factor
        pnl = proceeds - initial - costs
        break_even = ((initial + costs) / (n * factor) - 1) * 100
        return {
            "model": "spot paper scenario in SOL",
            "assumptions": dict(zip(("size_sol", "move_pct", "buy_fee_pct", "sell_fee_pct",
                                     "extra_exit_slip_pct", "fixed_round_trip_sol"),
                                    map(plain, (n, m, buy, sell, impact, costs)))),
            "entry_including_buy_fee_sol": plain(initial),
            "gross_exit_sol": plain(gross),
            "exit_after_slip_and_sell_fee_sol": plain(proceeds),
            "net_pnl_sol": plain(pnl),
            "break_even_move_pct_approx": plain(break_even.quantize(Decimal("0.000001"))),
            "zero_recovery_pnl_same_costs_sol": plain(-initial - costs),
            "warning": "Illustration only. Execution, sale, and costs are uncertain.",
        }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for flag, help_text in (
        ("size", "spot notional in SOL, excluding costs"),
        ("move", "assumed price move in percent from entry fill, e.g. -30"),
        ("entry-fee", "additional buy fee percent"),
        ("exit-fee", "additional sell fee percent"),
        ("slip", "assumed extra exit deterioration percent"),
        ("fixed", "total fixed SOL costs for both legs"),
    ):
        p.add_argument("--" + flag, required=True, help=help_text)
    try:
        print(json.dumps(scenario(**vars(p.parse_args())), indent=2))
    except ValueError as error:
        p.error(str(error))
