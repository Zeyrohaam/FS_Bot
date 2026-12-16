from __future__ import annotations

from copy import deepcopy

from config import PREMIUM_PRICES, STARS_PRICES
from database import db

DEFAULT_STAR_RATES = [
    {"min": 50, "max": 149, "rate": 0.73},
    {"min": 150, "max": 499, "rate": 0.715},
    {"min": 500, "max": 1499, "rate": 0.692},
    {"min": 1500, "max": 10000, "rate": 0.674},
]
DEFAULT_STAR_PACKAGES = {int(k): float(v) for k, v in STARS_PRICES.items()}
DEFAULT_PREMIUM_PRICES = {int(k): float(v) for k, v in PREMIUM_PRICES.items()}
PACKAGE_SIZES = [50, 100, 150, 200, 250, 500]
DEFAULT_TON_RATE = 200.0
DEFAULT_BONUS_WAGER_X = 2.0


def _default_pricing_settings() -> dict:
    return {
        "star_rates": deepcopy(DEFAULT_STAR_RATES),
        "star_packages": deepcopy(DEFAULT_STAR_PACKAGES),
        "premium_prices": deepcopy(DEFAULT_PREMIUM_PRICES),
        "ton_rate": DEFAULT_TON_RATE,
        "star_packages_ton": {},
        "premium_prices_ton": {},
        "bonus_wager_x": DEFAULT_BONUS_WAGER_X,
    }


def ensure_pricing_settings() -> dict:
    db.refresh_pricing_settings()
    settings = getattr(db, "pricing_settings", None)
    if not isinstance(settings, dict):
        db.pricing_settings = _default_pricing_settings()
        db.save_data()
        return db.pricing_settings

    defaults = _default_pricing_settings()
    changed = False
    for key, default_val in defaults.items():
        if key not in settings:
            settings[key] = default_val
            changed = True
    if changed:
        db.save_data()
    return settings


def get_ton_rate() -> float:
    settings = ensure_pricing_settings()
    try:
        rate = float(settings.get("ton_rate", DEFAULT_TON_RATE))
        if rate > 0:
            return rate
    except Exception:
        pass
    return DEFAULT_TON_RATE


def update_ton_rate(new_rate: float) -> None:
    rate = float(new_rate)
    if rate <= 0:
        raise ValueError("Курс TON должен быть больше 0")
    ensure_pricing_settings()["ton_rate"] = round(rate, 4)
    db.save_data()


def get_bonus_wager_x() -> float:
    settings = ensure_pricing_settings()
    try:
        val = float(settings.get("bonus_wager_x", DEFAULT_BONUS_WAGER_X))
        if val >= 0:
            return val
    except Exception:
        pass
    return DEFAULT_BONUS_WAGER_X


def update_bonus_wager_x(new_x: float) -> None:
    val = float(new_x)
    if val < 0:
        raise ValueError("Вейджер не может быть меньше 0")
    ensure_pricing_settings()["bonus_wager_x"] = round(val, 2)
    db.save_data()


def get_star_rates() -> list[tuple[int, int, float]]:
    settings = ensure_pricing_settings()
    rates = []
    for item in settings.get("star_rates", []):
        try:
            rates.append((int(item["min"]), int(item["max"]), float(item["rate"])))
        except Exception:
            continue
    return rates or [(x["min"], x["max"], x["rate"]) for x in DEFAULT_STAR_RATES]


def get_star_packages() -> dict[int, float]:
    settings = ensure_pricing_settings()
    result: dict[int, float] = {}
    for key, value in settings.get("star_packages", {}).items():
        try:
            result[int(key)] = float(value)
        except Exception:
            continue
    return result or deepcopy(DEFAULT_STAR_PACKAGES)


def get_star_packages_ton() -> dict[int, float]:
    settings = ensure_pricing_settings()
    raw = settings.get("star_packages_ton", {})
    manual: dict[int, float] = {}
    if isinstance(raw, dict):
        for key, value in raw.items():
            try:
                k = int(key)
                v = float(value)
                if k > 0 and v > 0:
                    manual[k] = round(v, 4)
            except Exception:
                continue
    if manual:
        return manual
    ton_rate = get_ton_rate()
    return {
        int(stars): round(float(uah_price) / ton_rate, 4)
        for stars, uah_price in sorted(get_star_packages().items())
    }


def get_premium_prices() -> dict[int, float]:
    settings = ensure_pricing_settings()
    result: dict[int, float] = {}
    for key, value in settings.get("premium_prices", {}).items():
        try:
            result[int(key)] = float(value)
        except Exception:
            continue
    return result or deepcopy(DEFAULT_PREMIUM_PRICES)


