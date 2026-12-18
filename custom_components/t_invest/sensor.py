from __future__ import annotations

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import money_value, quotation_value
from .const import CONF_ACCOUNT_ID, CONF_ACCOUNT_NAME, CONF_CURRENCY, DEFAULT_CURRENCY, DOMAIN


async def async_setup_entry(hass, entry: ConfigEntry, async_add_entities):
    """Создать датчики портфеля Т-Инвестиции."""
    coordinator = hass.data[DOMAIN][entry.entry_id]
    currency_code = entry.options.get(
        CONF_CURRENCY, entry.data.get(CONF_CURRENCY, DEFAULT_CURRENCY)
    )
    async_add_entities([
        TInvestSensor(
            coordinator, entry, "total", "Стоимость портфеля",
            "totalAmountPortfolio", currency_code, "money"
        ),
        TInvestSensor(
            coordinator, entry, "daily", "Изменение за день",
            "dailyYield", currency_code, "money"
        ),
        TInvestSensor(
            coordinator, entry, "daily_percent", "Изменение за день",
            "dailyYieldRelative", "%", "quotation"
        ),
    ])


class TInvestSensor(CoordinatorEntity, SensorEntity):
    """Датчик показателя брокерского портфеля."""

    _attr_has_entity_name = True
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(
        self, coordinator, entry: ConfigEntry, key: str, name: str,
        field: str, unit: str, value_type: str
    ):
        super().__init__(coordinator)
        self.entry = entry
        self.field = field
        self.value_type = value_type
        self._attr_name = name if key != "daily_percent" else f"{name} (%)"
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_native_unit_of_measurement = unit
        self._attr_icon = "mdi:wallet" if key == "total" else "mdi:chart-line"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.data[CONF_ACCOUNT_ID])},
            name=f"Т-Инвестиции — {entry.data.get(CONF_ACCOUNT_NAME, 'Портфель')}",
            manufacturer="Т-Банк",
            model="Брокерский портфель",
        )

    @property
    def native_value(self):
        data = self.coordinator.data or {}
        converter = quotation_value if self.value_type == "quotation" else money_value
        value = converter(data.get(self.field))
        return round(value, 6) if value is not None else None

    @property
    def extra_state_attributes(self):
        return {
            "идентификатор_счёта": self.entry.data.get(CONF_ACCOUNT_ID),
            "валюта": self.entry.options.get(
                CONF_CURRENCY, self.entry.data.get(CONF_CURRENCY, DEFAULT_CURRENCY)
            ),
        }
