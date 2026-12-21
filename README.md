# STEINEL IP Sensors

Community Home Assistant setup wizard for IP sensors with native MQTT Discovery. Experimental 0.1.0. Not affiliated with STEINEL. [Český návod](#instalace)

[Install via HACS custom repository](https://my.home-assistant.io/redirect/hacs_repository/?owner=Koubkovi7&repository=ha-steinel-ip&category=integration)

## Instalace

1. V HA připrav integraci MQTT s funkčním brokerem (například Mosquitto), zapnutým Discovery a výchozím prefixem `homeassistant`. Pro senzor vytvoř samostatný účet. Nepoužívej heslo správce HA.
2. V HACS otevři nabídku ⋮ → Vlastní repozitáře. Přidej `https://github.com/Koubkovi7/ha-steinel-ip` jako **Integrace**. Stáhni STEINEL IP Sensors a restartuj HA.
3. V Nastavení → Zařízení a služby vyber nalezený senzor nebo Přidat integraci → STEINEL IP Sensors. Zadej místní IPv4 senzoru. Automatické nalezení vyžaduje mDNS a název služby začínající STEINEL.
4. Porovnej otisk SHA-256 s důvěryhodným údajem z Settings → SSL Certificate v senzoru. Při neshodě nepokračuj. Zadej heslo správce senzoru, adresu brokeru dostupnou ze sítě senzoru a přihlášení MQTT. U Mosquitto na HA OS použij LAN adresu HA, nikoli interní název core-mosquitto.
5. Ověřené TLS používá port 8883, vyžaduje důvěryhodný CA certifikát v senzoru a odpovídající jméno brokeru. Port 1883 bez TLS přenáší heslo i měření nešifrovaně. Používej jej pouze v izolované důvěryhodné síti.
6. Potvrzením se zapne MQTT, Home Assistant Discovery, JSON, hlášení změn a periodické odesílání po 60 s. V Dashboard → Data sending settings ověř Send on change u přítomnosti. Zkontroluj MQTT Connected na senzoru a zařízení v integraci MQTT v HA. Vyzkoušej přítomnost i odchod.

### Omezení a odebrání

Ověřeno pouze čtení struktury REST na Multisensor EO. Zápis a vznik entit v HA čekají na praktický test. Pro Bluetooth Mesh knihovnu není tento projekt určen. Uložená konfigurace nepotvrzuje spojení s brokerem. Existující nastavení MQTT průvodce nepřepisuje. Po chybě zkontroluj stav ve webu senzoru před dalším pokusem.

Hesla se neukládají do záznamu integrace. Senzor si ukládá přístup k brokeru. Odstranění průvodce nezastaví přenos. Pro odebrání entit vypni nejdřív Discovery při připojeném brokeru, poté MQTT na senzoru a odstraň záznam v HA.

## English setup

Configure HA MQTT discovery with the default prefix and a dedicated sensor login. Install through HACS as a custom integration and restart HA. Add STEINEL IP Sensors, enter its private IPv4 address and verify its HTTPS fingerprint independently. Supply sensor admin credentials and a LAN-accessible MQTT broker and account. Verified TLS requires the broker CA on the device and port 8883. Plain MQTT on 1883 exposes credentials and data. Confirm only on a trusted network.

The wizard configures change reporting and a 60-second refresh. Verify per-property change reporting on the sensor, broker connection and entities under MQTT. Existing MQTT configurations are left alone. Disable discovery while connected before disabling MQTT to remove entities. Removing the wizard alone does not stop publishing.

The sensor needs permission to publish its own `steinel/<mac>/#` measurements and its discovery messages under `homeassistant/`. Restrict broker permissions to the intended device. No remote command topic is configured.

MIT license. Updates follow the default branch until tagged releases are available.
