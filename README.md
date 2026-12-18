# T-Invest for Home Assistant

Unofficial custom integration for monitoring a T-Invest brokerage portfolio through the official T-Invest REST API.

## Features

- Authenticate with a read-only API token.
- Discover brokerage accounts available to the token.
- Select an account and reporting currency (RUB, USD, EUR).
- Create sensors for portfolio value and daily change in money and percent.
- Refresh portfolio data every 5 minutes.

## Manual installation

1. Copy the `custom_components/t_invest` directory from this repository into the `custom_components` directory in your Home Assistant configuration.
2. Restart Home Assistant.
3. Open **Settings → Devices & services → Add integration**.
4. Search for **T-Invest**.
5. Enter your read-only API token, choose the reporting currency, and select the brokerage account.

## Security

Enter the API token only in the Home Assistant integration setup. Never publish your token, backups, or diagnostic logs containing credentials.

## Development status

This is an early development release (0.1.0). It has not yet been validated against a live brokerage account in Home Assistant. Feedback and bug reports are welcome.

## Disclaimer

This is an unofficial community project and is not affiliated with, endorsed by, or supported by T-Bank.
