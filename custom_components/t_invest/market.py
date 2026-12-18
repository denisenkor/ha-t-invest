from __future__ import annotations

import logging
import xml.etree.ElementTree as ET

import aiohttp

_LOGGER = logging.getLogger(__name__)

MOEX_BASE = "https://iss.moex.com/iss"
CBR_URL = "https://www.cbr.ru/scripts/XML_daily.asp"
MARKET_UPDATE_INTERVAL = 300

INDEX_URL = (
    f"{MOEX_BASE}/engines/stock/markets/index/securities.json"
    "?iss.meta=off&iss.only=marketdata"
    "&marketdata.columns=SECID,BOARDID,CURRENTVALUE,UPDATETIME"
)
CNY_URL = (
    f"{MOEX_BASE}/engines/currency/markets/selt/boards/CETS/"
    "securities/CNYRUB_TOM.json"
    "?iss.meta=off&iss.only=marketdata"
    "&marketdata.columns=SECID,BOARDID,CURRENTVALUE,UPDATETIME"
)


class MarketDataError(Exception):
    """Ошибка получения рыночных котировок."""


async def _get_json(session: aiohttp.ClientSession, url: str) -> dict:
    async with session.get(
        url,
        timeout=aiohttp.ClientTimeout(total=20),
        headers={"User-Agent": "Home Assistant T-Invest integration"},
    ) as response:
        response.raise_for_status()
        data = await response.json(content_type=None)
        if not isinstance(data, dict):
            raise MarketDataError("Биржа вернула ответ в неожиданном формате.")
        return data


def _marketdata_rows(payload: dict) -> list[dict]:
    block = payload.get("marketdata", {})
    columns = block.get("columns", [])
    return [
        dict(zip(columns, values))
        for values in block.get("data", [])
    ]


def _number(value) -> float | None:
    if value in (None, "", "-"):
        return None
    try:
        return float(str(value).replace(",", "."))
    except (TypeError, ValueError):
        return None


async def _get_moex_indices(session: aiohttp.ClientSession) -> dict:
    payload = await _get_json(session, INDEX_URL)
    rows = _marketdata_rows(payload)
    result = {}
    for symbol, key in (("IMOEX", "imoex"), ("RTSI", "rtsi")):
        row = next((item for item in rows if item.get("SECID") == symbol), None)
        if row:
            result[key] = _number(row.get("CURRENTVALUE", row.get("LAST")) )
            result[f"{key}_updated"] = row.get("UPDATETIME")
    return result


async def _get_moex_cny(session: aiohttp.ClientSession) -> dict:
    payload = await _get_json(session, CNY_URL)
    rows = _marketdata_rows(payload)
    row = next((item for item in rows if item.get("SECID") == "CNYRUB_TOM"), None)
    if not row:
        raise MarketDataError("Котировка CNY/RUB не найдена на Московской бирже.")
    return {
        "cny": _number(row.get("LAST")),
        "cny_updated": row.get("UPDATETIME"),
    }


async def _get_cbr_rates(session: aiohttp.ClientSession) -> dict:
    async with session.get(
        CBR_URL,
        timeout=aiohttp.ClientTimeout(total=20),
        headers={"User-Agent": "Home Assistant T-Invest integration"},
    ) as response:
        response.raise_for_status()
        xml_data = await response.text()
    root = ET.fromstring(xml_data)
    rate_date = root.attrib.get("Date")
    result = {}
    for item in root.findall("Valute"):
        code = item.findtext("CharCode")
        if code not in ("USD", "EUR"):
            continue
        nominal = _number(item.findtext("Nominal"))
        value = _number(item.findtext("Value"))
        if nominal and value is not None:
            result[code.lower()] = value / nominal
            result[f"{code.lower()}_updated"] = rate_date
    if "usd" not in result or "eur" not in result:
        raise MarketDataError("Банк России не вернул курсы USD и EUR.")
    return result


async def async_get_market_data(session: aiohttp.ClientSession) -> dict:
    """Получить индексы MOEX, курс юаня MOEX и курсы USD/EUR Банка России."""
    result = {}
    errors = []

    for label, getter in (
        ("индексы Московской биржи", _get_moex_indices),
        ("курс юаня", _get_moex_cny),
        ("курсы Банка России", _get_cbr_rates),
    ):
        try:
            result.update(await getter(session))
        except (aiohttp.ClientError, TimeoutError, ET.ParseError, MarketDataError) as err:
            errors.append(f"{label}: {err}")
            _LOGGER.warning("Не удалось получить %s: %s", label, err)

    if not result:
        raise MarketDataError("; ".join(errors) or "Нет данных от поставщиков котировок.")

    result["errors"] = errors
    return result
