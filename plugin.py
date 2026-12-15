"""
HomeWizard P1 meter extended python plugin for Domoticz
Author: szelessavmuhely.hu,
Version: 1.2.1 (2026-12-15) 

<plugin key="HOME_WIZARD_ELECTRIC_P1_METER_EXTENDED" name="Home Wizard Electric P1 meter extended" author="szelessavmuhely.hu" version="1.2.1">
	<description>
		<h2>Home Wizard Electric P1 meter extended</h2><br/>
		<br/>
	</description>
	<params>
		<param field="Address" label="Domoticz IP Address" width="200px" required="true" default="127.0.0.1"/>
		<param field="Port" label="Port" width="40px" required="true" default="8080"/>
		<param field="Username" label="Username" width="200px" required="false" default=""/>
		<param field="Password" label="Password" width="200px" required="false" default=""/>
		<param field="Mode1" label="HomeWizard P1 IP Address" width="200px" required="true" default="" />
		<param field="Mode2" label="Data interval - Frissités" width="200px">
			<options>
				<option label="10 seconds" value="10"/>
				<option label="20 seconds" value="20"/>
				<option label="30 seconds" value="30"/>
				<option label="1 minute" value="60" default="true"/>
				<option label="2 minutes" value="120"/>
				<option label="3 minutes" value="180"/>
				<option label="4 minutes" value="240"/>
				<option label="5 minutes" value="300"/>
			</options>
		</param>
		<param field="Mode3" label="Migrate from Eraser's HomeWizard Wi-Fi P1 Meter / Migrálás az Eraser-féle HomeWizard Wi-Fi P1 Meter bővítményből" width="100px" default="No">
			<options>
				<option label="No" value="No" default="true"/>
				<option label="Yes" value="Yes"/>
			</options>
		</param>
		<param field="Mode4" label="Debug" width="75px">
			<options>
				<option label="True" value="Debug"/>
				<option label="False" value="Normal"  default="true" />
			</options>
		</param>
	</params>
</plugin>
"""
import Domoticz
import json
from urllib import parse, request
from datetime import datetime, timedelta
import time
import math
import base64
import itertools
import re
import os
import heapq

class deviceparam:

	def __init__(self, unit, nvalue, svalue):
		self.unit = unit
		self.nvalue = nvalue
		self.svalue = svalue

class switchparam:

	def __init__(self, idx, command):
		self.idx = idx
		self.command = command

class TranslationLoader:

	def __init__(self, language="en"):
		self.translations = self.load_translations(language)
		if not self.translations:
			Domoticz.Debug("An error occurred while loading the translations! | Hiba történt a fordítások betöltésekor!")
			self.translations = self.load_translations("en") 

	def load_translations(self, language):
		file_path = os.path.join(Parameters["HomeFolder"], f'homewizard_translate_{language}.json')
		try:
			with open(file_path, 'r', encoding='utf-8') as file:
				return json.load(file)
		except (FileNotFoundError, json.JSONDecodeError) as e:
			Domoticz.Debug(f"Error loading the file '{file_path}' | Hiba a(z) '{file_path}' fájl betöltésekor: {e}")
			return {} 

	def t(self, text):
		return self.translations.get(text, text)  # If there is no translation, it returns with the original text

