"""Currency conversion service using Frankfurter v2 with offline Demo fallback."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Dict
import httpx

from ..config import get_settings
from ..models.schemas import CurrencyConvertResponse, DataLabel

# Fallback rates relative to INR (1 unit of foreign currency = X INR)
FALLBACK_TO_INR: Dict[str, float] = {
    "INR": 1.0,
    "USD": 84.50,
    "EUR": 91.20,
    "GBP": 107.40,
    "AED": 23.01,
    "SGD": 62.80,
    "JPY": 0.56,
    "THB": 2.48,
    "AUD": 54.90,
    "CAD": 60.10,
    "MYR": 19.10,
    "IDR": 0.0053,
}

DESTINATION_CURRENCY_MAP: Dict[str, str] = {
    "singapore": "SGD",
    "usa": "USD",
    "new york": "USD",
    "san francisco": "USD",
    "dubai": "AED",
    "uae": "AED",
    "abu dhabi": "AED",
    "london": "GBP",
    "uk": "GBP",
    "paris": "EUR",
    "rome": "EUR",
    "barcelona": "EUR",
    "europe": "EUR",
    "tokyo": "JPY",
    "japan": "JPY",
    "kyoto": "JPY",
    "bangkok": "THB",
    "thailand": "THB",
    "phuket": "THB",
    "bali": "IDR",
    "indonesia": "IDR",
    "kuala lumpur": "MYR",
    "malaysia": "MYR",
    "sydney": "AUD",
    "australia": "AUD",
    "toronto": "CAD",
    "canada": "CAD",
}


def infer_currency_for_destination(destination: str) -> str:
    lowered = destination.lower()
    for key, code in DESTINATION_CURRENCY_MAP.items():
        if key in lowered:
            return code
    return "INR"


async def convert_currency(
    amount: float, from_currency: str, to_currency: str = "INR"
) -> CurrencyConvertResponse:
    src = from_currency.upper().strip()
    dst = to_currency.upper().strip()
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    if src == dst:
        inr_val = amount if dst == "INR" else amount * FALLBACK_TO_INR.get(src, 1.0)
        return CurrencyConvertResponse(
            amount=round(amount, 2),
            from_currency=src,
            to_currency=dst,
            converted_amount=round(amount, 2),
            rate=1.0,
            inr_equivalent=round(inr_val, 2),
            last_updated=now_iso,
            data_label="Live",
        )

    # 1. Try Frankfurter v2 (no API key required)
    try:
        async with httpx.AsyncClient(timeout=6.0) as client:
            resp = await client.get(
                "https://api.frankfurter.dev/v1/latest",
                params={"base": src, "symbols": f"{dst},INR" if dst != "INR" else "INR"},
            )
            if resp.status_code == 200:
                payload = resp.json()
                rates = payload.get("rates", {})
                if dst in rates:
                    rate = float(rates[dst])
                    converted = amount * rate
                    if dst == "INR":
                        inr_eq = converted
                    elif "INR" in rates:
                        inr_eq = amount * float(rates["INR"])
                    else:
                        inr_eq = amount * FALLBACK_TO_INR.get(src, 1.0)
                    return CurrencyConvertResponse(
                        amount=round(amount, 2),
                        from_currency=src,
                        to_currency=dst,
                        converted_amount=round(converted, 2),
                        rate=round(rate, 4),
                        inr_equivalent=round(inr_eq, 2),
                        last_updated=payload.get("date", now_iso),
                        data_label="Live",
                    )
    except Exception:
        pass

    # 2. Optional ExchangeRate-API fallback if key is configured
    settings = get_settings()
    if settings.exchangerate_api_key:
        try:
            async with httpx.AsyncClient(timeout=6.0) as client:
                url = f"https://v6.exchangerate-api.com/v6/{settings.exchangerate_api_key}/latest/{src}"
                resp = await client.get(url)
                if resp.status_code == 200:
                    rates = resp.json().get("conversion_rates", {})
                    if dst in rates:
                        rate = float(rates[dst])
                        converted = amount * rate
                        inr_eq = converted if dst == "INR" else amount * float(rates.get("INR", FALLBACK_TO_INR.get(src, 1.0)))
                        return CurrencyConvertResponse(
                            amount=round(amount, 2),
                            from_currency=src,
                            to_currency=dst,
                            converted_amount=round(converted, 2),
                            rate=round(rate, 4),
                            inr_equivalent=round(inr_eq, 2),
                            last_updated=now_iso,
                            data_label="Live",
                        )
        except Exception:
            pass

    # 3. Offline Demo fallback
    src_in_inr = FALLBACK_TO_INR.get(src, 84.5)
    dst_in_inr = FALLBACK_TO_INR.get(dst, 1.0)
    rate = src_in_inr / dst_in_inr
    converted = amount * rate
    inr_eq = amount * src_in_inr
    label: DataLabel = "Demo"
    return CurrencyConvertResponse(
        amount=round(amount, 2),
        from_currency=src,
        to_currency=dst,
        converted_amount=round(converted, 2),
        rate=round(rate, 4),
        inr_equivalent=round(inr_eq, 2),
        last_updated=f"{now_iso} (Offline Fallback)",
        data_label=label,
    )


async def get_supported_rates_to_inr() -> Dict[str, Dict[str, object]]:
    """Return a summary table of common currencies to INR."""
    codes = ["USD", "EUR", "GBP", "AED", "SGD", "JPY", "THB", "AUD"]
    results: Dict[str, Dict[str, object]] = {}
    for code in codes:
        res = await convert_currency(1.0, code, "INR")
        results[code] = {
            "rate_to_inr": res.rate,
            "data_label": res.data_label,
            "last_updated": res.last_updated,
        }
    return results

