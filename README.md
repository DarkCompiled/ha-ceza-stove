# Ceza Pellet Stove for Home Assistant

[![Validate with hassfest](https://github.com/DarkCompiled/ha-ceza-stove/actions/workflows/hassfest.yaml/badge.svg)](https://github.com/DarkCompiled/ha-ceza-stove/actions/workflows/hassfest.yaml) [![Validate with Marketplace](https://github.com/DarkCompiled/ha-ceza-stove/actions/workflows/validate.yml/badge.svg)](https://github.com/DarkCompiled/ha-ceza-stove/actions/workflows/validate.yml) [![GitHub Release](https://img.shields.io/github/v/release/DarkCompiled/ha-ceza-stove?style=plastic&logo=github&label=Release&labelColor=434C55&color=34CF58)](https://github.com/DarkCompiled/ha-ceza-stove/releases/latest)

Unofficial integration for pellet stoves connected to the Ceza cloud
("My Stove Remote"). Originally written for a Solzaima Douro 23 kW.
Not affiliated with Ceza Srl or Solzaima.

After the [official announcement by Ceza and Solzaima](https://solzaima.pt/noticias/comunicado-kit-wifi-ceza), I'm investing some time in automating the pellet stove without the official app. Currently, the implementation still relies on some official underlying services.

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

Requires Home Assistant 2026.9 or newer.

**From a custom repository:** add `https://github.com/DarkCompiled/ha-ceza-stove`
as a custom repository of type *Integration* (in the Marketplace or HACS),
download it and restart Home Assistant.

**Manually:** copy `custom_components/ceza_stove` into the
`custom_components` folder of your configuration and restart.

Then go to **Settings → Devices & services → Add integration → Ceza Pellet Stove**
and sign in with your stove app account. Choose a stove from the list, which
shows each stove's name, MAC address and online status. To add another stove
from the same account, repeat setup and choose that stove. Existing installations
do not need to be set up again. Online status labels use Home Assistant's system
language, which may differ from an individual user's interface language.

## Entities

- Sensors: descriptive state, raw alarm code, alarm description, smoke, room and water temperature, water pressure
- Sensors: smoke extractor speed, airflow and pellet feeder duty cycle
- Diagnostic sensors: control board, security and parameters codes
- Problem sensors: stove alarm, door, service, pellets, airflow, pressure and probe failures
- Switches: power, automatic on/off
- Numbers: room and water target temperature

Values arrive live over MQTT, with a poll every 5 minutes as a fallback.

The alarm description interprets codes 1–8;
code 0 means no alarm. Other nonzero codes show as **Other alarm**, including
the additional entries commented out in that configuration. The raw alarm
sensor retains the code, and the stove alarm problem sensor is on for any
nonzero numeric code. Missing or invalid codes are not treated as clear.
Alarm meanings can differ by model; check the stove's display and manual.
Warnings are separate from alarms and may be reported independently.

The app's configuration specifies room targets of 5–40 °C and water targets of
50–80 °C, both in 1 °C steps. Check your stove's own limits before changing a
target: they may differ by model. Updating this integration does not itself
change the stove's targets. The temperature and pressure sensors suggest one
decimal place for display; existing entity display settings can override this.

The state sensor translates codes `1`–`5` as off, activating, on,
deactivating and fault. Other codes appear as **Other state**; the original
code is available in the sensor's `raw_code` attribute. Automations that
previously matched numeric state values must be updated to use the new state
keys (`off`, `activating`, `on`, `deactivating`, `fault` or `other`).
State meanings can differ by model; check the stove's display and manual.

### Example dashboard

This uses built-in cards. Replace the example entity IDs with the IDs shown on
your device's entity page; they may differ. The automatic on/off switch selects
automatic when on and manual when off. The state history graph can help show
how long the stove has been in each reported state, provided the Recorder
integration records that entity.

Replace `pellet_stove` prefix with your device id.

```yaml
type: vertical-stack
cards:
  - type: entities
    title: Pellet stove
    entities:
      - entity: switch.pellet_stove_power
      - entity: sensor.pellet_stove_state
      - entity: sensor.pellet_stove_smoke_temperature
      - entity: sensor.pellet_stove_room_temperature
      - entity: sensor.pellet_stove_water_temperature
      - entity: sensor.pellet_stove_water_pressure
      - entity: binary_sensor.pellet_stove_stove_alarm
      - entity: sensor.pellet_stove_alarms
      - entity: sensor.pellet_stove_alarm_description
  - type: entities
    title: Settings
    entities:
      - entity: switch.pellet_stove_automatic_on_off
      - entity: number.pellet_stove_room_target_temperature
      - entity: number.pellet_stove_water_target_temperature
  - type: history-graph
    title: Stove state history
    hours_to_show: 24
    entities:
      - entity: sensor.pellet_stove_state
```

## Troubleshooting

If values only change every 5 minutes, check the log. For a certificate error,
open the integration's **Configure** dialog and turn off certificate
verification. This makes the connection less secure. Live status messages
without a usable stove MAC address are ignored to prevent updates from being
applied to the wrong stove; polling remains available as a fallback.

## Safety

This controls a combustion appliance. Do not rely on it as a safety system,
and think carefully before automating ignition while nobody is home.

## Enjoy!

If my contributions saved you a few hours of frustration, kept your house warm automatically, or just made your dashboard a little cooler, consider buying me a coffee! It fuels the late-night coding, debugging, and hardware tinkering for the next project.

<a href="https://www.buymeacoffee.com/darkcompiled" target="_blank"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me a Coffee" style="height: 60px !important;width: 217px !important;" ></a>