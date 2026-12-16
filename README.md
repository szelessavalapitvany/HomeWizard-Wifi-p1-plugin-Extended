# HomeWizard Wi-Fi P1 Plugin Extended for Domoticz

**What is it for?** This plugin exposes detailed electricity-meter readings in Domoticz so you can understand not only *how much* electricity your home uses, but also *when*, *on which phase*, and—in supported installations—how much is exported to the grid.

The plugin also supports gas consumption monitoring, monthly and annual energy balances, **forecasting the electricity balance at the next annual settlement date**, and migration of historical data from Eraser’s original plugin.

Python plugin for Domoticz to integrate the HomeWizard Wi-Fi P1 smart energy meter, including imported and exported energy, electricity tariffs, instantaneous power, voltage, current, reactive energy and other detailed electrical measurements.

This project extends the original HomeWizard P1 plugin with additional measurements, improved device handling and multi-language support. **You do not need to use every device it creates.** Basic energy monitoring works with just a few readings; the extra sensors are intended for diagnostics, automation and more advanced energy analysis.

[Magyar leírás / Hungarian documentation](#homewizard-wi-fi-p1-plugin-extended--magyar-leírás)

## Migration from the original HomeWizard P1 plugin by Eraser

**Existing historical data can now be imported from Eraser’s original HomeWizard P1 plugin. You do not need to start collecting energy data from scratch when switching to the Extended version.**

The recommended migration method is to install and operate both plugins in parallel. They can read the same HomeWizard P1 meter without conflicting with each other, and can remain active side by side for a period of time to compare readings and verify the migration.

### Recommended migration procedure

1. Back up your Domoticz database before starting.
2. Leave Eraser’s plugin installed and enabled.
3. Install the Extended plugin as a separate hardware device, following the installation instructions below.
4. Configure the Extended plugin to use the same HomeWizard P1 meter and select the historical data import option when starting it.
5. Allow the import to finish. Depending on the amount of historical data, this may take **20–30 minutes or longer**. Do not interrupt the import or restart Domoticz while it is running.
6. Check the imported history and compare the readings of both plugins.
7. Once you are satisfied with the results, you may disable the original plugin or continue running both in parallel for monitoring and comparison.

Do not delete the original hardware or its devices before verifying the imported data. Existing automations, events and dashboards that reference the original device IDX values should also be reviewed before switching them to the new devices.

### Migration log and troubleshooting

During historical data import, the plugin automatically creates a bilingual English/Hungarian `migration.log` file in the plugin directory (`domoticz/plugins/HomeWizard-Wifi-p1-plugin-Extended/migration.log`). Debug mode is not required. The file is overwritten whenever a new migration starts, so save a copy if you need to retain the previous log.

The log records the migration progress, source and target device IDs, historical periods, verification results and any errors. Since version 1.3.5, migration transfers long-term daily records only, using the Domoticz JSON API without direct database manipulation. Short-term records are not imported.

If the import fails or the imported history appears incorrect, check `migration.log`, especially the final summary (`devices`, `verified`, `skipped`, `errors`). Please attach the log, if possible, when reporting a problem via [GitHub Issues](https://github.com/szelessavalapitvany/HomeWizard-Wifi-p1-plugin-Extended/issues), together with your Domoticz and plugin versions.

**Privacy:** The migration log is not designed to record credentials, but error messages may contain measurement values or other installation-specific details. Review the file before sharing it publicly and redact any private information, such as IP addresses, credentials or identifying data, if present. Do not upload your complete Domoticz database or unrestricted Debug log.

## Features

Compared to the original HomeWizard Wi-Fi P1 plugin, this Extended version provides:

- Import of existing historical data from Eraser’s HomeWizard P1 plugin
- Parallel operation with the original plugin for a gradual migration
- Gas consumption monitoring, where gas meter data is available through the P1 interface
- Monthly and annual electricity balances and gas consumption totals
- Estimated annual electricity balance based on seasonal historical data and current measurements
- Independently configurable annual settlement dates in the Utility section (electricity default: July 15; gas default: January 1)
- Estimated power allocation for each electrical phase (L1, L2, L3)
- Per-phase voltage and current monitoring
- Imported and exported energy measurements by tariff
- Instantaneous imported and exported power
- Reactive energy measurements and power factor values
- Network frequency monitoring
- Active electricity tariff information
- Better handling of import/export values and tariffs
- More consistent device mapping in Domoticz
- Additional calculated values where available
- Improved stability and error handling
- Multi-language support using Domoticz language settings
- Cleaner and more structured device creation
- Designed for reliable long-term operation

The availability of individual measurements depends on the connected electricity meter and the information provided by the HomeWizard P1 interface.

The plugin aims to provide a more complete integration of the HomeWizard P1 meter into Domoticz.

## Electricity and gas consumption balances

The Extended plugin now monitors gas consumption in addition to electricity, provided that the connected meter supplies gas data through the HomeWizard P1 interface.

Both electricity and gas consumption can be monitored on a monthly and annual basis. The electricity balance takes into account imported and exported energy, while the gas balance represents consumption over the relevant period.

The annual settlement period can be aligned with the energy provider’s settlement date rather than being restricted to the calendar year.

Open the **Utility** section in Domoticz and configure the settlement month and day separately for electricity and gas. For newly created settlement settings, the default is **07-15 (July 15) for electricity** and **01-01 (January 1) for gas**. Existing settlement settings are retained when updating the plugin. The annual balances are recalculated during regular data updates, covering the period from the applicable settlement date to the current date.

The calculations depend on the historical data available in Domoticz. Importing the original plugin’s history is therefore particularly useful when migrating during an ongoing settlement period. These values are intended for energy monitoring and automation, not monetary billing calculations.

## Estimated annual electricity balance

The **Estimated annual electricity balance** device (Unit 59, kWh) shows the expected closing energy balance at the next annual electricity settlement date. It combines the current annual balance with the estimated net electricity balance for the remaining settlement period. Positive values indicate a net export surplus; negative values indicate net import.

Unlike a simple annual average, the forecast uses daily import and export records from corresponding calendar days in previous years, allowing it to reflect seasonal patterns such as photovoltaic generation and electric heating.

| Historical data available for a given day | Forecast method |
| --- | --- |
| Three years | 50% most recent, 30% second most recent, 20% oldest |
| Two years | 70% most recent, 30% older |
| One year | 100% of the available historical value |
| No corresponding historical data | Daily average of the available measurements in the current settlement period |

The weights are selected independently for each remaining day. Missing records are distinguished from valid zero values. February 29 is estimated from February 28 and March 1 for non-leap historical years when both records are available. The remaining fraction of the current day is estimated separately to avoid counting the already measured portion twice.

The device is created with an initial value of 0 kWh and starts calculating as soon as the current annual balance can be calculated from valid daily baseline data. Historical data are cached and normally processed once per day; the forecast is updated during regular balance calculations. Changing the electricity settlement date triggers recalculation. Debug mode reports historical coverage, the number of days calculated with each weighting method and the estimated balance.

**Important: this is an indicative forecast, not a guaranteed result.** Initial estimates may fluctuate considerably when only a short measurement period or incomplete historical data is available. The calculation cannot predict future changes in consumption habits, newly installed or removed appliances, weather, photovoltaic system changes or other changes in energy demand and production. The actual annual settlement balance may differ significantly from the estimate. Use it to assess trends, not as a guaranteed basis for financial settlement or energy consumption decisions.

## Why use the Extended plugin?

For a typical household, the most useful data are the current imported/exported power, accumulated energy consumption, and—if applicable—solar export. These can be used for monitoring and Domoticz automation. The extra measurements become useful if you want to:

- **Identify peak loads:** see when the household draws significant power and use Domoticz history to investigate changes.
- **Understand three-phase installations:** compare the voltage, current and power on L1, L2 and L3 to spot unusually uneven loading.
- **Monitor solar export:** distinguish electricity being drawn from the grid from electricity sent back to it, if reported by the meter.
- **Use tariffs in reports:** examine imported or exported energy counters by tariff, where your meter provides this information.
- **Support troubleshooting:** observe voltage, frequency, reactive values or power factor when investigating electrical-system behaviour.

The plugin is a monitoring/data source, **not** a replacement for certified electrical testing, safety devices or billing information from your energy provider. Extra readings do not necessarily imply a problem, and not every household needs them.

## Understanding the measurements

The table explains the **meaning and practical relevance** of each measurement group. Exact Domoticz device names, combinations and availability depend on the meter data and plugin version.

| Measurement in Domoticz | Unit | What it means | When it is useful |
| --- | --- | --- | --- |
| Total imported energy | kWh | Electricity accumulated while drawing from the grid | Long-term grid consumption and reporting |
| Total exported energy | kWh | Electricity accumulated while feeding into the grid | Monitoring solar or other generation exported to the grid |
| Imported/exported energy by tariff (T1–T4 where available) | kWh | Separate cumulative counters supplied for tariff periods | Comparing consumption across tariff registers; not a monetary cost calculation |
| Current imported power | W or kW | Instantaneous power being taken from the grid | Watching live demand and triggering automation |
| Current exported power | W or kW | Instantaneous power being sent to the grid | Identifying surplus generation where export is available |
| Per-phase power (L1, L2, L3) | kW | **Estimated** phase power calculated by the plugin, not a direct per-phase directional meter reading | Indication of phase loading; use with caution |
| Per-phase voltage (L1, L2, L3) | V | Electrical voltage on each phase | Observing voltage variations over time |
| Per-phase current (L1, L2, L3) | A | Current flowing on each phase | Estimating phase loading and identifying trends |
| Reactive energy / reactive power | kvarh / kvar | Reactive electrical energy or instantaneous reactive power, using distinct units | Advanced electrical analysis; usually not needed for basic household monitoring |
| Power factor | dimensionless | Relationship between active and apparent power | Advanced diagnosis of electrical loads; values require context |
| Grid frequency | Hz | Frequency of the AC supply | Observing grid frequency, when the meter reports it |
| Active tariff | tariff/register identifier | Tariff register indicated by the electricity meter | Identifying which register is active, if supported |

**Import vs export:** Import means electricity flowing *from the grid into the home*; export means electricity flowing *from the home back to the grid*. The two energy totals are distinct cumulative counters. A meter may report zero export or omit export data entirely.

**Power vs energy:** Power (W/kW) tells you what is happening *right now*. Energy (Wh/kWh) accumulates over time. For example, a constant 1 kW import maintained for one hour adds approximately 1 kWh to the imported-energy counter.

**Three phases:** In three-phase installations, L1, L2 and L3 are separate phases. Looking at them individually can reveal whether one phase carries significantly more load than the others. In single-phase installations, L2/L3 values may be absent.

**Not all devices are necessary:** Start with total import, total export (if applicable), and current power. Enable or display additional devices only when they answer a specific question. An unavailable or zero reading is not by itself proof of a plugin fault; first check which fields the meter actually exposes.

## Domoticz device reference (plugin.py)

The **Unit** column is the plugin-local unit number, **not** the global Domoticz IDX. Device names below are the English keys; Domoticz may translate them according to its language settings.

### Energy

| Unit | Device name | Unit / format | What it represents |
| ---: | --- | --- | --- |
| 1 | Total imported energy | W;Wh | Total imported energy: instantaneous import power (W) and cumulative imported energy (Wh). |
| 2 | Total exported energy | W;Wh | Total exported energy: instantaneous export power (W) and cumulative exported energy (Wh). |
| 3 | Total active energy | W;Wh | Total bidirectional throughput: imported + exported power (W) and imported + exported energy (Wh). |
| 4 | Imported energy tariff 1 | kWh | Imported cumulative energy for the indicated tariff register. |
| 5 | Imported energy tariff 2 | kWh | Imported cumulative energy for the indicated tariff register. |
| 6 | Imported energy tariff 3 | kWh | Imported cumulative energy for the indicated tariff register. |
| 7 | Imported energy tariff 4 | kWh | Imported cumulative energy for the indicated tariff register. |
| 8 | Exported energy tariff 1 | kWh | Exported cumulative energy for the indicated tariff register. |
| 9 | Exported energy tariff 2 | kWh | Exported cumulative energy for the indicated tariff register. |
| 10 | Exported energy tariff 3 | kWh | Exported cumulative energy for the indicated tariff register. |
| 11 | Exported energy tariff 4 | kWh | Exported cumulative energy for the indicated tariff register. |
| 12 | Reactive imported energy | kvarh | Cumulative reactive energy received / delivered. |
| 13 | Reactive exported energy | kvarh | Cumulative reactive energy received / delivered. |
| 14 | Reactive energy QI | kvarh | Cumulative reactive energy in quadrant QI–QIV. |
| 15 | Reactive energy QII | kvarh | Cumulative reactive energy in quadrant QI–QIV. |
| 16 | Reactive energy QIII | kvarh | Cumulative reactive energy in quadrant QI–QIV. |
| 17 | Reactive energy QIV | kvarh | Cumulative reactive energy in quadrant QI–QIV. |

### Power

| Unit | Device name | Unit / format | What it represents |
| ---: | --- | --- | --- |
| 18 | Instantaneous imported power | kW | Direct instantaneous import / export reading. |
| 19 | Instantaneous exported power | kW | Direct instantaneous import / export reading. |
| 20 | Imported power L1 | kW | Estimated from U × I × power factor, then scaled to whole-meter power. |
| 21 | Imported power L2 | kW | Estimated from U × I × power factor, then scaled to whole-meter power. |
| 22 | Imported power L3 | kW | Estimated from U × I × power factor, then scaled to whole-meter power. |
| 23 | Exported power L1 | kW | Estimated from U × I × power factor, then scaled to whole-meter power. |
| 24 | Exported power L2 | kW | Estimated from U × I × power factor, then scaled to whole-meter power. |
| 25 | Exported power L3 | kW | Estimated from U × I × power factor, then scaled to whole-meter power. |
| 26 | Reactive power QI | kvarh* | Instantaneous reactive power, but the plugin currently labels it kvarh (energy). |
| 27 | Reactive power QII | kvarh* | Instantaneous reactive power, but the plugin currently labels it kvarh (energy). |
| 28 | Reactive power QIII | kvarh* | Instantaneous reactive power, but the plugin currently labels it kvarh (energy). |
| 29 | Reactive power QIV | kvarh* | Instantaneous reactive power, but the plugin currently labels it kvarh (energy). |

### Electrical quantities

| Unit | Device name | Unit / format | What it represents |
| ---: | --- | --- | --- |
| 30 | Voltage L1 | V | Measured voltage of the indicated phase. |
| 31 | Voltage L2 | V | Measured voltage of the indicated phase. |
| 32 | Voltage L3 | V | Measured voltage of the indicated phase. |
| 33 | Current L1 | A | Measured current of the indicated phase. |
| 34 | Current L2 | A | Measured current of the indicated phase. |
| 35 | Current L3 | A | Measured current of the indicated phase. |
| 36 | Current Bl1 | A | Calculated quadrature/reactive current from current and power factor. |
| 37 | Current Bl2 | A | Calculated quadrature/reactive current from current and power factor. |
| 38 | Current Bl3 | A | Calculated quadrature/reactive current from current and power factor. |
| 39 | Network frequency | Hz | Measured mains frequency. |
| 40 | Power factor | cos φ | Total or per-phase power factor. |
| 41 | Power factor L1 | cos φ | Total or per-phase power factor. |
| 42 | Power factor L2 | cos φ | Total or per-phase power factor. |
| 43 | Power factor L3 | cos φ | Total or per-phase power factor. |

### Status and combined meter

| Unit | Device name | Unit / format | What it represents |
| ---: | --- | --- | --- |
| 44 | Meter serial number | text | Meter identifier reported in the telegram. |
| 45 | Circuit breaker status | On/Off | Breaker state from meter telegram (ON → On, else Off). |
| 46 | Active tariff | text | Current tariff code, usually 0001–0004. |
| 47 | Current - daily consumption | P1 smart meter | Domoticz six-field P1 smart-meter device: T1/T2 import, T1/T2 export (Wh), instantaneous import/export (W); displays daily use via Domoticz. |

### Gas monitoring and settlement devices

| Device / function | What it represents |
| --- | --- |
| Gas consumption | Gas meter consumption data, where available. |
| Monthly electricity balance | Imported and exported electricity balance for the month. |
| Electricity annual balance | Electricity balance for the current annual settlement period. |
| Estimated annual electricity balance (Unit 59) | Forecast of the electricity balance at the next annual settlement date, in kWh. |
| Monthly gas consumption | Gas consumption for the month. |
| Gas annual balance | Gas consumption for the current annual settlement period. |
| Settlement month and day | Configurable start date of the annual settlement period. |

### Important interpretation notes

- **Units 1–3:** after the agreed fix, all three use Domoticz `Type=113, Subtype=0` and the `power_W;energy_Wh` format. Unit 1 is import, Unit 2 export, and Unit 3 is their **sum (bidirectional throughput)**, not net consumption. The existing translated name “Total active energy” is retained for compatibility, but its meaning is the combined throughput.
- **Units 20–25:** per-phase imported/exported power is **estimated**, not read from separate per-phase import/export registers. It is calculated from voltage, current and power factor and scaled to the meter-wide imported/exported power. In some circumstances, especially where a signed power factor is unavailable, the estimate may be zero or unreliable.
- **Units 26–29:** the corrected custom unit is `kVAr`, consistent with instantaneous reactive power from `5.7.0`–`8.7.0`. Existing devices may still retain the old `kVArh` label until their Domoticz Options are updated.
- **Units 36–38:** reactive current component is a calculation, not a separate current measurement.
- **OBIS inputs:** the plugin expects the required OBIS fields to be present in the P1 telegram. No additional missing-field handling was added. The parser retains its existing `0.0` fallback; this is a technical limitation, not a guarantee that an absent field was measured as zero.
- **Unit 47:** only tariffs 1 and 2 are used in the combined six-field Domoticz P1 device. Tariffs 3 and 4, if present, remain in separate devices. The daily value is calculated/displayed by Domoticz, rather than coming directly from a daily counter in the telegram.
- **Device creation:** the plugin creates measurement and calculated-value devices, even if a particular meter does not supply every field. Users can choose which devices to display or use.


## Example uses in Domoticz

1. **Live household load:** place current import power on your dashboard to see how an EV charger, water heater or other large load changes demand.
2. **Solar monitoring:** track current export and the cumulative exported-energy counter to see when and how much energy is sent to the grid, if supported.
3. **Three-phase load overview:** compare L1/L2/L3 currents or power over time to identify sustained imbalances worth investigating.

These are monitoring examples, not preconfigured automations. Device data and suitable thresholds vary by installation.

## Screenshots

### Dashboard – Energy monitoring

The plugin integrates HomeWizard P1 energy measurements directly into the Domoticz dashboard.

The dashboard provides a quick overview of current power consumption, daily energy usage and the active electricity tariff.

![HomeWizard P1 Extended - Domoticz Dashboard](images/dashboard.png)

### Utility – Detailed electrical measurements

The Extended plugin creates a comprehensive set of Domoticz devices for detailed electricity monitoring.

Available measurements include imported and exported energy by tariff, instantaneous power, per-phase voltage and current, reactive energy, power factor and network frequency.

These measurements make it possible to monitor the electrical network in significantly greater detail.

The Utility section also provides gas consumption monitoring, monthly and annual balances, the estimated annual electricity balance, and settlement date settings.

![HomeWizard P1 Extended - Detailed Utility Sensors](images/utility.png)

### Hardware – Plugin configuration

The plugin can be configured directly from the Domoticz hardware settings.

The configuration includes the Domoticz connection parameters, HomeWizard P1 IP address, data refresh interval and the historical data import option.

![HomeWizard P1 Extended - Hardware Configuration](images/hardware.png)

## Prerequisites

- Historical data migration in plugin 1.3.5 successfully tested with Domoticz 2023.2 and 2025.2
- Tested with Domoticz 2025.2 and 2026.4 in an OpenWrt environment
- Domoticz with Python plugin support enabled
- HomeWizard Wi-Fi P1 meter connected to the local network
- Network connectivity between Domoticz and the HomeWizard device
- HomeWizard local API enabled, where required by the device firmware

For information about Python plugins, see:

[Domoticz Python Plugins Documentation](https://www.domoticz.com/wiki/Using_Python_plugins)

## Installation

The plugin can be installed manually or by using the [Domoticz Plugins Manager](https://github.com/stas-demydiuk/domoticz-plugins-manager).

### Manual installation

**1. Clone the repository into the Domoticz plugins directory:**

```bash
cd domoticz/plugins
git clone https://github.com/szelessavalapitvany/HomeWizard-Wifi-p1-plugin-Extended
```

Adjust the directory path to match your Domoticz installation.

**2. Restart Domoticz.**

**3. Enable "Accept new Hardware Devices"** in the Domoticz settings.

**4. Open Setup → Hardware.**

**5. Add a new hardware device** using the type:

`Home Wizard Electric P1 meter extended`

**6. Configure the plugin parameters:**

- **Name:** HomeWizard Extended
- **Domoticz IP Address:** 127.0.0.1 (for a local installation)
- **Port:** 8080 (or your configured Domoticz HTTP port)
- **HomeWizard P1 IP Address:** The IP address of your HomeWizard device
- **Data interval – Frissítés:** Select the required data refresh interval
- **Historical data import:** Enable when migrating from Eraser’s original plugin. See the migration instructions above.
- **Debug:** Enable only when diagnostic information is needed

**7. Click Add** to create the hardware device.

The plugin will create the supported devices in Domoticz and update their measurements periodically.

The available devices depend on the capabilities of the connected smart meter.

## Plugin update

To update the plugin to the latest version:

**1. Open the plugin directory and download the latest changes:**

```bash
cd domoticz/plugins/HomeWizard-Wifi-p1-plugin-Extended
git pull
```

**2. Restart Domoticz.**

### Local modifications

If you modified the plugin files and `git pull` fails because of local changes, you can temporarily save those changes:

```bash
git stash
git pull
```

If you want to restore your local modifications afterward:

```bash
git stash pop
```

Be aware that restoring local modifications may cause merge conflicts.

## Plugin downgrade

If a previous version is required, the repository can be restored to an earlier commit.

**1. Open the plugin directory:**

```bash
cd domoticz/plugins/HomeWizard-Wifi-p1-plugin-Extended
```

**2. Review the available commits:**

```bash
git log --oneline
```

**3. Reset to the required version:**

```bash
git reset --hard <commit_hash>
```

Replace `<commit_hash>` with the selected commit identifier.

**Warning:** `git reset --hard` discards uncommitted changes to tracked files. Back up any local modifications before running this command.

**4. Restart Domoticz.**

Alternatively, disabling and re-enabling the plugin under Setup → Hardware may be sufficient in some situations.

Browser cache cleanup may also be required after interface-related changes.

## Language support

The plugin supports multiple languages and uses the language configured in Domoticz for supported device descriptions.

This allows users to integrate HomeWizard P1 measurements into their existing Domoticz installation without requiring a separate language-specific plugin version.

## Notes

- The HomeWizard P1 device should preferably have a fixed IP address or a DHCP reservation.
- All communication with the HomeWizard P1 meter takes place through the local network.
- Supported measurements vary depending on the smart meter model and its available P1 data.
- Some values may not be available from every electricity meter.
- Enable Debug mode when troubleshooting communication or device creation problems.

## Project

Developed and maintained by **Szélessáv Közhasznú Alapítvány**.

Website: [Szélessáv Műhely – P1 Energy Monitor](https://www.szelessavmuhely.hu/en/p1_energymonitor)

GitHub: [HomeWizard-Wifi-p1-plugin-Extended](https://github.com/szelessavalapitvany/HomeWizard-Wifi-p1-plugin-Extended)

---

# HomeWizard Wi-Fi P1 Plugin Extended – Magyar leírás

**Mire való?** A plugin a villamos fogyasztásmérő részletes adatait jeleníti meg a Domoticzban. Így nemcsak azt követhetjük, mennyi áramot fogyasztottunk, hanem azt is, hogy mikor, melyik fázison jelentkezett a terhelés, és – megfelelő mérő esetén – mennyi energiát tápláltunk vissza a hálózatba.

A plugin emellett támogatja a gázfogyasztás monitorozását, a havi és éves energiaegyenlegek megjelenítését, **a következő elszámolási fordulónapra várható villamosenergia-egyenleg becslését**, valamint az Eraser-féle plugin korábbi adatainak importálását.

Python plugin Domoticzhoz, amely a HomeWizard Wi-Fi P1 okosmérő integrációját valósítja meg.

A plugin segítségével megjeleníthetők az importált és exportált energiamennyiségek, az aktuális teljesítmény, az egyes tarifák, a fázisonkénti feszültség és áramerősség, a meddő energia, valamint további részletes villamosenergia-hálózati adatok.

Ez a projekt az eredeti HomeWizard P1 plugin továbbfejlesztett változata. **Nem szükséges az összes létrehozott eszközt használni.** Az alapvető fogyasztásfigyeléshez néhány érték elegendő; a többi adat részletesebb elemzést, hibakeresést és automatizálást segíthet.

## Átállás az Eraser-féle eredeti HomeWizard P1 pluginről

**Az Eraser-féle HomeWizard P1 plugin korábban összegyűjtött adatai most már importálhatók. Az Extended változatra történő átálláskor nem kell elölről kezdeni az energiafogyasztási adatok gyűjtését.**

Az átállás javasolt módja a két plugin párhuzamos telepítése és üzemeltetése. Mindkét plugin képes ugyanazt a HomeWizard P1 mérőt egymás működésének zavarása nélkül lekérdezni. Ellenőrzési és összehasonlítási céllal akár hosszabb ideig is működhetnek egymás mellett.

### Az átállás javasolt menete

1. Az átállás előtt készíts biztonsági mentést a Domoticz adatbázisáról.
2. Az Eraser-féle plugint hagyd telepítve és engedélyezve.
3. Az alábbi telepítési útmutató alapján telepítsd az Extended plugint külön hardverként.
4. Állítsd be ugyanazt a HomeWizard P1 mérőt, és a plugin indításakor válaszd ki a korábbi adatok importálását.
5. Várd meg az importálás befejezését. A tárolt adatok mennyiségétől függően ez akár **20–30 percig vagy tovább is tarthat**. Az importálás alatt ne szakítsd meg a folyamatot, és ne indítsd újra a Domoticzot.
6. Ellenőrizd az importált előzményeket, és hasonlítsd össze a két plugin által megjelenített értékeket.
7. Sikeres ellenőrzés után a korábbi plugin letiltható, de kontroll céljából továbbra is párhuzamosan üzemeltethető.

Az importált adatok ellenőrzése előtt ne töröld a korábbi hardvert vagy annak eszközeit. Az átálláskor ellenőrizd a régi eszközök IDX-azonosítóira hivatkozó automatizmusokat, eseményeket és kezelőfelületi beállításokat is.

### Migrációs napló és hibakeresés

A korábbi adatok importálása során a plugin automatikusan létrehozza az angol–magyar kétnyelvű `migration.log` fájlt a plugin könyvtárában (`domoticz/plugins/HomeWizard-Wifi-p1-plugin-Extended/migration.log`). Ehhez nem szükséges a Debug mód engedélyezése. A fájl minden új migráció indításakor felülíródik, ezért szükség esetén mentsd el az előző napló másolatát.

A napló tartalmazza a migráció előrehaladását, a forrás- és céleszközök azonosítóit, a történeti időszakokat, az ellenőrzés eredményeit és az esetleges hibákat. Az 1.3.5 verziótól a migráció kizárólag a hosszú távú napi rekordokat viszi át a Domoticz JSON API használatával, közvetlen adatbázis-manipuláció nélkül. A rövid távú rekordok nem kerülnek importálásra.

Ha az importálás sikertelen, vagy az importált előzmények hibásnak tűnnek, ellenőrizd a `migration.log` fájlt, különösen a napló végén található összesítést (`devices`, `verified`, `skipped`, `errors`). Hibabejelentéskor lehetőség szerint csatold a naplófájlt a [GitHub Issues](https://github.com/szelessavalapitvany/HomeWizard-Wifi-p1-plugin-Extended/issues) felületén, és add meg a Domoticz és a plugin verziószámát is.

**Adatvédelem:** A migrációs napló nem hitelesítési adatok rögzítésére szolgál, de a hibaüzenetek mérési értékeket vagy egyéb, a telepítésre jellemző információkat is tartalmazhatnak. Nyilvános megosztás előtt ellenőrizd a fájl tartalmát, és szükség esetén takard ki a bizalmas adatokat, például az IP-címeket, hitelesítési adatokat vagy egyedi azonosítókat. Ne töltsd fel a teljes Domoticz adatbázist vagy a szűretlen Debug naplót.

## Funkciók

Az eredeti HomeWizard Wi-Fi P1 pluginhoz képest a kibővített változat az alábbi többletfunkciókat biztosítja:

- Az Eraser-féle HomeWizard P1 plugin korábbi adatainak importálása
- Párhuzamos üzemeltetés az eredeti pluginnel a fokozatos átálláshoz
- Gázfogyasztás monitorozása, amennyiben a P1 interfészen elérhetők a gázmérő adatai
- Havi és éves villamosenergia-egyenleg, valamint gázfogyasztási összesítés
- Becsült éves villamosenergia-egyenleg a szezonális történeti és aktuális mérési adatok alapján
- Külön beállítható éves elszámolási fordulónapok a Utility felületen (villamos energia: alapértelmezetten július 15.; gáz: január 1.)
- Becsült fázisonkénti teljesítmény (L1, L2, L3)
- Fázisonkénti feszültség- és áramerősség-értékek
- Importált és exportált energia mérése tarifánként
- Pillanatnyi vételezett és visszatáplált teljesítmény
- Meddőenergia-adatok és teljesítménytényezők
- Hálózati frekvencia figyelése
- Aktuális villamosenergia-tarifa megjelenítése
- Pontosabb import/export és tarifakezelés
- Konzisztensebb és átláthatóbb eszközkezelés a Domoticzban
- További számított értékek, ahol rendelkezésre állnak
- Stabilabb működés és jobb hibakezelés
- Többnyelvű támogatás a Domoticz nyelvi beállításainak felhasználásával
- Letisztultabb és strukturáltabb eszközlétrehozás
- Hosszú távú, megbízható működésre tervezve

Az egyes mérési adatok elérhetősége a csatlakoztatott villamos fogyasztásmérő típusától és a HomeWizard P1 interfész által szolgáltatott információktól függ.

A plugin célja, hogy a HomeWizard P1 mérő teljesebb és részletesebb integrációját biztosítsa a Domoticz rendszerben.

## Villamosenergia- és gázfogyasztási egyenleg

A kibővített plugin a villamosenergia-fogyasztás mellett a gázfogyasztást is monitorozza, amennyiben a csatlakoztatott mérő a HomeWizard P1 interfészen keresztül biztosítja a gázfogyasztási adatokat.

A plugin mindkét energiahordozó esetében havi és éves összesítéseket számít és jelenít meg. A villamosenergia-egyenleg a vételezett és visszatáplált energia különbségét, a gázfogyasztási egyenleg az adott időszakban elfogyasztott gáz mennyiségét mutatja.

Az éves elszámolási időszak kezdete a szolgáltató elszámolási fordulónapjához igazítható, így nem szükséges a naptári évhez kötni az összesítést.

A fordulónap hónapja és napja a Domoticz **Utility (Közüzem)** felületén külön állítható be a villamos energia és a gáz esetében. Újonnan létrehozott beállításoknál a villamosenergia-elszámolás alapértelmezett fordulónapja **07-15 (július 15.)**, a gázelszámolásé **01-01 (január 1.)**. A plugin frissítésekor a meglévő fordulónap-beállítások megmaradnak. Az éves egyenlegek minden rendszeres adatfrissítés során újraszámításra kerülnek az aktuális elszámolási időszak kezdetétől az adott időpontig.

A számítások a Domoticzban rendelkezésre álló korábbi adatokra épülnek, ezért az eredeti plugin adatainak importálása különösen hasznos, ha az átállás egy már folyamatban lévő elszámolási időszakban történik. Az egyenlegek energiafigyelésre és automatizálásra használhatók, nem pénzügyi elszámolások.

## Becsült éves villamosenergia-egyenleg

A **Becsült éves villamosenergia-egyenleg** eszköz (Unit 59, kWh) a következő villamosenergia-elszámolási fordulónapra várható záróegyenleget mutatja. Az aktuális éves egyenleghez hozzáadja az elszámolási időszak hátralévő részének becsült nettó villamosenergia-egyenlegét. A pozitív érték visszatáplálási többletet, a negatív érték vételezési többletet jelent.

Az egyszerű éves átlag helyett a becslés a korábbi évek azonos naptári napjainak vételezési és visszatáplálási adatait használja. Így figyelembe veszi a napelemes termelés és például a villamos fűtés szezonális sajátosságait.

| Az adott naphoz rendelkezésre álló történeti adatok | Becslési módszer |
| --- | --- |
| Három év | 50% legfrissebb, 30% második legfrissebb, 20% legrégebbi adat |
| Két év | 70% frissebb, 30% régebbi adat |
| Egy év | A rendelkezésre álló történeti érték 100%-a |
| Nincs megfelelő történeti adat | Az aktuális elszámolási időszak rendelkezésre álló méréseinek napi átlaga |

A súlyozás minden hátralévő napra külön történik. A hiányzó adatokat a számítás megkülönbözteti az érvényes nulla értékektől. Nem szökőévek esetén február 29. értékét február 28. és március 1. átlagából becsüli, ha mindkét adat rendelkezésre áll. A tárgynap hátralévő részét külön becsüli, így a már mért időszak nem kerül kétszer beszámításra.

Az eszköz telepítéskor 0 kWh kezdőértékkel jön létre, és amint az aktuális éves egyenleg érvényes napi kezdő mérőállás alapján kiszámítható, az előrejelzés is elindul. A történeti adatok feldolgozása gyorsítótárazott, normál esetben naponta egyszer történik; a becsült érték minden rendszeres energiamérleg-számításkor frissül. A villamosenergia-elszámolási fordulónap módosításakor a becslés újraszámításra kerül. Debug módban a történeti adatlefedettség, a különböző súlyozással becsült napok száma és a becsült energiamérleg is ellenőrizhető.

**Fontos: ez tájékoztató jellegű becslés, nem garantált előrejelzés.** Rövid mérési időszak vagy hiányos történeti adatok esetén a kezdeti becslés jelentősen ingadozhat. A számítás nem képes előre jelezni a fogyasztási szokások változását, új fogyasztók üzembe helyezését, meglévő berendezések leszerelését, az időjárás eltéréseit, a napelemes rendszer módosítását vagy az energiafogyasztást és -termelést befolyásoló egyéb változásokat. A tényleges éves záróegyenleg ezért jelentősen eltérhet a becsült értéktől. A funkció a várható tendencia követésére szolgál, nem tekinthető pénzügyi elszámolás vagy fogyasztási döntések garantált alapjának.

## Miért lehet hasznos a kibővített plugin?

Egy átlagos háztartásban a pillanatnyi vételezett vagy visszatáplált teljesítmény és az összesített energiamennyiség a legfontosabb. A további mérések akkor értékesek, ha:

- **A fogyasztási csúcsokat keresed:** követhető, mikor nő meg a hálózatból felvett teljesítmény.
- **Háromfázisú hálózatod van:** összehasonlítható az L1, L2 és L3 fázis feszültsége, árama és teljesítménye.
- **Napelemes rendszered van:** elkülöníthető a hálózatból vételezett és a hálózatba visszatáplált energia, ha a mérő ezt jelenti.
- **Tarifánként szeretnél adatokat gyűjteni:** külön vizsgálhatók a mérő által biztosított tarifaregiszterek.
- **Részletes hibakeresést végzel:** a feszültség, frekvencia, meddő értékek és teljesítménytényező további támpontot adhatnak.

A plugin **monitorozásra** szolgál. Nem helyettesít hiteles villamos mérést, érintésvédelmi vizsgálatot vagy a szolgáltató elszámolási adatait. Nem minden mérési adat fontos minden felhasználónak.

## A mérési adatok jelentése és gyakorlati haszna

A táblázat a mérési csoportokat magyarázza el. Az eszközök pontos neve és elérhetősége a mérőtől és a plugin verziójától függ.

| Mérési adat | Mértékegység | Mit jelent? | Mire használható? |
| --- | --- | --- | --- |
| Összes importált energia | kWh | A hálózatból vételezett összes energia | Hosszú távú fogyasztáskövetés |
| Összes exportált energia | kWh | A hálózatba visszatáplált összes energia | Napelemes visszatáplálás követése |
| Importált/exportált energia tarifánként (T1–T4, ha elérhető) | kWh | A mérő külön tarifaregisztereinek számlálói | Tarifák szerinti összehasonlítás; önmagában nem költségszámítás |
| Pillanatnyi importált teljesítmény | W vagy kW | A hálózatból éppen felvett teljesítmény | Nagy fogyasztók és terhelési csúcsok megfigyelése |
| Pillanatnyi exportált teljesítmény | W vagy kW | A hálózatba éppen visszatáplált teljesítmény | Pillanatnyi többlettermelés figyelése |
| Fázisonkénti teljesítmény (L1–L3) | kW | Számított, a mért összteljesítményhez arányosított becslés | Terheléseloszlás ellenőrzése |
| Fázisonkénti feszültség (L1–L3) | V | Az egyes fázisok feszültsége | Feszültségingadozások követése |
| Fázisonkénti áramerősség (L1–L3) | A | Az egyes fázisokon folyó áram | Fázisterhelés hosszú távú figyelése |
| Meddő energia / meddő teljesítmény | kvarh / var (a kijelzett adat szerint) | Meddő energia, illetve pillanatnyi meddő teljesítmény | Haladó villamos hálózati elemzés |
| Teljesítménytényező | dimenzió nélküli | A hatásos és látszólagos teljesítmény aránya | Villamos terhelések részletes vizsgálata |
| Hálózati frekvencia | Hz | A váltakozó áramú hálózat frekvenciája | Frekvencia megfigyelése, ha a mérő közli |
| Aktuális tarifa | tarifa-/regiszterazonosító | A mérő által jelzett aktív tarifaregiszter | Az éppen aktív tarifa azonosítása |

**Import és export:** Importnak nevezzük a hálózatból a házba érkező, exportnak a házból a hálózatba távozó energiát. Külön összesített számlálókról van szó. Visszatáplálás nélküli rendszernél az exportérték nulla vagy hiányzó is lehet.

**Teljesítmény és energia:** A W/kW a pillanatnyi teljesítményt, a Wh/kWh az idő alatt felhasznált vagy visszatáplált energiamennyiséget jelöli. Például 1 kW állandó vételezés egy óra alatt körülbelül 1 kWh energiát jelent.

**Három fázis:** Az L1, L2 és L3 külön fázisok. Külön mérésükkel látható, ha az egyik fázis tartósan nagyobb terhelést kap. Egyfázisú rendszernél az L2 és L3 értékek hiányozhatnak.

**Nem kell mindent megjeleníteni:** Elsőként az összes vételezett energia, az esetleges visszatáplálás és a pillanatnyi teljesítmény megjelenítését érdemes használni. A többi értéket akkor célszerű elővenni, ha konkrét kérdésre keresünk választ. A nulla vagy hiányzó érték önmagában nem bizonyít pluginhibát.

## Domoticz-eszközjegyzék (plugin.py)

A **Unit** a pluginen belüli eszközsorszám, **nem** a globális Domoticz IDX. Az alábbi elnevezések az angol kulcsok; a Domoticz nyelvi beállításai alapján fordítva jelenhetnek meg.

### Energia

| Unit | Device name | Unit / format | Jelentés, értelmezés |
| ---: | --- | --- | --- |
| 1 | Total imported energy | W;Wh | Vételezett pillanatnyi teljesítmény (W) és összes vételezett energia (Wh). |
| 2 | Total exported energy | W;Wh | Visszatáplált pillanatnyi teljesítmény (W) és összes visszatáplált energia (Wh). |
| 3 | Total active energy | W;Wh | Kétirányú energiaforgalom: import + export teljesítmény (W) és energia (Wh); nem nettó fogyasztás. |
| 4 | Imported energy tariff 1 | kWh | Vételezett energia gyűjtött értéke az adott tarifaregiszterben. |
| 5 | Imported energy tariff 2 | kWh | Vételezett energia gyűjtött értéke az adott tarifaregiszterben. |
| 6 | Imported energy tariff 3 | kWh | Vételezett energia gyűjtött értéke az adott tarifaregiszterben. |
| 7 | Imported energy tariff 4 | kWh | Vételezett energia gyűjtött értéke az adott tarifaregiszterben. |
| 8 | Exported energy tariff 1 | kWh | Visszatáplált energia gyűjtött értéke az adott tarifaregiszterben. |
| 9 | Exported energy tariff 2 | kWh | Visszatáplált energia gyűjtött értéke az adott tarifaregiszterben. |
| 10 | Exported energy tariff 3 | kWh | Visszatáplált energia gyűjtött értéke az adott tarifaregiszterben. |
| 11 | Exported energy tariff 4 | kWh | Visszatáplált energia gyűjtött értéke az adott tarifaregiszterben. |
| 12 | Reactive imported energy | kvarh | Összesített vételezett / visszatáplált meddő energia. |
| 13 | Reactive exported energy | kvarh | Összesített vételezett / visszatáplált meddő energia. |
| 14 | Reactive energy QI | kvarh | A QI–QIV negyedhez tartozó összesített meddő energia. |
| 15 | Reactive energy QII | kvarh | A QI–QIV negyedhez tartozó összesített meddő energia. |
| 16 | Reactive energy QIII | kvarh | A QI–QIV negyedhez tartozó összesített meddő energia. |
| 17 | Reactive energy QIV | kvarh | A QI–QIV negyedhez tartozó összesített meddő energia. |

### Teljesítmény

| Unit | Device name | Unit / format | Jelentés, értelmezés |
| ---: | --- | --- | --- |
| 18 | Instantaneous imported power | kW | Közvetlen pillanatnyi vételezési / visszatáplálási mérés. |
| 19 | Instantaneous exported power | kW | Közvetlen pillanatnyi vételezési / visszatáplálási mérés. |
| 20 | Imported power L1 | kW | U × I × teljesítménytényező alapján becsült, majd a teljes mérőteljesítményhez skálázott. |
| 21 | Imported power L2 | kW | U × I × teljesítménytényező alapján becsült, majd a teljes mérőteljesítményhez skálázott. |
| 22 | Imported power L3 | kW | U × I × teljesítménytényező alapján becsült, majd a teljes mérőteljesítményhez skálázott. |
| 23 | Exported power L1 | kW | U × I × teljesítménytényező alapján becsült, majd a teljes mérőteljesítményhez skálázott. |
| 24 | Exported power L2 | kW | U × I × teljesítménytényező alapján becsült, majd a teljes mérőteljesítményhez skálázott. |
| 25 | Exported power L3 | kW | U × I × teljesítménytényező alapján becsült, majd a teljes mérőteljesítményhez skálázott. |
| 26 | Reactive power QI | kvar | Pillanatnyi meddő teljesítmény, nem összesített meddő energia. |
| 27 | Reactive power QII | kvar | Pillanatnyi meddő teljesítmény, nem összesített meddő energia. |
| 28 | Reactive power QIII | kvar | Pillanatnyi meddő teljesítmény, nem összesített meddő energia. |
| 29 | Reactive power QIV | kvar | Pillanatnyi meddő teljesítmény, nem összesített meddő energia. |

### Villamos jellemzők

| Unit | Device name | Unit / format | Jelentés, értelmezés |
| ---: | --- | --- | --- |
| 30 | Voltage L1 | V | Az adott fázis mért feszültsége. |
| 31 | Voltage L2 | V | Az adott fázis mért feszültsége. |
| 32 | Voltage L3 | V | Az adott fázis mért feszültsége. |
| 33 | Current L1 | A | Az adott fázis mért áramerőssége. |
| 34 | Current L2 | A | Az adott fázis mért áramerőssége. |
| 35 | Current L3 | A | Az adott fázis mért áramerőssége. |
| 36 | Current Bl1 | A | Áramerősségből és teljesítménytényezőből számított meddőáram-komponens. |
| 37 | Current Bl2 | A | Áramerősségből és teljesítménytényezőből számított meddőáram-komponens. |
| 38 | Current Bl3 | A | Áramerősségből és teljesítménytényezőből számított meddőáram-komponens. |
| 39 | Network frequency | Hz | Mért hálózati frekvencia. |
| 40 | Power factor | cos φ | Összesített vagy fázisonkénti teljesítménytényező. |
| 41 | Power factor L1 | cos φ | Összesített vagy fázisonkénti teljesítménytényező. |
| 42 | Power factor L2 | cos φ | Összesített vagy fázisonkénti teljesítménytényező. |
| 43 | Power factor L3 | cos φ | Összesített vagy fázisonkénti teljesítménytényező. |

### Állapot és összetett mérő

| Unit | Device name | Unit / format | Jelentés, értelmezés |
| ---: | --- | --- | --- |
| 44 | Meter serial number | text | A táviratból kiolvasott mérőazonosító. |
| 45 | Circuit breaker status | On/Off | A mérőtávirat megszakítóállapota (ON → On, egyébként Off). |
| 46 | Active tariff | text | Aktuális tarifakód, általában 0001–0004. |
| 47 | Current - daily consumption | P1 smart meter | Hatmezős Domoticz P1 mérő: T1/T2 import, T1/T2 export (Wh), pillanatnyi import/export (W); a napi értéket a Domoticz jeleníti meg. |

### Gázfogyasztás és elszámolási eszközök

| Eszköz / funkció | Jelentés |
| --- | --- |
| Gas consumption | A gázmérő fogyasztási adatai, amennyiben elérhetők. |
| Havi villamosenergia-egyenleg | Az adott hónap vételezett és visszatáplált energiájának egyenlege. |
| Electricity annual balance | Az aktuális éves elszámolási időszak villamosenergia-egyenlege. |
| Estimated annual electricity balance (Unit 59) | A következő éves elszámolási fordulónapra becsült villamosenergia-egyenleg, kWh-ban. |
| Havi gázfogyasztás | Az adott hónap gázfogyasztása. |
| Gas annual balance | Az aktuális éves elszámolási időszak gázfogyasztása. |
| Elszámolási hónap és nap | Az éves elszámolási időszak beállítható kezdőnapja. |

### Fontos értelmezési megjegyzések

- **1–3. eszköz:** az egyeztetett javítás után mindhárom `Type=113, Subtype=0` típusú eszköz `teljesítmény_W;energia_Wh` formátumú adatot kap. Az 1. vételezés, a 2. visszatáplálás, a 3. pedig ezek **összege (kétirányú energiaforgalom)**, nem nettó fogyasztás. A „Total active energy” eredeti név kompatibilitási okból megmaradt, de ezt a jelentést kell hozzá társítani.
- **20–25. eszköz:** a fázisonkénti import/export teljesítmény **becslés**, nem külön fázisonkénti irányhelyes mérőregiszterek közvetlen kiolvasása. A kód a feszültségből, áramerősségből és teljesítménytényezőből számol, majd a teljes mért import/export értékhez igazítja. Bizonyos körülmények között, különösen előjeles teljesítménytényező nélkül, az eredmény nulla vagy pontatlan lehet.
- **26–29. eszköz:** a javított mértékegység `kVAr`, összhangban a `5.7.0`–`8.7.0` OBIS-mezők pillanatnyi meddő teljesítményével. A korábban létrehozott Domoticz-eszközökön külön szükséges lehet a régi `kVArh` felirat átállítása.
- **36–38. eszköz:** a meddőáram-komponens számított érték, nem külön mérés.
- **OBIS-adatok:** a plugin a szükséges OBIS-mezők jelenlétével számol; nem építettünk be külön hiányzóadat-kezelést. A parser meglévő `0.0` alapértéke megmaradt, ezért technikailag egy hiányzó mező is nullát eredményezhet.
- **47. eszköz:** az összetett, hatmezős Domoticz P1 eszköz csak az 1. és 2. tarifát használja. A 3–4. tarifa külön eszközökben marad. A napi adatot a Domoticz számítja és jeleníti meg; nem egy napi P1 számláló közvetlen kiolvasása.
- **Eszközlétrehozás:** a plugin mérési és számított értékeket megjelenítő eszközöket hoz létre, és a szükséges OBIS-mezők rendelkezésre állását feltételezi. A felhasználó kiválaszthatja, melyeket szeretné megjeleníteni.


## Gyakorlati példák Domoticzban

1. **Pillanatnyi házterhelés:** figyelhető, hogyan változik a hálózati vételezés villanyautó-töltés, villanybojler vagy más nagy fogyasztó bekapcsolásakor.
2. **Napelemes visszatáplálás:** a pillanatnyi exportteljesítmény és az összes exportált energia együtt mutatja a hálózatba leadott energiát, ha rendelkezésre állnak az adatok.
3. **Fázisok összehasonlítása:** az L1/L2/L3 áram- vagy teljesítményadataiból kiderülhet, van-e tartósan egyenlőtlen terhelés.

Ezek felhasználási példák, nem előre beállított automatizmusok. A rendelkezésre álló eszközök és az alkalmazható határértékek rendszerenként eltérnek.

## Képernyőképek

### Dashboard – Energiafogyasztás áttekintése

A plugin a HomeWizard P1 mérő által szolgáltatott adatokat közvetlenül a Domoticz kezelőfelületén jeleníti meg.

A Dashboard oldalon gyorsan áttekinthető a pillanatnyi teljesítményfelvétel, a napi energiafogyasztás és az aktuális villamosenergia-tarifa.

![HomeWizard P1 Extended - Domoticz Dashboard](images/dashboard.png)

### Utility – Részletes villamosenergia-adatok

A kibővített plugin számos Domoticz mérőeszközt hoz létre, amelyek segítségével részletesen követhető a villamosenergia-hálózat működése.

A megjelenített adatok között megtalálható a tarifánként importált és exportált energiamennyiség, a pillanatnyi teljesítmény, a fázisonkénti feszültség és áramerősség, a meddő energia, a teljesítménytényező és a hálózati frekvencia.

A Utility felületen a gázfogyasztás, a havi és éves egyenlegek, a becsült éves villamosenergia-egyenleg, valamint az elszámolási fordulónap beállításai is elérhetők.

![HomeWizard P1 Extended - Részletes mérési adatok](images/utility.png)

### Hardware – Plugin beállításai

A plugin a Domoticz Setup → Hardware menüpontjában konfigurálható.

Itt adhatók meg a Domoticz kapcsolati paraméterei, a HomeWizard P1 eszköz IP-címe, az adatfrissítés gyakorisága, valamint a korábbi adatok importálásának beállítása.

![HomeWizard P1 Extended - Hardverbeállítások](images/hardware.png)

## Előfeltételek

- Az 1.3.5 plugin történetiadat-migrációja sikeresen tesztelve Domoticz 2023.2 és 2025.2 verziókon
- OpenWrt környezetben tesztelt Domoticz-verziók: 2025.2 és 2026.4
- Engedélyezett Python plugin támogatás
- Helyi hálózathoz csatlakoztatott HomeWizard Wi-Fi P1 mérő
- Hálózati kapcsolat a Domoticz és a HomeWizard eszköz között
- A HomeWizard helyi API engedélyezése, amennyiben azt az eszköz firmware-verziója megköveteli

A Python pluginokról további információ:

[Domoticz Python plugin dokumentáció](https://www.domoticz.com/wiki/Using_Python_plugins)

## Telepítés

A plugin telepíthető manuálisan vagy a [Domoticz Plugins Manager](https://github.com/stas-demydiuk/domoticz-plugins-manager) segítségével.

### Manuális telepítés

**1. Másold vagy klónozd a plugint a Domoticz plugins könyvtárába:**

```bash
cd domoticz/plugins
git clone https://github.com/szelessavalapitvany/HomeWizard-Wifi-p1-plugin-Extended
```

A könyvtár elérési útját a saját Domoticz telepítésednek megfelelően állítsd be.

**2. Indítsd újra a Domoticzot.**

**3. Ellenőrizd, hogy az „Accept new Hardware Devices” beállítás engedélyezve van-e.**

**4. Lépj a Setup → Hardware menüpontba.**

**5. Adj hozzá új hardvert az alábbi típussal:**

`Home Wizard Electric P1 meter extended`

**6. Állítsd be a szükséges paramétereket:**

- **Name:** HomeWizard Extended
- **Domoticz IP Address:** 127.0.0.1 (helyi telepítés esetén)
- **Port:** 8080 (vagy a Domoticz beállított HTTP-portja)
- **HomeWizard P1 IP Address:** A HomeWizard eszköz IP-címe
- **Data interval – Frissítés:** Az adatok lekérdezésének gyakorisága
- **Korábbi adatok importálása:** Az Eraser-féle pluginről történő átálláskor válaszd ki az importálást a fenti útmutató szerint.
- **Debug:** Hibakeresés esetén engedélyezhető

**7. Kattints az Add gombra** a hardver létrehozásához.

A plugin létrehozza a támogatott mérőeszközöket a Domoticzban, majd a beállított időközönként frissíti azok adatait.

Az elérhető mérési értékek a csatlakoztatott villamos fogyasztásmérő képességeitől függnek.

## Plugin frissítése

A plugin legújabb verzióra történő frissítéséhez:

**1. Lépj be a plugin könyvtárába és töltsd le a legújabb módosításokat:**

```bash
cd domoticz/plugins/HomeWizard-Wifi-p1-plugin-Extended
git pull
```

**2. Indítsd újra a Domoticzot.**

### Helyi módosítások kezelése

Ha a plugin fájljait korábban módosítottad, és emiatt a `git pull` nem fut le, a helyi módosításokat ideiglenesen eltárolhatod:

```bash
git stash
git pull
```

A korábbi helyi módosítások visszaállításához:

```bash
git stash pop
```

A helyi módosítások visszaállítása bizonyos esetekben ütközéseket okozhat.

## Plugin visszaléptetése (downgrade)

Szükség esetén a plugin egy korábbi verziója is visszaállítható.

**1. Lépj be a plugin könyvtárába:**

```bash
cd domoticz/plugins/HomeWizard-Wifi-p1-plugin-Extended
```

**2. Tekintsd meg a korábbi verziókat:**

```bash
git log --oneline
```

**3. Állítsd vissza a kívánt verziót:**

```bash
git reset --hard <commit_hash>
```

A `<commit_hash>` helyére a visszaállítani kívánt verzió commitazonosítóját kell beírni.

**Figyelem:** A `git reset --hard` visszavonhatatlanul eldobja a követett fájlokon végzett, még nem mentett helyi módosításokat. A parancs futtatása előtt célszerű biztonsági mentést készíteni.

**4. Indítsd újra a Domoticzot.**

Bizonyos esetekben elegendő lehet a plugin letiltása, majd ismételt engedélyezése a Setup → Hardware menüpontban.

A kezelőfelületet érintő változtatások után szükség lehet a böngésző gyorsítótárának törlésére is.

## Többnyelvű támogatás

A plugin több nyelvet támogat, és a Domoticzban beállított nyelvet használja a támogatott eszközleírásokhoz.

Így ugyanaz a plugin külön nyelvi változat telepítése nélkül használható különböző nyelvű Domoticz rendszerekben.

## Megjegyzések

- A HomeWizard P1 eszköz számára célszerű fix IP-címet vagy DHCP-foglalást beállítani.
- A HomeWizard P1 mérővel történő kommunikáció a helyi hálózaton keresztül valósul meg.
- Az elérhető mérési adatok a villamos fogyasztásmérő típusától és a P1 interfész által biztosított információktól függnek.
- Egyes mérési értékek bizonyos fogyasztásmérőknél nem állnak rendelkezésre.
- Kommunikációs vagy eszközlétrehozási hibák esetén érdemes a Debug módot engedélyezni.

## Projekt

Fejlesztő és karbantartó: **Szélessáv Közhasznú Alapítvány**

Weboldal: [Szélessáv Műhely – P1 energia monitor](https://www.szelessavmuhely.hu/hu/p1-energiamonitor)

GitHub: [HomeWizard-Wifi-p1-plugin-Extended](https://github.com/szelessavalapitvany/HomeWizard-Wifi-p1-plugin-Extended)
