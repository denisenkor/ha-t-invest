from datetime import timedelta
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import TInvestApi, TInvestApiError
from .const import CONF_ACCOUNT_ID, CONF_CURRENCY, DEFAULT_CURRENCY, DOMAIN, UPDATE_INTERVAL
from .market import MARKET_UPDATE_INTERVAL, MarketDataError, async_get_market_data

PLATFORMS = ["sensor", "button"]
_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Настроить счёт Т-Инвестиции."""
    session = async_get_clientsession(hass)
    api = TInvestApi(entry.data["token"], session)
    currency = entry.options.get(
        CONF_CURRENCY, entry.data.get(CONF_CURRENCY, DEFAULT_CURRENCY)
    )

    async def async_update_data():
        try:
            return await api.get_portfolio(entry.data[CONF_ACCOUNT_ID], currency)
        except TInvestApiError as err:
            raise UpdateFailed(str(err)) from err

    async def async_update_market_data():
        try:
            return await async_get_market_data(session)
        except MarketDataError as err:
            raise UpdateFailed(str(err)) from err

    coordinator = DataUpdateCoordinator(
        hass,
        _LOGGER,
        name="Портфель Т-Инвестиции",
        update_method=async_update_data,
        update_interval=timedelta(seconds=UPDATE_INTERVAL),
    )
    market_coordinator = DataUpdateCoordinator(
        hass,
        _LOGGER,
        name="Индексы и валюты российского рынка",
        update_method=async_update_market_data,
        update_interval=timedelta(seconds=MARKET_UPDATE_INTERVAL),
    )

    await coordinator.async_config_entry_first_refresh()
    await market_coordinator.async_config_entry_first_refresh()
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    hass.data[DOMAIN][f"{entry.entry_id}_market"] = market_coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(async_reload_entry))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Выгрузить счёт Т-Инвестиции."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id)
        hass.data[DOMAIN].pop(f"{entry.entry_id}_market", None)
    return unload_ok


async def async_reload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Перезагрузить интеграцию при изменении настроек."""
    await hass.config_entries.async_reload(entry.entry_id)
