from __future__ import annotations

import time

from utils.pricing import get_ton_rate

_DEFAULT_USD_UAH = 41.5


# ──────────────────────────────────────────────────────
# Sync API (for miniapp_backend / non-async callers)
# ──────────────────────────────────────────────────────

def get_ton_market_data() -> dict[str, float]:
    """Return market-compatible dict derived from manual TON/UAH rate."""
    rate = float(get_ton_rate())
    usd_uah = _DEFAULT_USD_UAH
    ton_usdt = round(rate / usd_uah, 6) if usd_uah > 0 else 0.0
    return {
        "ton_uah": rate,
        "ton_usdt": ton_usdt,
        "usd_uah": usd_uah,
        "updated_at": time.time(),
    }


def get_ton_uah_rate() -> float:
    return float(get_ton_rate())


def get_ton_uah_sell_rate(markup_percent: float = 10.0) -> float:
    base_rate = get_ton_uah_rate()
    return base_rate * (1 + markup_percent / 100)


def uah_to_ton(uah_amount: float) -> float | None:
    rate = get_ton_uah_rate()
    if not rate or rate <= 0:
        return None
    return round(float(uah_amount) / rate, 4)


def ton_to_uah_buy_price(ton_amount: float, markup_percent: float = 10.0) -> dict[str, float]:
    data = get_ton_market_data()
    ton_amount = float(ton_amount)
    base_uah_per_ton = float(data["ton_uah"])
    final_uah_per_ton = base_uah_per_ton * (1 + markup_percent / 100)
    base_total_uah = ton_amount * base_uah_per_ton
    final_total_uah = ton_amount * final_uah_per_ton
    ton_usdt = float(data["ton_usdt"])
    final_total_usdt = ton_amount * ton_usdt * (1 + markup_percent / 100)

    return {
        "ton_amount": ton_amount,
        "ton_usdt": ton_usdt,
        "usd_uah": float(data["usd_uah"]),
        "base_uah_per_ton": base_uah_per_ton,
        "final_uah_per_ton": final_uah_per_ton,
        "base_total_uah": base_total_uah,
        "final_total_uah": final_total_uah,
        "final_total_usdt": final_total_usdt,
        "updated_at": float(data["updated_at"]),
        "markup_percent": float(markup_percent),
    }


# ──────────────────────────────────────────────────────
# Async API (for aiogram handlers)
# ──────────────────────────────────────────────────────

async def async_get_ton_market_data() -> dict[str, float]:
    return get_ton_market_data()


async def async_get_ton_uah_rate() -> float:
    return get_ton_uah_rate()


async def async_uah_to_ton(uah_amount: float) -> float | None:
    return uah_to_ton(uah_amount)


async def async_ton_to_uah_buy_price(ton_amount: float, markup_percent: float = 10.0) -> dict[str, float]:
    return ton_to_uah_buy_price(ton_amount, markup_percent=markup_percent)