def get_premium_prices_ton() -> dict[int, float]:
    settings = ensure_pricing_settings()
    raw = settings.get("premium_prices_ton", {})
    manual: dict[int, float] = {}
    if isinstance(raw, dict):
        for key, value in raw.items():
            try:
                k = int(key)
                v = float(value)
                if k > 0 and v > 0:
                    manual[k] = round(v, 4)
            except Exception:
                continue
    if manual:
        return manual
    ton_rate = get_ton_rate()
    return {
        int(months): round(float(uah_price) / ton_rate, 4)
        for months, uah_price in sorted(get_premium_prices().items())
    }


def get_star_rate_for_amount(stars: int) -> float:
    for min_stars, max_stars, rate in get_star_rates():
        if min_stars <= stars <= max_stars:
            return float(rate)
    raise ValueError("Количество звёзд вне допустимого диапазона")


def calculate_dynamic_star_price(stars: int) -> float:
    return round(stars * get_star_rate_for_amount(stars), 2)


def get_star_price_ton(stars: int) -> float:
    stars_int = int(stars)
    packages_ton = get_star_packages_ton()
    if stars_int in packages_ton:
        return round(float(packages_ton[stars_int]), 4)

    settings = ensure_pricing_settings()
    has_manual_ton = bool(isinstance(settings.get("star_packages_ton"), dict) and settings.get("star_packages_ton"))
    if has_manual_ton and packages_ton:
        points = sorted((amount, price) for amount, price in packages_ton.items() if amount > 0 and price > 0)
        if points:
            lower = None
            upper = None
            for amount, price in points:
                if amount < stars_int:
                    lower = (amount, price)
                    continue
                if amount > stars_int:
                    upper = (amount, price)
                    break
            if lower and upper:
                x0, y0 = lower
                x1, y1 = upper
                ratio = (stars_int - x0) / (x1 - x0)
                return round(y0 + (y1 - y0) * ratio, 4)
            if lower:
                x0, y0 = lower
                return round(stars_int * (y0 / x0), 4)
            x1, y1 = points[0]
            return round(stars_int * (y1 / x1), 4)

    ton_rate = get_ton_rate()
    try:
        uah_price = calculate_dynamic_star_price(stars_int)
    except ValueError:
        packages_uah = get_star_packages()
        points = sorted((amount, price) for amount, price in packages_uah.items() if amount > 0 and price > 0)
        if not points:
            raise
        x0, y0 = points[-1]
        uah_price = stars_int * (y0 / x0)
    return round(float(uah_price) / ton_rate, 4)


def get_premium_price_ton(months: int) -> float:
    months_int = int(months)
    prices_ton = get_premium_prices_ton()
    if months_int in prices_ton:
        return round(float(prices_ton[months_int]), 4)
    prices_uah = get_premium_prices()
    if months_int in prices_uah:
        return round(float(prices_uah[months_int]) / get_ton_rate(), 4)
    raise ValueError(f"Некорректный срок Premium: {months}")


def rebuild_star_packages_from_rates() -> dict[int, float]:
    packages = {size: calculate_dynamic_star_price(size) for size in PACKAGE_SIZES}
    ensure_pricing_settings()["star_packages"] = packages
    db.save_data()
    return packages


def update_star_rates(new_rates: list[tuple[int, int, float]]) -> None:
    ensure_pricing_settings()["star_rates"] = [
        {"min": int(min_stars), "max": int(max_stars), "rate": float(rate)}
        for min_stars, max_stars, rate in new_rates
    ]
    # Keep star packages manual. Rates are informational for calculator/admin views only.
    db.save_data()


def update_star_packages(new_packages: dict[int, float]) -> None:
    ensure_pricing_settings()["star_packages"] = {int(k): float(v) for k, v in new_packages.items()}
    db.save_data()


def update_star_packages_ton(new_packages: dict[int, float] | None) -> None:
    if not new_packages:
        ensure_pricing_settings()["star_packages_ton"] = {}
    else:
        ensure_pricing_settings()["star_packages_ton"] = {
            int(k): round(float(v), 4) for k, v in new_packages.items()
        }
    db.save_data()


def update_premium_prices(new_prices: dict[int, float]) -> None:
    ensure_pricing_settings()["premium_prices"] = {int(k): float(v) for k, v in new_prices.items()}
    db.save_data()


def update_premium_prices_ton(new_prices: dict[int, float] | None) -> None:
    if not new_prices:
        ensure_pricing_settings()["premium_prices_ton"] = {}
    else:
        ensure_pricing_settings()["premium_prices_ton"] = {
            int(k): round(float(v), 4) for k, v in new_prices.items()
        }
    db.save_data()
