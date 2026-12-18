# T-Invest for Home Assistant

Custom Home Assistant integration for monitoring a T-Invest brokerage portfolio.

## Features (initial development version)

- Connects to the official T-Invest REST API using a read-only API token.
- Discovers brokerage accounts available to the token.
- Lets you select an account and reporting currency.
- Creates sensors for total portfolio value and daily change (amount and percent).
- Refreshes data every 5 minutes.

## Installation

This project is under active development. Manual installation instructions and supported entities will be documented here as the integration matures.

## Security

Never share your API token, Home Assistant backups, or diagnostic logs containing credentials.

## Disclaimer

Unofficial community integration. Not affiliated with or endorsed by T-Bank.