class BasePlugin:

	def __init__(self):

		self.debug = True
		self.encoded_json = None
		return


	def onStart(self):

		self.location = Settings["Location"].split(";")
		
		self.tl = TranslationLoader(Parameters["Language"])

		self.dataIntervalCount = 0

		# Initialize energy balance calculation | Energiamérleg-számítás inicializálása
		self.energyBalance = {}
		self.energyBalanceSettings = None
		self.energyBalanceRetryAt = 0
		self.energyBalanceReady = False
		self.energyForecast = {}
		self.energyForecastSettings = None
		
		if Parameters["Mode4"] == "Debug":
			Domoticz.Debugging(1)
			DumpConfigToLog()
		
		# Accept data intervals between 10 seconds and 5 minutes | 10 másodperc és 5 perc közötti frissítési időköz elfogadása
		if 10 <= int(Parameters["Mode2"]) <= 300:
			self.dataInterval = int(Parameters["Mode2"])
		else:
			# Otherwise, use 60 seconds | Egyébként 60 másodperc használata
			self.dataInterval = 60

		devicecreated = []
		if 1 not in Devices:
			Domoticz.Device(Name=self.tl.t("Total imported energy"), Unit=1, Type=243, Subtype=29, Switchtype=0, Used=1).Create()
			devicecreated.append(deviceparam(1, 0, "0;0"))
		if 2 not in Devices:
			Domoticz.Device(Name=self.tl.t("Total exported energy"), Unit=2, Type=243, Subtype=29, Switchtype=4, Used=1).Create()
			devicecreated.append(deviceparam(2, 0, "0;0"))
		if 3 not in Devices:
			Domoticz.Device(Name=self.tl.t("Total active energy"), Unit=3, Type=243, Subtype=29, Switchtype=0, Used=1).Create()
			devicecreated.append(deviceparam(3, 0, "0;0"))
		if 4 not in Devices:
			Domoticz.Device(Name=self.tl.t("Imported energy tariff 1"), Unit=4, Type=113, Subtype=0, Used=1).Create()
			devicecreated.append(deviceparam(4, 0, "0"))
		if 5 not in Devices:
			Domoticz.Device(Name=self.tl.t("Imported energy tariff 2"), Unit=5, Type=113, Subtype=0, Used=1).Create()
			devicecreated.append(deviceparam(5, 0, "0"))
		if 6 not in Devices:
			Domoticz.Device(Name=self.tl.t("Imported energy tariff 3"), Unit=6, Type=113, Subtype=0, Used=1).Create()
			devicecreated.append(deviceparam(6, 0, "0"))
		if 7 not in Devices:
			Domoticz.Device(Name=self.tl.t("Imported energy tariff 4"), Unit=7, Type=113, Subtype=0, Used=1).Create()
			devicecreated.append(deviceparam(7, 0, "0"))
		if 8 not in Devices:
			Domoticz.Device(Name=self.tl.t("Exported energy tariff 1"), Unit=8, Type=113, Subtype=0, Used=1).Create()
			devicecreated.append(deviceparam(8, 0, "0"))
		if 9 not in Devices:
			Domoticz.Device(Name=self.tl.t("Exported energy tariff 2"), Unit=9, Type=113, Subtype=0, Used=1).Create()
			devicecreated.append(deviceparam(9, 0, "0"))
		if 10 not in Devices:
			Domoticz.Device(Name=self.tl.t("Exported energy tariff 3"), Unit=10, Type=113, Subtype=0, Used=1).Create()
			devicecreated.append(deviceparam(10, 0, "0"))
		if 11 not in Devices:
			Domoticz.Device(Name=self.tl.t("Exported energy tariff 4"), Unit=11, Type=113, Subtype=0, Used=1).Create()
			devicecreated.append(deviceparam(11, 0, "0"))
		if 12 not in Devices:
			Domoticz.Device(Name=self.tl.t("Reactive imported energy"), Unit=12, Type=243, Subtype=31, Options={"Custom": "1;kVArh"}, Used=1).Create()
			devicecreated.append(deviceparam(12, 0, "0"))
		if 13 not in Devices:
			Domoticz.Device(Name=self.tl.t("Reactive exported energy"), Unit=13, Type=243, Subtype=31, Options={"Custom": "1;kVArh"}, Used=1).Create()
			devicecreated.append(deviceparam(13, 0, "0"))
		if 14 not in Devices:
			Domoticz.Device(Name=self.tl.t("Reactive energy QI"), Unit=14, Type=243, Subtype=31, Options={"Custom": "1;kVArh"}, Used=1).Create()
			devicecreated.append(deviceparam(14, 0, "0"))
		if 15 not in Devices:
			Domoticz.Device(Name=self.tl.t("Reactive energy QII"), Unit=15, Type=243, Subtype=31, Options={"Custom": "1;kVArh"}, Used=1).Create()
			devicecreated.append(deviceparam(15, 0, "0"))
		if 16 not in Devices:
			Domoticz.Device(Name=self.tl.t("Reactive energy QIII"), Unit=16, Type=243, Subtype=31, Options={"Custom": "1;kVArh"}, Used=1).Create()
			devicecreated.append(deviceparam(16, 0, "0"))
		if 17 not in Devices:
			Domoticz.Device(Name=self.tl.t("Reactive energy QIV"), Unit=17, Type=243, Subtype=31, Options={"Custom": "1;kVArh"}, Used=1).Create()
			devicecreated.append(deviceparam(17, 0, "0"))
		if 18 not in Devices:
			Domoticz.Device(Name=self.tl.t("Instantaneous imported power"), Unit=18, Type=243, Subtype=31, Options={"Custom": "1;kW"}, Used=1).Create()
			devicecreated.append(deviceparam(18, 0, "0"))
		if 19 not in Devices:
			Domoticz.Device(Name=self.tl.t("Instantaneous exported power"), Unit=19, Type=243, Subtype=31, Options={"Custom": "1;kW"}, Used=1).Create()
			devicecreated.append(deviceparam(19, 0, "0"))
		if 20 not in Devices:
			Domoticz.Device(Name=self.tl.t("Imported power L1"), Unit=20, Type=243, Subtype=31, Options={"Custom": "1;kW"}, Used=1).Create()
			devicecreated.append(deviceparam(20, 0, "0"))
		if 21 not in Devices:
			Domoticz.Device(Name=self.tl.t("Imported power L2"), Unit=21, Type=243, Subtype=31, Options={"Custom": "1;kW"}, Used=1).Create()
			devicecreated.append(deviceparam(21, 0, "0"))
		if 22 not in Devices:
			Domoticz.Device(Name=self.tl.t("Imported power L3"), Unit=22, Type=243, Subtype=31, Options={"Custom": "1;kW"}, Used=1).Create()
			devicecreated.append(deviceparam(22, 0, "0"))
		if 23 not in Devices:
			Domoticz.Device(Name=self.tl.t("Exported power L1"), Unit=23, Type=243, Subtype=31, Options={"Custom": "1;kW"}, Used=1).Create()
			devicecreated.append(deviceparam(23, 0, "0"))
		if 24 not in Devices:
			Domoticz.Device(Name=self.tl.t("Exported power L2"), Unit=24, Type=243, Subtype=31, Options={"Custom": "1;kW"}, Used=1).Create()
			devicecreated.append(deviceparam(24, 0, "0"))
		if 25 not in Devices:
			Domoticz.Device(Name=self.tl.t("Exported power L3"), Unit=25, Type=243, Subtype=31, Options={"Custom": "1;kW"}, Used=1).Create()
			devicecreated.append(deviceparam(25, 0, "0"))

		# Instantaneous reactive power by quadrant (kVAr) | Pillanatnyi meddő teljesítmény negyedek szerint (kVAr)
		if 26 not in Devices:
			Domoticz.Device(Name=self.tl.t("Reactive power QI"), Unit=26, Type=243, Subtype=31, Options={"Custom": "1;kVAr"}, Used=1).Create()
			devicecreated.append(deviceparam(26, 0, "0"))
		if 27 not in Devices:
			Domoticz.Device(Name=self.tl.t("Reactive power QII"), Unit=27, Type=243, Subtype=31, Options={"Custom": "1;kVAr"}, Used=1).Create()
			devicecreated.append(deviceparam(27, 0, "0"))
		if 28 not in Devices:
			Domoticz.Device(Name=self.tl.t("Reactive power QIII"), Unit=28, Type=243, Subtype=31, Options={"Custom": "1;kVAr"}, Used=1).Create()
			devicecreated.append(deviceparam(28, 0, "0"))
		if 29 not in Devices:
			Domoticz.Device(Name=self.tl.t("Reactive power QIV"), Unit=29, Type=243, Subtype=31, Options={"Custom": "1;kVAr"}, Used=1).Create()
			devicecreated.append(deviceparam(29, 0, "0"))

		# Phase voltage (V) | Fázisfeszültség (V)
		if 30 not in Devices:
			Domoticz.Device(Name=self.tl.t("Voltage L1"), Unit=30, Type=243, Subtype=8, Used=1).Create()
			devicecreated.append(deviceparam(30, 0, "0"))
		if 31 not in Devices:
			Domoticz.Device(Name=self.tl.t("Voltage L2"), Unit=31, Type=243, Subtype=8, Used=1).Create()
			devicecreated.append(deviceparam(31, 0, "0"))
		if 32 not in Devices:
			Domoticz.Device(Name=self.tl.t("Voltage L3"), Unit=32, Type=243, Subtype=8, Used=1).Create()
			devicecreated.append(deviceparam(32, 0, "0"))

		# Phase current (A) | Fázisáramerősség (A)
		if 33 not in Devices:
			Domoticz.Device(Name=self.tl.t("Current L1"), Unit=33, Type=243, Subtype=23, Used=1).Create()
			devicecreated.append(deviceparam(33, 0, "0"))
		if 34 not in Devices:
			Domoticz.Device(Name=self.tl.t("Current L2"), Unit=34, Type=243, Subtype=23, Used=1).Create()
			devicecreated.append(deviceparam(34, 0, "0"))
		if 35 not in Devices:
			Domoticz.Device(Name=self.tl.t("Current L3"), Unit=35, Type=243, Subtype=23, Used=1).Create()
			devicecreated.append(deviceparam(35, 0, "0"))

		# Reactive phase current (A) | Meddő fázisáramerősség (A)
		if 36 not in Devices:
			Domoticz.Device(Name=self.tl.t("Current Bl1"), Unit=36, Type=243, Subtype=23, Used=1).Create()
			devicecreated.append(deviceparam(36, 0, "0"))
		if 37 not in Devices:
			Domoticz.Device(Name=self.tl.t("Current Bl2"), Unit=37, Type=243, Subtype=23, Used=1).Create()
			devicecreated.append(deviceparam(37, 0, "0"))
		if 38 not in Devices:
			Domoticz.Device(Name=self.tl.t("Current Bl3"), Unit=38, Type=243, Subtype=23, Used=1).Create()
			devicecreated.append(deviceparam(38, 0, "0"))
		if 39 not in Devices:
			Domoticz.Device(Name=self.tl.t("Network frequency"), Unit=39, Type=243, Subtype=31, Options={"Custom": "1;Hz"}, Used=1).Create()
			devicecreated.append(deviceparam(39, 0, "0"))
		if 40 not in Devices:
			Domoticz.Device(Name=self.tl.t("Power factor"), Unit=40, Type=243, Subtype=31, Options={"Custom": "1;cos φ"}, Used=1).Create()
			devicecreated.append(deviceparam(40, 0, "0"))
		if 41 not in Devices:
			Domoticz.Device(Name=self.tl.t("Power factor L1"), Unit=41, Type=243, Subtype=31, Options={"Custom": "1;cos φ"}, Used=1).Create()
			devicecreated.append(deviceparam(41, 0, "0"))
		if 42 not in Devices:
			Domoticz.Device(Name=self.tl.t("Power factor L2"), Unit=42, Type=243, Subtype=31, Options={"Custom": "1;cos φ"}, Used=1).Create()
			devicecreated.append(deviceparam(42, 0, "0"))
		if 43 not in Devices:
			Domoticz.Device(Name=self.tl.t("Power factor L3"), Unit=43, Type=243, Subtype=31, Options={"Custom": "1;cos φ"}, Used=1).Create()
			devicecreated.append(deviceparam(43, 0, "0"))
		if 44 not in Devices:
			Domoticz.Device(Name=self.tl.t("Meter serial number"), Unit=44, Type=243, Subtype=19, Used=1).Create()
			devicecreated.append(deviceparam(44, 0, "0"))
		if 45 not in Devices:
			Domoticz.Device(Name=self.tl.t("Circuit breaker status"), Unit=45, Type=244, Subtype=73, Switchtype=0, Image=9, Used=1).Create()
			devicecreated.append(deviceparam(45, 0, "0"))
		if 46 not in Devices:
			Domoticz.Device(Name=self.tl.t("Active tariff"), Unit=46, Type=243, Subtype=19, Used=1).Create()
			devicecreated.append(deviceparam(46, 0, "-"))
			self.addfavorite(Devices[46].ID)

		# Electricity consumption and settlement settings | Villamosenergia-fogyasztás és elszámolási beállítások
		if 47 not in Devices:
			Domoticz.Device(Name=self.tl.t("Electricity - daily"), Unit=47, Type=250, Subtype=1, Used=1).Create()
			devicecreated.append(deviceparam(47, 0, "0;0;0;0;0;0"))
			self.addfavorite(Devices[47].ID)
		if 50 not in Devices:
			Domoticz.Device(Name=self.tl.t("Electricity settlement month"), Unit=50, Type=242, Subtype=1, Image=21, Options={"ValueStep": "1", "ValueMin": "1", "ValueMax": "12", "ValueUnit": "-"}, Used=1).Create()
			devicecreated.append(deviceparam(50, 0, "7"))
		if 51 not in Devices:
			Domoticz.Device(Name=self.tl.t("Electricity settlement day"), Unit=51, Type=242, Subtype=1, Image=21, Options={"ValueStep": "1", "ValueMin": "1", "ValueMax": "31", "ValueUnit": "-"}, Used=1).Create()
			devicecreated.append(deviceparam(51, 0, "15"))

		# Gas consumption and settlement settings | Gázfogyasztás és elszámolási beállítások
		if 52 not in Devices:
			Domoticz.Device(Name=self.tl.t("Gas daily"), Unit=52, Type=251, Subtype=2, Used=1).Create()
			devicecreated.append(deviceparam(52, 0, "0"))
			self.addfavorite(Devices[52].ID)
		if 53 not in Devices:
			Domoticz.Device(Name=self.tl.t("Gas monthly"), Unit=53, Type=243, Subtype=31, Options={"Custom": "1;m³"}, Used=1).Create()
			devicecreated.append(deviceparam(53, 0, "0"))
			self.addfavorite(Devices[53].ID)
		if 54 not in Devices:
			Domoticz.Device(Name=self.tl.t("Gas annual"), Unit=54, Type=243, Subtype=31, Options={"Custom": "1;m³"}, Used=1).Create()
			devicecreated.append(deviceparam(54, 0, "0"))
			self.addfavorite(Devices[54].ID)
		if 55 not in Devices:
			Domoticz.Device(Name=self.tl.t("Gas settlement month"), Unit=55, Type=242, Subtype=1, Image=21, Options={"ValueStep": "1", "ValueMin": "1", "ValueMax": "12", "ValueUnit": "-"}, Used=1).Create()
			devicecreated.append(deviceparam(55, 0, "1"))
		if 56 not in Devices:
			Domoticz.Device(Name=self.tl.t("Gas settlement day"), Unit=56, Type=242, Subtype=1, Image=21, Options={"ValueStep": "1", "ValueMin": "1", "ValueMax": "31", "ValueUnit": "-"}, Used=1).Create()
			devicecreated.append(deviceparam(56, 0, "1"))

		# Electricity energy balance | Villamosenergia-mérleg
		if 57 not in Devices:
			Domoticz.Device(Name=self.tl.t("Electricity monthly balance"), Unit=57, Type=243, Subtype=31, Options={"Custom": "1;kWh"}, Used=1).Create()
			devicecreated.append(deviceparam(57, 0, "0"))
			self.addfavorite(Devices[57].ID)
		if 58 not in Devices:
			Domoticz.Device(Name=self.tl.t("Electricity annual balance"), Unit=58, Type=243, Subtype=31, Options={"Custom": "1;kWh"}, Used=1).Create()
			devicecreated.append(deviceparam(58, 0, "0"))
			self.addfavorite(Devices[58].ID)
		
		# Estimated annual electricity balance | Becsült éves villamosenergia-egyenleg
		if 59 not in Devices:
			Domoticz.Device(Name=self.tl.t("Estimated annual electricity balance"), Unit=59, Type=243, Subtype=31, Options={"Custom": "1;kWh"}, Used=1).Create()
			devicecreated.append(deviceparam(59, 0, "0"))
			self.addfavorite(Devices[59].ID)

		for device in devicecreated:
			Devices[device.unit].Update(nValue=device.nvalue, sValue=device.svalue)

		Domoticz.Log(f"P1 device options | P1 eszközopciói: {Devices[47].Options}")
		Domoticz.Log(f"Gas device options | Gázmérő eszközopciói: {Devices[52].Options}")

		# Check calculated device options | Számított eszközök opcióinak ellenőrzése
		for unit in (53, 54, 57, 58, 59):
			Domoticz.Log(f"Device options | Eszközopciók: Unit={unit}, IDX={Devices[unit].ID}, Options={Devices[unit].Options}")

		# Migrate original HomeWizard devices | Eredeti HomeWizard eszközök migrálása
		Domoticz.Log(f"Mode3: {Parameters['Mode3']!r}")

		# Migrate original HomeWizard devices | Eredeti HomeWizard eszközök migrálása
		if Parameters["Mode3"] == "Yes":

			# Read actual meter values before migration | Valós mérőállások lekérése a migráció előtt
			if self.readMeter():

				# Check stored meter values before migration | Tárolt mérőállások ellenőrzése migráció előtt
				check = DomoticzAPI(f"type=command&param=getdevices&rid={Devices[47].ID}")

				if check and check.get("result"):
					Domoticz.Log(f"P1 before migration | P1 migráció előtt: {check['result'][0].get('Data')}")
					Domoticz.Log(f"P1 local sValue | P1 helyi sValue: {Devices[47].sValue}")

				self.migrateDevices()

				self.resetMigrationMode()

			else:
				Domoticz.Error("Migration cancelled: meter reading failed | Migráció megszakítva: a mérő leolvasása sikertelen")
				self.resetMigrationMode()

		# Enable energy balance calculation after initialization | Energiamérleg-számítás engedélyezése az inicializálás után
		self.energyBalanceReady = True

	def onStop(self):
		Domoticz.Debugging(0)


	def onCommand(self, Unit, Command, Level, Color):

		Domoticz.Debug("Command received for unit {0}: command '{1}', level {2} | Egységparancs érkezett: egység={0}, parancs='{1}', szint={2}".format(Unit, Command, Level))

		nvalue = 1 if Level > 0 else 0
		svalue = str(Level)

		Devices[Unit].Update(nValue=nvalue, sValue=svalue)

	def onHeartbeat(self):

		self.dataIntervalCount += 10

		#------- Collect data | Adatok lekérése -------
		if ( self.dataIntervalCount >= self.dataInterval ):
			self.dataIntervalCount = 0
			self.readMeter()
		
		return

	def WriteLog(self, message, level="Normal"):

		if (self.loglevel == "Verbose" and level == "Verbose") or level == "Status":
			if self.statussupported:
				Domoticz.Status(message)
			else:
				Domoticz.Log(message)
		elif level == "Normal":
			Domoticz.Log(message)

	def addfavorite(self, deviceidx):

		idx = deviceidx
		DomoticzAPI("idx={}&isfavorite=1&param=makefavorite&type=command".format(idx))

	def removefavorite(self, deviceidx):

		idx = deviceidx
		DomoticzAPI("idx={}&isfavorite=0&param=makefavorite&type=command".format(idx))

	def readMeter(self):

		data = P1API()

		if not data:
			self.refreshEnergyBalance({})
			return False

		self.onMessage(data, "200", "")

		# Refresh calculated energy devices | Számított energiaeszközök frissítése
		self.refreshEnergyBalance(data)

		# Confirm valid electricity data | Érvényes villamosenergia-adatok ellenőrzése
		return bool(data.get("electricity_available", False))

	def onMessage(self, data, status, extra):

		# --- Electricity consumption | Villamosenergia-fogyasztás ---
		if data.get("electricity_available", False):

			# Total energy measurements | Összesített energiaadatok
			import_kwh = self._f(data, 'active_import_energy_total')
			export_kwh = self._f(data, 'active_export_energy_total')

			# Convert energy from kWh to Wh | Energia átalakítása kWh-ról Wh-ra
			import_wh = int(round(import_kwh * 1000))
			export_wh = int(round(export_kwh * 1000))

			# Convert instantaneous power from kW to W | Pillanatnyi teljesítmény átalakítása kW-ról W-ra
			import_w = int(round(self._f(data, 'instantaneous_power_import') * 1000))
			export_w = int(round(self._f(data, 'instantaneous_power_export') * 1000))

			# Unit 1: Total imported energy and instantaneous power | Összes vételezett energia és pillanatnyi teljesítmény
			Devices[1].Update(0, f"{import_w};{import_wh}")

			# Unit 2: Total exported energy and instantaneous power | Összes visszatáplált energia és pillanatnyi teljesítmény
			Devices[2].Update(0, f"{export_w};{export_wh}")

			# Unit 3: Total bidirectional energy throughput (import + export) | Összes kétirányú energiaforgalom (vételezés + visszatáplálás)
			Devices[3].Update(0, f"{import_w + export_w};{import_wh + export_wh}")

			# --- Imported energy by tariff (Wh) | Vételezett energia tarifánként (Wh) ---
			Devices[4].Update(0, str(int(round(self._f(data, 'active_import_energy_tariff_1') * 1000))))
			Devices[5].Update(0, str(int(round(self._f(data, 'active_import_energy_tariff_2') * 1000))))
			Devices[6].Update(0, str(int(round(self._f(data, 'active_import_energy_tariff_3') * 1000))))
			Devices[7].Update(0, str(int(round(self._f(data, 'active_import_energy_tariff_4') * 1000))))

			# --- Exported energy by tariff (Wh) | Visszatáplált energia tarifánként (Wh) ---
			Devices[8].Update(0, str(int(round(self._f(data, 'active_export_energy_tariff_1') * 1000))))
			Devices[9].Update(0, str(int(round(self._f(data, 'active_export_energy_tariff_2') * 1000))))
			Devices[10].Update(0, str(int(round(self._f(data, 'active_export_energy_tariff_3') * 1000))))
			Devices[11].Update(0, str(int(round(self._f(data, 'active_export_energy_tariff_4') * 1000))))

			# --- Reactive energy (kVArh) | Meddő energiák (kVArh) ---
			Devices[12].Update(0, f"{self._f(data,'reactive_import_energy')}")
			Devices[13].Update(0, f"{self._f(data,'reactive_export_energy')}")
			Devices[14].Update(0, f"{self._f(data,'reactive_energy_qi')}")
			Devices[15].Update(0, f"{self._f(data,'reactive_energy_qii')}")
			Devices[16].Update(0, f"{self._f(data,'reactive_energy_qiii')}")
			Devices[17].Update(0, f"{self._f(data,'reactive_energy_qiv')}")

			# --- Instantaneous active power (kW) | Pillanatnyi hatásos teljesítmények (kW) ---
			Devices[18].Update(0, f"{self._f(data,'instantaneous_power_import')}")
			Devices[19].Update(0, f"{self._f(data,'instantaneous_power_export')}")

			Devices[20].Update(0, f"{self._f(data,'instantaneous_power_import_l1')}")
			Devices[21].Update(0, f"{self._f(data,'instantaneous_power_import_l2')}")
			Devices[22].Update(0, f"{self._f(data,'instantaneous_power_import_l3')}")

			Devices[23].Update(0, f"{self._f(data,'instantaneous_power_export_l1')}")
			Devices[24].Update(0, f"{self._f(data,'instantaneous_power_export_l2')}")
			Devices[25].Update(0, f"{self._f(data,'instantaneous_power_export_l3')}")

			# --- Instantaneous reactive power | Pillanatnyi meddő teljesítmény ---
			Devices[26].Update(0, f"{self._f(data,'instantaneous_reactive_power_qi')}")
			Devices[27].Update(0, f"{self._f(data,'instantaneous_reactive_power_qii')}")
			Devices[28].Update(0, f"{self._f(data,'instantaneous_reactive_power_qiii')}")
			Devices[29].Update(0, f"{self._f(data,'instantaneous_reactive_power_qiv')}")

			# --- Voltages | Feszültségek ---
			Devices[30].Update(0, f"{self._f(data,'voltage_phase_l1')}")
			Devices[31].Update(0, f"{self._f(data,'voltage_phase_l2')}")
			Devices[32].Update(0, f"{self._f(data,'voltage_phase_l3')}")

			# --- Currents | Áramok ---
			Devices[33].Update(0, f"{self._f(data,'current_phase_l1')}")
			Devices[34].Update(0, f"{self._f(data,'current_phase_l2')}")
			Devices[35].Update(0, f"{self._f(data,'current_phase_l3')}")

			Devices[36].Update(0, f"{self._f(data,'current_phase_Bl1')}")
			Devices[37].Update(0, f"{self._f(data,'current_phase_Bl2')}")
			Devices[38].Update(0, f"{self._f(data,'current_phase_Bl3')}")

			# --- Frequency | Frekvencia ---
			Devices[39].Update(0, f"{self._f(data,'frequency')}")

			# --- Power factors | Teljesítménytényezők ---
			Devices[40].Update(0, f"{self._f(data,'power_factor')}")
			Devices[41].Update(0, f"{self._f(data,'power_factor_l1')}")
			Devices[42].Update(0, f"{self._f(data,'power_factor_l2')}")
			Devices[43].Update(0, f"{self._f(data,'power_factor_l3')}")

			# --- Meter serial number | Mérő sorozatszáma ---
			Devices[44].Update(0, self._s(data,'meter_serial_number'))

			# --- Circuit breaker | Kismegszakító ---
			cb = self._s(data,'circuit_breaker_status')
			if cb == "ON":
				Devices[45].Update(1, "On")
			else:
				Devices[45].Update(0, "Off")

			# --- Active tariff (selector) | Aktív tarifa (választó) ---
			tariff = data.get("current_tariff", "----")

			tariff_text = {
				"0001": "0001",
				"0002": "0002",
				"0003": "0003",
				"0004": "0004"
			}.get(tariff, tariff)

			Devices[46].Update(0, tariff_text)

			# --- Energy conversion (float kWh to integer Wh) | Energia átalakítása (lebegőpontos kWh-ról egész Wh-ra) ---
			import_t1_f = int(round(self._f(data, "active_import_energy_tariff_1") * 1000))
			import_t2_f = int(round(self._f(data, "active_import_energy_tariff_2") * 1000))
			export_t1_f = int(round(self._f(data, "active_export_energy_tariff_1") * 1000))
			export_t2_f = int(round(self._f(data, "active_export_energy_tariff_2") * 1000))

			# --- Instantaneous power (watts, floating point) | Pillanatnyi teljesítmény (watt, lebegőpontos) ---
			import_w_f = (self._f(data, "instantaneous_power_import") or 0.0) * 1000
			export_w_f = (self._f(data, "instantaneous_power_export") or 0.0) * 1000

			# --- Round to integers | Kerekítés egész számokra ---
			import_w_i = int(round(import_w_f))
			export_w_i = int(round(export_w_f))

			# --- P1 smart meter sValue (integers only) | P1 okosmérő sValue (csak egész számok) ---
			sValue = f"{import_t1_f};{import_t2_f};{export_t1_f};{export_t2_f};{import_w_i};{export_w_i}"

			Devices[47].Update(0, sValue)

		# --- Gas consumption | Gázfogyasztás ---
		gas_m3 = data.get("gas_meter_m3")

		if gas_m3 is not None:
			gas_liters = int(round(gas_m3 * 1000))
			Devices[52].Update(0, str(gas_liters))


	def _f(self, data, key, default=0.0):
		try:
			val = data.get(key, default)
			if val in ("", None):
				return default
			return float(val)
		except Exception:
			return default

	def _s(self, data, key, default=""):
		val = data.get(key, default)
		if val in (None, ""):
			return default
		return str(val)

	def numStr(self, s, decimals=0):
		try:
			return f"{float(s):.{decimals}f}"
		except:
			return "0"

	def getSettlementStart(self, date, month, day):

		# Normalize settlement settings | Elszámolási beállítások normalizálása
		month = max(1, min(12, int(float(month))))
		day = max(1, min(31, int(float(day))))

		def settlementDate(year):

			# Determine the last day of the selected month | A kiválasztott hónap utolsó napjának meghatározása
			if month == 12:
				next_month = datetime(year + 1, 1, 1)
			else:
				next_month = datetime(year, month + 1, 1)

			last_day = (next_month - timedelta(days=1)).day

			return datetime(year, month, min(day, last_day)).date()

		# Determine the current settlement period | Aktuális elszámolási időszak meghatározása
		start = settlementDate(date.year)

		if date < start:
			start = settlementDate(date.year - 1)

		return start

	def loadEnergyBalance(self, required_sources=None):

		today = datetime.now().date()

		# Initialize calculation cache | Számítási gyorsítótár inicializálása
		energy_balance = dict(self.energyBalance)

		configurations = (
			(47, 50, 51),
			(52, 55, 56)
		)

		for source, month_unit, day_unit in configurations:

			if required_sources is not None and source not in required_sources:
				continue

			energy_balance.pop(source, None)
			read_failed = False
			source_idx = Devices[source].ID

			# Determine current calculation periods | Aktuális számítási időszakok meghatározása
			monthly_start = today.replace(day=1)

			annual_start = self.getSettlementStart(
				today,
				Devices[month_unit].sValue,
				Devices[day_unit].sValue
			)

			first_year = min(monthly_start, annual_start).year
			value_count = 4 if source == 47 else 1

			monthly_total = [0] * value_count
			annual_total = [0] * value_count

			today_base = None

			# Read only the years required for the current periods | Csak az aktuális időszakokhoz szükséges évek lekérése
			for year in range(first_year, today.year + 1):

				data = DomoticzAPI(
					f"type=command&param=graph&sensor=counter&idx={source_idx}&range=year&actyear={year}"
				)

				if not data:

					Domoticz.Error(f"Unable to load energy balance, IDX={source_idx} | Energiamérleg betöltése sikertelen, IDX={source_idx}")

					read_failed = True
					break

				for row in data.get("result", []):

					try:

						date = datetime.strptime(row["d"], "%Y-%m-%d").date()

						if date.year != year:
							continue

						if date > today:
							continue

						if date == today:

							# Read today's starting meter values | Mai kezdő mérőállások lekérése
							if source == 47:

								# Reject invalid current daily baseline | Érvénytelen mai kezdőérték elutasítása
								if any(float(row[key]) < 0 for key in ("c1", "c2", "c3", "c4")):
									today_base = None
									Domoticz.Log(f"Invalid P1 daily baseline, date={date} | Hibás napi P1 kezdőérték, dátum={date}")
									continue

								today_base = [
									int(round(float(row[key]) * 1000))
									for key in ("c1", "c3", "c2", "c4")
								]

							else:

								today_base = [
									int(round(float(row["c"]) * 1000))
								]

							continue

						# Ignore records outside the current periods | Aktuális időszakokon kívüli bejegyzések kihagyása
						if date < min(monthly_start, annual_start):
							continue

						if source == 47:

							# Ignore invalid negative meter readings | Érvénytelen negatív mérőállások figyelmen kívül hagyása
							if any(float(row[key]) < 0 for key in ("c1", "c2", "c3", "c4")):
								Domoticz.Log(f"Invalid energy balance record skipped, date={date} | Hibás energiamérleg-rekord kihagyva, dátum={date}")
								continue

							values = [
								int(round(float(row[key]) * 1000))
								for key in ("v1", "v2", "r1", "r2")
							]

						else:

							values = [
								int(round(float(row["v"]) * 1000))
							]

						if min(values) < 0:
							raise ValueError("Negative consumption")

						# Calculate completed monthly consumption | Lezárt havi fogyasztás összesítése
						if date >= monthly_start:

							monthly_total = [
								a + b for a, b in zip(monthly_total, values)
							]

						# Calculate completed annual consumption | Lezárt éves fogyasztás összesítése
						if date >= annual_start:

							annual_total = [
								a + b for a, b in zip(annual_total, values)
							]

					except (KeyError, ValueError, TypeError, OverflowError) as e:

						Domoticz.Error(f"Invalid energy balance record, IDX={source_idx}: {e} | Érvénytelen energiamérleg-bejegyzés, IDX={source_idx}: {e}")

						read_failed = True
						break

				if read_failed:
					break

			if read_failed:
				continue

			# Do not calculate without a valid daily baseline | Számítás tiltása érvényes napi kezdőérték nélkül
			if today_base is None:

				Domoticz.Debug(f"Daily baseline unavailable, Unit={source} | Napi kezdőérték nem elérhető, Unit={source}")

				continue

			energy_balance[source] = {
				"date": today,
				"monthly_start": monthly_start,
				"annual_start": annual_start,
				"monthly_total": monthly_total,
				"annual_total": annual_total,
				"today_base": today_base
			}

			Domoticz.Debug(f"Energy balance loaded, Unit={source}, monthly={monthly_total}, annual={annual_total}, baseline={today_base} | Energiamérleg betöltve, Unit={source}, havi={monthly_total}, éves={annual_total}, kezdőérték={today_base}")

		self.energyBalance = energy_balance

		return bool(energy_balance)


	def loadEnergyForecast(self, today, annual_start):

		# Determine the next settlement date | Következő elszámolási fordulónap meghatározása
		annual_end = self.getSettlementStart(
			annual_start + timedelta(days=366),
			Devices[50].sValue,
			Devices[51].sValue
		)

		history = {}

		# Load current and previous three calendar years | Aktuális és előző három naptári év betöltése
		for year in range(today.year - 3, today.year + 1):

			data = DomoticzAPI(
				f"type=command&param=graph&sensor=counter&idx={Devices[47].ID}&range=year&actyear={year}"
			)

			if not data:
				continue

			for row in data.get("result", []):

				try:

					date = datetime.strptime(row["d"], "%Y-%m-%d").date()

					# Ignore incomplete current day and unrelated records | Lezáratlan tárgynap és idegen rekordok kihagyása
					if date >= today or date.year != year:
						continue

					# Validate daily energy values and meter counters | Napi energiaértékek és mérőállások ellenőrzése
					values = [
						float(row[key])
						for key in ("v1", "v2", "r1", "r2")
					]

					counters = [
						float(row[key])
						for key in ("c1", "c2", "c3", "c4")
					]

					if any(not math.isfinite(value) or value < 0 for value in values + counters):
						continue

					# Calculate daily net energy balance in kWh | Napi nettó energiamérleg kiszámítása kWh-ban
					history[date] = sum(values[2:]) - sum(values[:2])

				except (KeyError, ValueError, TypeError, OverflowError):
					continue

		self.energyForecast = {
			"date": today,
			"annual_start": annual_start,
			"annual_end": annual_end,
			"history": history
		}

		Domoticz.Debug(
			f"Energy forecast history loaded: {len(history)} days | "
			f"Energiamérleg-előrejelzés történeti adatai betöltve: {len(history)} nap"
		)


	def getHistoricalDailyBalance(self, date, history):

		values = []

		# Find the same calendar day in the previous three years | Azonos naptári nap keresése az előző három évben
		for offset in (1, 2, 3):

			year = date.year - offset

			try:

				historical_date = date.replace(year=year)

				if historical_date in history:
					values.append(history[historical_date])

			except ValueError:

				# Interpolate February 29 in non-leap years | Február 29. interpolációja nem szökőévekben
				before = date.replace(year=year, day=28)
				after = before + timedelta(days=1)

				if before in history and after in history:
					values.append((history[before] + history[after]) / 2.0)

		# Apply weights according to available historical years | Súlyozás az elérhető történeti évek alapján
		weights = {
			1: (1.0,),
			2: (0.7, 0.3),
			3: (0.5, 0.3, 0.2)
		}

		if not values:
			return None, 0

		return sum(
			value * weight
			for value, weight in zip(values, weights[len(values)])
		), len(values)

	def prepareEnergyForecast(self, today, annual_start):

		settings = (
			int(float(Devices[50].sValue)),
			int(float(Devices[51].sValue))
		)

		# Reuse the daily forecast cache | Napi előrejelzési gyorsítótár újrafelhasználása
		if (
			self.energyForecast.get("date") == today
			and self.energyForecastSettings == settings
		):
			return

		self.loadEnergyForecast(today, annual_start)
		self.energyForecastSettings = settings

		cache = self.energyForecast
		history = cache["history"]

		historical_balance = 0.0
		historical_days = 0
		missing_days = 0

		# Count days by available historical years | Napok számlálása az elérhető történeti évek szerint
		year_counts = {1: 0, 2: 0, 3: 0}

		date = today + timedelta(days=1)

		# Calculate the remaining complete days | Hátralévő teljes napok kiszámítása
		while date < cache["annual_end"]:

			value, years = self.getHistoricalDailyBalance(date, history)

			if value is None:
				missing_days += 1
			else:
				historical_balance += value
				historical_days += 1
				year_counts[years] += 1

			date += timedelta(days=1)

		# Calculate the current period's completed daily average | Aktuális időszak lezárt napi átlagának kiszámítása
		current_values = [
			value
			for date, value in history.items()
			if annual_start <= date < today
		]

		cache["historical_balance"] = historical_balance
		cache["historical_days"] = historical_days
		cache["missing_days"] = missing_days
		cache["current_total"] = sum(current_values)
		cache["current_days"] = len(current_values)
		cache["today_estimate"], today_years = self.getHistoricalDailyBalance(today, history)
		cache["year_counts"] = year_counts

		Domoticz.Debug(
			f"Forecast period: {today} - {cache['annual_end']} | "
			f"Előrejelzési időszak: {today} - {cache['annual_end']}"
		)

		Domoticz.Debug(
			f"Historical records: {len(history)} | "
			f"Történeti rekordok: {len(history)}"
		)

		Domoticz.Debug(
			f"Remaining complete days: {historical_days + missing_days} | "
			f"Hátralévő teljes napok: {historical_days + missing_days}"
		)

		Domoticz.Debug(
			f"Three-year forecast: {year_counts[3]} days (50/30/20%) | "
			f"Hároméves becslés: {year_counts[3]} nap (50/30/20%)"
		)

		Domoticz.Debug(
			f"Two-year forecast: {year_counts[2]} days (70/30%) | "
			f"Kétéves becslés: {year_counts[2]} nap (70/30%)"
		)

		Domoticz.Debug(
			f"One-year forecast: {year_counts[1]} days (100%) | "
			f"Egyéves becslés: {year_counts[1]} nap (100%)"
		)

		Domoticz.Debug(
			f"Fallback forecast: {missing_days} days | "
			f"Átlagalapú becslés: {missing_days} nap"
		)

		Domoticz.Debug(
			f"Historical years available for today: {today_years} | "
			f"A tárgynaphoz elérhető történeti évek: {today_years}"
		)

		Domoticz.Debug(
			f"Estimated remaining complete days balance: {historical_balance:.3f} kWh (historical data only) | "
			f"Hátralévő teljes napok becsült egyenlege: {historical_balance:.3f} kWh (csak történeti adatok)"
		)

	def updateEnergyForecast(self, annual_balance, daily, annual_start):

		now = datetime.now()
		today = now.date()

		self.prepareEnergyForecast(today, annual_start)

		cache = self.energyForecast

		# Calculate the elapsed and remaining fractions of today | A mai nap eltelt és hátralévő részének kiszámítása
		day_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
		day_end = day_start + timedelta(days=1)

		day_length = day_end.timestamp() - day_start.timestamp()
		elapsed = (now.timestamp() - day_start.timestamp()) / day_length
		elapsed = max(0.0, min(1.0, elapsed))

		remaining = 1.0 - elapsed

		# Calculate today's actual net energy balance | Mai tényleges nettó energiamérleg kiszámítása
		daily_balance = (
			sum(daily[2:]) - sum(daily[:2])
		) / 1000.0

		# Calculate fallback daily average from available measurements | Tartalék napi átlag kiszámítása az elérhető mérésekből
		measured_days = cache["current_days"] + elapsed
		measured_balance = cache["current_total"] + daily_balance

		daily_average = (
			measured_balance / measured_days
			if measured_days > 0 else 0.0
		)

		# Estimate the remaining part of today | Mai nap hátralévő részének becslése
		today_estimate = cache["today_estimate"]

		if today_estimate is None:
			today_estimate = daily_average

		# Calculate the expected annual closing balance | Várható éves záróegyenleg kiszámítása
		estimated_balance = (
			annual_balance
			+ cache["historical_balance"]
			+ cache["missing_days"] * daily_average
			+ today_estimate * remaining
		)

		# Update the forecast device | Előrejelzési eszköz frissítése
		Devices[59].Update(0, f"{estimated_balance:.3f}")

		Domoticz.Debug(
			f"Estimated annual electricity balance: {estimated_balance:.3f} kWh | "
			f"Becsült éves villamosenergia-egyenleg: {estimated_balance:.3f} kWh"
		)


	def readBalanceCounters(self, data):

		# Read persisted meter values, including externally updated meters | Tárolt mérőállások lekérése, a külső forrásból frissített mérőkkel együtt
		counters = {}
		today = datetime.now().date().isoformat()
		for unit in (47, 52):
			result = DomoticzAPI(f"type=command&param=getdevices&rid={Devices[unit].ID}")
			try:
				info = result["result"][0]
				if str(info.get("LastUpdate", ""))[:10] != today:
					continue
				if unit == 47:
					parts = str(info["Data"]).split(";")
					if len(parts) != 6:
						raise ValueError("Invalid P1 data")
					values = [int(value) for value in parts[:4]]
				else:
					values = [int(round(float(info["Counter"]) * 1000))]
				if min(values) < 0:
					raise ValueError("Negative meter reading")
				# Ignore an unused zero gas meter unless the telegram confirms it | Használaton kívüli nulla gázmérő kihagyása, ha a telegram nem igazolja
				if unit == 52 and values == [0] and data.get("gas_meter_m3") is None:
					continue
				counters[unit] = values
			except (KeyError, IndexError, TypeError, ValueError, OverflowError) as e:
				Domoticz.Debug(f"Current meter unavailable, Unit={unit}: {e} | Aktuális mérőállás nem elérhető, Unit={unit}: {e}")
		return counters

	def updateEnergyBalance(self, counters):

		today = datetime.now().date()

		# Check calculation cache availability | Számítási gyorsítótár ellenőrzése
		if not getattr(self, "energyBalance", None):
			return False

		updated = False

		# Electricity energy calculation | Villamosenergia-számítás
		if 47 in counters and 47 in self.energyBalance:

			cache = self.energyBalance[47]

			if cache["date"] == today:

				current = counters[47]

				# Calculate today's consumption | Mai fogyasztás kiszámítása
				daily = [
					a - b for a, b in zip(current, cache["today_base"])
				]

				# Allow a one-Wh counter discrepancy | Egy Wh mérőállás-eltérés megengedése
				if min(daily) >= -1:

					daily = [max(0, value) for value in daily]

					# Calculate monthly and annual electricity totals | Havi és éves villamosenergia-összesítés
					monthly = [
						a + b for a, b in zip(cache["monthly_total"], daily)
					]

					annual = [
						a + b for a, b in zip(cache["annual_total"], daily)
					]

					# Calculate energy balance in kWh | Energiamérleg kiszámítása kWh-ban
					monthly_balance = (
						sum(monthly[2:]) - sum(monthly[:2])
					) / 1000.0

					annual_balance = (
						sum(annual[2:]) - sum(annual[:2])
					) / 1000.0

					# Update energy balance devices | Energiamérleg-eszközök frissítése
					Devices[57].Update(0, f"{monthly_balance:.3f}")
					Devices[58].Update(0, f"{annual_balance:.3f}")

					# Update estimated annual balance | Becsült éves energiamérleg frissítése
					self.updateEnergyForecast(
						annual_balance,
						daily,
						cache["annual_start"]
					)

					updated = True
				else:

					Domoticz.Error("Invalid electricity counter difference | Érvénytelen villamosenergia-mérőállás-különbség")

		# Gas consumption calculation | Gázfogyasztás számítása
		if 52 in counters and 52 in self.energyBalance:

			cache = self.energyBalance[52]

			if cache["date"] == today:

				# Convert current gas counter to liters | Aktuális gázmérőállás átalakítása literre
				current = counters[52][0]

				# Calculate today's gas consumption | Mai gázfogyasztás kiszámítása
				daily = current - cache["today_base"][0]

				# Allow rounding of the gas graph baseline | Gázgrafikon kezdőértékének kerekítési eltérése
				if daily >= -5:
					daily = max(0, daily)

					# Calculate monthly and annual gas consumption | Havi és éves gázfogyasztás kiszámítása
					monthly = cache["monthly_total"][0] + daily
					annual = cache["annual_total"][0] + daily

					# Update custom gas sensors in cubic meters | Egyedi gázérzékelők frissítése köbméterben
					Devices[53].Update(0, f"{monthly / 1000.0:.3f}")
					Devices[54].Update(0, f"{annual / 1000.0:.3f}")
					Domoticz.Debug(f"Gas totals updated, monthly={monthly / 1000.0:.3f}, annual={annual / 1000.0:.3f} m3 | Gázösszesítők frissítve, havi={monthly / 1000.0:.3f}, éves={annual / 1000.0:.3f} m3")

					updated = True

				else:

					Domoticz.Error("Invalid gas counter difference | Érvénytelen gázmérőállás-különbség")

		return updated

	def refreshEnergyBalance(self, data):

		if not self.energyBalanceReady:
			return

		now = datetime.now()
		today = now.date()
		timestamp = time.monotonic()

		# Allow the daily database aggregation to finish | A napi adatbázis-összesítés befejezésének megvárása
		if now.hour == 0 and now.minute < 15:
			return

		# Read current settlement settings | Aktuális elszámolási beállítások lekérése
		settings = tuple(
			int(float(Devices[unit].sValue))
			for unit in (50, 51, 55, 56)
		)

		# Invalidate the cache when settlement settings change | Gyorsítótár érvénytelenítése az elszámolási beállítások változásakor
		if self.energyBalanceSettings != settings:
			self.energyBalanceSettings = settings
			self.energyBalance = {}
			self.energyBalanceRetryAt = 0

		# Refresh the calculation cache on a new day | Számítási gyorsítótár frissítése új nap kezdetén
		if any(cache["date"] != today for cache in self.energyBalance.values()):
			self.energyBalance = {}
			self.energyBalanceRetryAt = 0

		# Check required calculation baselines | Szükséges számítási alapok ellenőrzése
		counters = self.readBalanceCounters(data)
		required_sources = list(counters)

		reload_required = any(
			unit not in self.energyBalance
			or self.energyBalance[unit]["date"] != today
			for unit in required_sources
		)

		# Load calculation baselines when required | Számítási alapok betöltése szükség esetén
		if reload_required:

			if timestamp >= self.energyBalanceRetryAt:

				self.loadEnergyBalance(required_sources)
				self.energyBalanceRetryAt = time.monotonic() + 300

		# Update current energy balance devices | Aktuális energiamérleg-eszközök frissítése
		self.updateEnergyBalance(counters)

	def migrateDevices(self):

		import math

		Domoticz.Log("Starting HomeWizard history migration | HomeWizard mérési előzmények migrálásának indítása")

		# Device mapping | Eszközök megfeleltetése
		unit_mapping = {
			102: 47,
			108: 30,
			109: 31,
			110: 32,
			111: 33,
			112: 34,
			113: 35,
			121: 52
		}

		# Identify current hardware | Aktuális hardver azonosítása
		new_hardware_id = int(Parameters["HardwareID"])

		# Retrieve hardware list | Hardverlista lekérése
		hardware_data = DomoticzAPI("type=command&param=gethardware")

		if not hardware_data:
			Domoticz.Error("Unable to retrieve hardware list | A hardverlista lekérése sikertelen")
			return

		# Find original HomeWizard hardware | Eredeti HomeWizard hardver keresése
		old_hardware = [
			hardware for hardware in hardware_data.get("result", [])
			if hardware.get("Extra") == "HomeWizardWifiP1Meter"
		]

		if len(old_hardware) != 1:
			Domoticz.Log("No unique original HomeWizard hardware found | Nem található egyértelműen azonosítható eredeti HomeWizard hardver")
			return

		old_hardware_id = int(old_hardware[0]["idx"])

		Domoticz.Log(f"Migration source: {old_hardware_id}, target: {new_hardware_id} | Migráció forrása: {old_hardware_id}, célja: {new_hardware_id}")

		# Retrieve device list | Eszközlista lekérése
		device_data = DomoticzAPI("type=command&param=getdevices&filter=all&used=all")

		if not device_data:
			Domoticz.Error("Unable to retrieve device list | Az eszközlista lekérése sikertelen")
			return

		old_devices = {}
		new_devices = {}

		for device in device_data.get("result", []):

			hardware_id = int(device.get("HardwareID", -1))
			unit = int(device.get("Unit", -1))

			if hardware_id == old_hardware_id:
				old_devices[unit] = device

			elif hardware_id == new_hardware_id:
				new_devices[unit] = device

		# Define historical date range | Történeti dátumtartomány meghatározása
		migration_start = datetime.now()
		short_cutoff = migration_start.strftime("%Y-%m-%d %H:%M")
		current_year = migration_start.year
		yesterday = (migration_start - timedelta(days=1)).strftime("%Y-%m-%d")
		first_year = 2000

		# Determine first historical year | Első történeti év meghatározása
		if 101 in old_devices:

			source_idx = int(old_devices[101]["idx"])

			history_info = DomoticzAPI(
				f"type=command&param=graph&sensor=counter&idx={source_idx}&range=year&groupby=month"
			)

			if history_info:

				try:
					detected_year = int(history_info.get("firstYear", 0))

					if 2000 <= detected_year <= current_year:
						first_year = detected_year

				except (ValueError, TypeError):
					pass

		Domoticz.Log(f"Migration period: {first_year}-{current_year} | Migrációs időszak: {first_year}-{current_year}")

		migrated = 0
		total_written = 0
		total_skipped = 0
		total_errors = 0
		total_boundary = 0

		# Migrate measurement history | Mérési előzmények migrálása
		for old_unit, new_unit in unit_mapping.items():

			if old_unit not in old_devices:
				continue

			if new_unit not in new_devices or new_unit not in Devices:
				Domoticz.Error(f"Target Unit {new_unit} not found | A cél Unit {new_unit} nem található")
				total_errors += 1
				continue

			old_device = old_devices[old_unit]
			new_device = new_devices[new_unit]

			old_idx = int(old_device["idx"])
			new_idx = int(new_device["idx"])

			# Check device type compatibility | Eszköztípusok kompatibilitásának ellenőrzése
			if (
				old_device.get("Type") != new_device.get("Type")
				or old_device.get("SubType") != new_device.get("SubType")
			):
				Domoticz.Error(f"Incompatible device types: Unit {old_unit} -> {new_unit} | Nem kompatibilis eszköztípusok: Unit {old_unit} -> {new_unit}")
				total_errors += 1
				continue

			Domoticz.Log(f"Migrating history: Unit {old_unit} -> {new_unit}, IDX {old_idx} -> {new_idx} | Mérési előzmények migrálása: Unit {old_unit} -> {new_unit}, IDX {old_idx} -> {new_idx}")

			# Preserve device settings and normalize the temporary migration flag | Eszközbeállítások megőrzése és az ideiglenes migrációs jelző alaphelyzetbe állítása
			try:
				normal_options = dict(Devices[new_unit].Options)
				normal_options["AddDBLogEntry"] = "false"
				migration_options = dict(normal_options)
				migration_options["AddDBLogEntry"] = "true"
			except Exception as e:
				Domoticz.Error(f"Unable to read device options, IDX {new_idx}: {e} | Az eszközopciók lekérése sikertelen, IDX {new_idx}: {e}")
				total_errors += 1
				continue

			device_name = new_device["Name"]
			device_description = new_device.get("Description", "")
			if any(char in device_name + device_description for char in ("&", "=")):
				Domoticz.Error(f"Unsafe device metadata for API helper, IDX {new_idx} | Nem biztonságosan kódolható eszközadat, IDX {new_idx}")
				total_errors += 1
				continue
			device_used = "true" if int(new_device.get("Used", 1)) == 1 else "false"
			device_switchtype = int(new_device.get("SwitchTypeVal", 0))
			device_image = int(new_device.get("CustomImage", 0))

			def set_history_mode(options):
				options_text = ";".join(f"{key}:{value}" for key, value in options.items())
				encoded_options = base64.b64encode(options_text.encode("utf-8")).decode("ascii")
				result = DomoticzAPI(
					f"type=command&param=setused&idx={new_idx}&used={device_used}"
					f"&name={device_name}&description={device_description}"
					f"&switchtype={device_switchtype}&customimage={device_image}&options={encoded_options}"
				)
				return bool(result and result.get("status") == "OK")

			# Read existing history in normal mode | Meglévő előzmények lekérése normál módban
			if not set_history_mode(normal_options):
				Domoticz.Error(f"Unable to disable AddDBLogEntry, IDX {new_idx} | Az AddDBLogEntry kikapcsolása sikertelen, IDX {new_idx}")
				total_errors += 1
				continue
			Domoticz.Log(f"AddDBLogEntry disabled before reading, IDX {new_idx} | AddDBLogEntry kikapcsolva olvasás előtt, IDX {new_idx}")

			source_rows = {}
			p1_daily = {}
			p1_short = {}
			gas_daily = {}
			gas_short = {}
			written = 0
			skipped = 0
			errors = 0
			boundary = 0

			# Read source history year by year | Forrás mérési előzményeinek évenkénti lekérése
			for year in range(first_year, current_year + 1):

				source_data = DomoticzAPI(
					f"type=command&param=graph&sensor=counter&idx={old_idx}&range=year&actyear={year}"
				)

				if not source_data:
					Domoticz.Error(f"Unable to read source history, IDX {old_idx}, year {year} | A forrás mérési előzményeinek lekérése sikertelen, IDX {old_idx}, év {year}")
					errors += 1
					continue

				# Collect completed daily records | Lezárt napi bejegyzések összegyűjtése
				for row in source_data.get("result", []):

					date = row.get("d", "")

					if len(date) != 10:
						continue

					if not date.startswith(f"{year}-"):
						continue

					if old_unit == 102 and all(key in row for key in ("c1", "c2", "c3", "c4", "v1", "v2", "r1", "r2")):
						p1_daily[date] = row

					if old_unit == 121 and "c" in row and "v" in row:
						gas_daily[date] = row

					if date > yesterday:
						continue

					source_rows[date] = row

			Domoticz.Log(f"Source history found, IDX {old_idx}: {len(source_rows)} records | Mérési előzmények megtalálva, IDX {old_idx}: {len(source_rows)} bejegyzés")

			# Ignore unused daily gas history without skipping recent hourly data | Nem használt napi gázadatok kihagyása a friss órás adatok kihagyása nélkül
			if old_unit == 121:
				try:
					if all(float(row.get("c", 0)) == 0 and float(row["v"]) == 0 for row in source_rows.values()):
						skipped += len(source_rows)
						source_rows.clear()
				except (KeyError, ValueError, TypeError):
					pass

			# Reconstruct P1 short-term counters from daily energy and tariff differences | Rövid távú P1 számlálók rekonstruálása a napi energiából és tarifakülönbségekből
			if old_unit == 102:
				short_source = DomoticzAPI(f"type=command&param=graph&sensor=counter&idx={old_idx}&range=day")
				if not short_source:
					errors += 1
					Domoticz.Error(f"Unable to read P1 short-term history, IDX {old_idx} -> {new_idx} | A rövid távú P1 előzmények lekérése sikertelen, IDX {old_idx} -> {new_idx}")
				elif str(short_source.get("P1DisplayType", 0)) != "0":
					errors += 1
					Domoticz.Error("P1 tariff detail unavailable | A P1 tarifánkénti adatok nem elérhetők")
				else:
					day_rows = {}
					seen_minutes = set()
					duplicate_days = set()
					for row in short_source.get("result", []):
						date = row.get("d", "")
						try:
							if len(date) != 16:
								raise ValueError("Invalid timestamp")
							datetime.strptime(date, "%Y-%m-%d %H:%M")
							if date >= short_cutoff:
								continue
							if date in seen_minutes:
								duplicate_days.add(date[:10])
							seen_minutes.add(date)
							day_rows.setdefault(date[:10], []).append(row)
						except (ValueError, TypeError) as e:
							errors += 1
							Domoticz.Error(f"Invalid P1 timestamp: {date} | Érvénytelen P1 időpont: {date}")

					# Derive tariff increments with independent import/export multipliers | Tarifánkénti növekmény meghatározása független vételezési és visszatáplálási szorzóval
					def p1_delta(previous, current):
						energy = (int(current["eu"]) - int(previous["eu"]), -int(current.get("eg", 0)) + int(previous.get("eg", 0)))
						power = (int(current["v1"]), int(current["v2"]), -int(current["r1"]), -int(current["r2"]))

						if min(energy + power) < 0:
							raise ValueError("Negative increment")

						# Independent tariff multipliers | Független tarifaszorzók
						result = []

						for total, pair in zip(energy, (power[:2], power[2:])):
							factor = 1

							if total:
								factor, remainder = divmod(sum(pair), total)
								if remainder or factor < 1:
									raise ValueError("Unknown tariff multiplier")
							elif sum(pair):
								raise ValueError("Power without energy")

							if any(value % factor for value in pair):
								raise ValueError("Non-integral tariff increment")

							result.extend(value // factor for value in pair)

						return tuple(result)

					for day, rows in sorted(day_rows.items()):
						rows.sort(key=lambda row: row["d"])
						try:
							if day in duplicate_days or day not in p1_daily:
								raise ValueError("Missing daily anchor or duplicate minute")
							anchor = p1_daily[day]
							base = tuple(int(round(float(anchor[key]) * 1000)) for key in ("c1", "c3", "c2", "c4"))
							limits = tuple(int(round(float(anchor[key]) * 1000)) for key in ("v1", "v2", "r1", "r2"))
							if min(base + limits) < 0:
								raise ValueError("Negative daily anchor")
							increments = [p1_delta(a, b) for a, b in zip(rows, rows[1:])]
							remaining = tuple(limits[i] - sum(delta[i] for delta in increments) for i in range(4))
							first = (int(rows[0]["eu"]), -int(rows[0].get("eg", 0)))
							initial = []
							for total, pair in zip(first, (remaining[:2], remaining[2:])):
								# Accept only a unique allocation bounded by daily tariff totals | Csak a napi tarifaösszegekkel egyértelműen meghatározott megoszlás elfogadása
								low = max(0, total - pair[1])
								high = min(total, pair[0])
								if min(pair) < 0 or total < 0 or low != high:
									raise ValueError("Ambiguous initial tariff allocation")
								initial.extend((low, total - low))
							counters = tuple(a + b for a, b in zip(base, initial))
							prepared = {}
							for i, row in enumerate(rows):
								if i:
									counters = tuple(a + b for a, b in zip(counters, increments[i - 1]))
								if any(counters[j] > base[j] + limits[j] for j in range(4)):
									raise ValueError("Daily tariff limit exceeded")
								prepared[row["d"]] = counters
							for row in rows:
								date = row["d"]
								p1_short[date] = prepared[date]
								source_rows[date] = row
						except (KeyError, ValueError, TypeError, OverflowError) as e:
							skipped += len(rows)
							Domoticz.Log(f"P1 short-term day skipped, {day}: {e} | Rövid távú P1 nap kihagyva, {day}: {e}")
					Domoticz.Log(f"P1 short-term reconstructed records: {len(p1_short)} | Rekonstruált rövid távú P1 bejegyzések: {len(p1_short)}")

			# Read short-term phase history independently of daily history | Rövid távú fázisadatok lekérése a napi előzményektől függetlenül
			if old_unit in (108, 109, 110, 111, 112, 113):
				short_source = DomoticzAPI(f"type=command&param=graph&sensor=counter&idx={old_idx}&range=day")
				if not short_source:
					Domoticz.Error(f"Unable to read short-term history, IDX {old_idx} -> {new_idx} | A rövid távú előzmények lekérése sikertelen, IDX {old_idx} -> {new_idx}")
					errors += 1
				else:
					for row in short_source.get("result", []):
						date = row.get("d", "")
						try:
							if len(date) != 16:
								continue
							datetime.strptime(date, "%Y-%m-%d %H:%M")
							if date >= short_cutoff:
								continue
							value = float(row["v"])
							if not math.isfinite(value) or value < 0:
								raise ValueError("Invalid measurement")
							source_rows[date] = row
						except (KeyError, ValueError, TypeError, OverflowError) as e:
							errors += 1
							Domoticz.Error(f"Invalid short-term record, IDX {old_idx}, date {date}: {e} | Érvénytelen rövid távú bejegyzés, IDX {old_idx}, dátum {date}: {e}")
			elif old_unit == 121:
				# Read hourly gas totals independently of daily history | Órás gázösszesítések lekérése a napi előzményektől függetlenül
				short_source = DomoticzAPI(f"type=command&param=graph&sensor=counter&idx={old_idx}&range=day")
				short_target = DomoticzAPI(f"type=command&param=graph&sensor=counter&idx={new_idx}&range=day")
				gas_device = DomoticzAPI(f"type=command&param=getdevices&rid={old_idx}")
				if not short_source or not short_target or not gas_device:
					errors += 1
					Domoticz.Error("Unable to read gas history or counter | A gázelőzmények vagy a mérőállás lekérése sikertelen")
				else:
					# Only completed hours, using the reported divider | Csak lezárt órák, a megadott osztó használatával
					hour_cutoff = migration_start.strftime("%Y-%m-%d %H:00")
					today = migration_start.strftime("%Y-%m-%d")
					try:
						if int(short_source.get("PriceResolution", 0)) != 60 or int(short_target.get("PriceResolution", 0)) != 60:
							raise ValueError("Unsupported gas graph resolution")
						if float(short_source.get("Divider", 0)) != 1000 or float(short_target.get("Divider", 0)) != 1000:
							raise ValueError("Unsupported gas divider")
						info = gas_device["result"][0]
						if str(info.get("LastUpdate", ""))[:10] != today:
							raise ValueError("Current gas counter is not from today")
						current = int(round(float(info["Counter"]) * 1000))
						today_usage = int(round(float(str(info["CounterToday"]).split()[0]) * 1000))
						today_base = current - today_usage

						if current < 0 or today_usage < 0 or today_base < -1:
							raise ValueError("Invalid current gas counter")

						# Normalize a one-liter negative baseline | Egy literes negatív kezdőérték normalizálása
						if today_base == -1:
							Domoticz.Log("Gas baseline corrected from -1 to 0 liters | Gázmérő kezdőértékének korrigálása -1 literről 0 literre")
							today_base = 0
						if current < 0 or today_usage < 0 or today_base < -1:
							raise ValueError("Invalid current gas counter")
						seen = set()
						for row in sorted(short_source.get("result", []), key=lambda r: r.get("d", "")):
							date = row.get("d", "")
							try:
								stamp = datetime.strptime(date, "%Y-%m-%d %H:%M")
								if len(date) != 16 or stamp.minute != 0 or date >= hour_cutoff or stamp < datetime.now() - timedelta(days=1):
									continue
								if date in seen:
									raise ValueError("Duplicate gas hour")
								seen.add(date)
								usage = int(round(float(row["v"]) * 1000))
								cumulative = int(round(float(row["mu"]) * 1000))
								if usage < 0 or cumulative < usage:
									raise ValueError("Invalid hourly gas consumption")
								if date[:10] == today:
									base = today_base
								else:
									# Historical daily counter is rounded by the API | A történeti napi mérőállást az API kerekíti
									base = int(round(float(gas_daily[date[:10]]["c"]) * 1000))
								counter = base + cumulative
								if counter < 0:
									skipped += 1
									continue
								if date[:10] == today and counter > current:
									raise ValueError("Hourly gas counter exceeds current counter")
								gas_short[date] = (counter, usage)
								source_rows[date] = row
							except (KeyError, ValueError, TypeError, OverflowError) as e:
								errors += 1
								Domoticz.Error(f"Invalid gas hour, {date}: {e} | Érvénytelen gázóra, {date}: {e}")
						Domoticz.Log(f"Gas hourly records prepared: {len(gas_short)} | Előkészített órás gázbejegyzések: {len(gas_short)}")
					except (KeyError, ValueError, TypeError, IndexError, OverflowError) as e:
						errors += 1
						Domoticz.Error(f"Gas reconstruction unavailable: {e} | Gázadat-rekonstrukció nem lehetséges: {e}")

			# Prepare all source records for overwrite | Minden forrásrekord előkészítése felülírásra
			pending_dates = sorted(source_rows)

			if not pending_dates:

				total_skipped += skipped
				total_errors += errors

				Domoticz.Log(f"No historical records to import, IDX {new_idx} | Nincs importálható történeti bejegyzés, IDX {new_idx}")
				continue

			# Enable historical writes only when needed | Történeti írás engedélyezése csak szükség esetén
			if not set_history_mode(migration_options):
				Domoticz.Error(f"Unable to enable AddDBLogEntry, IDX {new_idx} | Az AddDBLogEntry engedélyezése sikertelen, IDX {new_idx}")
				if not set_history_mode(normal_options):
					Domoticz.Error(f"Unable to disable AddDBLogEntry, IDX {new_idx} | Az AddDBLogEntry kikapcsolása sikertelen, IDX {new_idx}")
				total_errors += errors + 1
				break
			Domoticz.Log(f"AddDBLogEntry enabled, IDX {new_idx} | AddDBLogEntry engedélyezve, IDX {new_idx}")

			expected_rows = {}
			first_verified = set()
			abort_import = False

			try:

				# Process historical records | Történeti bejegyzések feldolgozása
				for date in sorted(pending_dates, key=lambda date: (len(date), date)):

					row = source_rows[date]

					try:

						# Electricity history | Villamosenergia-előzmények
						if len(date) == 16 and old_unit == 102:
							counters = p1_short[date]
							usage = int(row["v1"]) + int(row["v2"])
							delivery = -int(row["r1"]) - int(row["r2"])
							svalue = ";".join(str(value) for value in counters + (usage, delivery)) + f";{date}:00"
							# P1 graph exposes relative energy, not absolute counters | A P1 grafikon relatív energiát mutat, nem abszolút számlálókat
							verify_keys = ()

						elif len(date) == 16 and old_unit == 121:
							counter, usage = gas_short[date]
							svalue = f"{counter};{usage};{date}:00"
							verify_keys = ("v",)

						elif len(date) == 16:
							value = int(round(float(row["v"]) * 1000))
							svalue = f"{value};0;{date}:00"
							verify_keys = ("v",)

						elif old_unit == 102:

							# Skip invalid negative meter readings | Érvénytelen negatív mérőállások kihagyása
							if any(float(row[key]) < 0 for key in ("c1", "c2", "c3", "c4")):
								Domoticz.Log(f"Invalid P1 daily record skipped, date={date} | Hibás napi P1 rekord kihagyva, dátum={date}")
								skipped += 1
								continue
							v1 = int(round(float(row["v1"]) * 1000))
							v2 = int(round(float(row["v2"]) * 1000))
							r1 = int(round(float(row["r1"]) * 1000))
							r2 = int(round(float(row["r2"]) * 1000))

							c1 = int(round(float(row["c1"]) * 1000)) + v1
							c2 = int(round(float(row["c2"]) * 1000)) + r1
							c3 = int(round(float(row["c3"]) * 1000)) + v2
							c4 = int(round(float(row["c4"]) * 1000)) + r2

							svalue = f"{v1};{v2};{r1};{r2};0;0;{c1};{c2};{c3};{c4};{date}"

							verify_keys = (
								"v1", "v2", "r1", "r2",
								"c1", "c2", "c3", "c4"
							)

						# Gas history | Gázfogyasztási előzmények
						elif old_unit == 121:

							usage = int(round(float(row["v"]) * 1000))
							counter = int(round(float(row["c"]) * 1000)) + usage

							if usage < 0 or counter < 0:
								skipped += 1
								continue

							svalue = f"{counter};{usage};{date}"

							verify_keys = ("v", "c")

						# Voltage and current history | Feszültség- és áramerősség-előzmények
						else:

							minimum = int(round(float(row["v_min"]) * 1000))
							maximum = int(round(float(row["v_max"]) * 1000))
							average = int(round(float(row.get("v_avg", 0)) * 1000))

							if minimum > maximum:
								errors += 1
								continue

							if "v_avg" in row and not minimum <= average <= maximum:
								errors += 1
								continue

							svalue = f"{minimum};0;{maximum};0;{average};0;0;0;0;0;{date}"

							verify_keys = ("v_min", "v_max", "v_avg") if "v_avg" in row else ("v_min", "v_max")

						expected = {
							key: float(row[key])
							for key in verify_keys
						}

					except (KeyError, ValueError, TypeError, OverflowError) as e:
						Domoticz.Error(f"Invalid history record, IDX {old_idx}, date {date}: {e} | Érvénytelen mérési bejegyzés, IDX {old_idx}, dátum {date}: {e}")
						errors += 1
						continue

					# Insert or overwrite historical record | Történeti bejegyzés mentése vagy felülírása
					result = DomoticzAPI(
						f"type=command&param=udevice&idx={new_idx}&nvalue=0&svalue={svalue}"
					)

					if not result or result.get("status") != "OK":
						Domoticz.Error(f"History import failed, IDX {new_idx}, date {date} | Mérési adat importálása sikertelen, IDX {new_idx}, dátum {date}")
						errors += 1
						abort_import = True
						break

					expected_rows[date] = expected

					# Verify first imported record | Első importált bejegyzés ellenőrzése
					if len(date) not in first_verified and old_unit != 121 and not (old_unit == 102 and len(date) == 16):

						year = int(date[:4])

						check_data = DomoticzAPI(
							f"type=command&param=graph&sensor=counter&idx={new_idx}&range=day" if len(date) == 16 else f"type=command&param=graph&sensor=counter&idx={new_idx}&range=year&actyear={year}"
						)

						verified = False

						if check_data:

							for check_row in check_data.get("result", []):

								if check_row.get("d") != date:
									continue

								try:
									verified = all(
										abs(float(check_row[key]) - value) <= 0.0005
										for key, value in expected.items()
									)

								except (KeyError, ValueError, TypeError):
									verified = False

								if verified:
									break

						if not verified:

							Domoticz.Error(f"First historical record verification failed, IDX {new_idx}, date {date} | Az első történeti bejegyzés ellenőrzése sikertelen, IDX {new_idx}, dátum {date}")
							errors += 1
							abort_import = True
							break

						first_verified.add(len(date))

						Domoticz.Log(f"First historical record verified, IDX {new_idx}, date {date} | Az első történeti bejegyzés ellenőrizve, IDX {new_idx}, dátum {date}")

			finally:
				# Explicitly disable the temporary flag before final verification | Az ideiglenes jelző explicit kikapcsolása a végleges ellenőrzés előtt
				normal_restored = set_history_mode(normal_options)
				if not normal_restored:
					Domoticz.Error(f"Unable to disable AddDBLogEntry, IDX {new_idx} | Az AddDBLogEntry kikapcsolása sikertelen, IDX {new_idx}")
					errors += 1
					abort_import = True
				else:
					Domoticz.Log(f"AddDBLogEntry disabled after writing, IDX {new_idx} | AddDBLogEntry kikapcsolva írás után, IDX {new_idx}")

			# Verify all imported records | Összes importált bejegyzés ellenőrzése
			if expected_rows and normal_restored:

				verify_years = sorted({
					int(date[:4])
					for date in expected_rows if len(date) == 10
				})

				verified_rows = set()
				boundary_dates = set()

				for year in verify_years + ([None] if any(len(date) == 16 for date in expected_rows) else []):

					check_data = DomoticzAPI(
						f"type=command&param=graph&sensor=counter&idx={new_idx}&range=day" if year is None else f"type=command&param=graph&sensor=counter&idx={new_idx}&range=year&actyear={year}"
					)

					if not check_data:
						continue

					if year is None and old_unit == 102:
						# Verify imported intervals and report mixed boundaries separately | Importált intervallumok ellenőrzése és vegyes határpontok külön naplózása
						requested = set(expected_rows).intersection(p1_short)
						visible = set()
						matched = set()
						failed = set()
						previous = None
						graph_dates = [row.get("d", "") for row in check_data.get("result", []) if len(row.get("d", "")) == 16]
						first_visible = min(graph_dates) if graph_dates else None
						for check_row in check_data.get("result", []):
							date = check_row.get("d", "")
							if date >= short_cutoff:
								continue
							if date in requested:
								visible.add(date)
							previous_date = previous.get("d", "") if previous is not None else ""
							# Only compare exact increments between two imported records | Pontos növekmény összehasonlítása csak két importált bejegyzés között
							if previous_date[:10] == date[:10] and previous is not None:
								endpoints = {date, previous_date}.intersection(requested)
								if len(endpoints) == 2:
									expected_delta = tuple(a - b for a, b in zip(p1_short[date], p1_short[previous_date]))
									try:
										elapsed = (datetime.strptime(date, "%Y-%m-%d %H:%M") - datetime.strptime(previous_date, "%Y-%m-%d %H:%M")).total_seconds()

										if elapsed <= 0:
											raise ValueError("Invalid sample interval")

										factor = int(3600 / elapsed)

										if factor < 1:
											raise ValueError("Invalid sample multiplier")

										power = (
											int(check_row["v1"]),
											int(check_row["v2"]),
											-int(check_row["r1"]),
											-int(check_row["r2"])
										)

										if any(value < 0 or value % factor for value in power):
											raise ValueError("Invalid tariff increment")

										actual = tuple(value // factor for value in power)

										energy_import = int(check_row["eu"]) - int(previous["eu"])
										energy_export = int(previous.get("eg", 0)) - int(check_row.get("eg", 0))

										if sum(actual[:2]) != energy_import or sum(actual[2:]) != energy_export:
											raise ValueError("Energy increment mismatch")
										if actual != expected_delta:
											raise ValueError(f"actual={actual}, expected={expected_delta}")
										matched.update(endpoints)
									except (KeyError, ValueError, TypeError, OverflowError) as e:
										failed.update(endpoints)
										Domoticz.Error(f"P1 interval mismatch, IDX {new_idx}, {previous_date} -> {date}, expected={expected_delta}: {e} | P1 intervallumeltérés, IDX {new_idx}, {previous_date} -> {date}, elvárt={expected_delta}: {e}")
								elif endpoints:
									# Existing samples may differ from the source snapshot; do not overwrite or claim an exact match | A meglévő minták eltérhetnek a forrás pillanatfelvételétől; nincs felülírás vagy igazolt egyezés
									try:
										p1_delta(previous, check_row)
									except (KeyError, ValueError, TypeError, OverflowError) as e:
										errors += 1
										Domoticz.Error(f"P1 mixed boundary anomaly, IDX {new_idx}, {previous_date} -> {date}: {e} | P1 importált és meglévő adat határán észlelt eltérés, IDX {new_idx}, {previous_date} -> {date}: {e}")
									else:
										Domoticz.Log(f"P1 mixed boundary not compared, IDX {new_idx}, {previous_date} -> {date} | P1 importált és meglévő adat határán nincs pontos összehasonlítás, IDX {new_idx}, {previous_date} -> {date}")
							previous = check_row
						verified_rows.update(matched - failed)
						# Do not claim verification of graph boundary records | A grafikon határpontjait ne tekintsük igazoltnak
						boundary_dates = (visible - matched - failed)
						if first_visible is not None:
							boundary_dates.update(date for date in requested - visible if date < first_visible)
						boundary += len(boundary_dates)
						for date in sorted(boundary_dates):
							Domoticz.Log(f"P1 boundary not verifiable, IDX {new_idx}, date {date}, visible={date in visible} | P1 határpont nem igazolható, IDX {new_idx}, dátum {date}, látható={date in visible}")
						continue

					for check_row in check_data.get("result", []):

						date = check_row.get("d", "")

						if date not in expected_rows:
							continue

						try:
							if all(
								abs(float(check_row[key]) - value) <= 0.0005
								for key, value in expected_rows[date].items()
							):
								verified_rows.add(date)

						except (KeyError, ValueError, TypeError):
							continue

				# Handle expired short-term phase records | Lejárt rövid távú fázisadatok kezelése
				if old_unit in (108, 109, 110, 111, 112, 113):

					expiration = datetime.now() - timedelta(hours=24)

					for date in sorted(set(expected_rows) - verified_rows):

						if len(date) != 16:
							continue

						if datetime.strptime(date, "%Y-%m-%d %H:%M") < expiration:

							boundary_dates.add(date)
							boundary += 1

							Domoticz.Log(f"Short-term record expired during migration, IDX {new_idx}, date {date} | Rövid távú bejegyzés lejárt a migráció során, IDX {new_idx}, dátum {date}")
				
				written = len(verified_rows)

				unverified = len(expected_rows) - written - boundary

				if unverified:

					for date in sorted(set(expected_rows) - verified_rows - boundary_dates):
						Domoticz.Error(f"Unverified record, IDX {new_idx}, date {date}, expected={expected_rows[date]}, counters={p1_short.get(date)} | Nem igazolt bejegyzés, IDX {new_idx}, dátum {date}, elvárt={expected_rows[date]}, számlálók={p1_short.get(date)}")
					errors += unverified
					abort_import = True

					Domoticz.Error(f"Unverified historical records, IDX {new_idx}: {unverified} | Nem igazolt történeti bejegyzések, IDX {new_idx}: {unverified}")

			total_written += written
			total_boundary += boundary
			total_skipped += skipped
			total_errors += errors

			if written > 0 and errors == 0:
				migrated += 1

			Domoticz.Log(f"IDX {old_idx} -> {new_idx}: verified={written}, boundary={boundary}, skipped={skipped}, errors={errors} | IDX {old_idx} -> {new_idx}: ellenőrizve={written}, határpont={boundary}, kihagyva={skipped}, hibák={errors}")

			# Abort migration on historical write failure | Migráció megszakítása történeti írási hiba esetén
			if abort_import:

				Domoticz.Error("History migration aborted for safety | Mérési előzmények migrálása biztonsági okból megszakítva")
				break

		Domoticz.Log(f"History migration finished: devices={migrated}, verified={total_written}, boundary={total_boundary}, skipped={total_skipped}, errors={total_errors} | Mérési előzmények migrálása befejeződött: eszközök={migrated}, ellenőrizve={total_written}, határpont={total_boundary}, kihagyva={total_skipped}, hibák={total_errors}")


	def resetMigrationMode(self):

		# Retrieve current hardware configuration | Aktuális hardverkonfiguráció lekérése
		hardware_data = DomoticzAPI("type=command&param=gethardware")

		if not hardware_data:
			Domoticz.Error("Unable to retrieve hardware configuration | A hardverkonfiguráció lekérése sikertelen")
			return

		hardware = next(
			(item for item in hardware_data.get("result", [])
			if str(item["idx"]) == str(Parameters["HardwareID"])),
			None
		)

		if hardware is None:
			Domoticz.Error("Current hardware not found | Az aktuális hardver nem található")
			return

		# Preserve all hardware settings except Mode3 | Minden hardverbeállítás megőrzése a Mode3 kivételével
		params = {
			"type": "command",
			"param": "updatehardware",
			"idx": hardware["idx"],
			"htype": hardware["Type"],
			"name": hardware["Name"],
			"enabled": hardware["Enabled"],
			"address": hardware["Address"],
			"port": hardware["Port"],
			"serialport": hardware["SerialPort"],
			"username": Parameters["Username"],
			"password": Parameters["Password"],
			"extra": hardware["Extra"],
			"datatimeout": hardware["DataTimeout"],
			"loglevel": hardware["LogLevel"],
			"Mode1": hardware["Mode1"],
			"Mode2": hardware["Mode2"],
			"Mode3": "No",
			"Mode4": hardware["Mode4"],
			"Mode5": hardware["Mode5"],
			"Mode6": hardware["Mode6"]
		}

		# Prepare asynchronous API request | Aszinkron API-kérés előkészítése
		self.migrationResetURL = "/json.htm?" + parse.urlencode(params)

		self.migrationResetConnection = Domoticz.Connection(
			Name="MigrationReset",
			Transport="TCP/IP",
			Protocol="HTTP",
			Address=Parameters["Address"],
			Port=str(Parameters["Port"])
		)

		self.migrationResetConnection.Connect()


	def onConnect(self, Connection, Status, Description):

		if Connection.Name != "MigrationReset":
			return

		if Status != 0:
			Domoticz.Error(f"Migration reset connection failed: {Description} | A migrációs beállítás visszaállításához szükséges kapcsolat sikertelen: {Description}")
			return

		headers = {
			"Accept": "application/json"
		}

		# Add authentication if configured | Hitelesítés hozzáadása, ha be van állítva
		if Parameters["Username"] != "":
			credentials = "{}:{}".format(Parameters["Username"], Parameters["Password"])
			encoded_credentials = base64.b64encode(credentials.encode("utf-8")).decode("ascii")
			headers["Authorization"] = "Basic " + encoded_credentials

		Domoticz.Log("Resetting migration mode to No | Migrációs beállítás visszaállítása Nem értékre")

		Connection.Send({
			"Verb": "GET",
			"URL": self.migrationResetURL,
			"Headers": headers
		})


global _plugin
_plugin = BasePlugin()


def onStart():
	global _plugin
	_plugin.onStart()


def onStop():
	global _plugin
	_plugin.onStop()


def onCommand(Unit, Command, Level, Color):
	global _plugin
	_plugin.onCommand(Unit, Command, Level, Color)


def onHeartbeat():
	global _plugin
	_plugin.onHeartbeat()

def onConnect(Connection, Status, Description):
	global _plugin
	_plugin.onConnect(Connection, Status, Description)


# Plugin utility functions | Beépülőmodul segédfüggvényei ---------------------------------------------------

def P1API():

	resultJson = None
	url = "http://{}/api/v1/telegram".format(Parameters["Mode1"])
	Domoticz.Debug("Calling HomeWizard P1 API | HomeWizard P1 API hívása: {}".format(url))

	try:
		req = request.Request(url)
		response = request.urlopen(req, timeout=5)

		if response.status == 200:
			telegram = response.read().decode('utf-8', errors='replace')
			resultJson = parseHomeWizardTelegram(telegram)
		else:
			Domoticz.Error("HomeWizard P1 API HTTP error | HomeWizard P1 API HTTP-hiba = {}".format(response.status))

	except Exception as e:
		Domoticz.Error("HomeWizard P1 API error | HomeWizard P1 API-hiba: {}".format(e))

	return resultJson

def DomoticzAPI(APICall):

	resultJson = None
	url = "http://{}:{}/json.htm?{}".format(Parameters["Address"], Parameters["Port"], parse.quote(APICall, safe="&="))
	Domoticz.Debug("Calling Domoticz API | Domoticz API hívása: {}".format(url))
	try:
		req = request.Request(url)
		if Parameters["Username"] != "":
			Domoticz.Debug("Adding authentication for user | Hitelesítés hozzáadása a felhasználóhoz: {}".format(Parameters["Username"]))
			credentials = ('%s:%s' % (Parameters["Username"], Parameters["Password"]))
			encoded_credentials = base64.b64encode(credentials.encode('utf-8'))
			req.add_header('Authorization', 'Basic %s' % encoded_credentials.decode("ascii"))

		response = request.urlopen(req)
		if response.status == 200:
			resultJson = json.loads(response.read().decode('utf-8'))
			if resultJson["status"] != "OK":
				Domoticz.Error("Domoticz API returned an error | A Domoticz API hibát adott vissza, állapot = {}".format(resultJson["status"]))
				resultJson = None
		else:
			Domoticz.Error("Domoticz API HTTP error | Domoticz API HTTP-hiba = {}".format(response.status))
	except:
		Domoticz.Error("Error calling '{}' | Hiba a(z) '{}' hívásakor".format(url, url))
	return resultJson


# Generic helper functions | Általános segédfüggvények
def DumpConfigToLog():
	for x in Parameters:
		if Parameters[x] != "":
			# Hide password in debug log | Jelszó elrejtése a hibakeresési naplóban
			value = "********" if x == "Password" else str(Parameters[x])
			Domoticz.Debug("'" + x + "':'" + value + "'")

	Domoticz.Debug("Device count | Eszközök száma: " + str(len(Devices)))

	for x in Devices:
		Domoticz.Debug("Device | Eszköz: " + str(x) + " - " + str(Devices[x]))
		Domoticz.Debug("Device ID | Eszközazonosító: '" + str(Devices[x].ID) + "'")
		Domoticz.Debug("Device Name | Eszköznév: '" + Devices[x].Name + "'")
		Domoticz.Debug("Device nValue | Eszköz nValue: " + str(Devices[x].nValue))
		Domoticz.Debug("Device sValue | Eszköz sValue: '" + Devices[x].sValue + "'")
		Domoticz.Debug("Device LastLevel | Eszköz utolsó szintje: " + str(Devices[x].LastLevel))

	return

def _obis_value(telegram, obis, default=""):
	pattern = re.escape(obis) + r"\(([^)]*)\)"
	match = re.search(pattern, telegram)
	if match:
		return match.group(1).strip()
	return default

def _obis_float(telegram, obis, default=0.0):
	value = _obis_value(telegram, obis, "")
	if value == "":
		return default

	value = value.split("*")[0].strip().replace(",", ".")
	try:
		return float(value)
	except:
		return default

def parseHomeWizardTelegram(telegram):

	data = {}

	# --- Electricity data detection | Villamosenergia-adatok felismerése ---
	data["electricity_available"] = (
		_obis_float(telegram, "1-0:1.8.0", None) is not None
		or _obis_float(telegram, "1-0:1.8.1", None) is not None
		or _obis_float(telegram, "1-0:1.8.2", None) is not None
	)

	# --- Basic identifiers | Alapazonosítók ---
	data["meter_serial_number"] = _obis_value(telegram, "0-0:96.1.0", "")
	data["current_tariff"] = _obis_value(telegram, "0-0:96.14.0", "----")
	data["circuit_breaker_status"] = _obis_value(telegram, "0-0:96.50.68", "OFF")

	# --- Active energy import / export | Hatásos energia vételezés / visszatáplálás ---
	data["active_import_energy_total"] = _obis_float(telegram, "1-0:1.8.0")
	data["active_import_energy_tariff_1"] = _obis_float(telegram, "1-0:1.8.1")
	data["active_import_energy_tariff_2"] = _obis_float(telegram, "1-0:1.8.2")
	data["active_import_energy_tariff_3"] = _obis_float(telegram, "1-0:1.8.3")
	data["active_import_energy_tariff_4"] = _obis_float(telegram, "1-0:1.8.4")

	data["active_export_energy_total"] = _obis_float(telegram, "1-0:2.8.0")
	data["active_export_energy_tariff_1"] = _obis_float(telegram, "1-0:2.8.1")
	data["active_export_energy_tariff_2"] = _obis_float(telegram, "1-0:2.8.2")
	data["active_export_energy_tariff_3"] = _obis_float(telegram, "1-0:2.8.3")
	data["active_export_energy_tariff_4"] = _obis_float(telegram, "1-0:2.8.4")

	# --- Reactive energy | Meddő energia ---
	data["reactive_import_energy"] = _obis_float(telegram, "1-0:3.8.0")
	data["reactive_export_energy"] = _obis_float(telegram, "1-0:4.8.0")
	data["reactive_energy_qi"] = _obis_float(telegram, "1-0:5.8.0")
	data["reactive_energy_qii"] = _obis_float(telegram, "1-0:6.8.0")
	data["reactive_energy_qiii"] = _obis_float(telegram, "1-0:7.8.0")
	data["reactive_energy_qiv"] = _obis_float(telegram, "1-0:8.8.0")

	# --- Voltage | Feszültség ---
	data["voltage_phase_l1"] = _obis_float(telegram, "1-0:32.7.0")
	data["voltage_phase_l2"] = _obis_float(telegram, "1-0:52.7.0")
	data["voltage_phase_l3"] = _obis_float(telegram, "1-0:72.7.0")

	# --- Current | Áram ---
	data["current_phase_l1"] = _obis_float(telegram, "1-0:31.7.0")
	data["current_phase_l2"] = _obis_float(telegram, "1-0:51.7.0")
	data["current_phase_l3"] = _obis_float(telegram, "1-0:71.7.0")

	# --- Power factor / frequency | Teljesítménytényező / frekvencia ---
	data["power_factor"] = _obis_float(telegram, "1-0:13.7.0")
	data["power_factor_l1"] = _obis_float(telegram, "1-0:33.7.0")
	data["power_factor_l2"] = _obis_float(telegram, "1-0:53.7.0")
	data["power_factor_l3"] = _obis_float(telegram, "1-0:73.7.0")
	data["frequency"] = _obis_float(telegram, "1-0:14.7.0")

	# --- Reactive current | Meddő áram ---
	pf1 = min(1.0, abs(data["power_factor_l1"]))
	pf2 = min(1.0, abs(data["power_factor_l2"]))
	pf3 = min(1.0, abs(data["power_factor_l3"]))

	data["current_phase_Bl1"] = data["current_phase_l1"] * math.sqrt(max(0.0, 1.0 - pf1 * pf1))
	data["current_phase_Bl2"] = data["current_phase_l2"] * math.sqrt(max(0.0, 1.0 - pf2 * pf2))
	data["current_phase_Bl3"] = data["current_phase_l3"] * math.sqrt(max(0.0, 1.0 - pf3 * pf3))

	# --- Instantaneous active power | Pillanatnyi hatásos teljesítmény ---
	data["instantaneous_power_import"] = _obis_float(telegram, "1-0:1.7.0")
	data["instantaneous_power_export"] = _obis_float(telegram, "1-0:2.7.0")

	# --- Instantaneous reactive power | Pillanatnyi meddő teljesítmény ---
	data["instantaneous_reactive_power_qi"] = _obis_float(telegram, "1-0:5.7.0")
	data["instantaneous_reactive_power_qii"] = _obis_float(telegram, "1-0:6.7.0")
	data["instantaneous_reactive_power_qiii"] = _obis_float(telegram, "1-0:7.7.0")
	data["instantaneous_reactive_power_qiv"] = _obis_float(telegram, "1-0:8.7.0")

	# --- Active power by phase | Fázisonkénti hatásos teljesítmény ---
	# The telegram has no separate import/export values for L1/L2/L3, so estimate them | A telegramban nincs külön import/export érték az L1/L2/L3 fázisokra, ezért becslést alkalmazunk
	# P = U * I * cos(phi) / 1000 | Hatásos teljesítmény = feszültség × áram × teljesítménytényező / 1000
	p1 = (data["voltage_phase_l1"] * data["current_phase_l1"] * data["power_factor_l1"]) / 1000.0
	p2 = (data["voltage_phase_l2"] * data["current_phase_l2"] * data["power_factor_l2"]) / 1000.0
	p3 = (data["voltage_phase_l3"] * data["current_phase_l3"] * data["power_factor_l3"]) / 1000.0

	def split_power(p):
		if p >= 0:
			return p, 0.0
		else:
			return 0.0, abs(p)

	imp1_est, exp1_est = split_power(p1)
	imp2_est, exp2_est = split_power(p2)
	imp3_est, exp3_est = split_power(p3)

	total_imp_est = imp1_est + imp2_est + imp3_est
	total_exp_est = exp1_est + exp2_est + exp3_est

	total_imp_real = data["instantaneous_power_import"]
	total_exp_real = data["instantaneous_power_export"]

	if total_imp_est > 0:
		scale_imp = total_imp_real / total_imp_est
	else:
		scale_imp = 0.0

	if total_exp_est > 0:
		scale_exp = total_exp_real / total_exp_est
	else:
		scale_exp = 0.0

	data["instantaneous_power_import_l1"] = imp1_est * scale_imp
	data["instantaneous_power_import_l2"] = imp2_est * scale_imp
	data["instantaneous_power_import_l3"] = imp3_est * scale_imp

	data["instantaneous_power_export_l1"] = exp1_est * scale_exp
	data["instantaneous_power_export_l2"] = exp2_est * scale_exp
	data["instantaneous_power_export_l3"] = exp3_est * scale_exp

	# If total export is available but per-phase export is not, proportional allocation may be added later | Ha az összes visszatáplálás ismert, de a fázisonkénti nem, később arányos felosztás is alkalmazható
	# For now, keep the implementation stable and simple | Egyelőre maradjon stabil és egyszerű a megvalósítás

	# --- Gas meter reading | Gázmérő leolvasása ---
	data["gas_meter_m3"] = None

	for channel in range(1, 5):
		device_type = _obis_value(telegram, f"0-{channel}:24.1.0", "")

		if device_type != "003":
			continue

		pattern = rf"0-{channel}:24\.2\.1\([^)]*\)\((\d+(?:\.\d+)?)\*m3\)"
		match = re.search(pattern, telegram)

		if match:
			data["gas_meter_m3"] = float(match.group(1))
			break

	return data
