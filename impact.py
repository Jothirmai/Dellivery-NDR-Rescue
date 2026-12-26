"""Use the same incremental rescue definition in the desk and finance exports."""

from decimal import Decimal, InvalidOperation


def economics(spend, rescues):
    try:
        n = int(str(rescues))
        total = Decimal(str(spend))
        if not (0 <= n <= 100000000 and total.is_finite() and 0 <= total <= 10**12):
            raise ValueError()
    except (ValueError, InvalidOperation):
        raise ValueError("Invalid cost inputs")
    return dict(
        rescues=n,
        spend=float(total),
        unit=float(round(total / n, 2)) if n else None,
        net_low=float(150 * n - total),
        net_high=float(200 * n - total),
    )
