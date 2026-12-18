from __future__ import annotations

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import TInvestApi, TInvestApiError
from .const import (
    CONF_ACCOUNT_ID,
    CONF_ACCOUNT_NAME,
    CONF_CURRENCY,
    DEFAULT_CURRENCY,
    DOMAIN,
)


class TInvestConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle the config flow for T-Invest."""

    VERSION = 1

    def __init__(self):
        self._token = None
        self._accounts = []
        self._currency = DEFAULT_CURRENCY

    @staticmethod
    def async_get_options_flow(config_entry):
        return TInvestOptionsFlow(config_entry)

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            token = user_input["token"].strip()
            currency = user_input.get(CONF_CURRENCY, DEFAULT_CURRENCY)
            api = TInvestApi(token, async_get_clientsession(self.hass))
            try:
                self._accounts = await api.get_accounts()
                if not self._accounts:
                    errors["base"] = "no_accounts"
                else:
                    self._token = token
                    self._currency = currency
                    return await self.async_step_account()
            except TInvestApiError:
                errors["base"] = "cannot_connect"

        schema = vol.Schema({
            vol.Required("token"): str,
            vol.Optional(CONF_CURRENCY, default=DEFAULT_CURRENCY): vol.In(["RUB", "USD", "EUR"]),
        })
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    async def async_step_account(self, user_input=None):
        if user_input is not None:
            account_id = user_input[CONF_ACCOUNT_ID]
            account = next((a for a in self._accounts if a.get("id") == account_id), {})
            title = account.get("name") or account.get("type") or "Brokerage account"
            await self.async_set_unique_id(account_id)
            self._abort_if_unique_id_configured()
            return self.async_create_entry(
                title=f"T-Invest — {title}",
                data={
                    "token": self._token,
                    CONF_ACCOUNT_ID: account_id,
                    CONF_ACCOUNT_NAME: title,
                    CONF_CURRENCY: self._currency,
                },
            )

        choices = {
            account["id"]: (
                f'{account.get("name") or account.get("type") or "Account"} '
                f'({account.get("status", "status unknown")})'
            )
            for account in self._accounts
            if account.get("id")
        }
        return self.async_show_form(
            step_id="account",
            data_schema=vol.Schema({vol.Required(CONF_ACCOUNT_ID): vol.In(choices)}),
        )


class TInvestOptionsFlow(config_entries.OptionsFlow):
    """Handle options for an existing T-Invest entry."""

    def __init__(self, config_entry):
        self.config_entry = config_entry

    async def async_step_init(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema({
                vol.Optional(
                    CONF_CURRENCY,
                    default=self.config_entry.options.get(
                        CONF_CURRENCY,
                        self.config_entry.data.get(CONF_CURRENCY, DEFAULT_CURRENCY),
                    ),
                ): vol.In(["RUB", "USD", "EUR"])
            }),
        )
