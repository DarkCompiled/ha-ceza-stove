# Ceza Pellet Stove for Home Assistant

Unofficial integration for pellet stoves connected to the Ceza cloud
("My Stove Remote"). Originally written for a Solzaima Douro 23 kW.
Not affiliated with Ceza or Solzaima.

## Install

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
