from __future__ import annotations

import aiohttp


class TInvestApiError(Exception):
    """Raised when the T-Invest API request fails."""


class TInvestApi:
    """Small async client for the T-Invest REST proxy."""

    def __init__(self, token: str, session: aiohttp.ClientSession):
        self.session = session
        self.headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        }

    async def request(self, service_method: str, payload: dict | None = None) -> dict:
        url = (
            "https://invest-public-api.tbank.ru/rest/"
            f"tinkoff.public.invest.api.contract.v1.{service_method}"
        )
        try:
            async with self.session.post(
                url,
                headers=self.headers,
                json=payload or {},
                timeout=aiohttp.ClientTimeout(total=20),
            ) as response:
                data = await response.json(content_type=None)
                if response.status >= 400:
                    if isinstance(data, dict):
                        message = data.get("message") or data.get("description") or str(data)
                    else:
                        message = str(data)
                    raise TInvestApiError(f"HTTP {response.status}: {message}")
                if not isinstance(data, dict):
                    raise TInvestApiError("The API returned an unexpected response.")
                if data.get("code") and data.get("message"):
                    raise TInvestApiError(data["message"])
                return data
        except (aiohttp.ClientError, TimeoutError) as err:
            raise TInvestApiError(str(err)) from err

    async def get_accounts(self) -> list[dict]:
        data = await self.request("UsersService/GetAccounts")
        return data.get("accounts", [])

    async def get_portfolio(self, account_id: str, currency: str) -> dict:
        return await self.request(
            "OperationsService/GetPortfolio",
            {"accountId": account_id, "currency": currency},
        )


def money_value(value: dict | None) -> float | None:
    """Convert T-Invest MoneyValue or Quotation to a float."""
    if not value:
        return None
    try:
        return float(value.get("units", 0)) + int(value.get("nano", 0)) / 1_000_000_000
    except (TypeError, ValueError):
        return None


def quotation_value(value: dict | None) -> float | None:
    return money_value(value)
