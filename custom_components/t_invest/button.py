from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_ACCOUNT_ID, CONF_ACCOUNT_NAME, DOMAIN


async def async_setup_entry(hass, entry: ConfigEntry, async_add_entities):
    """Создать кнопку обновления портфеля."""
    coordinator = hass.data[DOMAIN][entry.entry_id]
    market_coordinator = hass.data[DOMAIN][f"{entry.entry_id}_market"]
    async_add_entities([TInvestRefreshButton(coordinator, market_coordinator, entry)])


class TInvestRefreshButton(CoordinatorEntity, ButtonEntity):
    """Кнопка немедленного обновления данных портфеля."""

    _attr_has_entity_name = True
    _attr_name = "Обновить данные"
    _attr_icon = "mdi:refresh"

    def __init__(self, coordinator, market_coordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        self.market_coordinator = market_coordinator
        self._attr_unique_id = f"{entry.entry_id}_refresh"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.data[CONF_ACCOUNT_ID])},
            name=f"Т-Инвестиции — {entry.data.get(CONF_ACCOUNT_NAME, 'Портфель')}",
            manufacturer="Т-Банк",
            model="Брокерский портфель",
        )

    async def async_press(self) -> None:
        """Немедленно запросить обновление портфеля."""
        await self.coordinator.async_request_refresh()
        await self.market_coordinator.async_request_refresh()
