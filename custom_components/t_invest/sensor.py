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
    market_coordinator = hass.data[DOMAIN][f"{entry.entry_id}_market"]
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
        MarketSensor(market_coordinator, entry, "imoex", "Индекс МосБиржи (IMOEX)", "пунктов", "mdi:chart-line"),
        MarketSensor(market_coordinator, entry, "rtsi", "Индекс РТС (RTSI)", "пунктов", "mdi:chart-line"),
        MarketSensor(market_coordinator, entry, "cny", "Юань к рублю (CNY/RUB)", "₽", "mdi:currency-cny"),
        MarketSensor(market_coordinator, entry, "usd", "Доллар к рублю (USD/RUB)", "₽", "mdi:currency-usd"),
        MarketSensor(market_coordinator, entry, "eur", "Евро к рублю (EUR/RUB)", "₽", "mdi:currency-eur"),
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
            "account_id": self.entry.data.get(CONF_ACCOUNT_ID),
            "currency": self.entry.options.get(
                CONF_CURRENCY, self.entry.data.get(CONF_CURRENCY, DEFAULT_CURRENCY)
            ),
        }



class MarketSensor(CoordinatorEntity, SensorEntity):
    """Датчик индекса или валютного курса российского рынка."""

    _attr_has_entity_name = True
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator, entry: ConfigEntry, key: str, name: str, unit: str, icon: str):
        super().__init__(coordinator)
        self.key = key
        self._attr_name = name
        self._attr_unique_id = f"{entry.entry_id}_market_{key}"
        self._attr_native_unit_of_measurement = unit
        self._attr_icon = icon
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, "russian_market")},
            name="Российский фондовый рынок",
            manufacturer="Московская биржа / Банк России",
            model="Биржевые индексы и валютные курсы",
        )

    @property
    def native_value(self):
        data = self.coordinator.data or {}
        value = data.get(self.key)
        return round(value, 4) if value is not None else None

    @property
    def extra_state_attributes(self):
        data = self.coordinator.data or {}
        return {
            "источник": (
                "Московская биржа (MOEX ISS)"
                if self.key in ("imoex", "rtsi", "cny")
                else "Банк России"
            ),
            "время_котировки": data.get(f"{self.key}_updated"),
            "ошибки_получения": data.get("errors", []),
        }
