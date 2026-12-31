# Ceza Pellet Stove for Home Assistant

[![Validate with hassfest](https://github.com/DarkCompiled/ha-ceza-stove/actions/workflows/hassfest.yaml/badge.svg)](https://github.com/DarkCompiled/ha-ceza-stove/actions/workflows/hassfest.yaml) [![Validate with Marketplace](https://github.com/DarkCompiled/ha-ceza-stove/actions/workflows/validate.yml/badge.svg)](https://github.com/DarkCompiled/ha-ceza-stove/actions/workflows/validate.yml) [![GitHub Release](https://img.shields.io/github/v/release/DarkCompiled/ha-ceza-stove?style=plastic&logo=github&label=Release&labelColor=434C55&color=34CF58)](https://github.com/DarkCompiled/ha-ceza-stove/releases/latest)

Unofficial integration for pellet stoves connected to the Ceza cloud
("My Stove Remote"). Originally written for a Solzaima Douro 23 kW.
Not affiliated with Ceza Srl or Solzaima.

## Disclaimer

This is an unofficial community project. It is not affiliated with, endorsed by or supported by Ceza Srl, Solzaima, or any of its subsidiaries. "Ceza Srl" and "Solzaima" are trademarks of their respective owners.

- The integration relies on an API that is not public and not documented. It can change or stop working at any time.
- Ceza Srl and Solzaima have not reviewed or approved this integration. Whether its use complies with the terms of use is your own responsibility.
- Do not contact Ceza Srl and Solzaima support about this integration. They will not help you with it.
- The software is provided for educational and research purposes, without warranty of any kind (see LICENSE). You use it at your own risk, including the risk of a blocked account.

## Quick install

**1. Add and download the integration**

[![Open this repository in your Home Assistant instance.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=darkcompiled&repository=ha-ceza-stove&category=integration)

**2. Restart Home Assistant if asked, then set it up**

[![Start setting up the integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=ceza_stove)

## Manual Install

Requires Home Assistant 2026.3 or newer.

**From a custom repository:** add `https://github.com/DarkCompiled/ha-ceza-stove`
as a custom repository of type *Integration* (in the Marketplace or HACS),
download it and restart Home Assistant.

**Manually:** copy `custom_components/ceza_stove` into the
`custom_components` folder of your configuration and restart.

Then go to **Settings → Devices & services → Add integration → Ceza Pellet Stove**
and sign in with your stove app account.

## Entities

- Sensors: state, alarms, smoke, room and water temperature, water pressure
- Problem sensors: door, service, pellets, airflow, pressure and probe failures
- Switches: power, automatic on/off
- Numbers: room and water target temperature

Values arrive live over MQTT, with a poll every 5 minutes as a fallback.

## Troubleshooting

If values only change every 5 minutes, check the log. For a certificate error,
open the integration's **Configure** dialog and turn off certificate
verification. This makes the connection less secure.

## Safety

This controls a combustion appliance. Do not rely on it as a safety system,
and think carefully before automating ignition while nobody is home.

## Enjoy!

If my contributions saved you a few hours of frustration, kept your house warm automatically, or just made your dashboard a little cooler, consider buying me a coffee! It fuels the late-night coding, debugging, and hardware tinkering for the next project.

<a href="https://www.buymeacoffee.com/darkcompiled" target="_blank"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me a Coffee" style="height: 60px !important;width: 217px !important;" ></a>