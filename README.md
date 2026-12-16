# Energy Excess for Home Assistant

Bring the [ToU Discharge Forecaster](https://github.com/funkmaster-dan/evening-energy) recommendation into Home Assistant. **Should export** tells an automation when to allow forced battery discharge. Three sensors show the expected energy, the cap and the simulated risk of needing extra grid power.

<img src="https://raw.githubusercontent.com/funkmaster-dan/ha-energy-excess/main/docs/images/entities.png" width="390" alt="Home Assistant device card with the four live Energy Excess entities">

*The four current entities on a live installation. Retired entities are hidden.*

The example above shows **Should export** off while the expected export is positive. The energy figures can describe an upcoming window. The binary sensor answers whether to discharge **now**.

![The same forecast in the web app with an upcoming window and a Hold now recommendation](https://raw.githubusercontent.com/funkmaster-dan/ha-energy-excess/main/docs/images/recommendation.png)

## Moving from 0.2 to 0.3

Version 0.3 requires **ToU Discharge Forecaster 2.0** and replaces the twelve low, middle and high scenario sensors. Existing dashboard cards and automations need new entity references.

1. Disable the old discharge automation and check that the controller has stopped forced discharge.
2. [Update the forecaster](https://github.com/funkmaster-dan/evening-energy#upgrading-to-20) first. Review the import risk limit, battery reserve, discharge power and tariff windows.
3. Update Energy Excess through HACS and restart Home Assistant. Keep the existing integration entry.
4. Open the Energy Excess device. Replace old numeric triggers with **Should export**. Use **Expected export** for energy displays and **Export cap** for the limit.
5. Verify the off state and stop actions before enabling the replacement automation. Home Assistant may still list retired entities as unavailable.

## Install with HACS

You need a running forecaster that Home Assistant can reach over your network. The forecaster handles training, scheduling and connections to the household sensors. This integration polls its local HTTP API.

1. Open **HACS → Custom repositories**. Add `https://github.com/funkmaster-dan/ha-energy-excess` as an **Integration**.
2. Download **Energy Excess** and restart Home Assistant.
3. Go to **Settings → Devices & services → Add integration** and select **Energy Excess**.
4. Enter the forecaster’s base URL, for example `http://your-server:8099`. Leave off the API path. The default refresh interval is 60 seconds.
5. Open the new device to check the four entities. Choose **Configure** on the integration entry to change the URL or polling interval.

For a manual installation, copy [custom_components/energy_excess](custom_components/energy_excess) into your Home Assistant configuration directory under `custom_components/`. Restart Home Assistant and continue from step 3.

## What the entities mean

| Entity | State | Use |
| --- | --- | --- |
| **Should export** | On / Off | Time-limited permission to force discharge during the active window. |
| **Expected export** | kWh | Average battery energy expected to reach the grid in the current or next window. |
| **Export cap** | kWh | Maximum planned battery export for that window. Home use and battery limits can reduce delivery. |
| **Additional import risk** | % | Share of simulated futures where the schedule adds more than 0.01 kWh of unplanned imports across the full forecast. |

The percentage compares each simulation with the same household demand and solar generation without discretionary export. Grid energy within configured charging allowances is excluded. The estimate can differ from real outcomes.

**Should export** also exposes `export_until`, `valid_until`, `import_risk_percent`, `planned_export_kwh` and `expected_export_kwh`. The first two are deadlines. The risk attribute is the configured limit. The separate risk sensor shows the current estimate.

## Use the signal in an automation

Energy Excess reads advice. Your automation controls the inverter. The following example assumes a dedicated force-discharge switch and an evening tariff window. Replace both placeholder entity IDs with the IDs from your installation and match the hours to your tariff.

```yaml
alias: Follow battery export advice
triggers:
  - trigger: state
    entity_id: binary_sensor.example_should_export
    to: null
  - trigger: homeassistant
    event: start
  - trigger: time_pattern
    minutes: "/1"
actions:
  - if:
      - condition: time
        after: "18:00:00"
        before: "21:00:00"
      - condition: state
        entity_id: binary_sensor.example_should_export
        state: "on"
      - condition: template
        value_template: >-
          {{ as_timestamp(state_attr('binary_sensor.example_should_export',
             'export_until'), 0) > as_timestamp(now()) }}
    then:
      - condition: state
        entity_id: switch.example_force_discharge
        state: "off"
      - action: switch.turn_on
        target:
          entity_id: switch.example_force_discharge
    else:
      - condition: state
        entity_id: switch.example_force_discharge
        state: "on"
      - action: switch.turn_off
        target:
          entity_id: switch.example_force_discharge
mode: restart
```

The integration schedules a local stop at the earlier deadline, even between polls. The automation also checks once a minute and at startup. Off, unknown and unavailable all take the stop branch. A controller that is unreachable may miss the stop command. Configure a timeout and minimum charge on the inverter itself.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| Cannot connect | Use a URL reachable from Home Assistant. `localhost` usually refers to Home Assistant itself. Check the app’s `/api/health` endpoint. |
| Entities unavailable | Confirm the server runs the risk-based API. Open Overview and check model readiness, battery readings and forecast freshness. |
| Positive expected export but the switch stays off | Check the window start, time zone, reserve, **Should export** state and the automation trace. |
| Forecast and metered export differ | The controller supplies home demand first. The plan also changes when a new charge reading or forecast arrives. |

[Forecaster setup and risk calculation](https://github.com/funkmaster-dan/evening-energy#choose-your-import-risk) · [Releases](https://github.com/funkmaster-dan/ha-energy-excess/releases) · [MIT licence](LICENSE)
